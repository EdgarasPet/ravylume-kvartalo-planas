"""Semantic work zones, resolved from the single authoritative SVG.

A registry bbox is a search window. Only a referenced, simple SVG polygon is
an editing boundary. Required zones are enforced by the ordinary patch loop;
omitting request.zone_id does not disable their guards. This is drawing-scope
validation, not cadastral, traffic, accessibility or Lithuanian-law approval.

Straight paths are checked against concave boundaries without sampling them.
Curves/ellipses can only pass containment when their analytic enclosing box
passes. Strokes use a conservative metric envelope; screen-space strokes,
filters, markers and unsupported required shapes fail closed. Existing
unchanged paint is not retroactively required to fit the new work boundary.
An explicit exact-state appearance policy can permit a reviewed RGB-only
transition without claiming metric containment; it is not user approval.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from .geometry import (IDENTITY, GeometryError, bbox_intersects, compose,
                       element_bounds, element_style, local_name,
                       parse_transform, transform_point)

SVG_NS = "http://www.w3.org/2000/svg"
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_URL = re.compile(r"url\(\s*['\"]?#([^\s)'\"]+)['\"]?\s*\)")
_NON_RENDERING = {"defs", "clipPath", "mask", "pattern", "marker", "symbol",
                  "metadata", "title", "desc", "linearGradient", "radialGradient",
                  "stop", "filter", "style"}
_CONTAINERS = {"svg", "g", "a"}
_GEOMETRY_ATTRIBUTES = {"d", "points", "x", "y", "x1", "y1", "x2", "y2",
                        "width", "height", "cx", "cy", "r", "rx", "ry",
                        "viewBox", "preserveAspectRatio", "pathLength", "href"}
_PAINT_ATTRIBUTES = {"fill", "fill-rule", "fill-opacity", "stroke", "stroke-width",
                     "stroke-opacity", "stroke-linecap", "stroke-linejoin",
                     "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset",
                     "vector-effect", "paint-order", "color", "visibility",
                     "display", "opacity", "mix-blend-mode", "isolation"}
_EFFECTS = {"clip-path", "mask", "filter", "marker-start", "marker-mid", "marker-end"}
_SUPPORTED_POLICIES = {"boundary_fixed", "inside_zone", "immutable_geometry",
                       "protected_footprint", "connections_exist", "connection_preserved"}
LIMITS = [
    "Work boundaries describe the declared drawing scope, not cadastral ownership or a verified historical boundary.",
    "Linear contours use polygon containment. Curves and stroke envelopes may conservatively reject an edit that needs a more precise local check.",
    "Stroke caps/joins require supported literal values and a finite unitless miter limit of at least one; unresolved CSS-wide values are not guessed.",
    "Connection references prove that a drawing element exists, not that a route is accessible, connected in reality or legally compliant.",
    "No Lithuanian regulatory, swept-path, gradient, utility or real-world accuracy compliance is certified here.",
]


class ZoneError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def _number(value, label="number"):
    if isinstance(value, bool):
        raise ZoneError("zone_geometry", f"Invalid {label}")
    text = str(value).strip()
    if text.endswith("px"):
        text = text[:-2]
    if not _NUMBER.fullmatch(text):
        raise ZoneError("zone_shape_unsupported", f"Unsupported {label}: {value!r}")
    number = float(text)
    if not math.isfinite(number):
        raise ZoneError("zone_geometry", f"Non-finite {label}")
    return number


def _numbers(text):
    result, position = [], 0
    for match in _NUMBER.finditer(text):
        if text[position:match.start()].strip(" \r\n\t,"):
            raise ZoneError("zone_geometry", "Invalid polygon number list")
        result.append(_number(match.group()))
        position = match.end()
    if text[position:].strip(" \r\n\t,"):
        raise ZoneError("zone_geometry", "Invalid polygon number list")
    return result


def _check_envelope_style(style):
    """Reject values whose browser fallback could enlarge our paint envelope.

    Ordinary implicit inheritance is handled by element_style. This is not a
    second CSS cascade: unresolved inherit/unset/initial/revert and unsupported
    SVG2 join/effect values must not silently become butt/bevel/hidden here.
    Visibility/display keywords already resolved by element_style are safe.
    """
    enums = {"stroke-linecap": {"butt", "round", "square"},
             "stroke-linejoin": {"miter", "round", "bevel"},
             "vector-effect": {"none", "non-scaling-stroke"},
             "visibility": {"visible", "hidden", "collapse"},
             "display": {"inline", "none"}}
    for key, allowed in enums.items():
        if key in style and style[key] not in allowed:
            raise ZoneError("zone_shape_unsupported", f"Unsupported or unresolved {key}: {style[key]!r}")
    if "stroke-miterlimit" in style:
        value = style["stroke-miterlimit"].strip()
        if not _NUMBER.fullmatch(value) or _number(value, "stroke-miterlimit") < 1:
            raise ZoneError("zone_shape_unsupported", "stroke-miterlimit must be a finite unitless number of at least one")


def _linear_paths(value):
    """Return exact M/L/H/V/Z subpaths; never flatten an unsupported curve."""
    position, command, current, start, points, result = 0, None, (0., 0.), None, [], []

    def skip():
        nonlocal position
        while position < len(value) and value[position] in " \t\r\n,":
            position += 1

    def number():
        nonlocal position
        skip()
        match = _NUMBER.match(value, position)
        if not match:
            raise ZoneError("zone_geometry", "Missing linear-path coordinate")
        position = match.end()
        return _number(match.group())

    while True:
        skip()
        if position == len(value):
            break
        if value[position].isalpha():
            command = value[position]
            position += 1
            if command.upper() not in {"M", "L", "H", "V", "Z"}:
                raise ZoneError("zone_shape_unsupported", "A precise zone boundary requires a straight M/L/H/V/Z path")
            if command.upper() == "Z":
                if not points or start is None:
                    raise ZoneError("zone_geometry", "Close-path without an open contour")
                result.append((points, True))
                points, current, command = [], start, None
                continue
        if command is None:
            raise ZoneError("zone_geometry", "Path must start with a move command")
        kind, relative = command.upper(), command.islower()
        if kind != "M" and start is None:
            raise ZoneError("zone_geometry", "Path must start with a move command")
        if kind in {"M", "L"}:
            x, y = number(), number()
            point = (x + current[0], y + current[1]) if relative else (x, y)
        elif kind == "H":
            x = number()
            point = (x + current[0] if relative else x, current[1])
        else:
            y = number()
            point = (current[0], y + current[1] if relative else y)
        if kind == "M":
            if points:
                result.append((points, False))
            points, start = [], point
            command = "l" if relative else "L"
        elif not points:
            points = [current]
        points.append(point)
        current = point
        if sum(len(p) for p, _ in result) + len(points) > 100_000:
            raise ZoneError("zone_geometry", "Path exceeds the bounded zone-check budget")
    if points:
        result.append((points, False))
    return result


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _area(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1])) / 2


def _epsilon(points):
    return 1e-9 * max(1., max(p[0] for p in points)-min(p[0] for p in points),
                     max(p[1] for p in points)-min(p[1] for p in points))


def _edges(points, closed=True):
    if len(points) == 1:
        return [(points[0], points[0])]
    return list(zip(points, points[1:]+points[:1] if closed else points[1:]))


def _on_segment(point, a, b, eps):
    return (abs(_cross(a, b, point)) <= eps * max(1., math.dist(a, b))
            and min(a[0], b[0])-eps <= point[0] <= max(a[0], b[0])+eps
            and min(a[1], b[1])-eps <= point[1] <= max(a[1], b[1])+eps)


def _point_inside(point, polygon, eps, *, strict=False):
    inside = False
    for a, b in _edges(polygon):
        if _on_segment(point, a, b, eps):
            return not strict
        if (a[1] > point[1]) != (b[1] > point[1]):
            x = a[0] + (point[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if point[0] < x:
                inside = not inside
    return inside


def _intersections(a, b, c, d, eps):
    """Parameters on AB, including collinear boundary intervals."""
    dx, dy, ex, ey = b[0]-a[0], b[1]-a[1], d[0]-c[0], d[1]-c[1]
    denominator = dx*ey-dy*ex
    tolerance = eps * max(1., math.hypot(dx, dy), math.hypot(ex, ey))
    if abs(denominator) > tolerance:
        t = ((c[0]-a[0])*ey-(c[1]-a[1])*ex)/denominator
        u = ((c[0]-a[0])*dy-(c[1]-a[1])*dx)/denominator
        return [max(0., min(1., t))] if -eps <= t <= 1+eps and -eps <= u <= 1+eps else []
    if abs(_cross(a, b, c)) > tolerance:
        return []
    length2 = dx*dx+dy*dy
    if length2 <= eps*eps:
        return [0.] if _on_segment(a, c, d, eps) else []
    values = [((p[0]-a[0])*dx+(p[1]-a[1])*dy)/length2 for p in (c, d)]
    low, high = max(0., min(values)), min(1., max(values))
    return [low, high] if low <= high+eps else []


def _simple_polygon(points):
    points = list(points)
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    if len(points) < 3 or len(points) > 2000:
        raise ZoneError("zone_boundary", "Boundary requires 3–2000 vertices")
    eps = _epsilon(points)
    if abs(_area(points)) <= eps*eps:
        raise ZoneError("zone_boundary", "Boundary has no positive area")
    edges = _edges(points)
    for index, (a, b) in enumerate(edges):
        if math.dist(a, b) <= eps:
            raise ZoneError("zone_boundary", "Boundary contains a zero-length edge")
        for other in range(index+1, len(edges)):
            if other in {index+1, len(edges)-1 if index == 0 else -1}:
                continue
            if _intersections(a, b, *edges[other], eps):
                raise ZoneError("zone_boundary", "Boundary must be a simple polygon without crossings or holes")
    return points


def _segment_inside(a, b, polygon, eps):
    if not _point_inside(a, polygon, eps) or not _point_inside(b, polygon, eps):
        return False
    cuts = [0., 1.]
    for c, d in _edges(polygon):
        cuts.extend(_intersections(a, b, c, d, eps))
    cuts.sort()
    for first, last in zip(cuts, cuts[1:]):
        if last-first > 1e-12:
            t = (first+last)/2
            if not _point_inside((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])), polygon, eps):
                return False
    return True


def _point_segment_distance(point, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    norm = dx*dx+dy*dy
    t = max(0., min(1., ((point[0]-a[0])*dx+(point[1]-a[1])*dy)/norm)) if norm else 0.
    return math.hypot(point[0]-a[0]-t*dx, point[1]-a[1]-t*dy)


def _segment_distance(a, b, c, d, eps):
    if _intersections(a, b, c, d, eps):
        return 0.
    return min(_point_segment_distance(p, u, v) for p, u, v in
               ((a, c, d), (b, c, d), (c, a, b), (d, a, b)))


@dataclass
class _Record:
    key: tuple
    owner: str
    element: ET.Element
    matrix: tuple
    style: dict
    effects: tuple
    visible: bool
    opacity: float
    order: int


class _Document:
    def __init__(self, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        if re.search(rb"<!\s*(?:DOCTYPE|ENTITY)\b", data, re.I):
            raise ZoneError("zone_svg", "DTD and entities are not permitted")
        try:
            self.root = ET.fromstring(data)
        except ET.ParseError as exc:
            raise ZoneError("zone_svg", str(exc)) from exc
        if self.root.tag != f"{{{SVG_NS}}}svg":
            raise ZoneError("zone_svg", "Expected an SVG document")
        self.ids, self.objects, self.contexts, self.records = {}, {}, {}, []
        self.parents = {child: parent for parent in self.root.iter() for child in parent}
        self._ref_cache = {}
        owner_counts = {}

        def walk(node, matrix=IDENTITY, inherited=None, effects=(), visible=True,
                 opacity=1., definition=False, owner=None):
            tag = local_name(node.tag)
            for name, mapping in (("id", self.ids), ("data-object-id", self.objects)):
                if node.get(name):
                    if node.get(name) in mapping:
                        raise ZoneError("zone_svg", f"Duplicate {name}: {node.get(name)}")
                    mapping[node.get(name)] = node
            matrix = compose(matrix, parse_transform(node.get("transform")))
            style = element_style(node, inherited)
            for key in {"fill-rule", "clip-rule", "color", "stroke-dasharray", "stroke-dashoffset", "paint-order"}:
                if key not in style and inherited and key in inherited:
                    style[key] = inherited[key]
            _check_envelope_style(style)
            visible = visible and style.get("display") != "none"
            opacity *= _number(style.get("opacity", "1"), "opacity")
            definition = definition or tag in _NON_RENDERING
            effects = effects + tuple((key, style[key]) for key in sorted(_EFFECTS)
                                      if style.get(key, "none") != "none")
            if node.get("data-object-id"):
                owner = node.get("data-object-id")
            elif owner is None and node.get("id") and tag != "svg" and node.get("id") != "map-drawing" and not definition:
                owner = "svg:" + node.get("id")
            self.contexts[node] = (matrix, style, effects, visible, opacity, definition)
            if tag not in _CONTAINERS and tag not in _NON_RENDERING and not definition:
                identity = owner or "svg:"+node.get("id", "__unowned__")
                index = owner_counts.get(identity, 0)
                owner_counts[identity] = index+1
                self.records.append(_Record((identity, index), identity, node, matrix, style, effects,
                                            visible and opacity > 0 and style.get("visibility", "visible") == "visible",
                                            opacity, len(self.records)))
            for child in node:
                walk(child, matrix, style, effects, visible, opacity, definition, owner)
        walk(self.root)

    def resolve(self, reference):
        if isinstance(reference, str) and reference:
            node = self.ids.get(reference[4:]) if reference.startswith("svg:") else self.objects.get(reference, self.ids.get(reference))
        elif isinstance(reference, dict) and set(reference) == {"object_id", "data_part"}:
            parent = self.resolve(reference["object_id"])
            matches = [node for node in parent.iter() if node.get("data-part") == reference["data_part"]]
            if len(matches) != 1:
                raise ZoneError("zone_reference", f"Expected one data-part match: {reference!r}")
            node = matches[0]
        else:
            raise ZoneError("zone_reference", f"Unsupported geometry reference: {reference!r}")
        if node is None:
            raise ZoneError("zone_reference", f"Missing SVG geometry reference: {reference!r}")
        return node

    def reference_digest(self, identity, stack=()):
        if identity in self._ref_cache:
            return self._ref_cache[identity]
        if identity in stack:
            raise ZoneError("zone_reference", "Cyclic SVG resource reference")
        node = self.ids.get(identity)
        if node is None:
            raise ZoneError("zone_reference", f"Missing SVG reference #{identity}")
        refs = set()
        for child in node.iter():
            for key, value in child.attrib.items():
                refs.update(_URL.findall(value))
                if local_name(key) == "href" and value.startswith("#"):
                    refs.add(value[1:])
        digest = hashlib.sha256(ET.tostring(node) + repr([
            self.reference_digest(ref, stack+(identity,)) for ref in sorted(refs)
        ]).encode()).hexdigest()
        self._ref_cache[identity] = digest
        return digest

    def signature(self, record, *, geometry_only=False):
        node, style = record.element, record.style
        coordinates = tuple(sorted((local_name(key), value) for key, value in node.attrib.items()
                                   if local_name(key) in _GEOMETRY_ATTRIBUTES))
        paints = {key: style[key] for key in _PAINT_ATTRIBUTES if key in style}
        if geometry_only:
            paints.pop("color", None)
            for key in ("fill", "stroke"):
                paints[key] = style.get(key, "black" if key == "fill" else "none") != "none"
        effects = tuple((key, value, tuple(self.reference_digest(ref) for ref in _URL.findall(value)))
                        for key, value in record.effects)
        refs = () if geometry_only else tuple(sorted(self.reference_digest(ref) for value in paints.values()
                                                       if isinstance(value, str) for ref in _URL.findall(value)))
        return (local_name(node.tag), coordinates, record.matrix, tuple(sorted(paints.items())),
                record.visible, record.opacity, effects, refs)

    def anchor_signature(self, reference):
        node = self.resolve(reference)
        descendants = set(node.iter())
        return tuple(self.signature(record, geometry_only=True) for record in self.records if record.element in descendants)

    def reference_geometry_signature(self, reference):
        """Geometry of a referenced junction, including a nonrendered defs path."""
        result = []
        for node in self.resolve(reference).iter():
            if local_name(node.tag) in _NON_RENDERING | _CONTAINERS:
                continue
            matrix, style, effects, visible, opacity, _ = self.contexts[node]
            record = _Record(("reference", len(result)), "reference", node, matrix,
                             style, effects, visible, opacity, len(result))
            result.append(self.signature(record, geometry_only=True))
        if not result:
            raise ZoneError("zone_reference", "A preserved connection requires a geometric shape")
        return tuple(result)


def _boundary(document, zone):
    reference = zone.get("boundary_ref")
    if not isinstance(reference, str) or not reference:
        raise ZoneError("zone_boundary", f"Zone {zone.get('id')} requires boundary_ref")
    node = document.ids.get(reference.removeprefix("svg:"))
    if node is None:
        raise ZoneError("zone_boundary", f"Missing boundary #{reference}")
    matrix = document.contexts[node][0]
    tag = local_name(node.tag)
    if tag == "path":
        paths = _linear_paths(node.get("d", ""))
        if len(paths) != 1 or not paths[0][1]:
            raise ZoneError("zone_boundary", "Boundary must be one explicitly closed path")
        points = paths[0][0]
    elif tag == "polygon":
        values = _numbers(node.get("points", ""))
        if len(values) % 2:
            raise ZoneError("zone_boundary", "Unpaired polygon coordinate")
        points = list(zip(values[::2], values[1::2]))
    else:
        raise ZoneError("zone_shape_unsupported", "Boundary reference must be a path or polygon")
    return _simple_polygon([transform_point(matrix, point) for point in points])


def _profile_map(registry, key):
    values = registry.get(key, [])
    if isinstance(values, dict):
        values = [{"id": identity, **value} if isinstance(value, dict) else value for identity, value in values.items()]
    if not isinstance(values, list) or any(not isinstance(value, dict) or not isinstance(value.get("id"), str) or not value["id"].strip() for value in values):
        raise ZoneError("zone_metadata", f"Invalid {key} registry")
    if len({value["id"] for value in values}) != len(values):
        raise ZoneError("zone_metadata", f"Duplicate IDs in {key}")
    return {value["id"]: value for value in values}


def _bbox(points):
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def _resolved(document, registry):
    zones = registry.get("zones", [])
    if not isinstance(zones, list):
        raise ZoneError("zone_metadata", "zones must be a list")
    policies = _profile_map(registry, "zone_policies")
    profiles = _profile_map(registry, "dna_profiles")
    templates = _profile_map(registry, "layout_templates")
    rule_profiles = _profile_map(registry, "rule_profiles")
    materials = _profile_map(registry, "materials")
    for profile in profiles.values():
        roles = profile.get("material_roles", {})
        if not isinstance(roles, dict) or any(not isinstance(identity, str) or identity not in materials for identity in roles.values()):
            raise ZoneError("zone_metadata", f"DNA profile {profile['id']} refers to an unknown material role")
        for identity in roles.values():
            for reference in materials[identity].get("definition_ids", []):
                if reference not in document.ids:
                    raise ZoneError("zone_reference", f"DNA material {identity} refers to missing #{reference}")
    results, identities = [], set()
    for raw in zones:
        if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not raw["id"].strip() or not isinstance(raw.get("name"), str):
            raise ZoneError("zone_metadata", "Every zone requires a stable id and name")
        keys = {raw["id"].casefold(), str(raw.get("code", raw["id"])).casefold()}
        if keys & identities:
            raise ZoneError("zone_metadata", "Duplicate zone ID/code")
        identities.update(keys)
        zone = dict(raw)
        required = zone.get("enforcement") == "required"
        if zone.get("enforcement") not in {None, "required", "advisory", "report-only"}:
            raise ZoneError("zone_metadata", "Unsupported zone enforcement")
        if required and not zone.get("boundary_ref"):
            raise ZoneError("zone_boundary", "A required zone cannot use a bbox as its boundary")
        if zone.get("boundary_ref"):
            points = _boundary(document, zone)
            if "bbox" in zone:
                zone["search_bbox"] = zone["bbox"]
            zone["bbox"] = _bbox(points)
            zone["area_m2"] = abs(_area(points))
            d = "M"+" L".join(f"{x:.12g} {y:.12g}" for x, y in points)+" Z"
            zone["boundary"] = {"d": d, "fill_rule": "nonzero"}
            zone["boundary_kind"] = "work-area"
            zone["status_label"] = raw.get("status_label", "Projektinis pasiūlymas")
        else:
            box = zone.get("bbox")
            if not isinstance(box, (list, tuple)) or len(box) != 4:
                raise ZoneError("zone_metadata", "A search window requires four bbox values")
            box = [_number(value, "zone bbox") for value in box]
            if box[0] >= box[2] or box[1] >= box[3]:
                raise ZoneError("zone_metadata", "Zone bbox requires positive dimensions")
            zone.update(bbox=box, boundary=None, boundary_kind="view-window", status_label="")
        for field in ("protected_object_ids", "protected_footprint_ids", "policy_ids"):
            values = zone.get(field, [])
            if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values) or len(values) != len(set(values)):
                raise ZoneError("zone_metadata", f"{field} must contain unique reference strings")
        for reference in set(zone.get("protected_object_ids", [])) | set(zone.get("protected_footprint_ids", [])):
            node = document.resolve(reference)
            if document.contexts[node][5] or not document.anchor_signature(reference):
                raise ZoneError("zone_reference", f"Protected anchor has no visible shape: {reference}")
        for identity in zone.get("policy_ids", []):
            policy = policies.get(identity)
            if policy is None:
                raise ZoneError("zone_policy", f"Missing zone policy: {identity}")
            if required and policy.get("enforcement", "required") == "required" and policy.get("type") not in _SUPPORTED_POLICIES:
                raise ZoneError("unsupported_required_zone_policy", f"Unsupported required zone policy: {policy.get('type')}")
        if zone.get("dna_profile_id") and zone["dna_profile_id"] not in profiles:
            raise ZoneError("zone_metadata", f"Missing DNA profile: {zone['dna_profile_id']}")
        if zone.get("template_family") and zone["template_family"] not in templates:
            raise ZoneError("zone_metadata", f"Missing layout template: {zone['template_family']}")
        if zone.get("rule_profile_id") and zone["rule_profile_id"] not in rule_profiles:
            raise ZoneError("zone_metadata", f"Missing rule profile: {zone['rule_profile_id']}")
        address = zone.get("address_anchor")
        if address is not None and (not isinstance(address, dict) or not address.get("status")):
            raise ZoneError("zone_metadata", "address_anchor requires an explicit status")
        zone["address_status_label"] = ("Adresas tikslinamas" if address and address.get("status") not in {"verified", "confirmed"} else "")
        connections = zone.get("connections", [])
        if not isinstance(connections, list):
            raise ZoneError("zone_metadata", "connections must be a list")
        seen = set()
        for connection in connections:
            if not isinstance(connection, dict) or not connection.get("id") or connection["id"] in seen:
                raise ZoneError("zone_metadata", "Connections require unique IDs")
            seen.add(connection["id"])
            node = document.resolve(connection.get("geometry_ref"))
            parent = document.parents.get(node)
            matrix = document.contexts[parent][0] if parent is not None else IDENTITY
            if element_bounds(node, matrix) is None:
                raise ZoneError("zone_reference", f"Connection has no geometric extent: {connection['id']}")
        results.append(zone)
    zone_ids = {zone["id"] for zone in results}
    if any(zone.get("parent_zone_id") and zone["parent_zone_id"] not in zone_ids for zone in results):
        raise ZoneError("zone_metadata", "A zone refers to a missing parent zone")
    return results


def resolve_zones(svg_bytes, registry):
    """Resolve cards from actual SVG; no duplicated editable coordinates."""
    return _resolved(_Document(svg_bytes), registry)


def _inputs(repo):
    repo = Path(repo).resolve()
    registry = json.loads((repo / "map_engine/registry.json").read_text(encoding="utf-8"))
    source = (repo / registry.get("source", {}).get("path", "planas/map.svg")).resolve()
    if not source.is_relative_to(repo):
        raise ZoneError("zone_source", "Zone source must stay inside the repository")
    return source.read_bytes(), registry


def load_zones(repo):
    return resolve_zones(*_inputs(repo))


def public_zones_payload(repo):
    fields = ("id", "name", "purpose", "bbox", "boundary", "boundary_kind", "status_label", "address_status_label")
    return {"zones": [{**{key: zone.get(key, "") for key in fields},
                       "code": zone.get("code", zone["id"])} for zone in load_zones(repo)]}


def _report():
    return {"ok": True, "errors": [], "warnings": [], "checks": {}, "limits": list(LIMITS)}


def _problem(report, error, **details):
    report["error_count"] = report.get("error_count", 0)+1
    if len(report["errors"]) < 40:
        report["errors"].append({"code": getattr(error, "code", "zone_geometry"), "message": str(error), **details})
    else:
        report["errors_truncated"] = True
    report["ok"] = False


def validate_zone_metadata(svg_bytes, registry):
    report = _report()
    try:
        _appearance_exceptions(registry)
        zones = resolve_zones(svg_bytes, registry)
        report["zone_count"] = len(zones)
        report["required_zone_count"] = sum(zone.get("enforcement") == "required" for zone in zones)
    except (ValueError, TypeError, ArithmeticError) as error:
        _problem(report, error)
    report["checks"]["zone_metadata_and_references"] = report["ok"]
    return report


@dataclass
class _Shape:
    # Each part has points, whether its boundary is closed, and whether it fills.
    parts: list
    radius: float
    bbox: list
    conservative: bool = False
    straight_radius: float | None = None


def _shape(record):
    """A proved enclosure, never an optimistic flattening of curve or paint."""
    if not record.visible:
        return None
    node, style, matrix = record.element, record.style, record.matrix
    if any(key in {"filter", "marker-start", "marker-mid", "marker-end"} for key, _ in record.effects):
        raise ZoneError("zone_shape_unsupported", "Required paint bounds do not support filters or markers")
    tag = local_name(node.tag)
    fill = style.get("fill", "black") != "none" and _number(style.get("fill-opacity", "1"), "fill-opacity") > 0
    stroke = style.get("stroke", "none") != "none" and _number(style.get("stroke-opacity", "1"), "stroke-opacity") > 0
    width = _number(style.get("stroke-width", "1"), "stroke-width") if stroke else 0.
    if width < 0:
        raise ZoneError("zone_geometry", "Negative stroke width")
    if width and style.get("vector-effect", "none") != "none":
        raise ZoneError("zone_shape_unsupported", "A screen-space/nonstandard stroke cannot prove a metric zone boundary")
    approximate = False
    if tag == "path":
        try:
            parts = _linear_paths(node.get("d", ""))
        except ZoneError as error:
            if error.code != "zone_shape_unsupported":
                raise
            parts, approximate = [], True
    elif tag in {"polygon", "polyline"}:
        values = _numbers(node.get("points", ""))
        if len(values) % 2:
            raise ZoneError("zone_geometry", "Unpaired polygon coordinate")
        parts = [(list(zip(values[::2], values[1::2])), tag == "polygon")]
    elif tag == "line":
        parts = [([(_number(node.get(x, "0")), _number(node.get(y, "0")))
                   for x, y in (("x1", "y1"), ("x2", "y2"))], False)]
        fill = False
    elif tag == "rect":
        x, y = _number(node.get("x", "0")), _number(node.get("y", "0"))
        w, h = _number(node.get("width", "0")), _number(node.get("height", "0"))
        if w < 0 or h < 0:
            raise ZoneError("zone_geometry", "Negative rectangle dimension")
        parts = [([(x, y), (x+w, y), (x+w, y+h), (x, y+h)], True)]
        approximate = bool(node.get("rx") or node.get("ry"))
    elif tag in {"circle", "ellipse"}:
        parts, approximate = [], True
    else:
        raise ZoneError("zone_shape_unsupported", f"Unsupported required visible shape: {tag}")
    if approximate and (fill or width):
        # A curved/hollow stroke may lie anywhere inside its outer enclosure.
        # Treat that enclosure as solid, not only its rectangular perimeter.
        fill = True
    if parts:
        parts = [([transform_point(matrix, point) for point in points], closed) for points, closed in parts if points]
    else:
        # element_bounds already computes analytic Bezier/arc/ellipse extrema.
        # The whole enclosing rectangle must fit; it is not called the curve.
        leaf = ET.Element(node.tag, {key: value for key, value in node.attrib.items() if key != "transform"})
        box = element_bounds(leaf, matrix)
        if box is None:
            return None
        parts = [([(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])], True)]
    if not parts:
        return None
    result = []
    for points, closed in parts:
        if len(points) > 1 and points[-1] == points[0]:
            points = points[:-1]
            closed = True
        # A self-crossing filled path can have signed area zero while painting
        # large lobes. Never use signed area to call such a contour empty.
        painted_fill = fill and len(points) >= 3
        if painted_fill:
            try:
                _simple_polygon(points)
            except ZoneError:
                # Complex winding/holes are not approximated as empty. Their
                # bounding rectangle is a conservative outer envelope.
                box = _bbox(points)
                points = [(box[0], box[1]), (box[2], box[1]), (box[2], box[3]), (box[0], box[3])]
                approximate, closed = True, True
        result.append((points, closed or painted_fill, painted_fill))
    a, b, c, d, _, _ = matrix
    # Largest singular value: a tight upper bound on the transformed disk.
    trace = a*a+b*b+c*c+d*d
    determinant = (a*d-b*c)**2
    stretch = math.sqrt(max(0., (trace+math.sqrt(max(0., trace*trace-4*determinant)))/2))
    radius = width/2*stretch
    straight_radius = None if approximate else radius
    if radius:
        factor = math.sqrt(2.) if style.get("stroke-linecap", "butt") == "square" else 1.
        if style.get("stroke-linejoin", "miter") == "miter" and any(len(p) > 2 for p, _, _ in result):
            factor = max(factor, _number(style.get("stroke-miterlimit", "4"), "stroke-miterlimit"))
        radius *= factor
        approximate = True
    box = _bbox([point for points, _, _ in result for point in points])
    box = [box[0]-radius, box[1]-radius, box[2]+radius, box[3]+radius]
    return _Shape(result, radius, box, approximate, straight_radius)


def _shape_inside(shape, polygon):
    eps = _epsilon(polygon)
    for points, closed, _ in shape.parts:
        if any(not _point_inside(point, polygon, eps) for point in points):
            return False
        segments = _edges(points, closed)
        if any(not _segment_inside(a, b, polygon, eps) for a, b in segments):
            return False
        if shape.radius:
            if any(_segment_distance(a, b, c, d, eps) < shape.radius-eps
                   for a, b in segments for c, d in _edges(polygon)):
                return False
            if len(points) == 1 and any(_point_segment_distance(points[0], c, d) < shape.radius-eps for c, d in _edges(polygon)):
                return False
    return True


def _shape_intersects(shape, polygon):
    if not bbox_intersects(shape.bbox, _bbox(polygon)):
        return False
    eps = _epsilon(polygon)
    for points, closed, filled in shape.parts:
        if any(_point_inside(point, polygon, eps) for point in points):
            return True
        if filled and any(_point_inside(point, points, eps) for point in polygon):
            return True
        for a, b in _edges(points, closed):
            for c, d in _edges(polygon):
                if _intersections(a, b, c, d, eps) or _segment_distance(a, b, c, d, eps) < shape.radius:
                    return True
        if len(points) == 1 and any(_point_segment_distance(points[0], c, d) < shape.radius for c, d in _edges(polygon)):
            return True
    return False


def _polygons_overlap(first, second, eps):
    """Positive-area intersection of simple polygons; touching is permitted."""
    if any(_point_inside(point, second, eps, strict=True) for point in first):
        return True
    if any(_point_inside(point, first, eps, strict=True) for point in second):
        return True
    for a, b in _edges(first):
        for c, d in _edges(second):
            cross = [_cross(a, b, c), _cross(a, b, d), _cross(c, d, a), _cross(c, d, b)]
            tolerance = eps*max(1., math.dist(a, b), math.dist(c, d))
            if cross[0]*cross[1] < -tolerance*tolerance and cross[2]*cross[3] < -tolerance*tolerance:
                return True
            cuts = _intersections(a, b, c, d, eps)
            if len(cuts) == 2 and cuts[1]-cuts[0] > eps and max(abs(cross[0]), abs(cross[1])) <= tolerance:
                # Coincident boundaries overlap in area iff both interiors
                # lie on the same side of their common interval.
                sign1, sign2 = (1 if _area(first) > 0 else -1), (1 if _area(second) > 0 else -1)
                if sign1*sign2*((b[0]-a[0])*(d[0]-c[0])+(b[1]-a[1])*(d[1]-c[1])) > 0:
                    return True
    # Split at every boundary crossing, including crossings exactly at a
    # vertex. A single whole-edge midpoint could miss a narrow overlap.
    for subject, target in ((first, second), (second, first)):
        for a, b in _edges(subject):
            cuts = [0., 1.]
            for c, d in _edges(target):
                cuts.extend(_intersections(a, b, c, d, eps))
            cuts.sort()
            for start, end in zip(cuts, cuts[1:]):
                if end-start <= 1e-12:
                    continue
                t = (start+end)/2
                point = (a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1]))
                if _point_inside(point, target, eps, strict=True):
                    return True
    return False


def _stroke_overlaps_fill(shape, line, closed, polygon, eps):
    """Bound straight stroke bodies separately from joins and end caps."""
    if not shape.radius:
        return False
    if any(_point_inside(p, polygon, eps, strict=True) for p in line):
        return True
    radius = shape.radius if shape.straight_radius is None else shape.straight_radius
    boundary = list(_edges(polygon))
    if any(_segment_distance(*ab, *cd, eps) < radius-eps
           for ab in _edges(line, closed) for cd in boundary):
        return True
    # Extra reach from a miter or square cap is local to the vertex.
    return shape.radius > radius and any(
        _point_segment_distance(vertex, *cd) < shape.radius-eps
        for vertex in line for cd in boundary)


def _shapes_overlap(first, second):
    if not bbox_intersects(first.bbox, second.bbox):
        return False
    eps = 1e-8
    for a, closed_a, fill_a in first.parts:
        for b, closed_b, fill_b in second.parts:
            if fill_a and fill_b and _polygons_overlap(a, b, eps):
                return True
            if fill_b and _stroke_overlaps_fill(first, a, closed_a, b, eps):
                return True
            if fill_a and _stroke_overlaps_fill(second, b, closed_b, a, eps):
                return True
            if first.radius and second.radius and any(
                    _segment_distance(*ab, *cd, eps) < first.radius+second.radius-eps
                    for ab in _edges(a, closed_a) for cd in _edges(b, closed_b)):
                return True
    return False


def _literal_rgb(value):
    if not isinstance(value, str):
        return False
    if re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return True
    match = re.fullmatch(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", value)
    return match is not None and all(int(channel) <= 255 for channel in match.groups())


def _appearance_exceptions(registry):
    """Parse explicit policy exceptions; an entry is not user approval.

    These leases authorize one exact unzoned RGB-only transition, in either
    permitted direction. They do not prove containment of screen-space paint.
    Complete SVG hashes bind all inherited state, metadata and definitions.
    """
    policies = registry.get("exact_appearance_exceptions", [])
    if not isinstance(policies, list):
        raise ZoneError("zone_appearance_policy", "Appearance exceptions must be a list")
    identities = set()
    required = {"id", "type", "reason", "source_sha256", "candidate_sha256", "allow_reverse", "changes"}
    for policy in policies:
        if not isinstance(policy, dict) or set(policy) != required:
            raise ZoneError("zone_appearance_policy", "Invalid exact appearance exception fields")
        if (not isinstance(policy["id"], str) or not policy["id"].strip() or policy["id"] in identities
                or policy["type"] != "exact_unzoned_path_recolour"
                or not isinstance(policy["reason"], str) or not policy["reason"].strip()
                or not isinstance(policy["allow_reverse"], bool)):
            raise ZoneError("zone_appearance_policy", "Invalid or duplicate exact appearance exception")
        identities.add(policy["id"])
        for field in ("source_sha256", "candidate_sha256"):
            if not isinstance(policy[field], str) or not re.fullmatch(r"[0-9a-f]{64}", policy[field]):
                raise ZoneError("zone_appearance_policy", "Appearance leases require complete SVG SHA-256 values")
        if policy["source_sha256"] == policy["candidate_sha256"]:
            raise ZoneError("zone_appearance_policy", "An appearance exception must change its exact candidate")
        changes, targets = policy["changes"], set()
        if not isinstance(changes, list) or not 1 <= len(changes) <= 20:
            raise ZoneError("zone_appearance_policy", "An appearance exception requires 1–20 exact leaf changes")
        for change in changes:
            if not isinstance(change, dict) or set(change) != {"object_id", "target", "before", "after"}:
                raise ZoneError("zone_appearance_policy", "Invalid exact stroke change fields")
            identity, target = change["object_id"], change["target"]
            if (not isinstance(identity, str) or not identity.strip() or identity.startswith("svg:")
                    or not isinstance(target, list) or not target or len(target) > 20
                    or any(type(index) is not int or index < 0 for index in target)):
                raise ZoneError("zone_appearance_policy", "A stroke exception requires an object and exact child path")
            key = identity, tuple(target)
            if key in targets:
                raise ZoneError("zone_appearance_policy", "Duplicate exact stroke exception target")
            targets.add(key)
            for field in ("before", "after"):
                colours = change[field]
                if (not isinstance(colours, dict) or set(colours) not in ({"stroke"}, {"stroke", "fill"})
                        or not all(_literal_rgb(value) for value in colours.values())):
                    raise ZoneError("zone_appearance_policy", "Only literal opaque RGB stroke/fill colours are eligible")
            if (change["before"].keys() != change["after"].keys()
                    or any(value == change["after"][key] for key, value in change["before"].items())):
                raise ZoneError("zone_appearance_policy", "Every listed paint attribute must change only its RGB value")
    return policies


def _exact_appearance_exception(before_bytes, after_bytes, before, after, policies, request):
    """Return a narrowly leased policy exception, never a metric-bound claim.

    Rebuilding only the listed colour attributes independently proves that
    every other source byte, including ancestors and resource definitions,
    is unchanged. The hash pair also prevents unrelated edits from sharing
    this exception. Normal patch approval, locks and metadata gates still run.
    """
    if not policies or request.get("zone_id") is not None:
        return None
    if isinstance(before_bytes, str):
        before_bytes = before_bytes.encode("utf-8")
    if isinstance(after_bytes, str):
        after_bytes = after_bytes.encode("utf-8")
    hashes = hashlib.sha256(before_bytes).hexdigest(), hashlib.sha256(after_bytes).hexdigest()
    for policy in policies:
        forward = hashes == (policy["source_sha256"], policy["candidate_sha256"])
        reverse = policy["allow_reverse"] and hashes == (policy["candidate_sha256"], policy["source_sha256"])
        if not forward and not reverse:
            continue
        old_field, new_field = ("before", "after") if forward else ("after", "before")
        expected = [{"op": "set_attributes", "object_id": change["object_id"], "target": change["target"],
                     "attributes": change[new_field]} for change in policy["changes"]]
        operations = request.get("operations", [])
        # A rollback has exact inverse bytes plus the durable ledger's owners;
        # all ordinary requests must use only these concrete attribute edits.
        rollback = [{"op": "rollback", "object_id": change["object_id"]} for change in policy["changes"]]
        canonical = lambda items: sorted(json.dumps(item, sort_keys=True) for item in items)
        if not isinstance(operations, list) or (canonical(operations) != canonical(expected)
                and not (reverse and canonical(operations) == canonical(rollback))):
            continue
        # Import locally to avoid a module-level dependency cycle. _build only
        # reconstructs bytes; it does not approve, validate or write a map.
        from .patches import _build
        rebuilt, _ = _build(before_bytes, {"title": "Exact appearance policy verification",
                                          "reason": policy["reason"], "operations": expected})
        if rebuilt != after_bytes:
            continue
        inverse = [{**operation, "attributes": change[old_field]}
                   for operation, change in zip(expected, policy["changes"])]
        restored, _ = _build(after_bytes, {"title": "Exact appearance byte-preservation verification",
                                           "reason": policy["reason"], "operations": inverse})
        if restored != before_bytes:
            continue  # Attribute quote/whitespace normalization is not RGB-only.
        keys, referenced_ids = set(), set()
        eligible = True
        for change in policy["changes"]:
            for document, field in ((before, old_field), (after, new_field)):
                node = document.objects.get(change["object_id"])
                for index in change["target"]:
                    node = node[index] if node is not None and index < len(node) else None
                record = next((record for record in document.records if record.element is node), None)
                if (record is None or local_name(node.tag) != "path" or len(node)
                        or any(node.get(name) != value or record.style.get(name) != value
                               for name, value in change[field].items())
                        or not record.visible
                        or (record.style.get("fill", "black") != "none" and not _literal_rgb(record.style.get("fill")))
                        or record.style.get("vector-effect") != "non-scaling-stroke"
                        or record.style.get("stroke-dasharray", "none") != "none"
                        or _number(record.style.get("stroke-width", "1")) <= 0
                        or _number(record.style.get("stroke-opacity", "1")) <= 0
                        or ("fill" in change[field] and _number(record.style.get("fill-opacity", "1")) <= 0)
                        or any(effect != "clip-path" for effect, _ in record.effects)):
                    eligible = False
                    break
                # This exception handles existing straight projection strokes,
                # not unsupported or newly inserted graphical primitives.
                if not _linear_paths(node.get("d", "")):
                    eligible = False
                    break
                keys.add(record.key)
                while node is not None:
                    if node.get("id"):
                        referenced_ids.add(node.get("id"))
                    if document.contexts[node][1].get("mix-blend-mode", "normal") != "normal":
                        eligible = False
                    node = document.parents.get(node)
            if not eligible:
                break
        # A recoloured shape (or ancestor) reused as a luminance mask, filter
        # input, paint server or <use> source could change another support.
        for document in (before, after):
            for node in document.root.iter():
                for attribute, value in node.attrib.items():
                    refs = set(re.findall(_URL.pattern, value, re.I))
                    if local_name(attribute) == "href" and value.startswith("#"):
                        refs.add(value[1:])
                    if refs & referenced_ids:
                        eligible = False
        if eligible and len(keys) == len(policy["changes"]):
            return {"policy_id": policy["id"], "direction": "forward" if forward else "reverse",
                    "keys": keys, "all_other_svg_bytes_preserved": True, "containment_proved": False}
    return None


def _kerb_migration(before_bytes, after_bytes, old, new, changed, registry, request):
    """Retire a reviewed legacy screen halo, never grant general px support.

    Both full SVG states must match. Check BOTH states at 3 CSS px/m or
    closer, including a 0.9 m guard disk around the old 5.4 px line.
    At smaller scales the retired halo has no finite metric bound. Only
    its removal (or the audited exact undo) is covered by this policy.
    """
    policy = registry.get("reviewed_kerb_migration")
    if not policy or request.get("zone_id") is not None or not changed:
        return None
    pair = (hashlib.sha256(before_bytes).hexdigest(), hashlib.sha256(after_bytes).hexdigest())
    expected = (policy.get("source_sha256"), policy.get("candidate_sha256"))
    if pair not in (expected, expected[::-1]):
        return None
    reverse = pair != expected
    ops = request.get("operations", [])
    owners = {key[0] for key in changed}
    if (len(owners) != policy.get("count") or len(changed) != 2 * len(owners)
            or len(ops) != len(owners) or {op.get("object_id") for op in ops} != owners
            or any(op.get("op") != ("rollback" if reverse else "replace_object") for op in ops)):
        return None
    screen, metric = (new, old) if reverse else (old, new)
    for key in changed:
        a, b = screen.get(key), metric.get(key)
        if (not a or not b or a.owner != b.owner or a.matrix != IDENTITY or b.matrix != IDENTITY
                or a.element.tag != b.element.tag or local_name(a.element.tag) != "path"
                or a.element.get("d") != b.element.get("d") or a.effects != b.effects
                or a.order != b.order or not a.visible or not b.visible
                or a.style.get("vector-effect") != "non-scaling-stroke"
                or b.style.get("vector-effect", "none") != "none"
                or a.style.get("stroke-linejoin") != "round" or a.style.get("stroke-linecap") != "round"
                or (a.style.get("stroke-width"), b.style.get("stroke-width"))
                not in {("5.4px", "0.15"), ("3.1px", "0.134")}):
            return None
    return "after" if reverse else "before"


def _kerb_envelope(record):
    width = float(record.style["stroke-width"][:-2]) / 3
    return _shape(replace(record, style={**record.style, "stroke-width": str(width), "vector-effect": "none"}))


def _walk_realign(before_bytes, after_bytes, old, new, changed, registry, request, zone, ring):
    """Review only the changed paint of this exact shared path and its undo.

    The work ring stays fixed. The physical seam follows the same straight
    edge within its original 76 mm kerb allowance. Both directions use the
    same geometric proof, with the old and straight states in canonical order.
    """
    policy = registry.get("reviewed_walk_realign")
    if not policy or not zone or zone.get("code") != policy["zone_code"]:
        return None
    pair = tuple(hashlib.sha256(data).hexdigest() for data in (before_bytes, after_bytes))
    expected = policy["source_sha256"], policy["candidate_sha256"]
    if pair not in (expected, expected[::-1]):
        return None
    reverse = pair != expected
    ops = request.get("operations", [])
    leaves = {(owner, index) for owner, indices in policy["leaves"].items() for index in indices}
    if (changed != leaves or len(ops) != len(leaves)
            or sorted(op["object_id"] for op in ops) != sorted(owner for owner, index in leaves)
            or any(op.get("op") != ("rollback" if reverse else "set_attributes") for op in ops)
            or (not reverse and {(op["object_id"], tuple(op.get("target", []))) for op in ops}
                != {(owner, (index,)) for owner, index in leaves})):
        return None
    seam, walk = policy["seam_id"], policy["walk_id"]
    if (not {seam, walk}.issubset(zone["protected_object_ids"])
            or not any(c["id"] == policy["connection_id"] and c["geometry_ref"] == seam
                       and c["neighbor_object_id"] == walk for c in zone["connections"])):
        return None
    try:
        from shapely import LineString, Point, Polygon, GeometryCollection, union_all
    except ImportError as exc:
        raise ZoneError("zone_walk_review", "Shapely is required to verify the shared walk") from exc

    source, target = (new, old) if reverse else (old, new)
    inner = ("court-contour-south-lawn", 45)
    def vertices(records, key):
        paths = _linear_paths(records[key].element.get("d", ""))
        if len(paths) != 1:
            raise ZoneError("zone_walk_review", "Expected one walk contour")
        return paths[0][0]

    openings = [vertices(records, (seam, 0)) for records in (source, target)]
    lower = [vertices(records, (walk, 0)) for records in (source, target)]
    upper = [vertices(records, inner) for records in (source, target)]
    if (any(len(p) != 2 for p in openings) or any(len(p) != 5 for p in lower)
            or lower[0][2:] != lower[1][2:] or upper[0][-2:] != upper[1][-2:]
            or any(p[:2] != cut for p, cut in zip(lower, openings))
            or any(math.dist(a, b) > 1.30 for a, b in zip(*openings))):
        return None
    # Require the same straight supporting line and actual boundary proximity.
    baseline = LineString(openings[0])
    if (not Polygon(ring).boundary.buffer(.07601).covers(LineString(openings[1]))
            or any(_point_segment_distance(p, *openings[0]) > 1.30 for p in openings[1])
            or any(abs(_cross(*openings[0], p)) > 1e-5 * baseline.length for p in openings[1])):
        return None
    u, v = upper[1], lower[1]
    if len(u) != 8 or u[1:3] != v[:2]:
        return None
    sides = LineString([u[0], v[4]]), LineString([u[3], v[2]])
    if (any(side.distance(Point(p)) > 1e-6 for side, p in zip(sides, openings[1]))
            or abs(sides[0].distance(sides[1]) - 1.453336) > 1e-5
            or abs(_cross(u[0], v[4], v[2]) - _cross(u[0], v[4], u[3])) > 1e-5):
        return None

    def paint(record):
        if record.matrix != IDENTITY or any(k != 'clip-path' for k, _ in record.effects) or local_name(record.element.tag) != "path":
            raise ZoneError("zone_walk_review", "Unsupported shared walk paint")
        paths = _linear_paths(record.element.get("d", ""))
        if record.style.get("fill", "black") != "none":
            return union_all([Polygon(points) for points, closed in paths if closed])
        if record.style.get("stroke", "none") == "none":
            return GeometryCollection()
        radius = float(record.style["stroke-width"]) / 2
        return union_all([LineString(points).buffer(radius) for points, _ in paths])

    corridor = union_all([Polygon(p) for p in lower + upper]).buffer(.20)
    for key in leaves:
        if source[key].order != target[key].order or source[key].effects != target[key].effects:
            return None
        start, end = paint(source[key]), paint(target[key])
        delta = start.symmetric_difference(end).difference(corridor)
        # Recutting 6-decimal lawn edges produces submicron slivers.
        # Only tolerate points on BOTH historical and current boundaries.
        if not delta.is_empty and not all(p.boundary.buffer(1e-6).covers(delta) for p in (start, end)):
            raise ZoneError("zone_walk_review", "Paint outside the reviewed corridor: " + key[0])
    return {"anchors": {seam, walk}, "leaves": leaves, "connection": policy["connection_id"],
            "direction": "rollback" if reverse else "forward"}


def validate_zone_change(before_bytes, after_bytes, registry, request):
    """Mandatory draft/check guard, including omitted-zone and ancestor edits.

    A changed leaf is checked in both states. This deliberately does not infer
    that editing a tiny section of one long path leaves its other parts safe.
    Refactor such a path in a separately reviewed scope before local edits.
    """
    report = _report()
    try:
        appearance_policies = _appearance_exceptions(registry)
        before, after = _Document(before_bytes), _Document(after_bytes)
        old_zones, zones = _resolved(before, registry), _resolved(after, registry)
        required = [zone for zone in zones if zone.get("enforcement") == "required"]
        selected = None
        selection = request.get("zone_id")
        if selection is not None:
            if not isinstance(selection, str) or not selection.strip():
                raise ZoneError("zone_selection", "request.zone_id must be a nonempty ID or code")
            selected = next((zone for zone in zones if selection.casefold() in
                             {zone["id"].casefold(), str(zone.get("code", "")).casefold()}), None)
            if selected is None or not selected.get("boundary_ref"):
                raise ZoneError("zone_selection", "An editing zone requires a known precise boundary, not a bbox search window")
        # Legacy unzoned operations continue through the original workflow.
        if not required and selected is None:
            report["checks"]["zone_guards"] = True
            report["required_zone_count"] = 0
            return report
        polygons = {zone["id"]: _boundary(before, zone) for zone in required + ([selected] if selected else [])}
        old_by_id = {zone["id"]: zone for zone in old_zones}
        old = {record.key: record for record in before.records}
        new = {record.key: record for record in after.records}
        changed = {key for key in old.keys() | new.keys()
                   if key not in old or key not in new or before.signature(old[key]) != after.signature(new[key])}
        walk = _walk_realign(before_bytes, after_bytes, old, new, changed, registry, request,
                             selected, polygons[selected["id"]] if selected else None)
        if walk:
            report["warnings"].append({"code": "reviewed_walk_realign", "direction": walk["direction"],
                                       "connection_id": walk["connection"], "changed_leaves": len(walk["leaves"])})
        for zone in required:
            if _boundary(before, old_by_id[zone["id"]]) != _boundary(after, zone):
                _problem(report, ZoneError("zone_boundary_locked", "The declared work boundary is immutable"), zone_id=zone["id"])
            for identity in set(zone.get("protected_object_ids", [])) | set(zone.get("protected_footprint_ids", [])):
                if walk and selected["id"] == zone["id"] and identity in walk["anchors"]:
                    continue
                if before.anchor_signature(identity) != after.anchor_signature(identity):
                    _problem(report, ZoneError("zone_anchor_locked", "Protected geometry, transforms or visibility changed"), zone_id=zone["id"], object_id=identity)
            for connection in zone.get("connections", []):
                reference = connection["geometry_ref"]
                if walk and selected["id"] == zone["id"] and connection["id"] == walk["connection"]:
                    continue
                if before.reference_geometry_signature(reference) != after.reference_geometry_signature(reference):
                    _problem(report, ZoneError("zone_connection_locked", "A declared shared connection changed geometry or its world transform"),
                             zone_id=zone["id"], connection_id=connection["id"])

        appearance = _exact_appearance_exception(before_bytes, after_bytes, before, after,
                                                appearance_policies, request)
        # Never let a matching pair excuse another changed leaf or dependency.
        if appearance and changed != appearance["keys"]:
            appearance = None
        footprint_ids = {identity for zone in required for identity in zone.get("protected_footprint_ids", [])}
        old_footprints, new_footprints = {}, {}
        for identity in footprint_ids:
            old_nodes, new_nodes = set(before.resolve(identity).iter()), set(after.resolve(identity).iter())
            old_footprints[identity] = [record for record in before.records if record.element in old_nodes]
            new_footprints[identity] = [record for record in after.records if record.element in new_nodes]
            # A remove/re-add can change z-order without changing any geometry.
            changed.update(key for key in old.keys() & new.keys()
                           if any(old[key].order < old_anchor.order and new[key].order > new_anchor.order
                                  for old_anchor, new_anchor in zip(old_footprints[identity], new_footprints[identity])))
        screen_state = _kerb_migration(before_bytes, after_bytes, old, new, changed, registry, request)
        if screen_state:
            report["warnings"].append({"code": "reviewed_kerb_migration", "screen_state": screen_state,
                "message": "Legacy halo checked at >=3 CSS px/m. At lower zoom only the exact reviewed retirement or restoration is authorized. Metric paint checked at every scale."})
        shapes = {}
        affected = set()
        conservative = set()
        for key in sorted(changed):
            if appearance and key in appearance["keys"]:
                continue
            for label, records in (("before", old), ("after", new)):
                record = records.get(key)
                if record is None or not record.visible:
                    continue
                try:
                    shape = _kerb_envelope(record) if label == screen_state else _shape(record)
                    shapes[(label, key)] = shape
                    if shape is None:
                        continue
                    if shape.conservative:
                        conservative.add(record.owner)
                    for zone in required:
                        if _shape_intersects(shape, polygons[zone["id"]]):
                            affected.add(zone["id"])
                    if selected and not (walk and key in walk["leaves"]) and not _shape_inside(shape, polygons[selected["id"]]):
                        _problem(report, ZoneError("zone_outside_boundary", "Changed geometry or its proved paint envelope leaves the selected work boundary"),
                                 zone_id=selected["id"], object_id=record.owner, state=label)
                except (ValueError, TypeError, ArithmeticError) as error:
                    _problem(report, error, object_id=record.owner, state=label)
        if affected and selected is None:
            _problem(report, ZoneError("zone_required", "This edit affects a required work zone; declare its id/code in request.zone_id"), zone_ids=sorted(affected))
        elif selected and affected - {selected["id"]}:
            _problem(report, ZoneError("zone_scope", "The edit also affects another required work zone"), zone_ids=sorted(affected - {selected["id"]}))

        for identity, anchor_records in new_footprints.items():
            for key in sorted(changed & new.keys()):
                record = new[key]
                if record.element in set(after.resolve(identity).iter()) or not record.visible:
                    continue
                # Existing intentional overpaint is not retroactively called a
                # new collision merely because its colour changed.
                old_record = old.get(key)
                same_footprint = old_record is not None and before.signature(old_record, geometry_only=True) == after.signature(record, geometry_only=True)
                crossed_order = old_record is not None and any(
                    old_record.order < old_anchor.order and record.order > new_anchor.order
                    for old_anchor, new_anchor in zip(old_footprints[identity], anchor_records))
                if same_footprint and not crossed_order:
                    continue
                try:
                    shape = shapes.get(("after", key)) or _shape(record)
                    if shape is None:
                        continue
                    for anchor in anchor_records:
                        if record.order <= anchor.order:
                            continue  # Underpainting cannot cover this anchor.
                        protected = _shape(anchor)
                        if protected and _shapes_overlap(shape, protected):
                            _problem(report, ZoneError("zone_protected_footprint", "New or changed paint would cover a protected footprint"),
                                     object_id=record.owner, protected_object_id=identity)
                            break
                except (ValueError, TypeError, ArithmeticError) as error:
                    _problem(report, error, object_id=record.owner, protected_object_id=identity)
        report.update(selected_zone_id=selected["id"] if selected else None,
                      affected_zone_ids=sorted(affected), changed_shape_count=len(changed),
                      required_zone_count=len(required))
        if appearance:
            report["affected_zones_evaluated"] = False
            report["exact_appearance_exception"] = {key: value for key, value in appearance.items() if key != "keys"}
            report["warnings"].append({"code": "zone_exact_appearance_exception",
                "message": "Explicit appearance permission in the registry covers only this exact unzoned RGB transition. "
                           "All other SVG bytes are unchanged; screen-space containment and affected zones were not inferred. "
                           "The ordinary patch approval gate still applies.",
                "policy_id": appearance["policy_id"]})
        if conservative:
            report["warnings"].append({"code": "zone_conservative_envelope",
                                       "message": "Analytic enclosing rectangles or stroke envelopes were used; passing proves containment of that enclosure.",
                                       "object_count": len(conservative)})
    except (ValueError, TypeError, ArithmeticError) as error:
        _problem(report, error)
    report["checks"]["zone_guards"] = report["ok"]
    return report
