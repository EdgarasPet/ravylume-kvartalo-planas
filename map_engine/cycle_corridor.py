"""Regenerate the Liepojos cycle finish from survey strips, not the previous finish.

The reference footprint and its ports stay in the SVG. All offsets are in metres.
This generates a reviewable draft, never a survey or a traffic approval.
"""

import itertools
from math import ceil, dist, hypot
from xml.etree import ElementTree as ET

import numpy as np
from shapely import (
    LineString, MultiPolygon, Point, Polygon, get_parts, normalize, set_precision, union_all,
)
from shapely.ops import substring

from .cycle_driveway import fit_boundary_end, fit_driveway, tangent_cubic
from .cycle_terminals import full_width_mouth
from .cycle_verge import lawn_infill, verge_returns
from .edge_quality import _lines
from .zones import _linear_paths

SIMPLIFY_M = 0.002
WIDTH = 2.5
PAINT = "#faf2dd"
PAVING = "url(#walkway-bond)"
RED = "url(#site-finish-pavement-_23df846c)"
NAME = "liepojos-cycle-profile-v1"


def coords(node):
    return _linear_paths(node.get("d"))[0][0]


def path(points, close=False):
    return (
        "M" + " L".join(f"{x:.5f} {y:.5f}" for x, y in points) + (" Z" if close else "")
    )


def same_finish(a, b):
    """Compare even-odd outlines across GEOS builds at the precision used by area()."""
    if a == b:
        return True
    if {k: v for k, v in a.items() if k != "d"} != {
        k: v for k, v in b.items() if k != "d"
    }:
        return False

    def region(d):
        shape = Polygon()
        for pts, closed in _linear_paths(d):
            if not closed:
                raise ValueError("Open cycle finish contour")
            polygon = Polygon(pts)
            if not polygon.is_valid:
                # A collapsed return can have zero area but still leave a
                # metre-long stroke in the actual serialized outline.
                return None
            shape = shape.symmetric_difference(polygon)
        return shape

    left, right = region(a["d"]), region(b["d"])
    if left is None or right is None:
        return False
    # Each independently simplified edge can move by 2 mm. Allow another
    # 0.02 mm for coordinate rounding, and at most 0.2 mm mean displacement.
    tol = 2 * SIMPLIFY_M + 0.00002
    return (
        left.symmetric_difference(right).area <= 0.0002 * min(left.length, right.length)
        and left.boundary.buffer(tol).covers(right.boundary)
        and right.boundary.buffer(tol).covers(left.boundary)
    )


def stable_paint(geometry, previous=None):
    """Simplify the new stencil between matching SVG vertices.

    Closed-ring simplification can choose a different subset of wheel vertices
    on a different GEOS build. Use old points only as keys into the new ring.
    Every span is regenerated, so new bends, holes and moved vertices survive.
    """
    anchors = set()
    if previous is not None and previous.get("fill") == PAINT:
        anchors = {pt for pts, closed in _linear_paths(previous.get("d", ""))
                   if closed for pt in pts}

    def simplify_ring(ring):
        points = list(ring.coords)[:-1]
        cuts = [i for i, (x, y) in enumerate(points)
                if (round(x, 5), round(y, 5)) in anchors]
        if len(cuts) < 3:
            return ring.simplify(SIMPLIFY_M).coords
        points.extend(points[:cuts[0] + 1])
        result = []
        for start, stop in itertools.pairwise(cuts + [len(points) - 1]):
            span = points[start:stop + 1]
            if len(span) > 2:
                span = list(LineString(span).simplify(SIMPLIFY_M).coords)
            result.extend(span[:-1])
        return result

    paint = normalize(set_precision(geometry, 0.00001))
    if not anchors:
        return paint.simplify(SIMPLIFY_M)
    simplified = MultiPolygon([
        Polygon(simplify_ring(p.exterior), [simplify_ring(r) for r in p.interiors])
        for p in get_parts(paint)
    ])
    if simplified.is_valid:
        return simplified
    # Close neighbours may need joint, topology-preserving simplification.
    return paint.simplify(SIMPLIFY_M)


def area(geom, fill, *, simplify=True):
    pieces = []
    simplified = geom.simplify(SIMPLIFY_M, preserve_topology=True) if simplify else geom
    if not set_precision(simplified, 0.00001, mode="pointwise").is_valid:
        simplified = set_precision(simplified, 0.00001)
    for poly in get_parts(simplified):
        if poly.geom_type == "Polygon" and poly.area > 0.00001:
            for ring in [poly.exterior, *poly.interiors]:
                pieces.append(path(list(ring.coords)[:-1], True))
    if not pieces:
        return ""
    return f'<path d="{" ".join(pieces)}" fill="{fill}" fill-rule="evenodd" stroke="none"/>'


def smooth(line, sigma=1.15):
    """Gaussian smoothing in metres, reflected endpoints to preserve the ports."""
    count = ceil(line.length / 0.08)
    p = np.array(
        [
            line.interpolate(i / count, normalized=True).coords[0]
            for i in range(count + 1)
        ]
    )
    r = min(count - 1, ceil(3 * sigma * count / line.length))
    kernel = np.exp(-0.5 * (np.arange(-r, r + 1) * line.length / count / sigma) ** 2)
    ext = np.pad(p, ((r, r), (0, 0)), mode="reflect", reflect_type="odd")
    return LineString(
        np.stack(
            [np.convolve(col, kernel / kernel.sum(), "valid") for col in ext.T], axis=1
        )
    )


