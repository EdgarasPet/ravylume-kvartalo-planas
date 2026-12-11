"""Read-only metric plan audit shared by draft review, the CLI and Pages."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from .geometry import element_bounds

GROUPS = {"edge": "Bortai", "surface": "Dangos", "parking": "Stovėjimas",
          "access": "Pastatai ir prieigos", "drawing": "Brėžinys", "marking": "Linijos ir simboliai"}


def check_objects(root, emit, registry):
    """Use only untransformed, simple footprints as access references."""
    from shapely.geometry import Point, Polygon
    from shapely.strtree import STRtree

    buildings, doors = [], []
    for group in root.iter():
        key = group.get("data-object-id")
        if not key:
            continue
        kind = group.get("data-kind") or registry.get(key, {}).get("kind")
        role = group.get("data-render-role")
        door_symbol = kind in {"door", "entrance"} or key.startswith("door-") or key.endswith("-door")
        if (door_symbol and kind != "annotation" and role not in {"editor-annotation", "schematic-loading-opening"}
                and group.get("display") != "none" and group.get("visibility") != "hidden"):
            bounds = element_bounds(group)
            if bounds:
                x, y, x1, y1 = bounds
                doors.append((key, Point((x+x1)/2, (y+y1)/2)))
        if kind == "building" and "transform" not in group.attrib:
            for path in group:
                data = path.get("d", "").strip()
                if (path.get("transform") or path.get("fill") == "none" or not data.endswith(("Z", "z"))
                        or data.count("M") != 1 or re.search("[a-zA-Z]", data[1:-1].replace("L", ""))):
                    continue
                coords = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", data)]
                if len(coords) >= 6 and len(coords) % 2 == 0:
                    footprint = Polygon(list(zip(coords[::2], coords[1::2])))
                    if footprint.is_valid and footprint.area > 5:
                        buildings.append(footprint)
        for node in group:
            if node.get("display") == "none" or node.get("visibility") == "hidden":
                continue
            if node.tag.rsplit("}", 1)[-1] == "path" and not node.get("d", "").strip():
                box = element_bounds(group)
                if box:
                    emit("drawing.empty", [key], box[0], box[1], "Tuščias kontūras. Patikrinkite objekto dalis.")
    if buildings:
        index = STRtree(buildings)
        for key, point in doors:
            dist = point.distance(buildings[index.nearest(point)])
            if dist > 1.0:
                emit("access.detached", [key], point.x, point.y,
                     f"Iki artimiausio atpažinto pastato {dist:.2f} m. Patikrinkite įėjimo vietą.")
    return {"door_symbols": len(doors), "simple_footprints": len(buildings)}


def check_paint(root, emit):
    """Screen paint independently of parking assignment, including cycle strips."""
    from shapely import STRtree
    from .parking_quality import _groups, _parts

    shapes = []
    for group in _groups(root):
        owner = group.get("data-object-id")
        for node in group:
            if not (node.get("data-paint-id") or group.get("data-kind") == "marking"
                    or owner.startswith("paint-")):
                continue
            if not node.get("d") or node.get("visibility") == "hidden":
                continue
            for poly in _parts(node):
                shapes.append((owner, poly))
                low, bottom, high, top = poly.bounds
                if max(high-low, top-bottom) < .09:
                    emit("marking.fragment", [owner], poly.centroid.x, poly.centroid.y,
                         "Ženklinimo fragmentas trumpesnis nei 9 cm. Patikrinkite linijos galą.")
    tree = STRtree([p for _, p in shapes])
    for i, (key, poly) in enumerate(shapes):
        for j in tree.query(poly, predicate="intersects"):
            other, shape = shapes[j]
            if j <= i or key == other:
                continue
            shared = poly.intersection(shape)
            if shared.area >= .90 * max(poly.area, shape.area):
                pos = shared.representative_point()
                emit("marking.duplicate", [key, other], pos.x, pos.y,
                     "Du ženklinimo elementai sutampa bent 90 %. Patikrinkite sluoksnius.")
    return len(shapes)


def audit(data, registry=None):
    from . import edge_quality, parking_quality, path_widths, surface_quality

    if re.search(br"<!\s*(DOCTYPE|ENTITY)\b", data, re.I):
        raise ValueError("Unsafe SVG declaration")
    root = ET.fromstring(data)
    findings = {}

    def emit(code, ids, x, y, message, severity="review"):
        family = code.split(".")[0].split("_")[0]
        if family not in GROUPS or severity not in ("review", "error") or not all(map(math.isfinite, (x, y))):
            raise ValueError(f"Invalid audit result {code}")
        ids = sorted(set(ids))
        x, y = round(float(x), 3), round(float(y), 3)
        token = json.dumps([code, ids, x, y], ensure_ascii=False)
        ident = sha256(token.encode()).hexdigest()[:20]
        findings[ident] = dict(id=ident, category=family, code=code, objects=ids,
                               x=x, y=y, message=message, severity=severity)

    coverage = check_objects(root, emit, (registry or {}).get("objects", {}))
    coverage["paint_shapes"] = check_paint(root, emit)
    for name, module in (("edge", edge_quality), ("surface", surface_quality), ("parking", parking_quality)):
        coverage[name] = module.scan(root, emit)
    walks = path_widths.profiles(root)
    coverage["walk_profiles"] = len(walks)
    for profile in walks:
        for step in profile["width_steps"]:
            emit("surface.walk_width_step", [profile["edge"], step["opposite_before"], step["opposite_after"]],
                 *step["at"], f"Tako plotis ties jungtimi keičiasi nuo {step['before']:.2f} iki "
                 f"{step['after']:.2f} m. Patikrinkite, ar praplatėjimas numatytas.")
    issues = sorted(findings.values(), key=lambda i: (i["severity"], i["category"], i["y"], i["x"], i["id"]))
    counts = Counter(i["severity"] for i in issues)
    return {"ok": not counts["error"], "map_hash": sha256(data).hexdigest(),
            "objects": sum(bool(g.get("data-object-id")) for g in root.iter()),
            "categories": GROUPS, "coverage": coverage, "errors": counts["error"],
            "review": counts["review"], "issues": issues}


def compare(previous, current):
    old = {item["id"] for item in previous["issues"]}
    new = {item["id"] for item in current["issues"]}
    def counts(report):
        for key, value in report.get("coverage", {}).items():
            if isinstance(value, dict):
                for name, count in value.items():
                    if isinstance(count, int) and name != "free_ends":
                        yield f"{key}.{name}", count
            elif isinstance(value, int):
                yield key, value

    after = dict(counts(current))
    lost = {key: count - after.get(key, 0) for key, count in counts(previous)
            if count > after.get(key, 0)}
    return {"coverage_reductions": lost, "added": [item for item in current["issues"] if item["id"] not in old],
            "resolved": sorted(old-new), "remaining": len(old & new)}


def run(repo: Path, draft=None):
    registry = json.loads((repo / "map_engine/registry.json").read_bytes())
    report = audit((repo / "planas/map.svg").read_bytes(), registry)
    if not draft:
        notes = repo / "map_engine/quality_reviews.json"
        if notes.exists():
            known = json.loads(notes.read_bytes()).get(report["map_hash"], {})
            for issue in report["issues"]:
                if issue["severity"] == "review" and issue["id"] in known:
                    issue["note"] = known[issue["id"]]
        return report
    from .patches import _draft_dir
    folder = _draft_dir(repo, draft)
    metadata = json.loads((folder / "draft.json").read_bytes())
    candidate = audit((folder / "candidate.svg").read_bytes(), registry)
    if metadata["candidate_hash"] != candidate["map_hash"] or metadata["base_hash"] != report["map_hash"]:
        raise ValueError("Draft or map changed. Regenerate the draft.")
    candidate["changes"] = compare(report, candidate)
    return candidate
