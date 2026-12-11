"""Screen metric kerb centre lines for local drafting faults, without snapping.

Only the physical outline of paired kerbs participates. Painted faces, polygon
fills and sparse ends do not imply a barrier across a path or driveway.
"""
from __future__ import annotations

import math

from shapely import LineString, Point, STRtree
from shapely.ops import nearest_points

from .geometry import (IDENTITY, GeometryError, _PathReader, compose, element_style,
                       local_name, parse_transform, transform_point)
from .zones import ZoneError, _linear_paths

# Metres. Ignore survey rounding and narrow construction joints. Never span an
# entrance. Search only within roughly one and a half standard kerb widths.
JOINT = .025
LIMIT = .225
MIN_OVERLAP = .12
RIMS = {"#74736c", "rgb(116,115,108)"}
LEGACY = {"rgb(225,207,173)", "rgb(201,186,161)"}


def _paths(node):
    tag = local_name(node.tag)
    if tag == "line":
        return [[(float(node.get("x" + i, 0)), float(node.get("y" + i, 0))) for i in "12"]]
    value = "M" + node.get("points", "") if tag == "polyline" else node.get("d", "")
    if not any(c in value for c in "QqCc"):
        return [pts + ([pts[0]] if closed else []) for pts, closed in _linear_paths(value)]
    # Native kerbs use explicit quadratic turns. Reuse the engine number
    # parser and sample only supported segments, never bridge a second move.
    reader = _PathReader(value)
    parts, pts, command = [], [], ""
    while reader.peek():
        if reader.peek().isalpha():
            command = reader.peek()
            reader.position += 1
        op = command.upper()
        if op not in {"M", "L", "Q", "C"} or (not pts and op != "M"):
            return []
        x, y = pts[-1] if pts and command.islower() else (0., 0.)

        def point():
            return x + reader.number(), y + reader.number()

        if op == "M":
            pts = [point()]
            parts.append(pts)
            command = "l" if command.islower() else "L"
        elif op == "L":
            pts.append(point())
        else:
            vertices = [pts[-1]] + [point() for _ in range(2 if op == "Q" else 3)]
            for step in range(1, 65):
                curve = vertices
                t = step / 64
                while len(curve) > 1:
                    curve = [((1 - t) * a + t * c, (1 - t) * b + t * d)
                             for (a, b), (c, d) in zip(curve, curve[1:])]
                pts.append(curve[0])
    return parts


def _lines(node, owner=None, kind=None, matrix=IDENTITY, inherited=None):
    tag = local_name(node.tag)
    if tag in {"defs", "clipPath", "mask", "pattern", "symbol", "marker", "metadata"}:
        return
    style = element_style(node, inherited)
    if style.get("display") == "none" or style.get("opacity") == "0":
        return
    if node.get("data-object-id"):
        owner, kind = node.get("data-object-id"), node.get("data-kind")
    if kind in {"reference-line", "surface-restoration"} or node.get("data-physical-role") == "nonphysical-historical-line":
        return
    matrix = compose(matrix, parse_transform(node.get("transform")))
    if owner and tag in {"path", "polyline", "line"} and style.get("visibility") != "hidden":
        stroke = style.get("stroke", "none").lower().replace(" ", "")
        width = style.get("stroke-width", "").removesuffix("px")
        # Legacy pairs have a non-metric dark outline and a coloured centre.
        # The viewer specifically treats those two centre colours as concrete.
        legacy = stroke in LEGACY and style.get("vector-effect") == "non-scaling-stroke"
        explicit = kind in {"kerb", "curb"} and stroke not in {
            "none", "#bcb9ae", "rgb(188,185,174)"
        }
        try:
            metric = not width or .07 <= float(width) <= .25
        except ValueError:
            metric = False
        if (legacy and style.get("fill") == "none") or (metric and (stroke in RIMS or explicit)):
            try:
                for pts in _paths(node):
                    if len(pts) > 1:
                        line = LineString([transform_point(matrix, p) for p in pts])
                        if not line.is_closed and line.length >= .1:
                            yield owner, line
            except (GeometryError, ZoneError):
                # Unsupported curves belong to the main SVG validator.
                return
    for child in node:
        yield from _lines(child, owner, kind, matrix, style)


def _check_pairs(root, emit):
    """A rim and the concrete on it must share the same SVG path.

    Check before the viewer skips a mismatched pair. Do not treat narrow
    seams, standalone infills, or lines across openings as physical pairs.
    """
    count = 0
    for group in root.iter():
        key = group.get("data-object-id")
        if not key or group.get("data-kind") == "reference-line" or group.get("display") == "none":
            continue
        for rim, face in zip(group, group[1:]):
            if (rim.get("stroke", "").lower().replace(" ", "") not in RIMS or
                    face.get("stroke", "").lower().replace(" ", "") not in {"#bcb9ae", "rgb(188,185,174)"} or
                    rim.get("stroke-width", "").removesuffix("px") not in {".15", "0.15"} or
                    face.get("stroke-width", "").removesuffix("px") not in {".134", "0.134"} or
                    any(local_name(node.tag) != "path" or node.get("fill") != "none"
                        or node.get("display") == "none" for node in (rim, face))):
                continue
            count += 1
            if rim.get("d") != face.get("d") or rim.get("transform") != face.get("transform"):
                from .geometry import element_bounds
                x, y = (element_bounds(group) or (0, 0))[:2]
                emit("edge.pair_geometry", [key], x, y,
                     "Borto kontūras ir betono danga turi naudoti tą pačią ašį.", "error")
    return count


