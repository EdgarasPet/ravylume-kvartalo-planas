"""One metric alignment for a cycleway, adjacent walk, open kerbs and paint.

Only versioned, explicitly generated proposals may have their derived paths
rebuilt. The source of truth is the driving profile in the SVG. Site fitting,
intersections and protected entrances remain subject to normal draft checks.
"""

from __future__ import annotations

import hashlib
import json
import math
from xml.etree import ElementTree as ET

from shapely import LineString, Polygon
from shapely.errors import GEOSException

from . import drawing as draw
from .drawing import DrawingError
from .west_approach import _area, _dashes, _fillet, _path
from .zones import _linear_paths

PROFILE = "cycle-corridor-v1"
DEFAULTS = {"cycle_width": 2.5, "walk_width": 2.0, "walk_side": "right", "radius": 6.0}
FIELDS = {
    "type",
    "id",
    "name",
    "source",
    "title",
    "reason",
    "units",
    "kind",
    "status",
    "placement",
    "points",
    *DEFAULTS,
}


def _axis(points, radius, side, half, walk):
    """Use K62 arcs, refusing short legs instead of decreasing requested radii."""
    original = LineString(points)
    if not original.is_simple or original.is_closed or original.length > 2000:
        raise DrawingError("Use an open, simple alignment of up to 2000 metres")
    points = list(original.simplify(0).coords)
    coords = [points[0]]
    used = 0.0
    for a, b, c in zip(points, points[1:], points[2:]):
        first, second = math.dist(a, b), math.dist(b, c)
        u = (complex(*b) - complex(*a)) / first
        v = (complex(*c) - complex(*b)) / second
        delta = v / u
        angle = math.atan2(delta.imag, delta.real)
        if abs(angle) < 1e-6:
            raise DrawingError("Remove redundant straight waypoints")
        cut = radius * math.tan(abs(angle) / 2)
        inside = half + (walk if angle * side > 0 else 0)
        if radius <= inside + 0.075:
            raise DrawingError("Inside kerb would fold back on itself")
        if first - used - cut < 0.01 or second - cut < 0.01:
            raise DrawingError("Requested radius does not fit between bends")
        # Give the arc helper room for its symmetric setbacks. Only the arc
        # itself survives. Above, lengths were checked on the actual alignment.
        start, end = complex(*b) - 3 * cut * u, complex(*b) + 3 * cut * v
        arc = _fillet([(start.real, start.imag), b, (end.real, end.imag)], radius)
        coords.extend(list(arc.coords)[1:-1])
        used = cut
    axis = LineString([*coords, points[-1]])
    if not axis.is_simple or axis.length < 1.6:
        raise DrawingError("Alignment intersects itself or cannot fit a full dash")
    return axis


def _edge(axis, distance):
    # Positive in GEOS is the visual right in the SVG y-down coordinate system.
    line = axis.offset_curve(distance, join_style="mitre")
    if line.geom_type != "LineString" or line.is_empty or not line.is_simple:
        raise DrawingError("Offset is fragmented")
    edge = list(line.coords)
    if math.dist(edge[0], axis.coords[0]) > math.dist(edge[-1], axis.coords[0]):
        edge.reverse()
    if len(edge) != len(axis.coords) or any(
        abs(math.dist(a, b) - abs(distance)) > 0.002 for a, b in zip(axis.coords, edge)
    ):
        raise DrawingError("Offset was clipped or changed width")
    return [(round(x, 5), round(y, 5)) for x, y in edge]


def _ribbon(a, b):
    band = Polygon([*a, *reversed(b)])
    if not band.is_valid or band.area <= 0:
        raise DrawingError("Corridor folds or intersects itself")
    return band


