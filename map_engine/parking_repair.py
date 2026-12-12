"""Reconstruct internal parking stripes only where the row declares its own grid."""

from __future__ import annotations

from copy import deepcopy
from math import hypot, isfinite
from xml.etree import ElementTree as ET

from shapely import Polygon, STRtree, box, equals_exact
from shapely.errors import GEOSException

from . import drawing as draw
from . import parking_quality as qa
from .geometry import (
    IDENTITY,
    compose,
    element_bounds,
    element_style,
    local_name,
    parse_transform,
)
from .surface_quality import _shape
from .zones import _linear_paths

_TOL = 1e-6  # SVG rounding in metres. Not an allowance for moving bay boundaries.
_DRIFT = 0.25  # Beyond this, the old mark may belong to a different layout.


def _require(ok, reason="Neatitinka patvirtintas stovėjimo eilės profilis."):
    if not ok:
        raise ValueError(reason)


def _quad(node):
    # A display scanner may safely ignore tiny extra paths, a rewrite may not.
    d = node.get("d") if "d" in node.attrib else "M" + node.get("points", "") + "Z"
    parts = _linear_paths(d)
    _require(len(parts) == 1 and parts[0][1] and len(parts[0][0]) == 4)
    poly = Polygon(parts[0][0])
    _require(poly.is_valid and poly.area > 0.001)
    return poly


def _expected(group, generated):
    """Validate the surface and cell anchors independently of existing paint."""
    if generated:
        count = int(group.get("data-proposal-count"))
        width, depth, angle, line = (
            float(group.get("data-proposal-" + k))
            for k in ("bay-width", "bay-depth", "angle", "line-width")
        )
    else:
        count = int(group.get("data-bay-count"))
        width, depth, angle = (
            float(group.get(k)) for k in ("data-bay-width-m", "data-bay-depth-m", "data-axis-deg")
        )
        line = draw.PAINT_WIDTH
    _require(
        1 <= count <= 250
        and isfinite(angle)
        and 1.8 <= width <= 7
        and 1.8 <= depth <= 7
        and 0.035 <= line <= 0.28
        and len(group)
    )
    surface = _quad(group[0])
    # Base paint survives unchanged in the copied row. Its visible opacity
    # does not define the grid. A hidden or unresolved base is ambiguous.
    _require(0 < float(group[0].get("fill-opacity", "1")) <= 1)
    surface_keys = group[0].attrib.keys() - {"fill-opacity"}
    frame = draw._frame(list(surface.centroid.coords[0]), angle)
    half, span = count * width / 2, depth / 2
    rectangle = (-half, -span, half, span) if generated else (-span, -half, span, half)
    _require(
        equals_exact(surface, Polygon(draw._rect(frame, *rectangle)), tolerance=_TOL),
        "Dangos ribos nesutampa su įrašytais matmenimis.",
    )
    if generated:
        _require(
            group[0].get("fill") == "url(#court-bond)"
            and group[0].get("stroke") == "none"
            and surface_keys == {"points", "fill", "stroke"}
        )
        return list(draw._parking_strips(frame, count, width, depth, line))

    # Indexed rows use the perpendicular convention. Only explicitly ordinary
    # bays sharing the full edge qualify. No end stripes or back line here.
    _require(
        group[0].get("data-part") == "parking-surface"
        and group[0].get("fill") == "url(#court-bond)"
        and surface_keys == {"d", "fill", "data-part"}
        and group.get("data-rear-line") == "none"
        and len(group) > count
    )
    for i, cell in enumerate(group[1 : count + 1]):
        lo = -half + i * width
        _require(
            cell.get("data-part") == "bay-surface"
            and cell.get("fill") == group[0].get("fill")
            and cell.get("data-use") == "ordinary"
            and cell.get("data-bay-index") == str(i + 1)
            and cell.attrib.keys()
            <= {"d", "fill", "data-part", "data-use", "data-bay-index", "data-concept-number"}
            and equals_exact(
                _quad(cell), Polygon(draw._rect(frame, -span, lo, span, lo + width)), tolerance=_TOL
            ),
            "Vietos ribos ar paskirtis neleidžia atkurti linijos.",
        )
    return [
        draw._rect(frame, -span, -half + i * width - line / 2, span, -half + i * width + line / 2)
        for i in range(1, count)
    ]