def frame(axis, s):
    a, b = (axis.interpolate(t) for t in (max(0, s - 0.06), min(axis.length, s + 0.06)))
    dx, dy = b.x - a.x, b.y - a.y
    return np.array(axis.interpolate(s).coords[0]), np.array([dx, dy]) / hypot(dx, dy)


def median(left, right):
    """Refine the first estimate with normals through both measured edges."""
    l, r = LineString(left), LineString(right)
    n = ceil((l.length + r.length) / 0.60)
    pts = np.array(
        [
            [side.interpolate(i / n, normalized=True).coords[0] for side in (l, r)]
            for i in range(n + 1)
        ]
    ).mean(axis=1)
    axis = smooth(LineString(pts), 2.15)
    for _ in range(2):
        for i in range(1, n):
            p, u = frame(axis, axis.length * i / n)
            v = np.array([-u[1], u[0]])
            ray = LineString([p - 3 * v, p + 3 * v])
            a, b = ray.intersection(l), ray.intersection(r)
            if all(q.geom_type == "Point" and not q.is_empty for q in (a, b)):
                pts[i] = (np.array(a.coords[0]) + np.array(b.coords[0])) / 2
        axis = smooth(LineString(pts), 2.15)
    return axis


def profile(axis):
    """PDT table 9 scenario, 20 km/h, flush edge. Report sub-table radii for review."""
    stations = np.linspace(0, axis.length, ceil(axis.length / 0.08) + 1)
    pts = np.array([axis.interpolate(s).coords[0] for s in stations])
    w = min(10, (len(stations) - 1) // 2)
    a, b, c = pts[: -2 * w], pts[w:-w], pts[2 * w :]
    lengths = lambda v: np.linalg.norm(v, axis=1)
    cross = np.abs((b - a)[:, 0] * (c - b)[:, 1] - (b - a)[:, 1] * (c - b)[:, 0])
    r = lengths(b - a) * lengths(c - b) * lengths(c - a) / np.maximum(2 * cross, 1e-12)
    radius = np.pad(r, w, mode="edge")
    # Round upward at the survey precision. A smooth envelope keeps the
    # widening across the bend, tapering it into adjacent straights.
    extra = (
        np.ceil(np.interp(radius, [12, 15, 20, 25], [0.35, 0.25, 0.15, 0]) * 20) / 20
    )
    envelope = extra.copy()
    for i in range(1, min(32, len(extra))):
        t = i / 32
        k = 1 - t * t * (3 - 2 * t)
        envelope[i:] = np.maximum(envelope[i:], k * extra[:-i])
        envelope[:-i] = np.maximum(envelope[:-i], k * extra[i:])
    envelope = np.convolve(np.pad(envelope, 5, mode="edge"), np.ones(11) / 11, "valid")
    return stations, radius, WIDTH + envelope


def ribbon(axis, start, end, width=None):
    """Two offsets of one axis. Blend into fixed oblique mouths only near ends."""
    edges = [[], []]
    n = ceil(axis.length / 0.08)
    widths = profile(axis)[2] if width is None else [width] * (n + 1)
    for i in range(n + 1):
        s = axis.length * i / n
        p, u = frame(axis, s)
        normal = np.array([-u[1], u[0]]) * widths[i] / 2
        port = start if s < axis.length / 2 else end
        target = (np.array(port[1]) - port[0]) / 2
        if normal @ target < 0:
            target = -target
        t = min(1, min(s, axis.length - s) / 1.85)
        normal += (target - normal) * (1 - t) ** 2 * (1 + 2 * t)
        for j in (0, 1):
            edges[j].append(p + (2 * j - 1) * normal)
    poly = Polygon(edges[0] + edges[1][::-1])
    if not poly.is_valid or not axis.is_simple:
        raise ValueError("Cycle offset folds over itself")
    return poly


def rectangle(p, u, length, width):
    p, u = np.asarray(p), np.asarray(u)
    v = np.array([-u[1], u[0]])
    return Polygon(
        [
            p + i * u * length / 2 + j * v * width / 2
            for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
    )


def dashes(axis, margin=0.65):
    n = int((axis.length - 2 * margin - 1) // 4) + 1
    for i in range(n):
        s = (axis.length - 4 * (n - 1)) / 2 + 4 * i
        yield substring(axis, s - 0.5, s + 0.5)


def glyph(axis, s, sign):
    """Diagrammatic bicycle in local path coordinates, facing the direction of travel."""
    p, u = frame(axis, s)
    u *= sign
    v = np.array([-u[1], u[0]])

    def xy(x, y):
        return p + (WIDTH / 4 + x) * v + y * u

    def chain(*ps):
        return LineString([xy(*q) for q in ps]).buffer(0.029)

    parts = [
        Point(xy(x, -0.20)).buffer(0.18).boundary.buffer(0.028) for x in (-0.30, 0.30)
    ]
    parts.extend(
        [
            chain(
                (-0.30, -0.20),
                (-0.15, 0.09),
                (0.16, 0.09),
                (-0.02, -0.20),
                (-0.30, -0.20),
            ),
            chain((-0.02, -0.20), (-0.18, 0.20)),
            chain((-0.27, 0.20), (-0.10, 0.20)),
            chain((0.30, -0.20), (0.12, 0.24), (0.23, 0.24), (0.25, 0.19)),
        ]
    )
    return union_all(parts)


def paint_surface(cover):
    """Use the drawable surface. A sub-grid cut is not a new kerb."""
    return set_precision(cover, 0.00001)


def place_glyph(axis, station, direction, cover, markings):
    """Keep the symbol in its own lane, allowing up to 75 cm along the axis."""
    for offset in (0, -.25, .25, -.5, .5, -.75, .75):
        s = station + offset
        if not .5 <= s <= axis.length - .5:
            continue
        bike = glyph(axis, s, direction)
        if (cover.contains(bike) and bike.distance(cover.boundary) >= .10
                and (markings.is_empty or bike.distance(markings) >= .25)):
            return bike
    raise ValueError("No unobstructed bicycle symbol at this approach")


def measurements(axis, poly, margin=2):
    values = []
    for s in np.arange(margin, axis.length - margin, 0.25):
        p, u = frame(axis, s)
        v = np.array([-u[1], u[0]])
        parts = get_parts(LineString([p - 4 * v, p + 4 * v]).intersection(poly))
        hit = [piece for piece in parts if piece.distance(Point(p)) < 0.001]
        if len(hit) != 1:
            raise ValueError(f"Unmatched section at {s}")
        values.append(hit[0].length)
    return [round(min(values), 4), round(max(values), 4), len(values)]


def walk_sections(axis, strip, walk, *, raw=False):
    """Clear distance to the outside of the mapped pavement. Exclude open forecourts."""
    limits = walk.union(strip).buffer(0.002)
    result = []
    for s in np.arange(2, axis.length - 2, 0.25):
        p, u = frame(axis, s)
        ray = LineString([p, p + np.array([-u[1], u[0]]) * 7])
        pieces = [
            x
            for x in get_parts(ray.intersection(limits))
            if x.distance(Point(p)) < 0.001
        ]
        if len(pieces) == 1 and pieces[0].length < 6.99:
            width = pieces[0].length - ray.intersection(strip).length - 0.087
            if width > 0.02:
                result.append((round(float(s), 2), round(width, 2)))
    if raw:
        return result
    return {
        "samples": len(result),
        "min_m": min((x[1] for x in result), default=None),
        "under_1_50_m": [s for s, w in result if w < 1.50],
    }


def preserve_footway(track, walk, footprint, road):
    """Use normal clearances to slide a bend gently away from the footway."""
    axis, strip, ports = track
    for _ in range(3):
        sections = walk_sections(axis, strip, walk.union(footprint), raw=True)
        tight = [(s, 1.57 - w) for s, w in sections if w < 1.53]
        if not tight:
            break
        stations = np.linspace(0, axis.length, len(axis.coords))
        offsets = np.max(
            [d * np.exp(-0.5 * ((stations - s) / 3.4) ** 2) for s, d in tight], axis=0
        )
        if max(offsets) > 0.55:
            raise ValueError("Footway conflict exceeds local adjustment limit")
        offsets *= np.minimum(1, np.minimum(stations, axis.length - stations) / 3) ** 2
        pts = []
        for station, offset in zip(stations, offsets):
            p, u = frame(axis, station)
            pts.append(p + offset * np.array([u[1], -u[0]]))
        axis = smooth(LineString(pts), 0.75)
        strip = ribbon(axis, *ports)
        if (
            strip.intersection(road).area > 0.001
            or axis.hausdorff_distance(track[0]) > 0.55
        ):
            raise ValueError("Reserved road or survey envelope violated")
    if walk_sections(axis, strip, walk.union(footprint))["under_1_50_m"]:
        raise ValueError("Check cycle offsets and clear footway before applying")
    return axis, strip, ports


def fit_beside_lawn(track, lawn, walk, footprint):
    """Fit the two-way cycle surface between the mapped lawn and the clear footway."""
    axis, original, ports = track
    stations = np.linspace(0, axis.length, ceil(axis.length / 0.08) + 1)
    points = np.array([axis.interpolate(s).coords[0] for s in stations])
    tangents = np.gradient(points, axis=0)
    tangents /= np.linalg.norm(tangents, axis=1)[:, None]
    towards_walk = np.column_stack((-tangents[:, 1], tangents[:, 0]))
    clearance = np.array([Point(point).distance(lawn) for point in points])
    # Reserve room for the flush dividing strip on the paved side. A soft
    # transition upstream and downstream avoids kinks at surveyed vertices.
    needed = np.maximum(0, WIDTH / 2 + 0.055 - clearance)
    offset = needed.copy()
    step = stations[1]
    for i in range(1, min(len(offset), ceil(1.6 / step) + 1)):
        weight = np.exp(-0.5 * (i * step / 0.95) ** 2)
        offset[i:] = np.maximum(offset[i:], needed[:-i] * weight)
        offset[:-i] = np.maximum(offset[:-i], needed[i:] * weight)
    window = np.exp(-0.5 * (np.arange(-12, 13) / 5) ** 2)
    offset = np.convolve(
        np.pad(offset, 12, mode="edge"), window / window.sum(), "valid"
    )
    taper = np.clip(np.minimum(stations, axis.length - stations) / 1.8, 0, 1)
    offset *= taper**2 * (3 - 2 * taper)
    fitted = smooth(LineString(points + towards_walk * offset[:, None]), 0.48)
    # Oblique fixed mouths have non-normal end cuts. Intersect their short
    # transitions with the same lawn polygon used to render the other finishes.
    reserved = lawn
    for port in ports:
        corner = min(map(Point, port), key=lawn.distance)
        if corner.distance(lawn) < 1.0:
            # Carry the lawn-side edge to its fixed end on the driveway. Using
            # just the lawn polygon leaves a notch around its pointed tip.
            tip = lawn.intersection(corner.buffer(1.8))
            reserved = reserved.union(tip.union(corner).convex_hull)
    surface = ribbon(fitted, *ports, width=WIDTH).difference(reserved)
    if (
        surface.geom_type != "Polygon"
        or not surface.is_valid
        or any(not surface.buffer(0.001).covers(LineString(port)) for port in ports)
    ):
        raise ValueError("Check the fixed cycle ports beside the lawn")
    if walk_sections(fitted, surface, walk.union(footprint))["under_1_50_m"]:
        raise ValueError("No clear footway beside the protected lawn")
    return (fitted, surface, ports), original.intersection(lawn).area


KERB_WIDTH_M = 0.15  # width of the existing concrete kerb in the drawing


def mouth(strip, port, road):
    """Replace a straight cut with the *shared* road arc between the two anchors."""
    # Select one local ring, never bridge a gap between two carriageways.
    a, b = map(Point, port)
    candidates = [
        ring
        for ring in get_parts(road.boundary)
        if max(ring.distance(a), ring.distance(b)) < 0.003
    ]
    if len(candidates) != 1:
        raise ValueError("Ambiguous crossing mouth")
    ring = candidates[0]
    coords = list(ring.coords)[:-1]
    i, j = [min(range(len(coords)), key=lambda k: dist(coords[k], p)) for p in port]
    if max(dist(coords[i], port[0]), dist(coords[j], port[1])) > 0.003:
        raise ValueError("Unmatched crossing anchors")

    def between(points, i, j):
        return points[i : j + 1] if i <= j else points[i:] + points[: j + 1]

    arc = min(
        (between(coords, i, j), between(coords, j, i)[::-1]),
        key=lambda q: LineString(q).length,
    )
    seam = LineString(arc)
    chord = LineString(port)
    if seam.length > 1.2 * chord.length or seam.hausdorff_distance(chord) > 0.35:
        raise ValueError("Check road curvature at crossing")
    outer = list(strip.exterior.coords)[:-1]
    i, j = [min(range(len(outer)), key=lambda k: dist(outer[k], p)) for p in port]
    if max(dist(outer[i], port[0]), dist(outer[j], port[1])) > 0.04:
        raise ValueError("Check end of cycle track")
    if i == j:
        raise ValueError("Degenerate crossing cut")
    if LineString(between(outer, i, j)).length > strip.exterior.length / 2:
        i, j = j, i
        arc.reverse()
    old = LineString(between(outer, i, j))
    if old.hausdorff_distance(chord) > 0.04:
        raise ValueError("Unexpected geometry at end of cycle track")
    rest = between(outer, j, i)[1:-1]
    fitted = Polygon(arc + rest, strip.interiors)
    if not fitted.is_valid or not fitted.boundary.covers(seam):
        raise ValueError("Unconnected crossing")
    # Road traces the middle of a 15 cm concrete kerb. At the flush opening
    # continue the two cycle side lines to its road-facing edge.
    chain = LineString([arc[-1], *rest, arc[0]])
    a, b = map(np.asarray, (arc[0], arc[-1]))
    ua = a - np.array(chain.interpolate(chain.length - 0.28).coords[0])
    ub = b - np.array(chain.interpolate(0.28).coords[0])
    extension = Polygon([*arc, b + ub * 4, a + ua * 4])
    lip = extension.intersection(road).difference(
        road.buffer(-KERB_WIDTH_M / 2, quad_segs=12)
    )
    finish = fitted.union(lip)
    if finish.geom_type != "Polygon" or not finish.is_valid:
        raise ValueError("Disconnected flush finish")
    return finish, seam, round(seam.hausdorff_distance(chord), 4)


# Pixel landmarks in the user's 527 x 517 aerial crop, clockwise from the
# end squares and the end zebra bars. Plane coordinates are the accepted K34
# marking centres. These are control points for tracing, not surveyed positions.
PHOTO_CONTROL = [
    (200, 264, -29.800, 240.375),
    (364, 76, -22.964, 233.077),
    (282, 306, -26.518, 242.082),
    (430, 137, -20.595, 235.531),
]
PHOTO_AXIS = [
    (65, 386.5),
    (82, 378),
    (99, 370),
    (116, 363.5),
    (132, 357),
    (149, 349.5),
    (165, 341),
    (181, 330),
    (195, 323),
]
PHOTO_DASHES = [(46, 399), (135, 356), (219, 301)]


def photo_registration():
    points = np.array(PHOTO_CONTROL)
    xy = np.column_stack((points[:, :2], np.ones(len(points))))
    fit, _, rank, _ = np.linalg.lstsq(xy, points[:, 2:], rcond=None)
    error = np.linalg.norm(xy @ fit - points[:, 2:], axis=1)
    if rank != 3 or max(error) > 0.15:
        raise ValueError("Check photo landmarks before tracing pavement")
    return fit, float(max(error))


def from_photo(points):
    fit, _ = photo_registration()
    return np.column_stack((points, np.ones(len(points)))) @ fit


def observed_dashes(axis):
    stations = np.array([axis.project(Point(p)) for p in from_photo(PHOTO_DASHES)])
    # Keep one metre per dash and a four-metre pitch, with the phase set
    # by the observed paint. Do not leave a truncated dash at the crossing.
    phase = np.median(stations - 4 * np.rint((stations - stations[1]) / 4)) % 4
    for s in np.arange(phase, axis.length, 4):
        if 0.58 <= s <= axis.length - 0.58:
            yield substring(axis, s - 0.5, s + 0.5)


def fork_axis(main_axis, gate, width, *, towards_start):
    """Connect a street opening to a through route in its intended travel direction."""
    origin = np.mean(gate, axis=0)
    edge = np.subtract(gate[1], gate[0])
    if hypot(*edge) <= 0 or width <= 0:
        raise ValueError("A cycle fork requires a gate and a positive width")
    entry = np.array([-edge[1], edge[0]]) / hypot(*edge)
    side = -1 if towards_start else 1
    foot = main_axis.project(Point(origin))
    lead = max(width, main_axis.distance(Point(origin)))
    station = foot + side * lead
    if not 0 < station < main_axis.length:
        raise ValueError("Not enough through route for a tangent cycle junction")
    target, tangent = frame(main_axis, station)
    if entry @ (target - origin) < 0:
        entry = -entry
    points, tangents = tangent_cubic(origin, entry, target, side * tangent)
    normals = np.column_stack((-tangents[:, 1], tangents[:, 0]))
    offsets = normals * (width / 2)
    if not Polygon([*(points + offsets), *(points - offsets)[::-1]]).is_valid:
        raise ValueError("Cycle fork too tight for its design width")
    return LineString(points)


def routes(sw, mid, north):
    start = (sw[0], sw[114])
    end = (sw[57], sw[60])
    branch = (sw[13], sw[14])
    a = smooth(
        LineString(
            [
                np.mean(start, axis=0),
                (-38.65, 249.55),
                (-37.22, 246.90),
                *from_photo(PHOTO_AXIS),
                np.mean(end, axis=0),
            ]
        ),
        1.17,
    )
    b = fork_axis(a, branch, WIDTH, towards_start=True)
    target = np.array(b.coords[-1])
    _, tangent = frame(b, b.length)
    half = WIDTH * 0.5 * np.array([-tangent[1], tangent[0]])
    fork = ribbon(a, start, end).union(
        ribbon(b, branch, (target - half, target + half), WIDTH)
    )
    # Round the two internal junctions without rounding the three ports.
    fork = fork.buffer(0.68, quad_segs=32, join_style="round").buffer(
        -0.68, quad_segs=32
    )
    m = median(mid[1:102], mid[102:176][::-1])
    n = median(north[1:183], north[183:][::-1])
    if dist(n.coords[0], np.mean([north[1], north[0]], axis=0)) > 0.001:
        raise ValueError("North anchor changed")
    return [
        (a, fork, [start, end, branch]),
        (
            m,
            ribbon(m, (mid[1], mid[175]), (mid[101], mid[102])),
            [(mid[1], mid[175]), (mid[101], mid[102])],
        ),
        (
            n,
            ribbon(n, (north[1], north[0]), (north[182], north[183])),
            [(north[1], north[0]), (north[182], north[183])],
        ),
    ]


# Previously surveyed lane runs, in geometric order. Keep the interpolated
# west dash and the separate approach rhythm. No extrapolation into a junction.
RUNS = (
    ("2fb52 f7eb6 894e4 9d846 970e5 - b3f47 b9873 5e1f6 ebd49 a0cde c9574", 2),
    ("e08d0 19d5c 16781", 3),
    (
        "e4562 0750e ec495 8d65d 1676d 21cee ef926 99f8e a1886 4f8e6 f037b a5ee7 2a24a 1ff57 8c9cc a1dd0 97144 9c3e4 b1ca7",
        2,
    ),
)


def proposal(data):
    root = ET.fromstring(data)
    groups = {
        n.get("data-object-id"): n
        for n in root.iter()
        if n.get("data-object-id")
    }

    def key(prefix):
        ids = [k for k in groups if k.startswith(prefix)]
        if len(ids) != 1:
            raise ValueError(f"Expected one source for {prefix}")
        return ids[0]

    def pts(prefix):
        return coords(groups[key(prefix)][0])

    def geom(prefix):
        return Polygon(pts(prefix)).buffer(0)

    ops = []

    def paint(k, poly):
        d = path(list(poly.exterior.coords)[:-1], True)
        if groups[k][0].get("d") != d:
            ops.append(
                {
                    "op": "set_attributes",
                    "object_id": k,
                    "target": [0],
                    "attributes": {"d": d},
                }
            )

    def row(first, last):
        ids = list(groups)
        return ids[
            ids.index(key("paint-" + first)) : ids.index(key("paint-" + last)) + 1
        ]

    src = [pts(x) for x in ("2d21d63c-", "6fb1e8e5-", "6d242168-")]
    if list(map(len, src)) != [120, 187, 397] or src[0][13] != (-40.424, 244.47):
        raise ValueError("Recheck the surveyed cycle ports")
    report = []
    elements = []
    tracks = routes(*src)
    road = Polygon(coords(groups["267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"][0])).buffer(0)
    walks = [geom(prefix) for prefix in ("60887bca-", "07edf9ec-", "cf44fbd4-")]
    lawns = {1: geom("cdbdbc66-"), 2: geom("ee215abf-")}
    overlaps = {}
    for i, lawn in lawns.items():
        footprint = Polygon(src[i])
        candidate = preserve_footway(tracks[i], walks[i], footprint, road)
        tracks[i], overlaps[i] = fit_beside_lawn(candidate, lawn, walks[i], footprint)
        if tracks[i][1].intersection(road).area > 0.001:
            raise ValueError(
                "The cycle path extends into the road away from a crossing"
            )
    tracks[0], south_cut = fit_boundary_end(tracks[0], 0)
    tracks[2], north_cut = fit_boundary_end(tracks[2], 1)
    driveway = geom("4e877112-")
    kerbs = list(_lines(root))
    tracks[1], tracks[2], bridge, drive_masks, drive_report = fit_driveway(
        tracks[1], tracks[2], driveway, lawns[1], lawns[2], WIDTH
    )
    zebra_keys = row("02a492", "5ee5f6")
    zebra = union_all([geom(k) for k in zebra_keys])
    mouths = []
    joins = []
    for index, port_no in ((0, 1), (0, 2), (1, 0)):
        axis, strip, ports = tracks[index]
        approach = (
            fork_axis(axis, ports[port_no], WIDTH, towards_start=True)
            if index == 0 and port_no == 2
            else axis
        )
        protected_lawn = lawns[index] if index in lawns else geom("14f07b01-")
        strip, seam, width_report = full_width_mouth(
            strip,
            ports[port_no],
            road,
            approach,
            lawn=protected_lawn,
            paint=zebra,
            kerb_width=KERB_WIDTH_M,
            width=WIDTH,
        )
        tracks[index] = (axis, strip, ports)
        joins.append(
            {
                "route": index,
                "port": port_no,
                "arc_points": len(seam.coords),
                **width_report,
                "length_m": round(seam.length, 4),
            }
        )
        mouths.append(seam)
    for port in (tracks[1][2][1], tracks[2][2][0]):
        if not bridge.boundary.buffer(0.001).covers(LineString(port)):
            raise ValueError("Driveway connection moved")
    bridge_axis = LineString([tracks[1][0].coords[-1], tracks[2][0].coords[0]])
    main = LineString([*tracks[1][0].coords, *tracks[2][0].coords])
    paint_runs = [list(observed_dashes(tracks[0][0])), list(dashes(main))]
    near = union_all([seam.buffer(0.45) for seam in mouths])
    keep = road.buffer(KERB_WIDTH_M / 2 + 0.001).intersection(near)
    street = road.difference(near).union(road.buffer(-KERB_WIDTH_M / 2))
    asphalt = {
        "street": "url(#site-finish-pavement-_2362717a)",
        "parking": "url(#site-finish-pavement-_234c5c64)",
    }
    for mask, side in drive_masks:
        elements.append(area(mask, asphalt[side]))
    elements.append(area(bridge, RED))
    for i, ((axis, strip, ports), old) in enumerate(zip(tracks, src)):
        footprint = Polygon(old)
        caps = union_all(
            [
                LineString(port)
                for j, port in enumerate(ports)
                if not any(x["route"] == i and x["port"] == j for x in joins)
            ]
        )
        # Only replace the old finish within the seam allowance. Preserve
        # the real carriageway beyond all end cuts, and the original apron.
        apron = footprint.buffer(0.105).difference(caps.buffer(0.13, cap_style="flat"))
        # Leave the sidewalk kerb intact on both sides of each opening.
        apron = apron.union(footprint).union(strip).difference(road.union(keep))
        walk = walks[i]
        if i == 0:
            # Carry the footway past the spur without the old pointed dead end.
            lawn = geom("14f07b01-")
            side = strip.buffer(1.655, quad_segs=32).intersection(lawn)
            border = side.difference(strip.buffer(1.585, quad_segs=32))
            elements.extend(
                [
                    area(side.buffer(0.14).intersection(strip.buffer(1.65)), PAVING),
                    area(border, "#bcb9ae"),
                ]
            )
            walk = walk.union(side)
        if i in lawns:
            returns, extensions, retired = verge_returns(
                lawns[i], footprint, strip, kerbs, width=KERB_WIDTH_M
            )
            for key_id in retired:
                # Never reclassify a composite object on the strength of a
                # single matching segment. Both paths must describe one kerb.
                curb = groups[key_id]
                if len(curb) != 2 or not curb[0].get("d") or curb[0].get("d") != curb[1].get("d"):
                    raise ValueError(f"Check verge edge group {key_id}")
                ops.append(
                    {
                        "op": "set_attributes",
                        "object_id": key_id,
                        "attributes": {
                            "data-kind": "reference-line",
                            "data-physical-role": "nonphysical-historical-line",
                        },
                    }
                )
            # Retain the old paving up to the driveway gate, but never let
            # the extra survey allowance project beyond that oblique cut.
            gate = footprint.boundary.intersection(driveway.boundary)
            apron = apron.difference(gate.buffer(0.13)).union(footprint).union(strip)
            apron = apron.difference(road.union(keep)).difference(lawns[i]).difference(returns)
        elements.append(area(apron, PAVING))
        if i in lawns:
            infill = lawn_infill(lawns[i], footprint, strip, walks[i], road)
            elements.append(area(infill, "url(#surveyed-turf-819a78)"))
        # A flat dividing strip outside the cycle width, no raised kerb at ports.
        band = (
            strip.buffer(0.085)
            .difference(caps.buffer(0.105))
            .difference(street)
            .union(strip)
        )
        if i in lawns:
            lip = gate.buffer(KERB_WIDTH_M / 2, cap_style="flat").difference(bridge)
            band = band.union(lip).union(extensions).difference(lawns[i])
            occupied = union_all([strip, apron, band]).intersection(lawns[i]).area
            if occupied > 1e-8:
                raise ValueError("A cycle finish covers the protected lawn")
        # Fix the ring start and the precision of the merged separator before
        # simplifying it, so different GEOS builds retain the same bend vertices.
        band = normalize(set_precision(band, 0.00001))
        elements.append(area(band, "#bcb9ae"))
        elements.append(area(strip, RED))
        strokes = [
            line
            for line in paint_runs[int(i > 0)]
            if strip.covers(line.interpolate(0.5, normalized=True))
        ]
        stations, radii, _widths = profile(axis)
        tight = stations[radii < 12]
        starts = tight[np.r_[True, np.diff(tight) > 0.1]] if len(tight) else []
        ends = tight[np.r_[np.diff(tight) > 0.1, True]] if len(tight) else []
        report.append(
            {
                "length": round(axis.length, 3),
                "before": measurements(axis, footprint),
                "after": measurements(axis, strip),
                "dashes": len(strokes),
                "walk": walk_sections(axis, strip, walk.union(apron)),
                "min_radius": round(float(min(radii)), 2),
                "review_radius_under_12m": [
                    [round(float(a), 2), round(float(b), 2)]
                    for a, b in zip(starts, ends)
                ],
                **(
                    {
                        "lawn_before_m2": round(overlaps[i], 4),
                        "lawn_after_m2": round(occupied, 8),
                    }
                    if i in lawns
                    else {}
                ),
                "added": round(strip.difference(footprint).area, 3),
                "removed": round(footprint.difference(strip).area, 3),
            }
        )
    for i, lines in enumerate(paint_runs):
        markings = union_all([line.buffer(0.06, cap_style="flat") for line in lines])
        cover = (
            tracks[0][1] if not i else union_all([bridge, tracks[1][1], tracks[2][1]])
        )
        surface = paint_surface(cover)
        if i:
            # At the south approach retain the reviewed 3.5 m layout. This
            # leaves 75 cm to the dash instead of 33 cm at the default 4 m.
            for (axis, _, _), end_inset in zip(tracks[1:], (3.5, 4), strict=True):
                for station, direction in [
                    (4, 1),
                    (8, -1),
                    (axis.length - 8, 1),
                    (axis.length - end_inset, -1),
                ]:
                    bike = place_glyph(axis, station, direction, surface, markings)
                    markings = markings.union(bike)
        else:
            axis = tracks[0][0]
            station = axis.project(Point(from_photo([(204, 332)])[0]))
            markings = markings.union(place_glyph(axis, station, 1, surface, markings))
            # The opposite, west-facing stencil is also visible at the fork
            # in the registered 2024 ortho. Its precise station is schematic.
            branch = fork_axis(axis, tracks[0][2][2], WIDTH, towards_start=True)
            markings = markings.union(place_glyph(branch, 1.0, -1, surface, markings))
        if not cover.buffer(0.001).contains(markings):
            raise ValueError("Paint outside cycle surface")
        previous = groups.get(NAME, ())
        old = previous[len(elements)] if len(previous) > len(elements) else None
        elements.append(area(stable_paint(markings, old), PAINT, simplify=False))
    # Tallies and road obstacles are derived from the actual drawing.

    street_finish = union_all([t[1] for t in tracks]).intersection(road)
    if street_finish.intersection(zebra).area > 1e-8:
        raise ValueError("Crossing finish covers zebra stripes")
    crossings = []
    for j, (keys, u, start, n, spacing, sides) in enumerate(
        [
            (
                row("6cc872", "a9683a"),
                (0.68360, -0.72984),
                (-29.80, 240.375),
                11,
                2.38,
                (0,),
            ),
            (
                row("1a5792", "77f7a6"),
                (-0.74, -0.67260687),
                (-39.12, 242.45),
                8,
                2.38,
                (0, 1),
            ),
        ]
    ):
        if len(keys) != n or any(not k.startswith("paint-") for k in keys):
            raise ValueError("Crossing source sequence changed")
        u = np.array(u) / hypot(*u)
        v = np.array([-u[1], u[0]]) * (1 if j == 0 else -1)
        painted = []
        # A visible zebra-side crossing is traced as observed. The west
        # crossing is outside the photograph and retains its previous layout.
        for side in sides:
            for index in range(n):
                p = np.array(start) + u * index + side * v * spacing
                sq = rectangle(p, u, 0.5, 0.5)
                if not road.contains(sq) or sq.distance(zebra) < 0.03:
                    continue
                if sq.intersection(street_finish).area > 1e-8:
                    raise ValueError("Crossing finish covers a square")
                painted.append(sq)
        if len(painted) < len(keys):
            raise ValueError(f"Crossing {j} lacks space for existing marks")
        for k, sq in zip(keys, painted):
            paint(k, sq)
        elements.append(area(union_all(painted[len(keys) :]), PAINT))
        crossings.append(len(painted))
    lanes = []
    for prefixes, length in RUNS:
        centers = []
        for short in prefixes.split():
            k = key("liepojos-west-interpolated" if short == "-" else "paint-" + short)
            poly = geom(k)
            centers.append(poly.centroid)
            corners = list(poly.minimum_rotated_rectangle.exterior.coords)
            u = max(
                (np.subtract(b, a) for a, b in itertools.pairwise(corners)),
                key=lambda q: hypot(*q),
            )
            if abs(hypot(*u) - length) > 0.002:
                raise ValueError(f"Unexpected lane stripe {k}")
            if abs(poly.area / length - 0.12) < 0.00002:
                continue
            if u[0] < 0:
                u = -u
            bar = rectangle(poly.centroid.coords[0], u / hypot(*u), length, 0.12)
            if not road.contains(bar):
                raise ValueError("Marking off road")
            paint(k, bar)
        pitch = 8 if length == 2 else 4
        if any(
            abs(a.distance(b) - pitch) > 0.002 for a, b in itertools.pairwise(centers)
        ):
            raise ValueError("Lane dash spacing has drifted from the axis")
        lanes.append(
            {
                "count": len(centers),
                "width": 0.12,
                "length": length,
                "gap": pitch - length,
            }
        )
    label = "Liepojos dvipusis takas, pervažos ir gretimi paviršiai"
    source = "Matomas pietinis vingis ir gretimos pervažos ženklinimas pagal vietos nuotrauką. Išvažiavimų plotis matuojamas statmenai važiavimo krypčiai iki gatvės krašto. Gretimų ruožų dangos ribojamos pagal veją. Vakarinės jungties kryptis patikrinta Klaipėdos 2024 m. ortofotografijoje ir 3D atlase. Posūkis skaičiuojamas pagal išvažiavimo ir pagrindinio tako kryptis. Matmenys vietoje netikrinti."
    attrs = f'data-object-id="{NAME}" data-name="{label}" data-kind="surface-restoration" data-source-status="proposal" data-source="{source}"'
    xml = f"<g {attrs}>{''.join(elements)}</g>"
    if NAME not in groups:
        ops.append(
            {
                "op": "add_object",
                "object_id": NAME,
                "xml": xml,
                "before": "j-cycle-mark-20261210",
            }
        )
    else:
        children = ET.fromstring(xml)
        if (
            len(groups[NAME]) != len(children)
            or groups[NAME].get("data-source") != source
        ):
            ops.append({"op": "replace_object", "object_id": NAME, "xml": xml})
            children = []

        for i, (a, b) in enumerate(zip(groups[NAME], children)):
            if not same_finish(a.attrib, b.attrib):
                ops.append(
                    {
                        "op": "set_attributes",
                        "object_id": NAME,
                        "target": [i],
                        "attributes": b.attrib,
                    }
                )
    return {
        "title": "K43 · Dviračių tako vejos kraštai ir nuovažos jungtys",
        "reason": source,
        "operations": ops,
    }, {
        "routes": report,
        "crossing_edges": joins,
        "driveway": drive_report,
        "boundary_cuts": [south_cut, north_cut],
        "photo_fit_max_m": round(photo_registration()[1], 3),
        "photo_axis_max_m": round(
            max(tracks[0][0].distance(Point(p)) for p in from_photo(PHOTO_AXIS)), 3
        ),
        "road_runs": lanes,
        "squares": crossings,
        "adjacent_zebra_bars": len(zebra_keys),
        "bridge_m": round(bridge_axis.length, 3),
        "cycle_dashes": sum(map(len, paint_runs)),
    }
