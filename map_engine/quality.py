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


def check_opening_axes(root, emit, records=None):
    """Check the same jamb-to-jamb axis used to display a door."""
    from .geometry import IDENTITY, compose, parse_transform, transform_point
    from .zones import ZoneError, _linear_paths, _point_segment_distance

    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    adopted = any("data-door-axis" in g.attrib or "data-door-profile" in g.attrib for g in groups.values())
    if not adopted:
        return {"opening_axes": 0, "mounted_openings": 0}
    # A standalone symbol sheet has no walls. In a plan which uses host
    # references, dropping the reference must not silently disable the check.
    require_host = any("data-host-building" in g.attrib for g in groups.values())
    parents = {child: parent for parent in root.iter() for child in parent}
    def world_matrix(node):
        matrix = IDENTITY
        while node is not None:
            matrix = compose(parse_transform(node.get("transform")), matrix)
            node = parents.get(node)
        return matrix

    walls = {}
    spans = {}
    count = mounted = 0
    for key, group in groups.items():
        raw, profile = group.get("data-door-axis"), group.get("data-door-profile")
        if raw is None and profile is None:
            role = group.get("data-render-role", "")
            physical = (group.get("data-kind") in ("door", "entrance")
                        or key.endswith("-door") or role in ("schematic-sliding-entrance",
                        "schematic-service-opening", "schematic-loading-opening", "schematic-technical-threshold"))
            if (physical and group.get("data-kind") != "annotation" and group.get("display") != "none"
                    and group.get("visibility") != "hidden"):
                box = element_bounds(group) or (0, 0)
                emit("access.axis_missing", [key], box[0], box[1], "Anga dar neturi bendros staktos ašies.", "error")
            continue
        try:
            x, y, x2, y2 = map(float, (raw or "").split())
            if not all(map(math.isfinite, (x, y, x2, y2))) or math.hypot(x2-x, y2-y) <= 0:
                raise ValueError
        except ValueError:
            box = element_bounds(group) or (0, 0)
            emit("access.axis", [key], box[0], box[1], "Durų ašiai reikia dviejų skirtingų staktos galų.", "error")
            continue
        matrix = world_matrix(group)
        (x, y), (x2, y2) = (transform_point(matrix, p) for p in ((x, y), (x2, y2)))
        mid = ((x+x2)/2, (y+y2)/2)
        if not math.isfinite(math.hypot(x2-x, y2-y)) or (x, y) == (x2, y2):
            emit("access.axis", [key], 0, 0, "Po transformacijos neliko tinkamos durų ašies.", "error")
            continue
        if profile not in ("plain", "covered", "sliding", "loading") or group.get("data-door-arrow-side", "1") not in ("1", "-1"):
            emit("access.profile", [key], *mid, "Neatpažintas angos vaizdavimo būdas.", "error")
            continue
        count += 1
        # A covered entrance meets the *inner* edge of the porch/stair,
        # not the roof perimeter. Reuse its existing data-opening link.
        recess = next((p.get("data-opening") for p in group.iter() if p.get("data-opening")), None)
        covered = profile == "covered" and recess is not None
        host = recess if covered else group.get("data-host-building")
        if records is not None:
            records[key] = dict(id=key, profile=profile, host=host, mounted=False,
                                axis=[round(v, 6) for v in (x, y, x2, y2)],
                                width=round(math.hypot(x2-x, y2-y), 4),
                                x=round(mid[0], 5), y=round(mid[1], 5),
                                source=group.get("data-source-status", "unverified"))
        if not host:
            if require_host:
                emit("access.host_missing", [key], *mid, "Durys nesusietos su siena arba įėjimo įduba.", "error")
            continue
        ref = (host, covered)
        if ref not in walls:
            building = groups.get(host)
            if covered and building is not None:
                building = next((p for p in building.iter() if p.get("data-hidden-part")
                                 in {"recess", "coveredStair"}), None)
            path = next((p for p in building if p.tag.rsplit("}", 1)[-1] == "path"), None) if building is not None else None
            try:
                rings = _linear_paths(path.get("d", "")) if path is not None else []
            except ZoneError:
                rings = []
            matrix = world_matrix(path)
            walls[ref] = [(transform_point(matrix, a), transform_point(matrix, b))
                           for points, closed in rings if closed
                           for a, b in zip(points, points[1:] + points[:1]) if a != b]
        # Both ends must lie on the same segment, including at a corner.
        edge = next(((a, b) for a, b in walls[ref] if
                     max(_point_segment_distance(point, a, b) for point in [(x, y), (x2, y2)]) <= .012), None)
        if not edge:
            emit("access.mount", [key, host], *mid, "Staktos galai nesutampa su viena sienos arba įdubos briauna.", "error")
            continue
        mounted += 1
        if records is not None:
            records[key]["mounted"] = True
        # Compare metric intervals on the shared wall, even if an imported
        # door was drawn in reverse or sits slightly off the wall centreline.
        (ax, ay), (bx, by) = edge
        length = math.hypot(bx-ax, by-ay)
        dx, dy = (bx-ax)/length, (by-ay)/length
        lo, hi = sorted((px-ax)*dx + (py-ay)*dy for px, py in [(x, y), (x2, y2)])
        neighbours = spans.setdefault((ref, edge), [])
        for start, end, other in neighbours:
            left, right = max(lo, start), min(hi, end)
            if right - left > .012:
                pos = (left+right)/2
                emit("access.overlap", [key, other], ax+pos*dx, ay+pos*dy,
                     "Dvi angos užima tą pačią sienos dalį.", "error")
        neighbours.append((lo, hi, key))
    return {"opening_axes": count, "mounted_openings": mounted}


