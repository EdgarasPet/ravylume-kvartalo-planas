"""Fit an open-ended median inside diverging approach markings, in metres."""

from math import hypot

from shapely import LineString, Point, Polygon, get_parts, line_merge, union_all

from .geometry import IDENTITY
from .surface_quality import _shape
from .zones import _linear_paths

ROAD = "267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"
RIM = "k58-north-material-edge"
GUIDES = ("paint-149aabfb-0b3e-5dcc-89b1-1efff01bd909", "paint-f7157283-f06d-5ab1-9139-91d8dd7ec03d")
KEY = "k61-north-grass-median"
NOTE = ("Liepojos g. skiriamoji juosta pagal Klaipėdos 2024 m. ortofotografiją. "
        "Tikroji pradžia už kvartalo ribos. Projektinė pradžia perkelta apie 9 m į pietvakarius "
        "tarp esamų juostų, išlaikant eismo plotį.")
POSES = [[41, 112, 36, 36], [52, 116, 14, 14], [56, 121, 4, 4]]


def _solid(p):
    if p.geom_type != "Polygon" or not p.is_valid or p.is_empty or p.interiors:
        raise ValueError("Expected one solid median or marking")
    return p


def fit(guides, extent, radius=.71, clearance=.125):
    """Use actual paint faces, not guide centrelines. Return turf, open kerb, paint."""
    a, b = map(_solid, guides)
    if a.intersects(b) or radius <= .15 or clearance < .10:
        raise ValueError("Invalid median guides or clearance")
    rim = extent.boundary
    gap = clearance + .075  # kerb centre to paint
    caps = [g.buffer(radius + gap, quad_segs=64) for g in guides]
    centres = [p for p in get_parts(caps[0].boundary.intersection(caps[1].boundary))
               if p.geom_type == "Point" and extent.contains(p)]
    # Only the point contained in the widening funnel is useful. The second
    # intersection of round buffers is behind the start of the paint.
    funnel = a.union(b).convex_hull
    inside = [p for p in centres if funnel.contains(p)]
    if len(inside) != 1 or inside[0].distance(rim) < 2 * radius:
        raise ValueError("Need one widening with room for a complete nose")
    centre = inside[0]
    ends = []
    for side, opposite in ((a, b), (b, a)):
        cuts = list(get_parts(side.buffer(gap + .06, quad_segs=64).boundary.intersection(rim)))
        if len(cuts) != 2 or any(p.geom_type != "Point" for p in cuts):
            raise ValueError("Both guide ends must reach one survey edge")
        ends.append(min(cuts, key=opposite.distance))
    chord = LineString(ends)
    if chord.length <= 2 * radius:
        raise ValueError("Not a widening median")
    # The envelope gives two tangent flanks and one circular nose. Include
    # the survey arc in the lawn, never in the open-ended kerb.
    cap = centre.buffer(radius, quad_segs=64)
    kerb = line_merge(union_all([cap, chord]).convex_hull.boundary.difference(chord))
    edge = [p for p in map(Point, extent.exterior.coords)
            if chord.distance(p) < .05 and 0 < chord.project(p) < chord.length]
    turf = _solid(union_all([kerb, *edge]).convex_hull)
    if (kerb.geom_type != "LineString" or kerb.is_ring or
            min(turf.distance(g) for g in guides) < gap - .025 or
            turf.difference(extent).area > 1e-7):
        raise ValueError("Kerb crosses a lane or the survey edge")
    # A single transverse station ends both lines just before the nose.
    dx, dy = chord.centroid.x - centre.x, chord.centroid.y - centre.y
    length = hypot(dx, dy)
    x, y = dx / length, dy / length
    reach = max(g.length for g in guides) * 2
    gate = Polygon([(centre.x + s*x - t*y, centre.y + s*y + t*x)
                    for s, t in ((-reach, -reach), (-radius-.16, -reach),
                                 (-radius-.16, reach), (-reach, reach))])
    paint = [_solid(p.intersection(gate)) for p in guides]
    if any(not .115 < p.boundary.intersection(gate.boundary.buffer(1e-7)).length < .125
           for p in paint):
        raise ValueError("Expected 12 cm approach markings")
    return turf, kerb, paint


def _path(curve, close=False):
    points = curve.coords[:-1] if close else curve.coords
    return "M" + " L".join(f"{x:.8f} {y:.8f}" for x, y in points) + (" Z" if close else "")


def _road_bed(objects):
    return union_all([_shape(node, IDENTITY) for key in (ROAD, RIM) for node in objects[key]
                      if node.get("fill") == "url(#site-finish-pavement-_2362717a)"])


def _verify(objects, guides, extent):
    """Do not silently skip a damaged existing median, or fit again to cut stripes."""
    group = objects[KEY]
    if len(group) != 3 or group[1].get("d") != group[2].get("d"):
        raise ValueError("Median kerb layers diverge")
    turf = _solid(_shape(group[0], IDENTITY))
    [(points, closed)] = _linear_paths(group[1].get("d"))
    kerb = LineString(points)
    if (closed or not kerb.is_simple or kerb.length < 1 or
            kerb.difference(turf.boundary.buffer(1e-6)).length > 1e-6 or
            any(extent.boundary.distance(Point(p)) > 1e-6 for p in (points[0], points[-1]))):
        raise ValueError("Open kerb must follow the lawn to the survey rim")
    if any(not .40 < p.distance(turf) < .60 for p in guides):
        raise ValueError("Approach paint no longer ends before the median")
    asphalt = _road_bed(objects)
    if (group.get("data-physical-role") != "road-median" or
            turf.difference(asphalt).area > 1e-6 or
            any(p.difference(asphalt).area > 1e-6 for p in guides)):
        raise ValueError("Road bed must contain the raised median and approach paint")


def proposal(root):
    """K61 site adapter. Produce an isolated request, never mutate the survey."""
    objects = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    circle = root.find(".//*[@id='district']")[0]
    extent = Point(float(circle.get("cx")), float(circle.get("cy"))).buffer(
        float(circle.get("r")), quad_segs=1024)
    guides = [_shape(objects[key][0], IDENTITY) for key in GUIDES]
    if KEY in objects:
        _verify(objects, guides, extent)
        return []
    turf, kerb, paint = fit(guides, extent)
    if turf.difference(_road_bed(objects)).area > 1e-6:
        raise ValueError("Missing or changed asphalt at district boundary")
    # The road is a locked survey anchor. A raised median sits on that bed,
    # with its own closed physical footprint. Only paint ends are shortened.
    ops = []
    for key, polygon in zip(GUIDES, paint):
        ops.append(dict(op="set_attributes", object_id=key, target=[0],
                        attributes={"d": _path(polygon.exterior, True)}))
        ops.append(dict(op="set_attributes", object_id=key, target="self",
                        attributes={"data-source": NOTE}))
    line = _path(kerb)
    xml = (f'<g data-object-id="{KEY}" data-kind="lawn" data-physical-role="road-median" data-name="Liepojos g. skiriamoji veja" '
           f'data-source-status="proposal" data-source="{NOTE}">'
           f'<path fill="url(#surveyed-turf-819a78)" d="{_path(turf.exterior, True)}" stroke="none"/>'
           f'<path d="{line}" fill="none" stroke="#74736c" stroke-width="0.15" stroke-linecap="butt"/>'
           f'<path d="{line}" fill="none" stroke="#bcb9ae" stroke-width="0.134" stroke-linecap="butt" '
           f'stroke-dasharray="0.982 0.018"/></g>')
    ops.append(dict(op="add_object", object_id=KEY, before=GUIDES[0], xml=xml))
    return ops