def _proposal(group, generated):
    allowed = {"data-object-id", "data-kind", "data-source-status", "data-source", "data-name"}
    if generated:
        allowed.update(
            "data-proposal-" + key
            for key in ("profile", "line-width", "angle", "count", "bay-width", "bay-depth")
        )
    else:
        allowed.update(
            {
                "data-axis-deg",
                "data-bay-count",
                "data-bay-width-m",
                "data-bay-depth-m",
                "data-rear-line",
                "data-row-v-start-m",
                "data-row-v-end-m",
                "data-wheel-stops",
            }
        )
    _require(
        group.tag in ("g", "{http://www.w3.org/2000/svg}g")
        and not (group.text or "").strip()
        and group.get("data-source-status") == "proposal"
        and group.get("data-kind") == "parking"
        and group.attrib.keys() <= allowed
    )
    name = "polygon" if generated else "path"
    _require(
        all(
            not len(n)
            and n.tag == group.tag[:-1] + name
            and not (n.text or "").strip()
            and not (n.tail or "").strip()
            and not (
                {
                    "style",
                    "class",
                    "transform",
                    "clip-path",
                    "mask",
                    "display",
                    "visibility",
                    "opacity",
                }
                & n.attrib.keys()
            )
            for n in group
        )
    )
    points = _expected(group, generated)
    targets = [Polygon(p) for p in points]
    stations = STRtree([p.centroid for p in targets]) if generated else None
    start = 1 if generated else len(points) + 2
    existing = []
    rear = False
    for child in group[start:]:
        if not generated and child.get("data-part") in ("rear-curb", "rear-curb-finish"):
            rear = True
            _require(child.attrib.keys() == {"d", "fill", "data-part"})
            _require(child.get("fill") in {"#74736c", draw.KERB})
            continue
        _require(not rear)
        _require(child.get("fill") == draw.PAINT and child.get("stroke", "none") == "none")
        observed = _quad(child)
        if generated:
            _require(child.attrib.keys() == {"points", "fill", "stroke"})
            i = int(stations.nearest(observed.centroid))
        else:
            _require(
                child.get("data-part") == "separator"
                and child.attrib.keys() == {"d", "fill", "data-part", "data-boundary"}
            )
            i = int(child.get("data-boundary")) - 1
        _require(
            0 <= i < len(targets) and (not existing or i > existing[-1][0]),
            "Dubliuota ar neatpažinta skiriamoji linija.",
        )
        expected = targets[i]
        same = equals_exact(observed, expected, tolerance=_TOL)
        _require(
            same
            or (
                equals_exact(observed, expected, tolerance=_DRIFT)
                and abs(observed.area / expected.area - 1) < 0.15
            ),
            "Linija per toli nuo numatytos ribos arba pakeistas jos plotis.",
        )
        existing.append((i, same))
    intact = {i for i, same in existing if same}
    if generated:
        _require(
            {0, len(points) - 2, len(points) - 1} <= intact,
            "Kraštinė ar galinė linija nepatvirtinta. Angos automatiškai neuždaromos.",
        )
    elif points:
        _require(intact, "Nėra nepakitusios skiriamosios linijos pločiui patvirtinti.")
    _require(all(n.get("fill") == draw.PAINT for n in group[start : start + len(existing)]))
    if len(intact) == len(points):
        return None

    fixed = deepcopy(group)
    fixed.tail = None
    old = {i: child for (i, _), child in zip(existing, fixed[start:])}
    marks = []
    for i, corners in enumerate(points):
        if i in intact:
            mark = old[i]
        elif generated:
            mark = draw._polygon(ET.Element("g"), corners, draw.PAINT, stroke="none")
        else:
            d = "M" + " L".join(f"{x:.9f} {y:.9f}" for x, y in corners) + " Z"
            mark = ET.Element(
                "path",
                {"d": d, "fill": draw.PAINT, "data-part": "separator", "data-boundary": str(i + 1)},
            )
        marks.append(mark)
    fixed[start : start + len(existing)] = marks
    # Keep the fragment valid under prefixed and default SVG roots alike.
    if group.tag.startswith("{http://www.w3.org/2000/svg}"):
        fixed.set("xmlns", "http://www.w3.org/2000/svg")
    for node in fixed.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    return fixed, [p for i, p in enumerate(targets) if i not in intact]


def _protected(node, protected):
    key = node.get("id")
    return node.get("data-object-id") in protected or bool(
        key and (key in protected or "svg:" + key in protected)
    )


