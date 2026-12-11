"""Pedestrian approach probes for marked crossings in the metric SVG.

The terminal stripe owns its approach. No registry, fixed coordinates or
inferred continuation across an unmarked road is required.
"""
from dataclasses import dataclass
from math import ceil

from shapely import Point, STRtree, box, get_parts, union_all
from shapely.affinity import translate

from .corridor_quality import _segment, _striped_groups, _stripes, _zebra_rows
from .surface_quality import _polygons, _sheets


@dataclass(frozen=True)
class CrossingPort:
    key: str
    point: tuple[float, float]
    inward: tuple[float, float]
    width: float
    owner: str
    surface: str
    cycle_overlap: float
    curb: object = None


def _landing(bar, inward, width, sheets, index):
    """First visible ground beyond traffic along the stripe centre ray.

    Start inside the stripe for ends slightly overpainted onto the footway.
    Search at most 75 cm past the paint, as in the corridor audit. Retain
    unsupported ends at the paint edge for review rather than snapping them
    across a gap. Cycle contact is in square metres across the marked width,
    independent of whether the centre itself lands on a footway.
    """
    edge = bar.center + inward * bar.width / 2
    end = edge + inward * .75
    ray = _segment(bar.center, end)
    remaining = ray
    strip = _segment(edge, end).buffer(width / 2, cap_style="flat")
    mouth = _segment(bar.center, end).buffer(width / 2, cap_style="flat")
    road = []
    hits = []
    cycle = 0.
    # Evaluate the local stack in reverse paint order. The plan includes
    # historical finishes underneath the current cycle and footway layers.
    for i in sorted(index.query(mouth if width else ray), reverse=True):
        sheet = sheets[i]
        if sheet.kind in {"road", "drive"}:
            road.append(mouth.intersection(sheet.shape))
        mouth = mouth.difference(sheet.shape)
        if sheet.kind == "cycleway":
            cycle += strip.intersection(sheet.shape).area
        strip = strip.difference(sheet.shape)
        if sheet.kind not in {"road", "drive"}:
            for segment in get_parts(remaining.intersection(sheet.shape)):
                if segment.length > 1e-6:
                    hits.append((min(ray.project(p) for p in segment.boundary.geoms), sheet.kind))
        remaining = remaining.difference(sheet.shape)
    if hits:
        distance, kind = min(hits)
        point = ray.interpolate(distance)
        # A skew or curved boundary can sit several centimetres ahead of the
        # centre on one side. Retain the actual terminal road, never a lawn
        # or a disconnected road fragment, as the curb reference.
        curb = next((p for p in _polygons(union_all(road))
                     if p.distance(point) < .001 and p.intersects(ray)), None)
        return point.coords[0], kind, cycle, curb
    return (edge.real, edge.imag), "unknown", cycle, None


def ports(root, *, sheets=None) -> list[CrossingPort]:
    """Return both ends even if one has no mapped pavement. Width is the
    common marked span, not a claim that the landing is clear of obstacles.
    """
    bars = [bar for group in _striped_groups(root) for kind, bar in _stripes(group)
            if kind == "zebra"]
    if not bars:
        return []
    if sheets is None:
        sheets = list(_sheets(root, [], routing=True))
    index = STRtree([s.shape for s in sheets])
    ends = []
    for row, axis in _zebra_rows(bars):
        width = max(0., min((b.center / axis).real + b.length/2 for b in row)
                    - max((b.center / axis).real - b.length/2 for b in row))
        for bar, direction in ((row[0], -1j * axis), (row[-1], 1j * axis)):
            ends.append((bar, direction, width))
    # A single group may own both terminal bars or several independent rows.
    # Order by position, not winding or SVG child order.
    result = []
    counts = {}
    for bar, direction, width in sorted(ends, key=lambda e: (e[0].key, e[0].center.real, e[0].center.imag)):
        point, surface, cycle, curb = _landing(bar, direction, width, sheets, index)
        serial = counts.get(bar.key, 0)
        counts[bar.key] = serial + 1
        result.append(CrossingPort(f"crossing:{bar.key}:{serial}", point,
                                   (direction.real, direction.imag), width, bar.key, surface, cycle, curb))
    return result


def _probe(port, floor):
    """Stay on a single line from the crossing into the approach. A probe
    clear of obstacles on its own does not prove that the approach is open.
    """
    radius = .31
    limit = port.width / 2 - radius
    if limit < 0 or port.surface not in {"walk", "cycleway"}:
        return None
    x, y = port.point
    direction = complex(*port.inward)
    # Work locally even if the walkable surface spans a whole district.
    reach = port.width / 2 + 1.1
    local = union_all(list(_polygons(floor.intersection(box(x - reach, y - reach, x + reach, y + reach)))))
    if local.is_empty:
        return None
    edge = local.boundary
    # Translate only the measured terminal edge by 11 cm in the walking
    # direction. Buffering the walkable area instead would bridge gaps.
    if port.curb is not None:
        allowance = translate(port.curb, .11 * direction.real, .11 * direction.imag)
        approach = local.union(allowance)
    else:
        approach = local
    # Centre first, then alternating sides at <= 2 cm spacing. Include both
    # extreme positions where the disc just fits within the marked width.
    steps = max(1, ceil(limit / .02))
    offsets = [0.]
    if limit:
        for i in range(1, steps + 1):
            offsets.extend((i * limit / steps, -i * limit / steps))
    for offset in offsets:
        origin = complex(x, y) + 1j * direction * offset
        start = origin if port.curb is not None else origin + .11 * direction
        for depth in (.60, .58, .62, .56, .64, .54, .66, .52, .68, .50, .70, .48):
            end = origin + depth * direction
            point = Point(end.real, end.imag)
            if not local.covers(point) or edge.distance(point) < radius - 1e-10:
                continue
            if approach.covers(_segment(start, end).buffer(.30, cap_style="flat")):
                return point.coords[0]
    return None


def landings(ports, floor) -> dict[str, tuple[float, float]]:
    """Reachable crossing probes on the supplied walkable ground, in metres.

    Missing keys denote unverified or obstructed landings. The first 11 cm
    allow for the terminal curb only. No holes in the floor are filled.
    """
    return {p.key: point for p in ports if (point := _probe(p, floor)) is not None}
