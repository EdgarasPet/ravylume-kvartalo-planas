"""Advisory corridor checks on rendered metric paint and pavement.

Recognise local drawing conventions geometrically. Never extrapolate a row
beyond its observed endpoints. Tolerances are for the drawing, not regulations.
"""

from dataclasses import dataclass
from statistics import median

from shapely import LineString, Point, Polygon, STRtree, get_parts, is_valid_reason, union_all
from shapely.ops import nearest_points

from .cycle_corridor import PAINT, RED, WIDTH
from .geometry import IDENTITY
from .parking_quality import _groups, _parts, _rect
from .surface_quality import _shape, _sheets
from .zones import _linear_paths


@dataclass
class Bar:
    key: str
    polygon: object
    axis: complex
    length: float
    width: float

    @property
    def center(self):
        return complex(*self.polygon.centroid.coords[0])


def _segment(a, b):
    return LineString([(a.real, a.imag), (b.real, b.imag)])


def _bars(group, node):
    if (node.get("visibility") == "hidden" or node.get("opacity") == "0"
            or node.get("mask") or node.get("fill-opacity") == "0"):
        return
    for polygon in _parts(node):
        axis, length, width = _rect(polygon)
        if polygon.area >= .72 * length * width:
            yield Bar(group.get("data-object-id"), polygon, axis, length, width)


def _cycle(group, counts, emit):
    """Use only the composed finish. Survey underlays may span a real gap."""
    key = group.get("data-object-id")
    parts = []
    invalid = []
    dashes = []
    for node in group:
        if node.get("display") == "none" or node.get("visibility") == "hidden" or node.get("opacity") == "0":
            continue
        if node.get("fill") == RED:
            if node.get("transform") or node.get("mask") or node.get("clip-path"):
                return
            try:
                # Check serialized rings before _shape repairs them for sampling.
                for pts, closed in _linear_paths(node.get("d", "")):
                    if closed and len(pts) >= 3:
                        poly = Polygon(pts)
                        if not poly.is_valid:
                            # GEOS typically appends the conflict point in brackets.
                            reason = is_valid_reason(poly)
                            location = reason.partition("[")[2].partition("]")[0].split()
                            invalid.append(Point(*map(float, location)) if len(location) == 2 else poly.centroid)
                shape = _shape(node, IDENTITY)
            except ValueError:
                return
            if shape is not None:
                parts.append(shape)
        elif node.get("fill") == PAINT:
            dashes.extend(b for b in _bars(group, node)
                          if .6 < b.length < 1.4 and .07 < b.width < .19)
    if not parts or not dashes:
        return
    for location in invalid:
        emit("surface.cycle_ring", [key], location.x, location.y,
             "Dviračių tako kontūras kerta pats save arba turi sutapusių briaunų.")
    track = union_all(parts)
    counts["cycle_profiles"] += 1
    counts["cycle_dashes"] += len(dashes)
    # A hairline gap can fall between stations, even in a long straight.
    strips = [p for p in get_parts(track) if p.area > .5]
    tree = STRtree(strips)
    for i, strip in enumerate(strips):
        for j in tree.query(strip, predicate="dwithin", distance=.45):
            if j <= i:
                continue
            a, b = nearest_points(strip, strips[j])
            if a.distance(b) > .005:
                emit("surface.cycle_gap", [key], (a.x+b.x)/2, (a.y+b.y)/2,
                     f"Tarp dviračių tako dalių liko {a.distance(b):.3f} m tarpas.")
    for bar in dashes:
        c = bar.center
        if not track.covers(bar.polygon):
            emit("marking.cycle_outside", [key], c.real, c.imag,
                 "Dviračių tako ašies brūkšnys išeina už dangos.")
            continue
        for offset in (-.35, 0, .35):
            station = c + offset * bar.length * bar.axis
            point = Point(station.real, station.imag)
            # At a skew mouth the ray can exit diagonally through the street
            # gate. Only measure cuts with track continuing on both sides.
            if not track.covers(_segment(station - .6 * bar.axis, station + .6 * bar.axis)):
                continue
            normal = 1j * bar.axis * WIDTH
            cut = track.intersection(_segment(station - normal, station + normal))
            section = next((p for p in get_parts(cut)
                            if p.geom_type == "LineString" and p.distance(point) < .001), None)
            if section is None:
                continue
            counts["cycle_sections"] += 1
            # Forks and terminal flares can legitimately exceed nominal width.
            if section.length < WIDTH - .06:
                emit("surface.cycle_pinch", [key], point.x, point.y,
                     f"Dviračių tako skerspjūvis {section.length:.2f} m, numatyta {WIDTH:.2f} m.")
                break
            if section.length <= WIDTH + .06 and abs(section.project(point)-section.length/2) > .08:
                emit("marking.cycle_axis", [key], point.x, point.y,
                     "Brūkšnys nutolęs nuo dviračių tako vidurio daugiau kaip 8 cm.")
                break
    _rhythm(dashes, 4, counts, emit, cycle=True)


