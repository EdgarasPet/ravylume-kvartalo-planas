"""Deterministic vector review exports. Never writes the authoritative drawing."""
from __future__ import annotations

import copy
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from .catalog import load_catalog
from .geometry import bbox_intersects


def checked_output_path(repo: Path, destination: Path) -> Path:
    """Generated output cannot overwrite project sources or an unrelated file."""
    repo = Path(repo).resolve()
    destination = Path(destination).resolve()
    try:
        relative = destination.relative_to(repo)
    except ValueError:
        if destination.exists():
            raise ValueError("An export cannot overwrite an existing external file; choose a fresh path")
    else:
        if not relative.parts or relative.parts[0] != ".map-work":
            raise ValueError("Generated files inside the project belong under .map-work; source and policy files are protected")
    return destination


def export_view(repo: Path, destination: Path, bbox=None, object_ids=None, map_path=None, size=1000):
    repo = Path(repo).resolve()
    source = Path(map_path) if map_path else repo / "planas/map.svg"
    destination = checked_output_path(repo, destination)
    if destination == source.resolve():
        raise ValueError("A review export cannot overwrite its input drawing")
    if size < 100 or size > 10000:
        raise ValueError("Review image size must be between 100 and 10000 pixels")
    tree = ET.parse(source)
    root = tree.getroot()
    if bbox is None:
        x, y, w, h = map(float, root.get("viewBox").split())
        bbox = [x, y, x + w, y + h]
    bbox = list(map(float, bbox))
    if len(bbox) != 4 or not all(math.isfinite(v) for v in bbox) or bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
        raise ValueError("A finite, positive-area review box is required")
    # With a draft source retain all its contents: its catalog may differ from live.
    # The live export can safely remove unrelated object groups before rendering.
    selected = None
    if map_path is None:
        catalog = load_catalog(repo)
        selected = set(object_ids if object_ids is not None else [o["id"] for o in catalog["objects"] if not o.get("is_container") and (o.get("bounds_conservative") or (o.get("bbox") and bbox_intersects(o["bbox"], bbox)))])
        containers = {o["id"] for o in catalog["objects"] if o.get("is_container")}
        for parent in list(root.iter()):
            for child in list(parent):
                identity = child.get("data-object-id")
                if identity is None and child.get("id"):
                    key = "svg:" + child.get("id")
                    if any(o["id"] == key for o in catalog["objects"]):
                        identity = key
                if identity and identity not in containers and identity not in selected:
                    parent.remove(child)
    # Keep shared definitions and repair references to definitions that lived
    # inside an omitted object, without copying unrelated geometry.
    original = ET.parse(source).getroot()
    original_ids = {n.get("id"): n for n in original.iter() if n.get("id")}
    defs = root.find("{http://www.w3.org/2000/svg}defs")
    if defs is None:
        defs = ET.SubElement(root, "{http://www.w3.org/2000/svg}defs")
    reference = re.compile(r"url\(\s*['\"]?#([^\s)'\"]+)['\"]?\s*\)")
    def refs(node):
        values = set()
        for n in node.iter():
            for key, value in n.attrib.items():
                values.update(reference.findall(value))
                if key.rsplit("}", 1)[-1] == "href" and value.startswith("#"):
                    values.add(value[1:])
        return values
    for _ in range(len(original_ids) + 1):
        present = {n.get("id") for n in root.iter() if n.get("id")}
        missing = refs(root) - present
        if not missing:
            break
        for identity in missing:
            node = original_ids.get(identity)
            if node is None or node.tag.rsplit("}", 1)[-1] not in {"clipPath", "pattern", "linearGradient", "radialGradient", "marker", "filter", "mask", "symbol"}:
                raise ValueError(f"Review has an unresolved definition: {identity}")
            defs.append(copy.deepcopy(node))
    width, height = bbox[2] - bbox[0], bbox[3] - bbox[1]
    root.set("viewBox", " ".join(format(v, ".12g") for v in (bbox[0], bbox[1], width, height)))
    root.set("width", format(size * width / max(width, height), ".8g"))
    root.set("height", format(size * height / max(width, height), ".8g"))
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    destination.parent.mkdir(parents=True, exist_ok=True)
    tree.write(destination, encoding="utf-8", xml_declaration=True)
    return {"path": str(destination), "bbox": bbox, "selected_count": len(selected) if selected is not None else None, "source_unchanged": True}
