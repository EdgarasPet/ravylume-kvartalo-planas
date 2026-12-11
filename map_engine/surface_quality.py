"""Advisory checks for metric ground surfaces, not cadastral validation.

Inspect projected plan geometry, not paint pixels. Clip at the district boundary,
ignore inset details and never infer a defect from a single free path endpoint.
Check shared edges, detached walking surfaces and compact reverse bends.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, hypot

from shapely import STRtree, make_valid, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points

from .geometry import IDENTITY, _numbers, compose, local_name, parse_transform, path_bounds, transform_point
from .zones import _linear_paths

# Review tolerances in metres, not construction standards.
MIN_WIDTH, MAX_WIDTH = .012, .18
MIN_RUN = .65
MATERIAL = {
    "walkway-bond": "walk", "court-weave": "drive",
    "site-finish-pavement-_2362717a": "road",
    "site-finish-pavement-_234c5c64": "drive",
    "site-finish-pavement-_23df846c": "cycleway",
}
KINDS = {
    "walkway": "walk", "walk": "walk", "footway": "walk", "sidewalk": "walk",
    "parking": "parking", "lawn": "lawn", "road": "road", "drive": "drive",
    "cycleway": "cycleway", "cycle": "cycleway", "bike": "cycleway",
    "pavement": "walk", "paved-surface": "walk",
}


@dataclass
class Sheet:
    key: str
    kind: str
    shape: Polygon


def court_bond_use(kind, part=None):
    """The same laid paver is also used for walk inlays. Old rows only declare the fill."""
    if part == "parking-surface":
        return "parking"
    return KINDS.get(kind, "parking")


def _kind(fill, kind, part=None):
    pattern = fill.removeprefix("url(#").removesuffix(")")
    if pattern.startswith(("site-finish-lawn-", "surveyed-turf-")):
        return "lawn"
    if pattern.startswith("north-observed-slabs-"):
        return "walk"
    if pattern == "court-bond":
        return court_bond_use(kind, part)
    if pattern in MATERIAL:
        return MATERIAL[pattern]
    # Restrict fallback to plain ground colours, not symbols, shadows or rims.
    if fill in {"none", "transparent", "#74736c", "#bcb9ae", "#faf4df", "#888780"}:
        return None
    if not fill.startswith("url("):
        return KINDS.get(kind)


def _polygons(geom):
    if geom.geom_type == "Polygon":
        yield geom
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from _polygons(part)


def _shape(node, matrix, *, sample_curves=False):
    tag = local_name(node.tag)
    if tag == "rect":
        if node.get("rx") or node.get("ry"):
            return None
        x, y = float(node.get("x", 0)), float(node.get("y", 0))
        pts = box(x, y, x + float(node.get("width")), y + float(node.get("height")))
        rings = [(pts.exterior.coords, True)]
    elif tag == "polygon":
        values = _numbers(node.get("points", ""))
        rings = [(list(zip(values[::2], values[1::2])), True)]
    elif tag == "path":
        # Do not substitute straight chords for unsupported curved paths.
        try:
            rings = _linear_paths(node.get("d", ""))
        except ValueError:
            if not sample_curves:
                raise
            samples = []
            path_bounds(node.get("d", ""), matrix, closed_rings=samples)
            rings = [(pts, True) for pts in samples]
            matrix = IDENTITY  # already sampled in plan metres
    else:
        return None
    parts = []
    for pts, closed in rings:
        if closed and len(pts) >= 3:
            polygon = Polygon([transform_point(matrix, p) for p in pts])
            parts.extend(_polygons(polygon if polygon.is_valid else make_valid(polygon)))
    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    if node.get("fill-rule") == "evenodd":
        # Explicit fold respects nested islands without relying on deprecated APIs.
        from functools import reduce
        return reduce(lambda a, b: a.symmetric_difference(b), parts)
    return union_all(parts)


def _masks(node, matrix, fill):
    """Known kerbs, slab edges and aprons can intentionally occupy a gap."""
    if fill in {"rgb(169, 168, 159)", "rgb(180, 177, 168)", "rgb(99, 115, 125)",
                "#bcb9ae", "#74736c", "#b4b1a8", "#a9b4ac", "#797973"}:
        shape = _shape(node, matrix)
        if shape is not None:
            yield shape
    if (local_name(node.tag) == "path" and node.get("stroke") in
            {"#74736c", "rgb(116, 115, 108)", "#bcb9ae", "rgb(188, 185, 174)"}
            and node.get("vector-effect") != "non-scaling-stroke"):
        width = float(node.get("stroke-width", "0").removesuffix("px"))
        if .05 <= width <= .3:
            for points, closed in _linear_paths(node.get("d", "")):
                if len(points) > 1:
                    pts = [transform_point(matrix, pt) for pt in points]
                    yield LineString(pts + pts[:int(closed)]).buffer(width/2, cap_style="flat")


def _sheets(root, masks, *, routing=False):
    # A clipping contour in defs is not ground. Restrict the district to its
    # inscribed approximation, avoiding pins just outside the live viewport.
    district = next((x for x in root.iter() if x.get("id") == "district"), None)
    clip = None
    if district is not None and len(district) == 1 and local_name(district[0].tag) == "circle":
        circle = district[0]
        clip = Point(float(circle.get("cx", 0)), float(circle.get("cy", 0))).buffer(
            float(circle.get("r")), quad_segs=256)

    def visit(n, key=None, kind=None, matrix=IDENTITY, clipped=False, fill="none"):
        if routing and "data-entry-canopy" in n.attrib:
            return
        if local_name(n.tag) in {"defs", "mask", "symbol", "clipPath", "pattern"}:
            return
        if n.get("display") == "none" or n.get("visibility") == "hidden" or n.get("opacity") == "0":
            return
        if n.get("clip-path") not in (None, "none", "url(#district)") or n.get("mask"):
            return
        clipped = clipped or n.get("clip-path") == "url(#district)"
        matrix = compose(matrix, parse_transform(n.get("transform")))
        if n.get("data-object-id"):
            key, kind = n.get("data-object-id"), n.get("data-kind")
        fill = n.get("fill", fill)
        if key and n.get("fill-opacity") != "0":
            try:
                masks.extend(_masks(n, matrix, fill))
            except ValueError:
                pass
        material = _kind(fill, kind, n.get("data-part"))
        if key and material and n.get("fill-opacity") != "0":
            try:
                shape = _shape(n, matrix, sample_curves=routing)
            except ValueError:
                shape = None
            if shape is not None:
                if clipped and clip is not None:
                    shape = shape.intersection(clip)
                for part in _polygons(shape):
                    if part.area > .00001:
                        yield Sheet(key, material, part)
        for child in n:
            yield from visit(child, key, kind, matrix, clipped, fill)
    yield from visit(root)


def _seams(sheets, tree):
    """Probe opposing edges along the whole common run, including wedge gaps."""
    segments, owners = [], []
    for i, sheet in enumerate(sheets):
        reduced = sheet.shape.simplify(.004)
        for ring in (reduced.exterior, *reduced.interiors):
            coords = list(ring.coords)
            for p, q in zip(coords, coords[1:]):
                if hypot(q[0]-p[0], q[1]-p[1]) >= MIN_RUN:
                    segments.append(LineString([p, q]))
                    owners.append(i)
    if not segments:
        return
    edges = STRtree(segments)
    for a, b in zip(*edges.query(segments, predicate="dwithin", distance=MAX_WIDTH)):
        if a >= b:
            continue
        i, j = owners[a], owners[b]
        x, y = sheets[i], sheets[j]
        if x.key == y.key:
            continue
        (px, py), (qx, qy) = segments[a].coords
        (sx, sy), (tx, ty) = segments[b].coords
        length = hypot(qx-px, qy-py)
        u, v = (qx-px)/length, (qy-py)/length
        start, end = (sx-px)*u+(sy-py)*v, (tx-px)*u+(ty-py)*v
        lo, hi = max(0., min(start,end)), min(length, max(start,end))
        if hi-lo < MIN_RUN or abs((tx-sx)*v-(ty-sy)*u) > .18*abs(end-start):
            continue
        samples = []
        for fraction in (.2,.5,.8):
            t = lo+(hi-lo)*fraction
            alpha = (t-start)/(end-start)
            ax, ay = px+u*t, py+v*t
            bx, by = sx+(tx-sx)*alpha, sy+(ty-sy)*alpha
            width = hypot(ax-bx, ay-by)
            if not MIN_WIDTH <= width <= MAX_WIDTH:
                break
            mid = Point((ax+bx)/2, (ay+by)/2)
            inside = set(tree.query(mid, predicate="within"))
            if inside and inside != {i,j}:
                break
            # Samples just beyond the suspect strip must belong exclusively
            # to opposite polygons. Reject inset fields and stacked base fills.
            sides = [Point(ax-v*d, ay+u*d) for d in (-width-.012, width+.012)]
            labels = [{h for h in (i,j) if sheets[h].shape.contains(p)} for p in sides]
            if {frozenset(k) for k in labels} != {frozenset([i]), frozenset([j])}:
                break
            samples.append((bool(inside), mid, width))
        if len(samples) == 3 and len({s[0] for s in samples}) == 1:
            overlap, point, width = samples[1]
            if overlap and x.kind == y.kind:
                continue
            yield ("surface_overlap" if overlap else "surface_gap", x.key, y.key,
                   point, width, hi-lo)


def _lawn_wedges(sheets, masks, emit):
    """Find tapering drive slivers between planted edges and kerb faces."""
    if not masks:
        return
    kerbs = STRtree(masks)
    drives = STRtree([s.shape for s in sheets if s.kind == "drive"])
    other = STRtree([s.shape for s in sheets if s.kind not in ("drive", "lawn")])
    for s in sheets:
        if s.kind != "lawn":
            continue
        ring = s.shape.simplify(.004).exterior
        for a, b in zip(ring.coords, list(ring.coords)[1:]):
            edge = LineString([a, b])
            if edge.length < MIN_RUN:
                continue
            hits = []
            for f in (.1, .3, .5, .7, .9):
                pt = edge.interpolate(f, normalized=True)
                j = kerbs.nearest(pt)
                face = nearest_points(pt, masks[j])[1]
                gap = pt.distance(face)
                if gap < MIN_WIDTH or gap > MAX_WIDTH:
                    continue
                probe = LineString([pt, face])
                mid = probe.centroid
                if (s.shape.covers(mid) or len(other.query(mid, predicate="intersects"))
                        or not len(drives.query(probe, predicate="covered_by"))):
                    continue
                hits.append((f, gap, mid))
            if len(hits) >= 3 and hits[-1][0] - hits[0][0] >= .39:
                _, width, pin = max(hits, key=lambda item: item[1])
                emit("surface_lawn_strip", [s.key], pin.x, pin.y,
                     f"Tarp vejos ir borto liko iki {100*width:.1f} cm važiuojamosios dangos.")



def _reverse_turns(ring):
    """Flag tight alternating turns between straights, in either winding.

    Only inspect densely sampled returns. A normal tangent corner, a single
    S transition or a deliberate sharp vertex should not trigger a repair.
    """
    pts = list(ring.coords)
    edges = [(x-a, y-b) for (a,b), (x,y) in zip(pts, pts[1:])]
    straight = [i for i, e in enumerate(edges) if hypot(*e) >= .6]
    for start, end in zip(straight, straight[1:] + straight[:1]):
        run = (edges[start+1:end] if end > start else edges[start+1:] + edges[:end])
        if len(run) < 12 or max(hypot(*e) for e in run) > .20:
            continue
        length = sum(hypot(*e) for e in run)
        if not 1 <= length <= 6:
            continue
        turns = []
        for (a,b), (x,y) in zip(run, run[1:]):
            angle = degrees(atan2(a*y-b*x, a*x+b*y))
            if abs(angle) > 20:
                break
            if abs(angle) < .01:
                continue
            if turns and turns[-1]*angle > 0:
                turns[-1] += angle
            else:
                turns.append(angle)
        else:
            if (len(turns) == 3 and min(map(abs, turns)) > 40
                    and 65 < abs(sum(turns)) < 115):
                yield pts[(start+1+len(run)//2) % len(edges)]


def _shared_spikes(sheets, emit):
    """Two independent ground layers copying the same small return.

    An isolated taper is common at the end of a planted strip. Require the
    three points in both layers, in either winding, to the nearest millimetre.
    """
    spikes = {}
    for sheet in sheets:
        for ring in (sheet.shape.exterior, *sheet.shape.interiors):
            pts = list(ring.coords)[:-1]
            for b, (x, y) in enumerate(pts):
                a, c = pts[b-1], pts[(b+1) % len(pts)]
                i, j = a[0]-x, a[1]-y
                u, v = c[0]-x, c[1]-y
                if not (.025 < hypot(i, j) <= .15 and .025 < hypot(u, v) <= .15
                        and hypot(i-u, j-v) <= .075
                        and abs(degrees(atan2(i*v-j*u, i*u+j*v))) < 40):
                    continue
                triplet = tuple((round(px, 3), round(py, 3)) for px, py in (a, (x, y), c))
                spikes.setdefault(min(triplet, triplet[::-1]), set()).add(sheet.key)
    for (_, (x, y), _), keys in spikes.items():
        if len(keys) >= 2:
            emit("surface.shared_spike", sorted(keys), x, y,
                 "Keliose dangose sutampa trumpa atgal užlinkusi briauna. Patikrinkite kampą.")


def scan(root, emit):
    """Return coverage counts and emit local review pins without editing objects."""
    masks = []
    sheets = list(_sheets(root, masks))
    _shared_spikes(sheets, emit)
    _lawn_wedges(sheets, masks, emit)
    covers = STRtree(masks)
    tree = STRtree([s.shape for s in sheets])
    from . import planted_buffer
    planted_buffer.check(sheets, tree, emit)
    seen = {}
    for code, a, b, point, width, run in _seams(sheets, tree):
        if len(covers.query(point, predicate="intersects")):
            continue
        key = (code, *sorted([a,b]), round(point.x/2), round(point.y/2))
        if key not in seen or run > seen[key][0]:
            seen[key] = (run, point, width)
    for (code, a, b, _, _), (run, point, width) in sorted(seen.items()):
        label = "Dangų persidengimas" if code == "surface_overlap" else "Tarpas tarp dangų"
        emit(code, [a,b], point.x, point.y, f"{label} apie {100*width:.1f} cm, ruožas {run:.2f} m.")
    walks = [s for s in sheets if s.kind == "walk"]
    for walk in walks:
        for x, y in _reverse_turns(walk.shape.exterior):
            emit("surface_reverse_turn", [walk.key], x, y,
                 "Trumpame tako posūkyje kryptis dukart keičiasi. Patikrinkite jungtį.")
    index = STRtree([s.shape for s in walks])
    reported = set()
    for i, s in enumerate(walks):
        if s.shape.area < 1:
            continue
        near = [j for j in index.query(s.shape, predicate="dwithin", distance=.60) if i != j]
        if not near or any(s.shape.distance(walks[j].shape) <= MAX_WIDTH for j in near):
            continue
        j = min(near, key=lambda k: (s.shape.distance(walks[k].shape), walks[k].key))
        other = walks[j]
        first, last = nearest_points(s.shape, other.shape)
        line = LineString([first,last])
        if len(covers.query(line, predicate="intersects")):
            continue
        if any(k not in (s,other) and k.shape.intersects(line) for k in
               (sheets[q] for q in tree.query(line))):
            continue
        pair = tuple(sorted((i, j)))
        if pair in reported:
            continue
        reported.add(pair)
        pin = line.centroid
        emit("surface_walk_break", sorted({s.key,other.key}), pin.x, pin.y,
             f"Atskiras tako fragmentas. Iki gretimų trinkelių {line.length:.2f} m.")
    return {"polygons": len(sheets), "objects": len({s.key for s in sheets})}