def scan(root, emit):
    """Report candidates only. Compound repairs can cover underlying strokes."""
    edges = list(_lines(root))
    lines = [line for _, line in edges]
    index = STRtree(lines)
    boundary = next((c for clip in root.iter() if clip.get("id") == "district"
                     for c in clip if local_name(c.tag) == "circle"), None)
    if boundary is not None:
        centre = float(boundary.get("cx", 0)), float(boundary.get("cy", 0))
        radius = float(boundary.get("r", 0))

    def report(code, first, second, pt, text):
        if boundary is None or math.dist(centre, pt.coords[0]) < radius - JOINT:
            emit(code, sorted({edges[first][0], edges[second][0]}), pt.x, pt.y, text)

    free = []
    for i, line in enumerate(lines):
        for j in sorted(index.query(line, predicate="intersects")):
            if j <= i:
                continue
            overlap = line.intersection(lines[j])
            if overlap.length >= MIN_OVERLAP:
                report("edge_overlap", i, j, overlap.centroid,
                       f"Bortų ašys sutampa {overlap.length:.2f} m. Patikrinti, ar nėra dvigubo borto.")
        for end in (0, -1):
            p = Point(line.coords[end])
            others = [j for j in index.query(p, predicate="dwithin", distance=LIMIT) if j != i]
            if any(p.distance(lines[j]) <= JOINT for j in others):
                continue  # An exact end or a valid T junction.
            near = line.interpolate(.06 if end == 0 else -.06)
            # A transverse end that fails to reach the middle of an existing
            # edge is a different problem from a pair of free ends. Ignore
            # half-width contacts, where the stroke itself covers the join.
            if others:
                j = min(others, key=lambda k: (p.distance(lines[k]), k))
                other = lines[j]
                along = other.project(p)
                gap = p.distance(other)
                # At a T, the final part of the branch may have *crossed*
                # the through line. Distance alone cannot distinguish the
                # two sides. Ignore the normal flush half-width contact.
                tail = LineString([line.interpolate(LIMIT if end == 0 else -LIMIT), p])
                if (line.length >= LIMIT and LIMIT < along < other.length - LIMIT
                        and tail.crosses(other)):
                    report("edge_overrun", i, j, p,
                           f"Borto galas kerta skersinio borto ašį ir išsikiša {gap*100:.1f} cm.")
                # A corner can have both an overhang and a gap. Such ends
                # won't be mutual nearest neighbours in the free-end test.
                if (.08 < gap and JOINT < min(along, other.length - along) < LIMIT
                        and near.distance(other) > gap + .035):
                    report("edge_corner", i, j, p,
                           f"Prie kampo iki gretimo borto ašies liko {gap*100:.1f} cm. Patikrinkite abu galus.")
                if (gap > .08 and LIMIT < along < other.length - LIMIT
                        and near.distance(other) > gap + .035):
                    hit = nearest_points(p, other)[1]
                    report("edge_short_return", i, j, hit,
                           f"Borto galas iki skersinio borto ašies nesiekia {gap*100:.1f} cm.")
            free.append((i, p, near))

    # Match only mutual nearest free ends. A blind end on its own is normal.
    points = [p for _, p, _ in free]
    nearby = STRtree(points)
    pairs = {}
    for i, (edge, p, _) in enumerate(free):
        candidates = ((p.distance(points[j]), int(j)) for j in
                      nearby.query(p, predicate="dwithin", distance=LIMIT) if free[j][0] != edge)
        pairs[i] = min(candidates, default=(math.inf, None))
    for i, (distance, j) in pairs.items():
        if j is None or j <= i or pairs[j][1] != i:
            continue
        a, p, m = free[i]
        b, q, n = free[j]
        # Two stubs pointing away or running in parallel are not a missing link.
        if m.distance(q) < distance - JOINT or n.distance(p) < distance - JOINT:
            continue
        if math.dist((p.x - m.x, p.y - m.y), (q.x - n.x, q.y - n.y)) < .04:
            continue
        report("edge_gap", a, b, LineString([p, q]).interpolate(.5, normalized=True),
               f"Bortų galai prasilenkia {distance*100:.1f} cm. Patikrinti jungtį ir dangos ribą.")
    return {"lines": len(lines), "free_ends": len(free), "pairs": _check_pairs(root, emit)}
