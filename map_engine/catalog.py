"""Read-only semantic/spatial catalog derived from the authoritative SVG.

Registry entries contain descriptions and provenance, never a second copy of
object coordinates. Retired registry entries are reported, not resurrected.
References use SVG IDs; definition dependents use object IDs or ``def:<id>``.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET

from .geometry import (IDENTITY, GeometryError, bbox_intersects, compose,
                       element_geometry, element_style, local_name, parse_transform)


class CatalogError(ValueError):
    """Invalid SVG, registry, reference, or catalog request."""


_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)
_DEFINITION_TAGS = {"defs", "clipPath", "mask", "pattern", "marker", "symbol",
                    "linearGradient", "radialGradient", "filter"}
_ADDRESSABLE_TAGS = {"g", "path", "polygon", "polyline", "rect", "circle", "ellipse", "line"}
_COMPACT_KEYS = ("id", "name", "kind", "zone_ids", "bbox", "source_status",
                 "bounds_conservative", "is_container")


def normalize_query(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value).casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.findall(r"\w+", value, flags=re.UNICODE))


def _bbox(value, label="bbox") -> list[float]:
    if not isinstance(value, (list, tuple)) or len(value) != 4:
        raise CatalogError(f"{label} must contain four coordinates [minx,miny,maxx,maxy]")
    try:
        box = [float(coordinate) for coordinate in value]
    except (TypeError, ValueError) as error:
        raise CatalogError(f"Invalid {label}") from error
    if not all(map(math.isfinite, box)) or box[0] > box[2] or box[1] > box[3]:
        raise CatalogError(f"Invalid {label}: finite, ordered coordinates are required")
    return box


def _registry(raw: dict | None) -> dict:
    if raw is None:
        return {"schema_version": 1, "objects": {}, "zones": [], "source": {}}
    if not isinstance(raw, dict) or raw.get("schema_version", 1) != 1:
        raise CatalogError("Registry must be an object with schema_version 1")
    if not isinstance(raw.get("source", {}), dict):
        raise CatalogError("Registry source must be an object")
    if not isinstance(raw.get("objects", {}), dict):
        raise CatalogError("Registry objects must be keyed by stable object ID")
    for identifier, record in raw.get("objects", {}).items():
        if not isinstance(identifier, str) or not isinstance(record, dict):
            raise CatalogError("Invalid object metadata record")
        aliases = record.get("aliases", [])
        if not isinstance(aliases, list) or not all(isinstance(alias, str) for alias in aliases):
            raise CatalogError(f"Aliases must be a list of strings: {identifier}")
    if not isinstance(raw.get("zones", []), list):
        raise CatalogError("Registry zones must be a list")
    seen = set()
    for zone in raw.get("zones", []):
        if not isinstance(zone, dict) or not isinstance(zone.get("id"), str) or not zone["id"]:
            raise CatalogError("Every zone needs a stable string ID")
        if zone["id"] in seen:
            raise CatalogError(f"Duplicate zone ID: {zone['id']}")
        seen.add(zone["id"])
        _bbox(zone.get("bbox"), f"zone {zone['id']} bbox")
        if not isinstance(zone.get("aliases", []), list):
            raise CatalogError(f"Zone aliases must be a list: {zone['id']}")
    return raw


def _references(element: ET.Element) -> set[str]:
    result = set()
    for key, value in element.attrib.items():
        attribute = local_name(key).lower()
        if attribute.startswith("on"):
            raise CatalogError(f"Event handler attribute is forbidden: {key}")
        if attribute == "href":
            target = value.strip()
            if not target.startswith("#") or len(target) == 1:
                raise CatalogError(f"External or empty href is forbidden: {value!r}")
            result.add(target[1:])
        matches = list(_URL.finditer(value))
        if value.lower().count("url(") != len(matches):
            raise CatalogError(f"Malformed SVG URL reference: {value!r}")
        for match in matches:
            target = match.group(2).strip()
            if not target.startswith("#") or len(target) == 1:
                raise CatalogError(f"External or empty URL reference is forbidden: {target!r}")
            result.add(target[1:])
    return result


def _parse_svg(svg_bytes: bytes | str):
    if isinstance(svg_bytes, str):
        svg_bytes = svg_bytes.encode("utf-8")
    if not isinstance(svg_bytes, bytes):
        raise CatalogError("SVG input must be bytes or text")
    try:
        svg_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CatalogError("Map SVG must use UTF-8 encoding") from error
    if b"\x00" in svg_bytes:
        raise CatalogError("Map SVG must use UTF-8 encoding without NUL characters")
    if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", svg_bytes, flags=re.IGNORECASE):
        raise CatalogError("DTD and entity declarations are forbidden")
    try:
        root = ET.fromstring(svg_bytes)
    except ET.ParseError as error:
        raise CatalogError(f"Invalid SVG XML: {error}") from error
    if local_name(root.tag) != "svg":
        raise CatalogError("Document root must be <svg>")
    svg_ids, object_ids, direct_references = {}, {}, {}
    for element in root.iter():
        tag = local_name(element.tag)
        if tag.lower() in {"script", "foreignobject"}:
            raise CatalogError(f"Forbidden SVG element: {tag}")
        try:
            # Definitions are deliberately skipped by the geometry walk, but
            # must follow the same paint-only CSS rule as visible objects.
            element_style(element)
        except GeometryError as error:
            raise CatalogError(f"Invalid SVG presentation in <{tag}>: {error}") from error
        for attribute, index in (("id", svg_ids), ("data-object-id", object_ids)):
            if attribute in element.attrib:
                identifier = element.get(attribute)
                if not identifier or identifier != identifier.strip():
                    raise CatalogError(f"Empty or whitespace-padded {attribute}")
                if identifier in index:
                    raise CatalogError(f"Duplicate {attribute}: {identifier}")
                index[identifier] = element
        direct_references[element] = _references(element)
    missing = sorted({target for refs in direct_references.values() for target in refs}
                     - set(svg_ids))
    if missing:
        raise CatalogError("Missing SVG reference IDs: " + ", ".join(missing))
    if not object_ids:
        raise CatalogError("Map SVG must contain at least one non-empty data-object-id")
    return svg_bytes, root, svg_ids, object_ids, direct_references


def _view_box(root: ET.Element) -> list[float] | None:
    if root.get("viewBox") is None:
        return None
    try:
        values = [float(value) for value in re.split(r"[\s,]+", root.get("viewBox").strip())]
    except ValueError as error:
        raise CatalogError("Invalid SVG viewBox") from error
    if len(values) != 4 or not all(map(math.isfinite, values)) or values[2] <= 0 or values[3] <= 0:
        raise CatalogError("SVG viewBox needs x, y and positive width/height")
    return values


def _metadata(root: ET.Element) -> dict:
    for element in root:
        if local_name(element.tag) == "metadata":
            try:
                value = json.loads("".join(element.itertext()))
            except (ValueError, TypeError):
                continue
            if isinstance(value, dict):
                return value
    return {}


def _title(element: ET.Element) -> str | None:
    if element.get("aria-label"):
        return element.get("aria-label").strip()
    for descendant in element.iter():
        if local_name(descendant.tag) == "title":
            text = " ".join("".join(descendant.itertext()).split())
            if text:
                return text
    return None


def _source_value(element: ET.Element, record: dict):
    value = element.get("data-source")
    if value is None:
        return record.get("source")
    try:
        return json.loads(value)
    except ValueError:
        return value


def _walk(root: ET.Element):
    """Yield the parent context without applying a child's own transform twice."""
    def walk(element, parent_matrix, inherited, ancestors, in_definitions, in_object):
        tag = local_name(element.tag)
        now_definitions = in_definitions or tag in _DEFINITION_TAGS
        yield element, parent_matrix, inherited, ancestors, now_definitions, in_object
        matrix = compose(parent_matrix, parse_transform(element.get("transform")))
        style = element_style(element, inherited) if not now_definitions else inherited
        for child in element:
            yield from walk(child, matrix, style, (*ancestors, element), now_definitions,
                            in_object or bool(element.get("data-object-id")))
    yield from walk(root, IDENTITY, {}, (), False, False)