def _rhythm(bars, pitch, counts, emit, cycle=False):
    """Nearest neighbours along local tangents, allowing for curved approaches."""
    points = [b.polygon.centroid for b in bars]
    tree = STRtree(points)
    seen = set()
    for i, a in enumerate(bars):
        neighbours = {}
        for j in tree.query(points[i], predicate="dwithin", distance=2.1*pitch):
            if i == j:
                continue
            b = bars[j]
            direction = b.axis / a.axis
            if abs(direction.real) < (.75 if cycle else .97):
                continue
            tangent = a.axis + (b.axis if direction.real > 0 else -b.axis)
            delta = (b.center - a.center) * abs(tangent) / tangent
            if abs(delta.imag) > (.65 if cycle else .5) or abs(delta.real) < 1:
                continue
            side = delta.real > 0
            if abs(delta) < neighbours.get(side, (float("inf"),))[0]:
                neighbours[side] = abs(delta), int(j)
        for gap, j in neighbours.values():
            pair = tuple(sorted((i, j)))
            if pair in seen:
                continue
            seen.add(pair)
            counts["cycle_intervals" if cycle else "road_intervals"] += 1
            # Arc distance exceeds the chord on a bend.
            if not (pitch - (.3 if cycle else .10) <= gap <= pitch + .1):
                b = bars[j]
                c = (a.center + b.center)/2
                emit("marking.cycle_pitch" if cycle else "marking.lane_pitch",
                     [a.key, b.key], c.real, c.imag,
                     f"Gretimų brūkšnių centrus skiria {gap:.2f} m, įprastas žingsnis {pitch} m.")


def _zebra_rows(bars):
    """Group transverse bars across one potential missing stripe, in either winding."""
    points = [b.polygon.centroid for b in bars]
    tree = STRtree(points)
    visited = set()
    for first in range(len(bars)):
        if first in visited:
            continue
        stack = [first]
        row = []
        while stack:
            i = stack.pop()
            if i in visited:
                continue
            visited.add(i)
            a = bars[i]
            row.append(a)
            for j in tree.query(points[i], predicate="dwithin", distance=2.25):
                b = bars[j]
                if (abs((b.axis/a.axis).real) > .97
                        and abs(((b.center-a.center)/a.axis).real) < .4):
                    stack.append(int(j))
        if len(row) < 3:
            continue
        axis = row[0].axis
        vectors = [b.axis if (b.axis/axis).real > 0 else -b.axis for b in row]
        axis = complex(median(v.real for v in vectors), median(v.imag for v in vectors))
        axis /= abs(axis)
        row.sort(key=lambda b: (b.center/axis).imag)
        yield row, axis


def _zebras(bars, walk, counts, emit):
    for row, axis in _zebra_rows(bars):
        counts["zebras"] += 1
        counts["zebra_bars"] += len(row)
        typical = median(b.length for b in row)
        for b in row:
            if abs(b.length-typical) > .08 or abs((b.axis/axis).imag) > .05:
                emit("marking.zebra_bar", [b.key], b.center.real, b.center.imag,
                     "Perėjos juostos ilgis arba kryptis skiriasi nuo likusios eilės.")
        for a, b in zip(row, row[1:]):
            delta = (b.center-a.center)/axis
            if abs(delta.real) > .1 or abs(delta.imag-1) > .13:
                c = (a.center+b.center)/2
                emit("marking.zebra_pitch", [a.key, b.key], c.real, c.imag,
                     "Patikrinkite perėjos juostų lygiavimą ir tarpus.")
        # Reuse the G survey convention: extend by up to 75 cm beyond the
        # paint in the walking direction. Test actual through-width, not a dot.
        for b, sign in ((row[0], -1), (row[-1], 1)):
            outward = sign * axis * 1j
            start = b.center + outward * (b.width/2 - .02)
            end = start + outward * .77
            approach = _segment(start, end).buffer(.3, cap_style="flat")
            counts["zebra_approaches"] += 1
            if walk.intersection(approach).area < .015:
                emit("surface.zebra_approach", [b.key], end.real, end.imag,
                     "Perėjos gale per 0,75 m nerasta tako tęsinio. Patikrinkite jungtį.")


