"""Build reviewed add-object requests from explicit metric drawing specs.

This module reads the registry and current SVG for names/material references.
It never changes either file. Coordinates are SVG-local metres, not national
EPSG:3346 coordinates. Omitted status means ``proposal``. A parking row is
always a proposal and must fit an explicitly supplied simple footprint.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET


class DrawingError(ValueError):
    """The drawing specification is invalid or cannot be fitted safely."""


STATUSES = {"historical-source", "user-drawing", "proposal", "needs-verification"}
OBJECT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
KIND = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
# Project defaults documented in DESIGN-DNA.md; not traffic/accessibility norms.
BAY_WIDTH = 2.5
BAY_DEPTH = 5.0
PAINT_WIDTH = 0.12
PAINT = "#faf4df"
KERB = "#bcb9ae"
MAX_VERTICES = 2000
MAX_COORDINATE = 1_000_000_000


def _number(value, label, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DrawingError(f"{label} must be a finite number")
    try:
        value = float(value)
    except OverflowError as error:
        raise DrawingError(f"{label} is outside the supported numeric range") from error
    if not math.isfinite(value) or abs(value) > MAX_COORDINATE:
        raise DrawingError(f"{label} must be finite and within ±{MAX_COORDINATE} metres/degrees")
    if positive and value <= 0:
        raise DrawingError(f"{label} must be positive")
    return value


def _point(value, label):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise DrawingError(f"{label} must contain exactly two coordinates")
    return tuple(_number(n, label) for n in value)


def _cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _tolerances(points):
    span = max(1.0, max(p[0] for p in points) - min(p[0] for p in points),
               max(p[1] for p in points) - min(p[1] for p in points))
    return 1e-10 * span, 1e-10 * span * span


def _on_segment(point, a, b, length_epsilon, area_epsilon):
    return (abs(_cross(a, b, point)) <= area_epsilon
            and min(a[0], b[0]) - length_epsilon <= point[0] <= max(a[0], b[0]) + length_epsilon
            and min(a[1], b[1]) - length_epsilon <= point[1] <= max(a[1], b[1]) + length_epsilon)


def _segments_intersect(a, b, c, d, length_epsilon, area_epsilon):
    values = [_cross(a, b, c), _cross(a, b, d), _cross(c, d, a), _cross(c, d, b)]
    if ((values[0] > area_epsilon and values[1] < -area_epsilon
         or values[0] < -area_epsilon and values[1] > area_epsilon)
        and (values[2] > area_epsilon and values[3] < -area_epsilon
             or values[2] < -area_epsilon and values[3] > area_epsilon)):
        return True
    return any(_on_segment(p, u, v, length_epsilon, area_epsilon)
               for p, u, v in [(c, a, b), (d, a, b), (a, c, d), (b, c, d)])


def _points(value, label, polygon=False):
    if not isinstance(value, (list, tuple)) or not 2 <= len(value) <= MAX_VERTICES + 1:
        raise DrawingError(f"{label} must contain 2–{MAX_VERTICES} points")
    points = [_point(p, label) for p in value]
    if polygon and points[0] == points[-1]:
        points.pop()
    if len(points) > MAX_VERTICES or len(points) < (3 if polygon else 2):
        raise DrawingError(f"{label} has too few or too many vertices")
    if any(a == b for a, b in zip(points, points[1:])):
        raise DrawingError(f"{label} contains a zero-length edge")
    if not polygon:
        return points
    if len(set(points)) != len(points):
        raise DrawingError(f"{label} repeats a vertex")
    length_epsilon, area_epsilon = _tolerances(points)
    area_twice = math.fsum(_cross(points[0], points[i], points[i + 1]) for i in range(1, len(points) - 1))
    if abs(area_twice) <= area_epsilon:
        raise DrawingError(f"{label} is degenerate")
    count = len(points)
    for i, a in enumerate(points):
        b = points[(i + 1) % count]
        for j in range(i + 1, count):
            if j == i + 1 or i == 0 and j == count - 1:
                continue
            if _segments_intersect(a, b, points[j], points[(j + 1) % count], length_epsilon, area_epsilon):
                raise DrawingError(f"{label} must be a simple polygon without self-intersections")
    # Adjacent edges may share their endpoint, but may not double back.
    for i, b in enumerate(points):
        a, c = points[i - 1], points[(i + 1) % count]
        if abs(_cross(a, b, c)) <= area_epsilon and (a[0] - b[0]) * (c[0] - b[0]) + (a[1] - b[1]) * (c[1] - b[1]) > 0:
            raise DrawingError(f"{label} contains overlapping adjacent edges")
    return points


def _inside(point, polygon, length_epsilon, area_epsilon):
    inside = False
    for i, a in enumerate(polygon):
        b = polygon[(i + 1) % len(polygon)]
        if _on_segment(point, a, b, length_epsilon, area_epsilon):
            return True
        if (a[1] > point[1]) != (b[1] > point[1]):
            crossing = a[0] + (point[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if point[0] < crossing:
                inside = not inside
    return inside


def _fits(subject, footprint):
    """Check every edge interval, including excursions into concave notches."""
    length_epsilon, area_epsilon = _tolerances(footprint + subject)
    if not all(_inside(p, footprint, length_epsilon, area_epsilon) for p in subject):
        return False
    for i, a in enumerate(subject):
        b = subject[(i + 1) % len(subject)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length_squared = dx * dx + dy * dy
        cuts = [0.0, 1.0]
        for j, c in enumerate(footprint):
            d = footprint[(j + 1) % len(footprint)]
            ex, ey = d[0] - c[0], d[1] - c[1]
            denominator = dx * ey - dy * ex
            if abs(denominator) > area_epsilon:
                qx, qy = c[0] - a[0], c[1] - a[1]
                t = (qx * ey - qy * ex) / denominator
                u = (qx * dy - qy * dx) / denominator
                if 0 <= t <= 1 and 0 <= u <= 1:
                    cuts.append(t)
            elif abs(_cross(a, b, c)) <= area_epsilon:
                for p in (c, d):
                    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length_squared
                    if 0 <= t <= 1:
                        cuts.append(t)
        cuts = sorted(set(cuts))
        for t0, t1 in zip(cuts, cuts[1:]):
            t = (t0 + t1) / 2
            if not _inside((a[0] + dx * t, a[1] + dy * t), footprint, length_epsilon, area_epsilon):
                return False
    return True


def _frame(center, angle):
    angle = _number(angle, "angle") % 360
    cosine, sine = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    cosine = 0.0 if abs(cosine) < 1e-15 else cosine
    sine = 0.0 if abs(sine) < 1e-15 else sine
    return lambda x, y: _point([center[0] + x * cosine - y * sine,
                                 center[1] + x * sine + y * cosine], "generated point")


def _rect(frame, x0, y0, x1, y1):
    return [frame(x0, y0), frame(x1, y0), frame(x1, y1), frame(x0, y1)]


def _parking_strips(frame, count, width, depth, line_width):
    """Ordered outer and inner strips, then the back. All paint is inside the row."""
    x0, x1, y0, y1 = -count * width / 2, count * width / 2, -depth / 2, depth / 2
    for i in range(count + 1):
        left = x0 if i == 0 else x1 - line_width if i == count else x0 + i * width - line_width / 2
        yield _points(_rect(frame, left, y0, left + line_width, y1), "parking marking", polygon=True)
    yield _points(_rect(frame, x0, y0, x1, y0 + line_width), "parking marking", polygon=True)


def _fmt(number):
    return str(int(number)) if number.is_integer() else repr(number)


def _polygon(parent, points, fill, **attributes):
    return ET.SubElement(parent, "polygon", {
        "points": " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in points),
        "fill": fill, **attributes,
    })


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise DrawingError(f"{label} must be nonempty text")
    if any(not (ord(c) in {9, 10, 13} or 32 <= ord(c) <= 0xD7FF
                or 0xE000 <= ord(c) <= 0xFFFD or 0x10000 <= ord(c) <= 0x10FFFF) for c in value):
        raise DrawingError(f"{label} contains characters that cannot be represented in XML")
    return value.strip()


def _read_sources(repo):
    repo = Path(repo).resolve()
    try:
        registry = json.loads((repo / "map_engine/registry.json").read_text(encoding="utf-8"))
        svg_path = (repo / registry["source"]["path"]).resolve()
        if not svg_path.is_relative_to(repo):
            raise DrawingError("The registered SVG must be inside the repository")
        root = ET.parse(svg_path).getroot()
        return registry, root
    except (OSError, KeyError, TypeError, json.JSONDecodeError, ET.ParseError) as error:
        raise DrawingError(f"Cannot read the map registry/SVG: {error}") from error


def _material(registry, svg, material_id):
    material_id = _text(material_id, "material_id")
    records = [m for m in registry.get("materials", []) if m.get("id") == material_id]
    if len(records) != 1 or len(records[0].get("definition_ids", [])) != 1:
        raise DrawingError("material_id must select one registered existing SVG pattern")
    definition_id = records[0]["definition_ids"][0]
    matches = [e for e in svg.iter() if e.get("id") == definition_id]
    if len(matches) != 1 or matches[0].tag.rsplit("}", 1)[-1] != "pattern":
        raise DrawingError("The material's SVG pattern is missing or ambiguous")
    return f"url(#{definition_id})"


def _stroke(spec, kind, filled=False):
    stroke = spec.get("stroke", "none" if filled else KERB if kind == "kerb" else PAINT)
    if stroke != "none" and (not isinstance(stroke, str) or not COLOR.fullmatch(stroke)):
        raise DrawingError("stroke must be a six-digit hex color or 'none'")
    if not filled and stroke == "none":
        raise DrawingError("A polyline must have a visible stroke")
    if stroke == "none":
        if "stroke_width" in spec:
            raise DrawingError("stroke_width requires an explicit visible stroke")
        return {"stroke": "none"}
    width = _number(spec.get("stroke_width", PAINT_WIDTH), "stroke_width", positive=True)
    return {"stroke": stroke, "stroke-width": _fmt(width), "stroke-linecap": "round", "stroke-linejoin": "round"}


def _wall_threshold(group, spec, svg, registry):
    """Place a schematic sill on a named straight footprint edge in map metres."""
    from .zones import ZoneError, _Document, _area, _linear_paths, _shape

    owner = _text(spec.get("building"), "building")
    start = _point(spec.get("wall_start"), "wall_start")
    end = _point(spec.get("wall_end"), "wall_end")
    try:
        document = _Document(ET.tostring(svg))
        building = document.objects.get(owner)
        if building is None or (building.get("data-kind") or registry.get("objects", {}).get(owner, {}).get("kind")) != "building":
            raise DrawingError("building must refer to a mapped building")
        path = next((child for child in building if child.tag.rsplit("}", 1)[-1] == "path"), None)
        record = next((r for r in document.records if r.element is path), None)
        if record is None or record.matrix != (1, 0, 0, 1, 0, 0):
            raise DrawingError("Building requires a footprint in map coordinates")
        rings = _linear_paths(path.get("d", ""))
        shape = _shape(record)
    except ZoneError as exc:
        raise DrawingError("Building requires a measurable straight footprint edge") from exc
    if not shape or len(rings) != 1 or not rings[0][1]:
        raise DrawingError("Building requires one visible closed footprint")
    ring = rings[0][0]
    edges = list(zip(ring, ring[1:] + ring[:1]))
    if (start, end) not in edges and (end, start) not in edges:
        raise DrawingError("Wall endpoints must select one existing footprint edge")
    # Account for ring winding and caller direction when placing the exterior sill.
    outside = -1 if (_area(ring) > 0) == ((start, end) in edges) else 1
    length = math.dist(start, end)
    offset = _number(spec.get("offset"), "offset")
    width = _number(spec.get("width"), "width", positive=True)
    if not length or offset - width / 2 < 0 or offset + width / 2 > length:
        raise DrawingError("The complete door opening must fit on the selected wall")
    dx, dy = end[0] - start[0], end[1] - start[1]
    center = (start[0] + dx * offset / length, start[1] + dy * offset / length)
    profile = spec.get("opening_type", "plain")
    if profile not in ("plain", "sliding", "covered", "loading"):
        raise DrawingError("Unsupported opening_type")
    wall_frame = _frame(center, math.degrees(math.atan2(dy, dx)))
    jambs = [wall_frame(-width / 2, 0), wall_frame(width / 2, 0)]
    group.set("data-door-axis", " ".join(_fmt(v) for point in jambs for v in point))
    group.set("data-door-profile", profile)
    if profile == "sliding":
        group.set("data-door-arrow-side", str(outside))
    face = outside * ((shape.straight_radius if shape.straight_radius is not None else shape.radius) + .105)
    center = (center[0] - dy * face / length, center[1] + dx * face / length)
    frame = _frame(center, math.degrees(math.atan2(dy, dx)))
    half = width / 2
    group.set("data-host-building", owner)
    _polygon(group, _rect(frame, -half, -.105, half, .105), "#465453", **{"data-part": "threshold"})
    _polygon(group, _rect(frame, -.90 * half, -.035, .90 * half, .035), "#bcc3bd")


def make_request(repo: Path, spec: dict) -> dict:
    """Return a JSON-serializable add_object request; perform no writes.

    Common fields: type, id, name, kind, source; status defaults to proposal.
    Filled primitives require material_id. A polyline uses the DNA stroke
    unless stroke is supplied. Parking rows default to parking-pavers and
    require center, count and footprint; width/depth/line_width default to
    2.5/5/0.12 metres. Angle is clockwise in the SVG y-down coordinate system.
    """
    if not isinstance(spec, dict):
        raise DrawingError("The drawing spec must be an object")
    if any(not isinstance(key, str) for key in spec):
        raise DrawingError("Drawing spec field names must be strings")
    shape = spec.get("type")
    if shape == "cycle-corridor":
        from .auto_corridor import make_request as make_corridor
        return make_corridor(repo, spec)
    fields = {
        "wall-threshold": {"building", "wall_start", "wall_end", "offset", "width", "opening_type"},
        "polygon": {"points", "material_id", "stroke", "stroke_width"},
        "polyline": {"points", "stroke", "stroke_width"},
        "rectangle": {"center", "width", "depth", "angle", "material_id", "stroke", "stroke_width"},
        "parking-row": {"center", "width", "depth", "angle", "count", "line_width", "footprint", "material_id"},
    }
    if not isinstance(shape, str) or shape not in fields:
        raise DrawingError("Unsupported drawing type: " + str(shape))
    common = {"type", "id", "name", "kind", "source", "status", "title", "reason", "units"}
    unknown = set(spec) - common - fields[shape]
    if unknown:
        raise DrawingError("Unsupported spec fields: " + ", ".join(sorted(unknown)))
    if spec.get("units", "meters") != "meters":
        raise DrawingError("All drawing coordinates and dimensions must use metres")
    object_id = _text(spec.get("id"), "id")
    if not OBJECT_ID.fullmatch(object_id):
        raise DrawingError("id must use 1–128 ASCII letters/digits, dots, underscores or hyphens")
    name = _text(spec.get("name"), "name")
    kind = _text(spec.get("kind", "parking" if shape == "parking-row" else None), "kind")
    if not KIND.fullmatch(kind):
        raise DrawingError("kind must be a simple lowercase identifier")
    source = _text(spec.get("source"), "source")
    status = spec.get("status", "proposal")
    if not isinstance(status, str) or status not in STATUSES or shape == "parking-row" and status != "proposal":
        raise DrawingError("Invalid status; generated parking rows must remain proposals")
    if shape == "parking-row" and kind != "parking":
        raise DrawingError("A parking-row object must use kind='parking'")
    registry, svg = _read_sources(repo)
    if any(object_id in {e.get("data-object-id"), e.get("id")} for e in svg.iter()):
        raise DrawingError(f"Object ID already exists: {object_id}")
    group = ET.Element("g", {"data-object-id": object_id, "data-name": name,
        "data-kind": kind, "data-source-status": status, "data-source": source})
    details = ""
    if shape == "wall-threshold":
        if kind != "door":
            raise DrawingError("wall-threshold must have kind door")
        _wall_threshold(group, spec, svg, registry)
    elif shape in {"polygon", "polyline"}:
        points = _points(spec.get("points"), "points", polygon=shape == "polygon")
        if shape == "polygon":
            _polygon(group, points, _material(registry, svg, spec.get("material_id")), **_stroke(spec, kind, filled=True))
        else:
            ET.SubElement(group, "polyline", {"points": " ".join(f"{_fmt(x)},{_fmt(y)}" for x, y in points),
                "fill": "none", **_stroke(spec, kind)})
    else:
        center = _point(spec.get("center"), "center")
        width = _number(spec.get("width", BAY_WIDTH if shape == "parking-row" else None), "width", positive=True)
        depth = _number(spec.get("depth", BAY_DEPTH if shape == "parking-row" else None), "depth", positive=True)
        angle = _number(spec.get("angle", 0), "angle") % 360
        frame = _frame(center, angle)
        if shape == "rectangle":
            points = _points(_rect(frame, -width / 2, -depth / 2, width / 2, depth / 2), "rectangle", polygon=True)
            _polygon(group, points, _material(registry, svg, spec.get("material_id")), **_stroke(spec, kind, filled=True))
        else:
            count = spec.get("count")
            if type(count) is not int or not 1 <= count <= 250:
                raise DrawingError("count must be an integer from 1 to 250")
            line_width = _number(spec.get("line_width", PAINT_WIDTH), "line_width", positive=True)
            if line_width >= min(width, depth):
                raise DrawingError("line_width must be smaller than the bay width and depth")
            footprint = _points(spec.get("footprint"), "footprint", polygon=True)
            x0, x1, y0, y1 = -count * width / 2, count * width / 2, -depth / 2, depth / 2
            points = _points(_rect(frame, x0, y0, x1, y1), "parking row", polygon=True)
            if not _fits(points, footprint):
                raise DrawingError("Parking row does not fit the supplied footprint; count and dimensions were not changed")
            fill = _material(registry, svg, spec.get("material_id", "parking-pavers"))
            _polygon(group, points, fill, stroke="none")
            for marking in _parking_strips(frame, count, width, depth, line_width):
                _polygon(group, marking, PAINT, stroke="none")
            for key, value in {"count": count, "bay-width": width, "bay-depth": depth,
                               "line-width": line_width, "angle": angle}.items():
                group.set("data-proposal-" + key, str(value))
            group.set("data-proposal-profile", "parking-row-v1")
            details = (f" Projektinė eilė: {count} × {_fmt(width)} × {_fmt(depth)} m; dažai {_fmt(line_width)} m."
                       " Eilės danga ir ženklinimas telpa pateiktame kontūre; pravažiavimas ir manevrai nevertinti.")
    title = _text(spec.get("title", "Pridėti: " + name), "title")
    reason = _text(spec.get("reason", "Objektas pagal aiškiai pateiktas metrines koordinates ir nurodytą šaltinį."), "reason") + details
    return {"title": title, "reason": reason, "operations": [{"op": "add_object",
        "object_id": object_id, "xml": ET.tostring(group, encoding="unicode", short_empty_elements=True)}]}