def _foreign_paint(root, row, targets, protected):
    """Include nested, transformed and non-path paint skipped by the QA scanner."""
    paint = {draw.PAINT, "rgb(250,244,223)"}

    def visit(node, parent, inherited, reserved):
        tag = local_name(node.tag)
        if node is row or tag in {"defs", "mask", "symbol", "clipPath", "pattern", "metadata"}:
            return False
        style = element_style(node, inherited)
        matrix = compose(parent, parse_transform(node.get("transform")))
        reserved = (
            reserved
            or _protected(node, protected)
            or node.get("data-use") in {"accessible-reservation", "transfer"}
            or node.get("data-part") in {"separator", "parking-surface", "bay-surface"}
        )
        if tag in {"svg", "g", "a"}:
            return any(visit(child, matrix, style, reserved) for child in node)
        if not reserved and not any(
            style.get(k, "").lower().replace(" ", "") in paint for k in ("fill", "stroke")
        ):
            return False
        bounds = element_bounds(node, parent)
        if bounds is None:
            return False
        # Geometric bounds exclude stroke. Expand by the transformed half-width
        # and keep uncertain intersections for review rather than overpainting.
        pad = 0.0
        if style.get("stroke", "none") != "none":
            width = float(style.get("stroke-width", "1").removesuffix("px"))
            _require(isfinite(width) and width >= 0)
            a, b, c, d, _, _ = matrix
            pad = width / 2 * max(hypot(a, c), hypot(b, d))
        x, y, xx, yy = bounds
        extent = box(x - pad, y - pad, xx + pad, yy + pad)
        if not any(extent.intersects(t) for t in targets):
            return False
        # A long protected pavement may surround a row, or meet it at an
        # angled edge. Test actual filled areas before refusing these repairs.
        shape = _shape(node, matrix) if not pad else None
        return shape is None or any(shape.intersection(t).area > _TOL for t in targets)

    return visit(root, IDENTITY, None, False)


def propose(data: bytes, protected=()):
    """Scan all ordinary parking. Return proposals, never mutate the original."""
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.fromstring(data, parser=parser)
    parents = {child: parent for parent in root.iter() for child in parent}
    # QA expects only element nodes. Mark annotated owners ineligible before
    # removing comments from this temporary tree.
    annotated = set()
    for child, parent in parents.items():
        if not isinstance(child.tag, str):
            parent.remove(child)
            while parent is not None and not parent.get("data-object-id"):
                parent = parents.get(parent)
            annotated.add(parent)
    protected = set(protected)
    review, operations = [], []
    findings = []

    def report(code, ids, x, y, message, **kwargs):
        findings.append((code, ids, message))

    metrics = qa.scan(root, report)
    for group in qa._groups(root):
        key = group.get("data-object-id")
        generated = group.get("data-proposal-profile") == "parking-row-v1"
        if not generated and not any(n.get("data-part") == "bay-surface" for n in group):
            continue
        try:
            result = _proposal(group, generated)
            if result is None:
                continue
            fixed, targets = result
            _require(group not in annotated, "Eilėje yra rankinių pastabų.")
            _require(not _protected(group, protected), "Saugoma stovėjimo eilė.")
            parent = parents.get(group)
            while parent is not None:
                _require(
                    not _protected(parent, protected)
                    and not parent.get("data-object-id")
                    and not parent.get("data-use")
                    and (parent is root or local_name(parent.tag) == "g")
                    and not parent.get("mask")
                    and not parent.get("style")
                    and not parent.get("class"),
                    "Saugoma arba nestandartinė stovėjimo eilės grupė.",
                )
                parent = parents.get(parent)
            _require(
                not _foreign_paint(root, group, targets, protected)
                and not any(
                    key in ids and (len(ids) > 1 or code == "parking.end_strip")
                    for code, ids, _ in findings
                ),
                "Reikia patikrinti gretimus objektus.",
            )
        except (ValueError, TypeError, OverflowError, GEOSException) as exc:
            reason = (
                str(exc)
                if type(exc) is ValueError and str(exc).endswith(".")
                else "Nepakanka patikimų eilės duomenų."
            )
            review.append({"id": key, "reason": reason})
        else:
            operations.append(
                {
                    "op": "replace_object",
                    "object_id": key,
                    "xml": ET.tostring(fixed, encoding="unicode"),
                }
            )
    handled = {op["object_id"] for op in operations} | {r["id"] for r in review}
    for code, ids, message in findings:
        if not handled.intersection(ids):
            review.append({"id": ids[0], "reason": f"{code} · {message}"})
    return {"operations": operations, "review": review, "checked": metrics["row_surfaces"]}