def _generated(spec, bike_fill, walk_fill):
    points = draw._points(spec.get("points"), "points")
    radius, cycle, walk = (
        draw._number(spec[k], k, positive=True)
        for k in ("radius", "cycle_width", "walk_width")
    )
    if not (0.5 <= cycle <= 12 and 0.5 <= walk <= 12):
        raise DrawingError("Widths must be within the 0.5–12 m path profile")
    if spec["walk_side"] not in ("right", "left"):
        raise DrawingError("walk_side must be right or left")
    side = 1 if spec["walk_side"] == "right" else -1
    half = cycle / 2
    axis = _axis(points, radius, side, half, walk)
    outer, shared, far = [_edge(axis, side * d) for d in (-half, half, half + walk)]
    bike, paving = _ribbon(outer, shared), _ribbon(shared, far)
    _ribbon(
        _edge(axis, -side * (half + 0.075)), _edge(axis, side * (half + walk + 0.075))
    )
    # Cap vertices are rounded to five decimal places, so a diagonal axis
    # endpoint may lie a few micrometres beyond its rounded cut.
    if not bike.buffer(0.00001).covers(axis) or not bike.touches(paving):
        raise DrawingError("Cycleway and footpath conflict")
    key = draw._text(spec.get("id"), "id")
    if not draw.OBJECT_ID.fullmatch(key):
        raise DrawingError("Invalid corridor id")
    drivers = {k: spec[k] for k in ("points", *DEFAULTS)}
    group = ET.Element(
        "g",
        {
            "data-object-id": key,
            "data-kind": "cycleway",
            "data-name": draw._text(spec.get("name"), "name"),
            "data-source": draw._text(spec.get("source"), "source"),
            "data-source-status": "proposal",
            "data-proposal-profile": PROFILE,
            "data-corridor": json.dumps(drivers, separators=(",", ":"), sort_keys=True),
        },
    )
    for name, geom, fill in (("cycle", bike, bike_fill), ("walk", paving, walk_fill)):
        _area(group, geom, fill, **{"data-part": name})
    for name, edge in (("outer", outer), ("shared", shared), ("far", far)):
        base = {
            "fill": "none",
            "d": _path(edge),
            "stroke-linecap": "butt",
            "stroke-linejoin": "round",
        }
        ET.SubElement(
            group,
            "path",
            {
                **base,
                "data-part": name + "-base",
                "stroke": "#74736c",
                "stroke-width": "0.15",
            },
        )
        ET.SubElement(
            group,
            "path",
            {
                **base,
                "data-part": name + "-kerb",
                "stroke": draw.KERB,
                "stroke-width": "0.134",
                "stroke-dasharray": ".982 .018",
            },
        )
    start = len(group)
    _dashes(group, axis, 0.8, 4.0, 0.1)
    for i, mark in enumerate(group[start:]):
        mark.set("data-part", f"dash-{i}")
        mark.set("data-paint-id", f"{key}-dash-{i}")
    # Rebuild only if the driving data, material bindings and algorithm
    # reproduce the exact original generated object. No separate cache.
    group.set("data-corridor-signature", hashlib.sha256(ET.tostring(group)).hexdigest())
    return group


def make_request(repo, spec):
    """Return one add_object request. Use placement='extension' for new
    coverage outside the clipped district, below the original map. A route
    spanning both layers needs a reviewed split at their common boundary.
    """
    if (
        not isinstance(spec, dict)
        or spec.get("type") != "cycle-corridor"
        or set(spec) - FIELDS
    ):
        raise DrawingError("Unsupported cycle-corridor spec")
    if (
        spec.get("units", "meters") != "meters"
        or spec.get("status", "proposal") != "proposal"
        or spec.get("kind", "cycleway") != "cycleway"
        or spec.get("placement", "district") not in ("district", "extension")
    ):
        raise DrawingError("Use a metric cycleway proposal")
    registry, svg = draw._read_sources(repo)
    key = draw._text(spec.get("id"), "id")
    if any(key in (node.get("id"), node.get("data-object-id")) for node in svg.iter()):
        raise DrawingError("Duplicate object id")
    group = _generated(
        {**DEFAULTS, **spec},
        draw._material(registry, svg, "cycle-pavement"),
        draw._material(registry, svg, "walkway-pavers"),
    )
    operation = {
        "op": "add_object",
        "object_id": key,
        "xml": ET.tostring(group, encoding="unicode"),
    }
    if spec.get("placement") == "extension":
        operation["before"] = "svg:map-drawing"
    return {
        "title": draw._text(
            spec.get("title", "Pridėti taką · " + group.get("data-name")), "title"
        ),
        "reason": draw._text(
            spec.get(
                "reason",
                "Takas ir šaligatvis pagal bendrą ašį. Būtina patikrinti jungtis.",
            ),
            "reason",
        ),
        "operations": [operation],
    }


