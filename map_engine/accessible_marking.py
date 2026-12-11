"""Metric wheelchair pictogram shared by parking paint and the plan audit."""
from math import isfinite
from xml.etree import ElementTree as ET

from .geometry import element_bounds, local_name
from .parking_quality import _groups, _number
from .zones import ZoneError, _linear_paths


PARTS = ("accessible-head", "accessible-wheel", "accessible-body", "accessible-arm")


def symbol(center, axis, scale=1., color="#faf4df"):
    """Build four SVG shapes, centered by painted bounds, arm along the row axis.

    Dimensions are the existing courtyard artwork in metres at unit scale.
    Keep coordinates in plan space so the painted shapes can be measured.
    """
    direction = complex(*axis)
    anchor = complex(*center)
    if not all(map(isfinite, (abs(anchor), abs(direction), scale))) or scale <= 0 or not direction:
        raise ValueError("A finite center, nonzero axis and positive scale are required")
    u = scale * direction / abs(direction)
    head = -1.25j * u
    body = [p*u for p in (-.9j, .1-.1j, .9-.1j, 1.3+.5j, 1.6+.5j)]
    arm = [p*u for p in (.03-.6j, .73-.6j)]
    # Include rounded stroke tips when calculating the rotated symbol's center.
    points = [(head, .16), (0j, .62)] + [(p, .065) for p in body + arm]

    def middle(axis_name):
        return (min(getattr(p, axis_name) - r*scale for p, r in points) +
                max(getattr(p, axis_name) + r*scale for p, r in points)) / 2

    offset = anchor - complex(middle("real"), middle("imag"))

    def fmt(x):
        return f"{x:.8f}".rstrip("0").rstrip(".")

    def circle(p, radius, part, **style):
        p += offset
        return ET.Element("circle", {"cx": fmt(p.real), "cy": fmt(p.imag), "r": fmt(radius*scale),
                                     "data-part": part, **style})

    def line(path, part):
        d = "M" + " L".join(f"{fmt((p+offset).real)} {fmt((p+offset).imag)}" for p in path)
        return ET.Element("path", {"d": d, "data-part": part, "fill": "none", "stroke": color,
                                   "stroke-width": fmt(.13*scale), "stroke-linecap": "round",
                                   "stroke-linejoin": "round"})

    return [circle(head, .16, PARTS[0], fill=color),
            circle(0j, .56, PARTS[1], fill="none", stroke=color, **{"stroke-width": fmt(.12*scale)}),
            line(body, PARTS[2]), line(arm, PARTS[3])]


def is_part(node):
    return node.get("data-part") in PARTS


def paint_parts(node):
    """Measure actual ink, including the wheel's hole and the bent body stroke."""
    from shapely.geometry import LineString, Point

    if (not is_part(node) or node.get("transform") or node.get("display") == "none"
            or node.get("visibility") == "hidden"):
        return
    part = node.get("data-part")
    width = _number(node.get("stroke-width"))
    if part != PARTS[0] and (not width or node.get("stroke") in (None, "none")):
        return
    if part in PARTS[:2] and local_name(node.tag) == "circle":
        radius = _number(node.get("r"))
        if not radius:
            return
        x, y = float(node.get("cx", "0")), float(node.get("cy", "0"))
        if not all(map(isfinite, (x, y))):
            return
        center = Point(x, y)
        if part == PARTS[0] and node.get("fill") != "none":
            yield center.buffer(radius)
        elif part == PARTS[1] and radius > width / 2 and node.get("fill") == "none":
            yield center.buffer(radius + width/2).difference(center.buffer(radius - width/2))
    elif part in PARTS[2:] and local_name(node.tag) == "path":
        try:
            paths = _linear_paths(node.get("d", ""))
        except ZoneError:
            return
        count = 5 if part == PARTS[2] else 2
        if len(paths) == 1 and not paths[0][1] and len(paths[0][0]) == count:
            line = LineString(paths[0][0])
            if line.length > 0:
                yield line.buffer(width/2)


def _legacy_icon(node):
    """Recognize the atlas' blocky outline with a small lower-left wheel cutout."""
    if not node.get("data-paint-id") or node.get("fill-rule") != "evenodd" or node.get("fill") == "none":
        return False
    data = node.get("d", "")
    if data.upper().count("M") != 2:
        return False
    try:
        paths = _linear_paths(data)
    except ZoneError:
        return False
    if len(paths) != 2 or not all(closed for _, closed in paths):
        return False
    outline, hole = (pts for pts, closed in paths)
    if len(outline) < 16 or len(hole) < 6:
        return False
    x, y = map(min, zip(*outline))
    right, bottom = map(max, zip(*outline))
    w, h = right - x, bottom - y
    if not h or not .63 < w/h < .70:
        return False
    # The unlabelled raster glyph uses a 6 × 9 grid. Avoid triggering on ordinary paint.
    pixels = [((a-x)*6/w, (b-y)*9/h) for a, b in outline + hole]
    return (all(abs(p-round(p)) < .06 for pair in pixels for p in pair)
            and {(round(i), round(j)) for i, j in pixels[-len(hole):]} ==
            {(3, 7), (3, 6), (2, 6), (2, 5), (1, 5), (1, 6), (1, 7), (2, 7)})


def scan(root, emit):
    """Report legacy paint for review and reject incomplete marked symbols."""
    complete = 0
    for group in _groups(root):
        key = group.get("data-object-id")
        parts = [n for n in group if is_part(n)]
        for node in group:
            if _legacy_icon(node):
                x, y, x1, y1 = element_bounds(node)
                emit("marking.accessible_legacy", [key], (x+x1)/2, (y+y1)/2,
                     "Patikrinkite seną gardelinį vežimėlio ženklą.")
        if not parts and group.get("data-use") not in ("accessible-reservation", "accessible-symbol"):
            continue
        if (sorted(p.get("data-part") for p in parts) == sorted(PARTS)
                and all(any(paint_parts(p)) for p in parts)):
            complete += 1
        else:
            x, y, x1, y1 = element_bounds(group) or (0, 0, 0, 0)
            emit("marking.accessible_incomplete", [key], (x+x1)/2, (y+y1)/2,
                 "Vežimėlio ženklui reikia galvos, rato, kūno ir rankos.", "error")
    return complete