def catalog_from_svg(svg_bytes: bytes | str, registry: dict | None = None) -> dict:
    """Build/validate a candidate catalog without writing the authoritative file."""
    registry = _registry(registry)
    data, root, svg_ids, _, direct_refs = _parse_svg(svg_bytes)
    try:
        document_geometry = element_geometry(root)
    except GeometryError as error:
        raise CatalogError(f"Unsupported or invalid document geometry: {error}") from error
    registered = registry.get("objects", {})
    # Exact work-area bounds come from the same SVG as the drawing. Legacy
    # windows remain useful search candidates, never permission to edit.
    from .zones import resolve_zones
    zones = resolve_zones(data, registry)
    try:
        contexts = list(_walk(root))
    except GeometryError as error:
        raise CatalogError(f"Invalid SVG transform or presentation: {error}") from error
    candidates = []
    definitions = []
    for element, matrix, inherited, ancestors, in_defs, in_object in contexts:
        tag = local_name(element.tag)
        if in_defs:
            if element.get("id"):
                definitions.append(element)
            continue
        identifier = element.get("data-object-id")
        hidden_by_ancestor = any(element_style(ancestor).get("display") == "none"
                                 or element_style(ancestor).get("opacity") in ("0", "0.0")
                                 for ancestor in ancestors)
        own_style = element_style(element, inherited) if not in_defs else {}
        hidden = (hidden_by_ancestor or own_style.get("display") == "none"
                  or own_style.get("opacity") in ("0", "0.0"))
        if not identifier and not hidden and not in_object and element.get("id") and tag in _ADDRESSABLE_TAGS:
            identifier = "svg:" + element.get("id")
        if identifier:
            candidates.append((identifier, element, matrix, inherited, ancestors))
    identifiers = [candidate[0] for candidate in candidates]
    if len(set(identifiers)) != len(identifiers):
        raise CatalogError("An object ID collides with a supplementary svg:<id> address")
    candidate_elements = {entry[1] for entry in candidates}
    by_id, target_owners = {}, {}
    objects = []
    for identifier, element, matrix, inherited, ancestors in candidates:
        record = registered.get(identifier, {})
        inherited_refs = set().union(*(direct_refs[ancestor] for ancestor in ancestors))
        references = inherited_refs | set().union(*(direct_refs[child] for child in element.iter()))
        ancestor_warnings = set()
        for ancestor in ancestors:
            style = element_style(ancestor)
            for effect in ("clip-path", "mask", "filter"):
                if style.get(effect, "none") != "none":
                    ancestor_warnings.add(f"{effect}: geometric bounds are before this visual effect")
        try:
            geometry = element_geometry(element, matrix, inherited_style=inherited,
                                        ancestor_warnings=ancestor_warnings)
        except GeometryError as error:
            raise CatalogError(f"Cannot bound {identifier}: {error}") from error
        if any(element_style(ancestor).get("display") == "none"
               or element_style(ancestor).get("opacity") in ("0", "0.0") for ancestor in ancestors):
            geometry["bbox"] = None
        kind = (element.get("data-kind") or record.get("kind")
                or ("building" if identifier.startswith("auto-building-") else local_name(element.tag)))
        is_container = (kind == "layer" or any(child in candidate_elements for child in
                                               element.iter() if child is not element))
        obj = {
            "id": identifier,
            "svg_id": element.get("id"),
            "element_tag": local_name(element.tag),
            "name": element.get("data-name") or record.get("name") or _title(element) or identifier,
            "kind": kind,
            "aliases": list(record.get("aliases", [])),
            "notes": record.get("notes", ""),
            "source": _source_value(element, record),
            "source_status": element.get("data-source-status") or record.get("status", "needs-verification"),
            "zone_ids": [zone["id"] for zone in zones if bbox_intersects(geometry["bbox"], zone["bbox"])],
            "bbox": geometry["bbox"],
            "bounds_conservative": geometry["conservative"],
            "bounds_warnings": geometry["warnings"],
            "bounds_basis": geometry["basis"],
            "references": sorted(references),
            "dependents": [],
            "is_container": is_container,
            "is_supplementary": not bool(element.get("data-object-id")),
        }
        objects.append(obj)
        by_id[identifier] = obj
        # A more deeply nested object replaces its parent's ownership below.
        for child in element.iter():
            if child.get("id"):
                target_owners[child.get("id")] = identifier
    definition_records = []
    for element in definitions:
        identifier = element.get("id")
        references = set().union(*(direct_refs[child] for child in element.iter()))
        record = {"id": identifier, "catalog_id": "def:"+identifier,
                  "kind": local_name(element.tag), "references": sorted(references),
                  "dependents": []}
        definition_records.append(record)
        by_id[record["catalog_id"]] = record
        target_owners[identifier] = record["catalog_id"]
    for source in [*objects, *definition_records]:
        source_id = source.get("catalog_id", source["id"])
        for target in source["references"]:
            owner = target_owners.get(target)
            if owner in by_id and owner != source_id:
                by_id[owner]["dependents"].append(source_id)
    for record in by_id.values():
        record["dependents"] = sorted(set(record["dependents"]))
    metadata = _metadata(root)
    source = registry.get("source", {})
    retired = sorted(set(registered) - set(identifiers))
    warnings = ([f"{len(retired)} retired registry entries are absent from the current SVG"]
                if retired else [])
    return {
        "schema_version": 1,
        "map_hash": hashlib.sha256(data).hexdigest(),
        "view_box": _view_box(root),
        "geometry_bbox": document_geometry["bbox"],
        "origin": metadata.get("origin", source.get("origin")),
        "units": metadata.get("units", source.get("units", "unknown")),
        "coordinate_system": metadata.get("coordinateSystem", source.get("coordinate_system")),
        "source_path": source.get("path", "planas/map.svg"),
        "objects": objects,
        "definitions": definition_records,
        "zones": zones,
        "warnings": warnings,
        "retired_registry_ids": retired,
        "counts": {"objects": len(objects), "data_objects": sum(not o["is_supplementary"] for o in objects),
                   "supplementary": sum(o["is_supplementary"] for o in objects),
                   "definitions": len(definition_records)},
    }