def _small_drift(original, generated):
    """Keep structural cuts (e.g. driveway openings) and deliberate reroutes."""
    old = _linear_paths(original or "")
    new = _linear_paths(generated)
    if len(old) != 1 or len(new) != 1:
        return False
    (before, closed), (after, expected_closed) = old[0], new[0]
    return (
        closed == expected_closed
        and len(before) == len(after)
        and all(math.dist(a, b) <= 0.075 for a, b in zip(before, after))
    )


def _restore(group, key):
    if group.tag not in ("g", "{http://www.w3.org/2000/svg}g"):
        raise DrawingError("Not a corridor group")
    drivers = json.loads(group.get("data-corridor", ""))
    if (
        not isinstance(drivers, dict)
        or set(drivers) != {"points", *DEFAULTS}
        or len(group) < 8
    ):
        raise DrawingError("Incomplete driving profile")
    spec = dict(
        drivers, id=key, name=group.get("data-name"), source=group.get("data-source")
    )
    expected = _generated(spec, group[0].get("fill"), group[1].get("fill"))
    if expected.attrib != group.attrib or (group.text or "").strip():
        raise DrawingError("Changed metadata, geometry recipe or material")
    # Keep every child in order. Only an independently numbered generated
    # dash may be missing. Never erase additional SVG details or user styles.
    j = 0
    changed = False
    for template in expected:
        name = template.get("data-part")
        if j == len(group) or group[j].get("data-part") != name:
            if not name.startswith("dash-"):
                raise DrawingError("Missing or reordered structural part")
            changed = True
            continue
        node = group[j]
        j += 1
        if (
            node.tag != group.tag[:-1] + "path"
            or len(node)
            or (node.text or "").strip()
            or (node.tail or "").strip()
            or {**node.attrib, "d": template.get("d")} != template.attrib
        ):
            raise DrawingError("Non-geometric user edits")
        if node.get("d") != template.get("d"):
            if not _small_drift(node.get("d"), template.get("d")):
                raise DrawingError("Changed path topology or displacement above 75 mm")
            changed = True
    if j != len(group):
        raise DrawingError("Added or reordered artwork")
    if changed:
        return {
            "op": "replace_object",
            "object_id": key,
            "xml": ET.tostring(expected, encoding="unicode"),
        }


def propose(data: bytes, protected=()):
    """Only derived drift in versioned, untransformed proposals is eligible."""
    result = {"operations": [], "review": [], "checked": 0}
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.fromstring(data, parser=parser)
    parents = {child: parent for parent in root.iter() for child in parent}
    for group in root.iter():
        if group.get("data-proposal-profile") != PROFILE:
            continue
        key = group.get("data-object-id")
        result["checked"] += 1
        try:
            parent = group
            while parent is not None:
                if parent.get("id") and "svg:" + parent.get("id") in protected:
                    raise DrawingError("Protected layer")
                if parent.get("transform") or (
                    parent is not group and parent.get("data-object-id")
                ):
                    raise DrawingError("Nested or transformed corridor")
                parent = parents.get(parent)
            if operation := _restore(group, key):
                if key in protected:
                    raise DrawingError("Protected corridor")
                result["operations"].append(operation)
        except (
            ValueError,
            TypeError,
            KeyError,
            GEOSException,
            RecursionError,
        ) as error:
            result["review"].append({"id": key, "reason": str(error)})
    return result
