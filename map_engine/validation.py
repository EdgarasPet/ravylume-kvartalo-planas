"""Validation gates for the authoritative SVG, with no legacy-editor dependency."""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
SOURCE_STATUSES = frozenset({"historical-source", "user-drawing", "proposal", "needs-verification"})
URL_REF = re.compile(r"url\(\s*['\"]?#([^\s)'\"]+)['\"]?\s*\)")
FORBIDDEN = {"script", "foreignobject", "iframe", "object", "embed", "audio", "video", "style", "animate", "animatetransform", "animatemotion", "set", "mpath", "discard"}


def validate_map(repo: Path, map_path: Path | None = None) -> dict:
    repo = Path(repo).resolve()
    path = Path(map_path) if map_path else repo / "planas/map.svg"
    report = {"ok": False, "source": str(path), "errors": [], "warnings": [], "checks": {}}

    def problem(code, message, object_id=None, warning=False):
        value = {"code": code, "message": message}
        if object_id:
            value["object_id"] = object_id
        report["warnings" if warning else "errors"].append(value)

    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        problem("source_read", str(exc))
        return report
    report["map_hash"] = hashlib.sha256(data).hexdigest()
    if re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.I):
        problem("xml_declaration", "DTD and entity declarations are not allowed")
        return report
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        problem("invalid_xml", str(exc))
        return report
    if root.tag != f"{{{SVG_NS}}}svg":
        problem("svg_root", "The source must have an SVG root with its namespace")
        return report
    report["checks"]["xml"] = True
    try:
        box = [float(v) for v in re.split(r"[\s,]+", root.get("viewBox", "").strip())]
        if len(box) != 4 or not all(math.isfinite(v) for v in box) or min(box[2:]) <= 0:
            raise ValueError("Invalid viewBox")
        report["view_box"] = box
    except ValueError:
        problem("view_box", "A finite viewBox with positive width and height is required")

    ids, objects, references = {}, {}, []
    numbers = {"x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "stroke-width", "opacity", "fill-opacity", "stroke-opacity"}
    for node in root.iter():
        tag = node.tag.rsplit("}", 1)[-1].lower()
        identity = node.get("data-object-id") or node.get("id")
        if not node.tag.startswith("{" + SVG_NS + "}"):
            problem("foreign_namespace", "All drawing elements must use the SVG namespace", identity)
        if tag in FORBIDDEN:
            problem("active_svg", f"Element {tag} is not permitted", identity)
        try:
            from .geometry import element_style
            element_style(node)
        except ValueError as exc:
            problem("unsupported_presentation", str(exc), identity)
        for key in ("id", "data-object-id"):
            value = node.get(key)
            if value is not None:
                target = ids if key == "id" else objects
                if not value.strip() or value in target:
                    problem("duplicate_id", f"Empty or duplicate {key}: {value!r}", identity)
                target[value] = node
        for attribute, value in node.attrib.items():
            local = attribute.rsplit("}", 1)[-1].lower()
            if attribute == "{http://www.w3.org/XML/1998/namespace}base":
                problem("external_resource", "xml:base is not permitted in the drawing", identity)
            if local.startswith("on"):
                problem("event_handler", f"Event attribute {attribute} is not permitted", identity)
            if local == "href":
                if value.startswith("#"):
                    references.append((identity, value[1:]))
                elif value.strip():
                    problem("external_resource", "External href is not allowed in the drawing", identity)
            for match in URL_REF.finditer(value):
                references.append((identity, match.group(1)))
            remainder = URL_REF.sub("", value)
            if re.search(r"url\s*\(|@import|expression\s*\(|javascript\s*:", remainder, re.I):
                problem("external_style", "Only local SVG references are allowed", identity)
            if local in numbers:
                numeric = re.sub(r"(?:px|%)$", "", value.strip())
                try:
                    number = float(numeric)
                    if not math.isfinite(number):
                        raise ValueError()
                    if local in {"r", "rx", "ry", "width", "height", "stroke-width"} and number < 0:
                        raise ValueError()
                except ValueError:
                    problem("invalid_number", f"Invalid {attribute}: {value!r}", identity)
    for owner, target in references:
        if target not in ids:
            problem("missing_reference", f"Missing SVG target #{target}", owner)
    if not objects:
        problem("empty_map", "At least one identified map object is required")
    report["object_count"] = len(objects)
    report["reference_count"] = len(references)
    report["checks"]["ids_and_references"] = not any(e["code"] in {"duplicate_id", "missing_reference", "empty_map"} for e in report["errors"])

    try:
        from .geometry import element_geometry
        geometry = element_geometry(root)
        bounds = geometry.get("bbox")
        if bounds is None or not all(math.isfinite(v) for v in bounds):
            problem("geometry_bounds", "The drawing has no finite visible geometry")
        report["geometry_bounds"] = bounds
        report["bounds_note"] = "World-coordinate geometry bounds; clipping and screen-space strokes can reduce or enlarge painted pixels."
        report["checks"]["geometry_parsing"] = bounds is not None
    except (ValueError, TypeError, ArithmeticError) as exc:
        problem("geometry_parsing", str(exc))
        report["checks"]["geometry_parsing"] = False

    registry_path = repo / "map_engine/registry.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problem("registry_read", str(exc))
        registry = {}
    metadata = registry.get("objects", {})
    missing_metadata = []
    for identity, node in objects.items():
        fallback = metadata.get(identity, {})
        invalid_fields = []
        for attribute, field in (("data-name", "name"), ("data-kind", "kind"),
                                 ("data-source-status", "status"), ("data-source", "source")):
            value = node.get(attribute, fallback.get(field))
            if field == "status":
                valid = isinstance(value, str) and value in SOURCE_STATUSES
            elif field in {"name", "kind"} or isinstance(value, str):
                valid = isinstance(value, str) and bool(value.strip())
            else:
                # Imported registry provenance is structured; new SVG
                # data-source values are explicit nonempty text attributes.
                valid = isinstance(value, dict) and bool(value)
            if not valid:
                invalid_fields.append(field)
        if invalid_fields:
            missing_metadata.append(identity)
            problem("object_metadata", "Missing or invalid semantic metadata: " + ", ".join(invalid_fields), identity)
    if missing_metadata:
        report["invalid_metadata_count"] = len(missing_metadata)
    report["checks"]["semantic_coverage"] = not missing_metadata
    for material in registry.get("materials", []):
        for identity in material.get("definition_ids", []):
            if identity not in ids:
                problem("material_definition", f"Material {material.get('id')} refers to missing #{identity}")
    for constraint in registry.get("constraints", []):
        kind = constraint.get("type", constraint.get("check"))
        if constraint.get("enforcement") in {"advisory", "report-only"} or constraint.get("enforced") is False:
            continue
        if kind in ("object_exists", "required_object"):
            identity = constraint.get("object_id")
            if identity not in objects and not (str(identity).startswith("svg:") and identity[4:] in ids):
                problem("constraint", f"Required object missing: {identity}")
        elif kind in ("definition_exists", "reference_exists"):
            identity = constraint.get("definition_id", constraint.get("id_ref"))
            if identity not in ids:
                problem("constraint", f"Required definition missing: {identity}")
        elif kind:
            problem("advisory_constraint", f"Constraint {constraint.get('id', kind)} is descriptive, not an automatically proven spatial relationship", warning=True)
    report["checks"]["materials"] = not any(e["code"] == "material_definition" for e in report["errors"])
    report["checks"]["source_safety"] = not any(e["code"] in {"active_svg", "foreign_namespace", "unsupported_presentation", "event_handler", "external_resource", "external_style", "invalid_number"} for e in report["errors"])
    from .zones import validate_zone_metadata
    zones = validate_zone_metadata(data, registry)
    report["errors"].extend(zones["errors"])
    report["warnings"].extend(zones["warnings"])
    report["checks"]["zones"] = zones["checks"]
    report["zone_count"] = zones.get("zone_count", 0)
    report["required_zone_count"] = zones.get("required_zone_count", 0)
    report["ok"] = not report["errors"]
    report["limits"] = ["This validates drawing integrity, not the current real-world position of every feature.", "Geographic gaps and overlaps need explicit local constraints and a before/after visual review; ordinary roof/paint/surface overlaps are intentional."] + zones["limits"]
    return report