def _source_inputs(repo: Path):
    repo = Path(repo).resolve()
    registry_path = repo / "map_engine" / "registry.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else None
    except (OSError, ValueError) as error:
        raise CatalogError(f"Cannot read registry: {error}") from error
    registry = _registry(registry)
    source = registry.get("source", {})
    if not isinstance(source, dict) or not isinstance(source.get("path", "planas/map.svg"), str):
        raise CatalogError("Registry source.path must be a repository-relative path")
    path = (repo / source.get("path", "planas/map.svg")).resolve()
    if not path.is_relative_to(repo):
        raise CatalogError("Registry source.path must stay inside the repository")
    try:
        return path.read_bytes(), registry
    except OSError as error:
        raise CatalogError(f"Cannot read map source: {error}") from error


def load_catalog(repo: Path) -> dict:
    data, registry = _source_inputs(repo)
    return catalog_from_svg(data, registry)


def _limit(value: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise CatalogError("limit must be a non-negative integer")
    return value


def _compact(obj: dict) -> dict:
    return {key: obj[key] for key in _COMPACT_KEYS}


def find_objects(catalog: dict, query: str = "", zone: str | None = None,
                 bbox: list[float] | None = None, limit: int = 20) -> list[dict]:
    """Return small records, matching Lithuanian names with or without accents."""
    limit = _limit(limit)
    box = _bbox(bbox) if bbox is not None else None
    needle = normalize_query(query)
    selected_zones = None
    if zone is not None:
        zone_query = normalize_query(zone)
        selected_zones = {item["id"] for item in catalog.get("zones", []) if zone_query in
                          {normalize_query(value) for value in
                           [item["id"], item.get("code", ""), item.get("name", ""), *item.get("aliases", [])]}}
        if not selected_zones:
            raise CatalogError(f"Unknown zone: {zone}")
    matches = []
    for obj in catalog["objects"]:
        exact_id = query.strip() in (obj["id"], obj.get("svg_id")) if query.strip() else False
        if obj["is_container"] and not exact_id:
            continue
        if selected_zones is not None and not selected_zones.intersection(obj["zone_ids"]):
            continue
        if box is not None and not bbox_intersects(obj["bbox"], box):
            continue
        names = [obj["name"], *obj.get("aliases", [])]
        normalized_names = [normalize_query(value) for value in names]
        haystack = normalize_query(" ".join([obj["id"], obj["kind"], *names]))
        if needle and not exact_id and not all(token in haystack for token in needle.split()):
            continue
        rank = (0 if exact_id else 1 if needle and needle == normalized_names[0]
                else 2 if needle and needle in normalized_names else 3)
        matches.append((rank, obj["id"], obj))
    matches.sort(key=lambda result: result[:2])
    return [_compact(item[2]) for item in matches[:limit]]


def inspect_object(repo: Path, identifier: str) -> dict:
    """Return only the requested object's XML and its transformation context."""
    data, registry = _source_inputs(repo)
    catalog = catalog_from_svg(data, registry)
    _, root, svg_ids, object_ids, _ = _parse_svg(data)
    records = {record["id"]: record for record in catalog["objects"]}
    if identifier.startswith("def:"):
        definition_id = identifier[4:]
        record = next((item for item in catalog["definitions"] if item["id"] == definition_id), None)
        element = svg_ids.get(definition_id)
    else:
        record = records.get(identifier)
        element = object_ids.get(identifier)
        if element is None and identifier.startswith("svg:"):
            element = svg_ids.get(identifier[4:])
    if record is None or element is None:
        raise CatalogError(f"Unknown current map object: {identifier}")
    context = next(row for row in _walk(root) if row[0] is element)
    dependents = record.get("dependents", [])
    return {**record, "map_hash": catalog["map_hash"],
            "dependents": dependents[:20], "dependent_count": len(dependents),
            "dependents_truncated": len(dependents) > 20,
            "svg_fragment": ET.tostring(element, encoding="unicode"),
            "ancestor_transform": list(context[1]),
            "inherited_presentation": context[2],
            "reference_definitions": [
                {"id": definition["id"], "kind": definition["kind"],
                 "references": definition["references"],
                 "dependent_count": len(definition["dependents"])}
                for definition in catalog["definitions"] if definition["id"] in record["references"]]}


def context_for_bbox(catalog: dict, bbox: list[float], limit: int = 30) -> dict:
    """Select intersecting geometry and nearby objects within one output budget."""
    box = _bbox(bbox)
    limit = _limit(limit)
    margin = max(1., max(box[2]-box[0], box[3]-box[1]) * 0.15)
    neighborhood = [box[0]-margin, box[1]-margin, box[2]+margin, box[3]+margin]
    objects = [obj for obj in catalog["objects"] if not obj["is_container"] and obj["bbox"] is not None]
    selected = [obj for obj in objects if bbox_intersects(obj["bbox"], box)]
    selected_ids = {obj["id"] for obj in selected}
    neighbors = [obj for obj in objects if obj["id"] not in selected_ids
                 and bbox_intersects(obj["bbox"], neighborhood)]
    cx, cy = (box[0]+box[2])/2, (box[1]+box[3])/2

    def distance(obj):
        bounds = obj["bbox"]
        return (((bounds[0]+bounds[2])/2-cx)**2 + ((bounds[1]+bounds[3])/2-cy)**2, obj["id"])

    selected.sort(key=distance)
    neighbors.sort(key=distance)
    shown_selected = selected[:limit]
    shown_neighbors = neighbors[:max(0, limit-len(shown_selected))]
    truncation = {"selected": len(shown_selected) < len(selected),
                  "neighbors": len(shown_neighbors) < len(neighbors)}
    return {"map_hash": catalog["map_hash"], "bbox": box, "neighbor_bbox": neighborhood,
            "selected": [_compact(obj) for obj in shown_selected],
            "neighbors": [_compact(obj) for obj in shown_neighbors],
            "counts": {"selected": len(selected), "neighbors": len(neighbors),
                       "returned": len(shown_selected)+len(shown_neighbors)},
            "truncation": truncation, "truncated": any(truncation.values()),
            "selection_basis": "Geometric bbox intersection; clipping and stroke paint are not resolved"}