def check_objects(root, emit, registry):
    """Use only untransformed, simple footprints as access references."""
    from shapely.geometry import Point, Polygon
    from shapely.strtree import STRtree

    buildings, doors = [], []
    aligned_symbols = 0
    for group in root.iter():
        key = group.get("data-object-id")
        if not key:
            continue
        kind = group.get("data-kind") or registry.get(key, {}).get("kind")
        role = group.get("data-render-role")
        door_symbol = kind in {"door", "entrance"} or key.startswith("door-") or key.endswith("-door")
        if (door_symbol and kind != "annotation" and role not in {"editor-annotation", "schematic-loading-opening"}
                and group.get("display") != "none" and group.get("visibility") != "hidden"):
            # The viewer replaces imported geometry with the jamb axis.
            # A hidden legacy symbol is not evidence of the rendered position.
            if group.get("data-door-axis"):
                aligned_symbols += 1
            elif bounds := element_bounds(group):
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
    return {"door_symbols": len(doors) + aligned_symbols, "simple_footprints": len(buildings)}


def check_paint(root, emit):
    """Screen paint independently of parking assignment, including cycle strips."""
    from shapely import STRtree
    from . import accessible_marking
    from .parking_quality import _groups, _parts

    shapes = []
    for group in _groups(root):
        owner = group.get("data-object-id")
        for node in group:
            if accessible_marking.is_part(node):
                shapes.extend((owner, part) for part in accessible_marking.paint_parts(node))
                continue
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
            if j <= i:
                continue
            shared = poly.intersection(shape)
            if shared.area >= .90 * max(poly.area, shape.area):
                pos = shared.representative_point()
                emit("marking.duplicate", [key, other], pos.x, pos.y,
                     "Du ženklinimo elementai sutampa bent 90 %. Patikrinkite sluoksnius.")
    return len(shapes)


def audit(data, registry=None):
    from . import (accessible_marking, corridor_quality, curve_quality, edge_quality, entrance_quality,
                   parking_quality, path_widths, surface_quality, walk_routes)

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
    openings, approaches = {}, []
    coverage.update(check_opening_axes(root, emit, openings))
    for key, entry in openings.items():
        if entry["source"] == "unverified":
            entry["source"] = (registry or {}).get("objects", {}).get(key, {}).get("status", "unverified")
    coverage["entrances"] = entrance_quality.scan(root, emit, approaches)
    coverage["stair_rails"] = entrance_quality.scan_rails(root, emit)
    for approach in approaches:
        if approach.key in openings:
            openings[approach.key].update(status=approach.status, detail=approach.detail,
                                          surfaces=list(approach.surfaces))
    coverage["routes"], coverage["routes_no_steps"], landings = walk_routes.scan(
        root, approaches, openings, (registry or {}).get("objects", {}), emit)
    coverage["paint_shapes"] = check_paint(root, emit)
    coverage["accessible_symbols"] = accessible_marking.scan(root, emit)
    for name, module in (("edge", edge_quality), ("surface", surface_quality), ("parking", parking_quality),
                         ("curves", curve_quality), ("corridors", corridor_quality)):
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
            "review": counts["review"], "issues": issues, "openings": list(openings.values()),
            "landings": landings}


def compare(previous, current):
    old = {item["id"] for item in previous["issues"]}
    new = {item["id"] for item in current["issues"]}
    def counts(report):
        for key, value in report.get("coverage", {}).items():
            if isinstance(value, dict):
                for name, count in value.items():
                    if key == "entrances" and name in {"gaps", "ambiguous", "unsupported"}:
                        continue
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