def _stripe_type(bar):
    if 1.05 < bar.length < 3.2 and .35 < bar.width < .68:
        return "zebra"
    if 1.65 < bar.length < 3.3 and .08 < bar.width < .16:
        return "lane"


def _striped_groups(root):
    for group in _groups(root):
        if group.get("visibility") != "hidden" and group.get("opacity") != "0":
            yield group


def _stripes(group):
    if group.get("data-kind") == "marking" or group.get("data-object-id").startswith("paint-"):
        for node in group:
            for bar in _bars(group, node):
                yield _stripe_type(bar), bar


def _without_bay_dividers(bars, parking):
    """Short separators across parallel bays can look just like lane dashes.

    Only defer to parking QA for a transverse bar which spans the depth
    of a rectangular row. A lane dash on the adjacent road still counts.
    """
    for b in bars:
        for i in parking.query(b.polygon):
            row = parking.geometries[i]
            if row.intersection(b.polygon).area < .9 * b.polygon.area:
                continue
            axis, length, depth = _rect(row)
            if (row.area >= .97 * length * depth and
                    abs((axis/b.axis).real) < .05 and .9*depth <= b.length <= 1.03*depth):
                break
        else:
            yield b


def scan(root, emit):
    counts = dict(cycle_profiles=0, cycle_sections=0, cycle_dashes=0, cycle_intervals=0,
                  road_dashes=0, road_intervals=0, zebras=0, zebra_bars=0, zebra_approaches=0)
    lanes = {4: [], 8: []}
    bays = []
    zebras = []
    for group in _striped_groups(root):
        if any(n.get("fill") == RED for n in group):
            _cycle(group, counts, emit)
        stripes = list(_stripes(group))
        # A bay is a compound stripe with a row of short, broad dashes.
        # Never mix these with a through lane, a zebra or a single arrow.
        short = [b for kind, b in stripes if kind is None and
                 .75 < b.length < 1.25 and .16 < b.width < .27]
        if len(short) >= 3 and len(short) >= len(stripes)-1:
            bays.append(short)
        for kind, bar in stripes:
            if kind == "zebra":
                zebras.append(bar)
            elif kind == "lane":
                lanes[8 if bar.length < 2.5 else 4].append(bar)
    if zebras or bays or any(lanes.values()):
        sheets = list(_sheets(root, []))
        road = union_all([s.shape for s in sheets if s.kind in {"road", "drive"}])
        walk = union_all([s.shape for s in sheets if s.kind == "walk"])
        parking = STRtree([s.shape for s in sheets if s.kind == "parking"])
        lanes = {pitch: list(_without_bay_dividers(bars, parking)) for pitch, bars in lanes.items()}
        _zebras(zebras, walk, counts, emit)
        for pitch, bars in list(lanes.items()) + [(2, bay) for bay in bays]:
            _rhythm(bars, pitch, counts, emit)
            counts["road_dashes"] += len(bars)
            length, width = {2: (1, .20), 4: (3, .12), 8: (2, .12)}[pitch]
            for b in bars:
                if abs(b.length-length) > .05 or abs(b.width-width) > .02:
                    emit("marking.lane_size", [b.key], b.center.real, b.center.imag,
                         "Gatvės brūkšnio matmenys neatitinka eilės žymėjimo.")
                if not road.is_empty and b.polygon.difference(road).area > .005:
                    emit("marking.lane_outside", [b.key], b.center.real, b.center.imag,
                         "Gatvės brūkšnys išeina už važiuojamosios dangos.")
    return counts
