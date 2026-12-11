"""SVG geometry in document user units, using only the Python standard library.

Bounds describe the geometric paths before clipping, not painted pixels. Strokes,
markers, clipping and filters are reported by ``element_geometry``. In particular,
non-scaling strokes cannot have viewport-independent painted bounds in metres.
Transforms and extrema of supported curves are evaluated, never sampled.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from xml.etree import ElementTree as ET

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
Matrix = tuple[float, float, float, float, float, float]
BBox = list[float]


class GeometryError(ValueError):
    """Malformed or non-finite SVG geometry."""


class UnsupportedGeometryError(GeometryError):
    """Geometry that cannot be bounded faithfully by this implementation."""


_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_TRANSFORM = re.compile(r"([A-Za-z]+)\s*\(([^()]*)\)")
_NON_RENDERING = {
    "defs", "clipPath", "mask", "pattern", "marker", "symbol", "metadata",
    "title", "desc", "linearGradient", "radialGradient", "stop", "filter",
}
_CONTAINERS = {"svg", "g", "a"}
_INHERITED_STYLE = {
    "fill", "fill-opacity", "stroke", "stroke-width", "stroke-opacity",
    "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "visibility",
    "vector-effect", "marker-start", "marker-mid", "marker-end",
}
# Styling must not introduce a second, browser-only source of coordinates.
# Extend this list deliberately; unknown CSS is an error, not silently ignored.
_PAINT_STYLE = {
    "fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity",
    "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray",
    "stroke-dashoffset", "opacity", "paint-order", "vector-effect", "color",
    "color-interpolation", "color-interpolation-filters", "color-rendering",
    "shape-rendering", "stop-color", "stop-opacity", "flood-color", "flood-opacity",
    "lighting-color", "filter", "clip-path", "clip-rule", "mask", "mask-type",
    "marker-start", "marker-mid", "marker-end", "mix-blend-mode", "isolation",
    "display", "visibility",
}
_DYNAMIC_CSS = re.compile(r"\b(?:var|env|attr|expression)\s*\(|@import|javascript\s*:", re.I)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def compose(outer: Matrix, inner: Matrix) -> Matrix:
    """Return outer × inner; points encounter inner first."""
    a, b, c, d, e, f = outer
    u, v, w, x, y, z = inner
    result = (a*u + c*v, b*u + d*v, a*w + c*x, b*w + d*x,
              a*y + c*z + e, b*y + d*z + f)
    if not all(math.isfinite(value) for value in result):
        raise GeometryError("Non-finite transformation matrix")
    return result


def transform_point(matrix: Matrix, point: tuple[float, float]) -> tuple[float, float]:
    a, b, c, d, e, f = matrix
    x, y = point
    result = (a*x + c*y + e, b*x + d*y + f)
    if not all(math.isfinite(value) for value in result):
        raise GeometryError("Non-finite transformed coordinate")
    return result


def _numbers(value: str, *, label: str = "number list") -> list[float]:
    result = []
    position = 0
    for match in _NUMBER.finditer(value):
        if value[position:match.start()].strip(" \t\r\n,"):
            raise GeometryError(f"Invalid {label}: {value!r}")
        result.append(float(match.group()))
        position = match.end()
    if value[position:].strip(" \t\r\n,") or not all(map(math.isfinite, result)):
        raise GeometryError(f"Invalid {label}: {value!r}")
    return result


def parse_transform(value: str | None) -> Matrix:
    """Parse an SVG transform list with the SVG multiplication order."""
    if not value or not value.strip():
        return IDENTITY
    matrix = IDENTITY
    position = 0
    for match in _TRANSFORM.finditer(value):
        if value[position:match.start()].strip(" \t\r\n,"):
            raise GeometryError(f"Invalid transform: {value!r}")
        name, raw = match.groups()
        values = _numbers(raw, label="transform arguments")
        if name == "matrix" and len(values) == 6:
            operation = tuple(values)
        elif name == "translate" and len(values) in (1, 2):
            operation = (1., 0., 0., 1., values[0], values[1] if len(values) == 2 else 0.)
        elif name == "scale" and len(values) in (1, 2):
            operation = (values[0], 0., 0., values[-1], 0., 0.)
        elif name == "rotate" and len(values) in (1, 3):
            angle = math.radians(values[0] % 360)
            cosine, sine = math.cos(angle), math.sin(angle)
            operation = (cosine, sine, -sine, cosine, 0., 0.)
            if len(values) == 3:
                cx, cy = values[1:]
                operation = compose((1., 0., 0., 1., cx, cy),
                                    compose(operation, (1., 0., 0., 1., -cx, -cy)))
        elif name in ("skewX", "skewY") and len(values) == 1:
            if abs(math.cos(math.radians(values[0]))) < 1e-14:
                raise GeometryError("Undefined skew at an odd multiple of 90 degrees")
            tangent = math.tan(math.radians(values[0]))
            operation = ((1., 0., tangent, 1., 0., 0.) if name == "skewX"
                         else (1., tangent, 0., 1., 0., 0.))
        else:
            raise UnsupportedGeometryError(f"Unsupported transform or arguments: {match.group()}")
        matrix = compose(matrix, operation)
        position = match.end()
    if value[position:].strip(" \t\r\n,") or position == 0:
        raise GeometryError(f"Invalid transform: {value!r}")
    return matrix


def bbox_union(boxes: Iterable[BBox | None]) -> BBox | None:
    result = None
    for box in boxes:
        if box is None:
            continue
        if result is None:
            result = list(box)
        else:
            result = [min(result[0], box[0]), min(result[1], box[1]),
                      max(result[2], box[2]), max(result[3], box[3])]
    return result


def bbox_intersects(first: BBox | None, second: BBox | None) -> bool:
    if first is None or second is None:
        return False
    return (first[0] <= second[2] and first[2] >= second[0]
            and first[1] <= second[3] and first[3] >= second[1])


def _point_bounds(points: Iterable[tuple[float, float]]) -> BBox | None:
    result = None
    for x, y in points:
        if not math.isfinite(x) or not math.isfinite(y):
            raise GeometryError("Non-finite geometry coordinate")
        if result is None:
            result = [x, y, x, y]
        else:
            result = [min(result[0], x), min(result[1], y),
                      max(result[2], x), max(result[3], y)]
    return result


def _quadratic_roots(a: float, b: float, c: float) -> list[float]:
    scale = max(abs(a), abs(b), abs(c))
    if scale == 0:
        return []
    a, b, c = a/scale, b/scale, c/scale
    if abs(a) < 1e-15:
        return [] if abs(b) < 1e-15 else [-c/b]
    discriminant = b*b - 4*a*c
    if discriminant < 0:
        return []
    root = math.sqrt(discriminant)
    q = -0.5 * (b + math.copysign(root, b))
    if q == 0:
        return [-b/(2*a)]
    return [q/a, c/q]


def _sample_count(curvature_bound):
    # Linear interpolation error <= max |f''| / (8 n²). This approximation
    # is only for the walking mesh, never used to author or measure a zone.
    n = max(1, math.ceil(math.sqrt(curvature_bound / (8 * .0005))))
    if n > 8192:
        raise GeometryError("Curve exceeds the metric sampling budget")
    return n


def _bezier_bounds(points: list[tuple[float, float]], matrix: Matrix, samples=None) -> BBox:
    transformed = [transform_point(matrix, p) for p in points]
    times = {0., 1.}
    for dimension in (0, 1):
        values = [point[dimension] for point in transformed]
        if len(points) == 3:
            p0, p1, p2 = values
            denominator = p0 - 2*p1 + p2
            roots = [(p0-p1)/denominator] if denominator else []
        else:
            p0, p1, p2, p3 = values
            roots = _quadratic_roots(-p0+3*p1-3*p2+p3,
                                     2*(p0-2*p1+p2), p1-p0)
        times.update(t for t in roots if 0 < t < 1)

    def evaluate(t):
        # De Casteljau evaluation avoids unnecessary cancellation.
        layer = transformed
        while len(layer) > 1:
            layer = [((1-t)*a[0]+t*b[0], (1-t)*a[1]+t*b[1])
                     for a, b in zip(layer, layer[1:])]
        return layer[0]

    if samples is not None:
        degree = len(points)-1
        bound = degree*(degree-1)*max(math.hypot(*(a[i]-2*b[i]+c[i] for i in (0, 1)))
                                      for a, b, c in zip(transformed, transformed[1:], transformed[2:]))
        count = _sample_count(bound)
        samples.extend(evaluate(j/count) for j in range(1, count+1))
    return _point_bounds(evaluate(t) for t in times)


def _arc_bounds(start: tuple[float, float], end: tuple[float, float],
                rx: float, ry: float, rotation: float, large: int, sweep: int,
                matrix: Matrix, samples=None) -> BBox | None:
    """SVG endpoint arc conversion, then analytic affine-ellipse extrema."""
    if start == end:
        return None  # SVG omits an arc whose endpoints coincide.
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        if samples is not None:
            samples.append(transform_point(matrix, end))
        return _point_bounds(transform_point(matrix, p) for p in (start, end))
    phi = math.radians(rotation % 360)
    cosine, sine = math.cos(phi), math.sin(phi)
    dx, dy = (start[0]-end[0])/2, (start[1]-end[1])/2
    xp, yp = cosine*dx + sine*dy, -sine*dx + cosine*dy
    ratio = (xp/rx)**2 + (yp/ry)**2
    if ratio > 1:
        factor = math.sqrt(ratio)
        rx, ry = rx*factor, ry*factor
    normalized_x, normalized_y = xp/rx, yp/ry
    denominator = normalized_x**2 + normalized_y**2
    factor = math.sqrt(max(0., (1-denominator)/denominator))
    if large == sweep:
        factor = -factor
    cxp, cyp = factor*rx*normalized_y, -factor*ry*normalized_x
    center = (cosine*cxp-sine*cyp+(start[0]+end[0])/2,
              sine*cxp+cosine*cyp+(start[1]+end[1])/2)
    ux, uy = (xp-cxp)/rx, (yp-cyp)/ry
    vx, vy = (-xp-cxp)/rx, (-yp-cyp)/ry
    theta = math.atan2(uy, ux)
    delta = math.atan2(ux*vy-uy*vx, ux*vx+uy*vy)
    if sweep and delta < 0:
        delta += math.tau
    elif not sweep and delta > 0:
        delta -= math.tau
    a, b, c, d, _, _ = matrix
    first = (a*rx*cosine+c*rx*sine, b*rx*cosine+d*rx*sine)
    second = (-a*ry*sine+c*ry*cosine, -b*ry*sine+d*ry*cosine)
    transformed_center = transform_point(matrix, center)
    if samples is not None:
        count = _sample_count(delta**2 * math.hypot(*first, *second))
        for j in range(1, count):
            angle = theta+delta*j/count
            samples.append(tuple(transformed_center[i]+first[i]*math.cos(angle)+second[i]*math.sin(angle)
                                 for i in (0, 1)))
        samples.append(transform_point(matrix, end))
    points = [transform_point(matrix, start), transform_point(matrix, end)]
    for dimension in (0, 1):
        angle = math.atan2(second[dimension], first[dimension])
        for candidate in (angle, angle+math.pi):
            distance = ((candidate-theta) % math.tau if delta >= 0
                        else (theta-candidate) % math.tau)
            if distance <= abs(delta) + 1e-12:
                points.append((transformed_center[0] + first[0]*math.cos(candidate)
                               + second[0]*math.sin(candidate),
                               transformed_center[1] + first[1]*math.cos(candidate)
                               + second[1]*math.sin(candidate)))
    return _point_bounds(points)


class _PathReader:
    def __init__(self, value: str):
        self.value = value
        self.position = 0

    def peek(self) -> str:
        while self.position < len(self.value) and self.value[self.position] in " \t\r\n,":
            self.position += 1
        return self.value[self.position:self.position+1]

    def number(self) -> float:
        self.peek()
        match = _NUMBER.match(self.value, self.position)
        if not match:
            raise GeometryError(f"Expected path number at character {self.position}")
        self.position = match.end()
        value = float(match.group())
        if not math.isfinite(value):
            raise GeometryError("Non-finite path coordinate")
        return value

    def flag(self) -> int:
        char = self.peek()
        if char not in ("0", "1"):
            raise GeometryError(f"Arc flag must be 0 or 1 at character {self.position}")
        self.position += 1
        return int(char)


def path_bounds(value: str, matrix: Matrix = IDENTITY, *, closed_rings=None) -> BBox | None:
    """Analytic bounds, optionally also collecting closed metric outlines."""
    reader = _PathReader(value)
    command = None
    previous = None
    current = (0., 0.)
    start = None
    cubic_control = quadratic_control = None
    boxes = []
    samples = None
    while reader.peek():
        if reader.peek().isalpha():
            command = reader.peek()
            reader.position += 1
        elif command is None:
            raise GeometryError(f"Path command required at character {reader.position}")
        upper = command.upper()
        relative = command.islower()
        if upper not in "MLHVCSQTAZ":
            raise UnsupportedGeometryError(f"Unsupported SVG path command: {command}")
        if start is None and upper != "M":
            raise GeometryError("SVG path must start with moveto")
        origin = current

        def point():
            x, y = reader.number(), reader.number()
            return (x+origin[0], y+origin[1]) if relative else (x, y)

        if upper == "M":
            current = point()
            start = current
            if closed_rings is not None:
                samples = [transform_point(matrix, start)]
            command = "l" if relative else "L"
        elif upper == "Z":
            if samples is not None:
                closed_rings.append(samples)
                samples = [transform_point(matrix, start)]
            boxes.append(_point_bounds(transform_point(matrix, p) for p in (current, start)))
            current = start
            command = None
        elif upper in ("L", "H", "V"):
            if upper == "L":
                end = point()
            elif upper == "H":
                x = reader.number()
                end = (x+origin[0] if relative else x, origin[1])
            else:
                y = reader.number()
                end = (origin[0], y+origin[1] if relative else y)
            boxes.append(_point_bounds(transform_point(matrix, p) for p in (current, end)))
            if samples is not None:
                samples.append(transform_point(matrix, end))
            current = end
        elif upper in ("Q", "T"):
            control = (point() if upper == "Q" else
                       (2*current[0]-quadratic_control[0], 2*current[1]-quadratic_control[1])
                       if previous in ("Q", "T") else current)
            end = point()
            boxes.append(_bezier_bounds([current, control, end], matrix, samples))
            quadratic_control, current = control, end
        elif upper in ("C", "S"):
            first = (point() if upper == "C" else
                     (2*current[0]-cubic_control[0], 2*current[1]-cubic_control[1])
                     if previous in ("C", "S") else current)
            second, end = point(), point()
            boxes.append(_bezier_bounds([current, first, second, end], matrix, samples))
            cubic_control, current = second, end
        else:  # A / a
            rx, ry, rotation = reader.number(), reader.number(), reader.number()
            large, sweep = reader.flag(), reader.flag()
            end = point()
            boxes.append(_arc_bounds(current, end, rx, ry, rotation, large, sweep, matrix, samples))
            current = end
        if upper not in ("C", "S"):
            cubic_control = None
        if upper not in ("Q", "T"):
            quadratic_control = None
        previous = upper
    return bbox_union(boxes)


def _length(element: ET.Element, attribute: str, default: float = 0.) -> float:
    value = element.get(attribute)
    if value is None:
        return default
    value = value.strip()
    if value.endswith("px"):
        value = value[:-2]
    match = _NUMBER.fullmatch(value)
    if not match:
        raise UnsupportedGeometryError(f"Unsupported SVG length {attribute}={value!r}")
    result = float(value)
    if not math.isfinite(result):
        raise GeometryError(f"Non-finite SVG length: {attribute}")
    return result


def _shape_bounds(element: ET.Element, matrix: Matrix) -> BBox | None:
    tag = local_name(element.tag)
    if tag == "path":
        return path_bounds(element.get("d", ""), matrix)
    if tag in ("polygon", "polyline"):
        values = _numbers(element.get("points", ""), label="polygon/polyline points")
        if len(values) % 2:
            raise GeometryError("Polygon/polyline has an unpaired coordinate")
        return _point_bounds(transform_point(matrix, p) for p in zip(values[::2], values[1::2]))
    if tag == "line":
        return _point_bounds(transform_point(matrix, (_length(element, x), _length(element, y)))
                             for x, y in (("x1", "y1"), ("x2", "y2")))
    if tag in ("circle", "ellipse"):
        cx, cy = _length(element, "cx"), _length(element, "cy")
        rx = _length(element, "r" if tag == "circle" else "rx")
        ry = rx if tag == "circle" else _length(element, "ry")
        if rx < 0 or ry < 0:
            raise GeometryError("Negative ellipse/circle radius")
        if rx == 0 or ry == 0:
            return None
        x, y = transform_point(matrix, (cx, cy))
        a, b, c, d, _, _ = matrix
        ex, ey = math.hypot(a*rx, c*ry), math.hypot(b*rx, d*ry)
        return _point_bounds(((x-ex, y-ey), (x+ex, y+ey)))
    if tag == "rect":
        x, y = _length(element, "x"), _length(element, "y")
        width, height = _length(element, "width"), _length(element, "height")
        if width < 0 or height < 0:
            raise GeometryError("Negative rectangle dimension")
        if width == 0 or height == 0:
            return None
        rx = _length(element, "rx", _length(element, "ry"))
        ry = _length(element, "ry", rx)
        if rx < 0 or ry < 0:
            raise GeometryError("Negative rounded rectangle radius")
        rx, ry = min(rx, width/2), min(ry, height/2)
        if not rx or not ry:
            return _point_bounds(transform_point(matrix, p) for p in
                                 ((x,y), (x+width,y), (x+width,y+height), (x,y+height)))
        points = [(x+rx,y), (x+width-rx,y), (x+width,y+ry), (x+width,y+height-ry),
                  (x+width-rx,y+height), (x+rx,y+height), (x,y+height-ry), (x,y+ry)]
        boxes = [_point_bounds(transform_point(matrix, p) for p in points)]
        for i in (1, 3, 5, 7):
            boxes.append(_arc_bounds(points[i], points[(i+1) % 8], rx, ry, 0, 0, 1, matrix))
        return bbox_union(boxes)
    raise UnsupportedGeometryError(f"Unsupported visible SVG element: <{tag}>")


def element_style(element: ET.Element, inherited: dict | None = None) -> dict:
    """Resolve the supported presentation attributes and inline style."""
    style = {key: value for key, value in (inherited or {}).items() if key in _INHERITED_STYLE}
    style.update({local_name(key): value for key, value in element.attrib.items()})

    def paint_value(name: str, value: str) -> str:
        if "\\" in value or "/*" in value or "*/" in value or _DYNAMIC_CSS.search(value):
            raise UnsupportedGeometryError(f"Escaped, dynamic or indirect CSS is unsupported: {name}")
        if name in {"display", "visibility"}:
            value = value.lower()
            default = "inline" if name == "display" else "visible"
            if value == "inherit" or value == "unset" and name in _INHERITED_STYLE:
                value = (inherited or {}).get(name, default)
            elif value in {"initial", "unset"}:
                value = default
            allowed = {"none", "inline"} if name == "display" else {"visible", "hidden", "collapse"}
            if value not in allowed:
                raise UnsupportedGeometryError(f"Unsupported layout/visibility value: {name}={value!r}")
        return value

    for name in set(style) & _PAINT_STYLE:
        style[name] = paint_value(name, style[name])
    for declaration in element.get("style", "").split(";"):
        if not declaration.strip():
            continue
        if ":" not in declaration:
            raise GeometryError(f"Invalid inline style: {declaration!r}")
        name, value = declaration.split(":", 1)
        name, value = name.strip().lower(), value.strip()
        if name not in _PAINT_STYLE:
            raise UnsupportedGeometryError(f"Only paint CSS is supported; unsupported property: {name}")
        value = re.sub(r"\s*!important\s*$", "", value, flags=re.I).strip()
        style[name] = paint_value(name, value)
    return style


def element_geometry(element: ET.Element, matrix: Matrix = IDENTITY, *,
                     inherited_style: dict | None = None,
                     ancestor_warnings: Iterable[str] = ()) -> dict:
    """Return geometric bounds and explicit qualifications about painted bounds.

    ``matrix`` is the transform of the element's ancestors. The element's own
    transform is applied internally. ``conservative`` signals that geometric
    bounds do not equal the visible painted extent; read ``warnings`` to see why.
    Clipping can shrink this box; a stroke or filter can extend paint beyond it.
    """
    warnings = set(ancestor_warnings)

    def visit(node: ET.Element, parent_matrix: Matrix, inherited: dict | None,
              is_root: bool = False) -> BBox | None:
        tag = local_name(node.tag)
        if tag in _NON_RENDERING:
            return None
        if tag == "style":
            raise UnsupportedGeometryError("Embedded CSS stylesheets are unsupported")
        style = element_style(node, inherited)
        if style.get("display") == "none" or style.get("opacity") in ("0", "0.0"):
            return None
        effective = compose(parent_matrix, parse_transform(node.get("transform")))
        if tag == "svg" and not is_root and any(node.get(key) for key in ("x", "y", "viewBox")):
            raise UnsupportedGeometryError("Nested SVG viewports require explicit viewport handling")
        for effect in ("clip-path", "mask", "filter"):
            if style.get(effect, "none") != "none":
                warnings.add(f"{effect}: geometric bounds are before this visual effect")
        if tag in _CONTAINERS:
            return bbox_union(visit(child, effective, style) for child in node)
        if style.get("visibility", "visible") in ("hidden", "collapse"):
            return None
        if style.get("stroke", "none") != "none" and style.get("stroke-width", "1") not in ("0", "0px"):
            warnings.add("stroke: bbox excludes painted stroke width, joins and caps")
            if style.get("vector-effect") == "non-scaling-stroke":
                warnings.add("non-scaling-stroke: painted bounds require the current viewport")
        if any(style.get(key, "none") != "none" for key in ("marker-start", "marker-mid", "marker-end")):
            warnings.add("markers: bbox excludes marker paint")
        return _shape_bounds(node, effective)

    try:
        bounds = visit(element, matrix, inherited_style, is_root=True)
    except (OverflowError, ZeroDivisionError) as error:
        raise GeometryError("Geometry exceeds finite numeric range") from error
    return {"bbox": bounds, "conservative": bool(warnings),
            "warnings": sorted(warnings), "basis": "geometry-before-clipping-and-stroke"}


def element_bounds(element: ET.Element, matrix: Matrix = IDENTITY) -> BBox | None:
    return element_geometry(element, matrix)["bbox"]
