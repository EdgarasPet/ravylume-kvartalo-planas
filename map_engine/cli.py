"""Small, bounded commands for the RAVYLUME Map Engine."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value, repo=None):
    path = Path(path)
    if repo is not None:
        from .render import checked_output_path
        path = checked_output_path(repo, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temporary = handle.name
    os.replace(temporary, path)


def view_box_from_url(url):
    parsed = urlparse(url)
    params = parse_qs(parsed.fragment)
    value = params.get("view", [None])[0]
    if value is None:
        raise ValueError("The link has no #view=x,y,width,height camera. Read the current Chrome canvas viewBox instead.")
    box = [float(v) for v in value.split(",")]
    if len(box) != 4 or not all(math.isfinite(v) for v in box) or min(box[2:]) <= 0:
        raise ValueError("Invalid camera in the link")
    return box


def selected_zone(catalog, query):
    """Resolve one stable code, ID or unambiguous human name/alias."""
    from .catalog import normalize_query
    needle = normalize_query(query)
    matches = [zone for zone in catalog.get("zones", []) if needle in {
        normalize_query(value) for value in (
            zone["id"], zone.get("code", ""), zone.get("name", ""),
            *zone.get("aliases", [])) if value}]
    if len(matches) != 1:
        raise ValueError(f"Unknown or ambiguous zone: {query}")
    return matches[0]


def box_arguments(args, catalog):
    if getattr(args, "url", None):
        params = parse_qs(urlparse(args.url).fragment)
        if "view" not in params and params.get("zone"):
            return selected_zone(catalog, params["zone"][0])["bbox"]
        view = view_box_from_url(args.url)
        return [view[0], view[1], view[0] + view[2], view[1] + view[3]]
    if getattr(args, "view_box", None):
        x, y, w, h = args.view_box
        if w <= 0 or h <= 0:
            raise ValueError("ViewBox width and height must be positive")
        return [x, y, x + w, y + h]
    if getattr(args, "bbox", None):
        return args.bbox
    if getattr(args, "zone", None):
        return selected_zone(catalog, args.zone)["bbox"]
    raise ValueError("Provide --bbox, --view-box, --url, or --zone")


def _without_geometry(value):
    if isinstance(value, dict):
        return {k: _without_geometry(v) for k, v in value.items() if k not in {"xml", "fragment", "svg_fragment", "geometry_xml", "before_xml", "after_xml", "before", "after", "svg", "d", "boundary_points"}}
    if isinstance(value, list):
        return [_without_geometry(v) for v in value]
    return value


def run(args):
    repo = Path(args.repo).resolve()
    command = args.command
    if command == "automate":
        from .automation import run as automate
        if args.zone and not args.draft:
            raise ValueError("--zone is a validation boundary for --draft, not a scan filter")
        return automate(repo, draft=args.draft, check=args.check, zone=args.zone)
    if command == "entrances":
        from .entrance_inventory import inventory
        return inventory((repo / "planas/map.svg").read_bytes(), read_json(repo / "map_engine/registry.json"))
    if command == "topology":
        from .topology import Topology
        graph = Topology((repo / "planas/map.svg").read_bytes(), read_json(repo / "map_engine/registry.json"))
        if args.remnant_request:
            return dict(title="K51 · likutinė pėsčiųjų danga",
                        reason="Atskiri iki 20 mm pločio trikampiai visiškai virš važiuojamosios dangos. Patikrinti prieš taikymą.",
                        operations=[dict(op="remove_object", object_id=row["object_id"]) for row in graph.stray_walks()])
        return graph.report()
    if command == "quality":
        if args.cycle_request or args.cycle_profile:
            from .cycle_corridor import proposal
            result = proposal((repo / "planas/map.svg").read_bytes())
            return result[0 if args.cycle_request else 1]
        if args.walk_widths:
            from xml.etree import ElementTree
            from .path_widths import profiles
            return {"units": "m", "measurement": "kerb centre lines", "profiles":
                    profiles(ElementTree.parse(repo / "planas/map.svg").getroot())}
        if args.turn_request or args.kerb_request:
            zones = json.loads((repo / "map_engine/registry.json").read_bytes())["zones"]
            locked = {key for z in zones for field in ("protected_object_ids", "protected_footprint_ids")
                      for key in z.get(field, [])}
        if args.turn_request:
            from .shared_turns import request
            return request((repo / "planas/map.svg").read_bytes(), locked)
        if args.kerb_request:
            from .kerb_repair import propose
            return propose((repo / "planas/map.svg").read_bytes(), locked)
        from .quality import run as audit
        return audit(repo, args.draft)
    from .catalog import load_catalog, find_objects, inspect_object, context_for_bbox
    if command in {"status", "find", "inspect", "context", "zones", "export", "index"}:
        catalog = load_catalog(repo)
        if getattr(args, "map_hash", None) and args.map_hash != catalog["map_hash"]:
            raise ValueError("The viewed map is not the current source. Refresh or inspect the matching revision before editing.")
    if command == "status":
        state_path = repo / "map_engine/work.json"
        state = read_json(state_path) if state_path.exists() else {}
        gates = state.get("acceptance", {})
        passed = sum(value == "passed" for value in gates.values())
        zone_gates = state.get("zone_system", {}).get("acceptance", {})
        zone_passed = sum(value == "passed" for value in zone_gates.values())
        checkpoint = state.get("checkpoint_map_hash")
        return {
            "engine": "RAVYLUME Map Engine",
            "source": "planas/map.svg",
            "map_hash": catalog["map_hash"],
            "objects": len([o for o in catalog["objects"] if not o.get("is_container")]),
            "source_groups": sum(not o["id"].startswith("svg:") for o in catalog["objects"]),
            "zones": len(catalog.get("zones", [])),
            "zone_system": {
                "work_areas": sum(bool(z.get("boundary_ref")) for z in catalog.get("zones", [])),
                "search_windows": sum(not bool(z.get("boundary_ref")) for z in catalog.get("zones", [])),
                "acceptance": {"passed": zone_passed, "total": len(zone_gates),
                               "percent": round(100 * zone_passed / len(zone_gates)) if zone_gates else None},
                "scope": "Exact work boundaries and project constraints; not cadastral or legal certification",
            },
            "checkpoint_matches_map": checkpoint == catalog["map_hash"] if checkpoint else None,
            "engine_acceptance": {"passed": passed, "total": len(gates), "percent": round(100 * passed / len(gates)) if gates else None, "scope": "Engine workflow; not real-world map accuracy"},
            "work": state,
            "commands": ["find", "inspect", "context", "zones", "materials", "make", "automate", "entrances", "validate", "draft", "diff", "check", "approve", "apply", "history", "rollback", "export", "index", "work"],
        }
    if command == "find":
        matches = find_objects(catalog, query=args.query, zone=args.zone, bbox=args.bbox, limit=args.limit)
        return {"map_hash": catalog["map_hash"], "limit": args.limit, "matches": matches, "note": "Names and bounding boxes narrow the search; inspect the actual geometry and provenance before editing."}
    if command == "inspect":
        value = inspect_object(repo, args.object_id)
        return value if args.geometry else _without_geometry(value)
    if command == "context":
        bbox = box_arguments(args, catalog)
        if not all(math.isfinite(x) for x in bbox) or bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
            raise ValueError("Invalid context bounds")
        result = context_for_bbox(catalog, bbox, limit=args.limit)
        query = args.zone
        if not query and args.url:
            query = parse_qs(urlparse(args.url).fragment).get("zone", [None])[0]
        if query:
            zone = selected_zone(catalog, query)
            result["zone"] = _without_geometry(zone)
        result["zone_membership_note"] = "Object lists are spatial search candidates. Actual editing requires the declared zone, its exact boundary, protected anchors and connection checks."
        return result
    if command == "zones":
        zones = [selected_zone(catalog, args.zone_id)] if args.zone_id else catalog.get("zones", [])
        if args.zone_id:
            value = {"zone": zones[0], "units": "meters", "map_hash": catalog["map_hash"]}
            registry = read_json(repo / "map_engine/registry.json")
            for collection, reference in (("dna_profiles", "dna_profile_id"), ("layout_templates", "template_family"), ("rule_profiles", "rule_profile_id")):
                profile_id = zones[0].get(reference)
                if profile_id:
                    value[collection] = [item for item in registry.get(collection, []) if item.get("id") == profile_id]
        else:
            keys = ("id", "code", "name", "purpose", "bbox", "boundary_ref", "boundary_kind", "boundary_status", "enforcement", "status_label")
            value = {"zones": zones if args.geometry else [{key: z[key] for key in keys if key in z} for z in zones], "units": "meters", "map_hash": catalog["map_hash"]}
        if args.check:
            from .zones import validate_zone_metadata
            report = validate_zone_metadata((repo / "planas/map.svg").read_bytes(), read_json(repo / "map_engine/registry.json"))
            value["validation"] = report
            value["ok"] = report["ok"]
        return value if args.geometry else _without_geometry(value)
    if command == "materials":
        materials = read_json(repo / "map_engine/registry.json").get("materials", [])
        if args.material_id:
            material = next((m for m in materials if m["id"] == args.material_id), None)
            if material is None:
                raise ValueError("Unknown material: " + args.material_id)
            return material
        return {"materials": materials, "rules": "map_engine/DESIGN-DNA.md"}
    if command == "validate":
        from .validation import validate_map
        return validate_map(repo, Path(args.source) if args.source else None)
    if command == "index":
        output = Path(args.output) if args.output else repo / ".map-work/catalog.json"
        write_json(output, catalog, repo=repo)
        return {"path": str(output), "map_hash": catalog["map_hash"], "objects": len(catalog["objects"]), "derived": True}
    if command == "export":
        from .render import export_view
        return export_view(repo, Path(args.output), bbox=box_arguments(args, catalog), size=args.size)
    if command in {"draft", "diff", "check", "approve", "apply", "rollback"}:
        from . import patches
        if command == "draft":
            return patches.create_draft(repo, read_json(args.request))
        if command == "diff":
            value = patches.inspect_draft(repo, args.draft_id)
            return value if args.geometry else _without_geometry(value)
        if command == "check":
            return patches.validate_draft(repo, args.draft_id)
        if command == "approve":
            if not args.reference.strip():
                raise ValueError("An explicit user approval reference is required")
            return patches.approve_draft(repo, args.draft_id, args.reference)
        if command == "apply":
            return patches.apply_draft(repo, args.draft_id)
        if not args.reference.strip():
            raise ValueError("An explicit user rollback approval reference is required")
        return patches.rollback(repo, args.event_id, args.reference)
    if command == "history":
        from . import patches
        value = patches.inspect_event(repo, args.event_id) if args.event_id else patches.history(repo, limit=args.limit)
        return value if args.geometry else _without_geometry(value)
    if command == "make":
        from .drawing import make_request
        return make_request(repo, read_json(args.spec))
    if command == "work":
        target = repo / "map_engine/work.json"
        state = read_json(target) if target.exists() else {"schema_version": 1}
        if args.task is None and args.next is None and args.zone is None:
            return state
        if args.zone:
            catalog = load_catalog(repo)
            state["current_zone"] = selected_zone(catalog, args.zone)["id"]
        if args.task is not None:
            state["current_task"] = args.task
        if args.next is not None:
            state["next_action"] = args.next
        state["checkpoint_map_hash"] = load_catalog(repo)["map_hash"]
        write_json(target, state)
        return state
    raise ValueError("Unknown command")


def parser():
    p = argparse.ArgumentParser(description="RAVYLUME Map Engine: bounded search, precise drafts, approval, validation and rollback.")
    p.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--output-json", help="Write the result as JSON instead of printing it")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    auto = sub.add_parser("automate", help="Inspect repairable geometry and uncertain joins across the plan")
    modes = auto.add_mutually_exclusive_group()
    modes.add_argument("--draft", action="store_true", help="Preview a validated repair batch, only if needed")
    modes.add_argument("--check", action="store_true", help="Fail on outstanding repairs or unreviewed exceptions")
    auto.add_argument("--zone", help="Existing exact boundary to validate the draft against")
    sub.add_parser("entrances", help="Find footprints without mapped doors and orphaned entrance features")
    topology = sub.add_parser("topology", help="Index shared metric edges of the current drawing")
    topology.add_argument("--remnant-request", action="store_true", help="Prepare a draft request for isolated walk slivers")
    quality = sub.add_parser("quality", help="Audit the drawing or a pending candidate")
    modes = quality.add_mutually_exclusive_group()
    modes.add_argument("--draft", metavar="DRAFT_ID")
    modes.add_argument("--cycle-profile", action="store_true", help="Measure cycle, footway and curve profiles")
    modes.add_argument("--cycle-request", action="store_true", help="Propose a refreshed Liepojos cycle corridor")
    modes.add_argument("--walk-widths", action="store_true", help="Measure opposing kerb lines on pedestrian surfaces")
    modes.add_argument("--turn-request", action="store_true", help="Propose shared tangent turns for matched surfaces and kerbs")
    modes.add_argument("--kerb-request", action="store_true", help="Propose metric kerb joins, straight corners and T cuts")
    find = sub.add_parser("find")
    find.add_argument("query", nargs="?", default="")
    find.add_argument("--zone")
    find.add_argument("--bbox", nargs=4, type=float)
    find.add_argument("--limit", type=int, default=20)
    find.add_argument("--map-hash")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("object_id")
    inspect.add_argument("--geometry", action="store_true")
    inspect.add_argument("--map-hash")
    for name in ("context", "export"):
        cmd = sub.add_parser(name)
        region = cmd.add_mutually_exclusive_group(required=True)
        region.add_argument("--bbox", nargs=4, type=float)
        region.add_argument("--view-box", nargs=4, type=float)
        region.add_argument("--url")
        region.add_argument("--zone")
        cmd.add_argument("--map-hash")
        if name == "context":
            cmd.add_argument("--limit", type=int, default=30)
        else:
            cmd.add_argument("--output", required=True)
            cmd.add_argument("--size", type=int, default=1000)
    zones = sub.add_parser("zones")
    zones.add_argument("zone_id", nargs="?", help="Stable zone ID, code, name or alias")
    zones.add_argument("--geometry", action="store_true", help="Include the resolved SVG boundary")
    zones.add_argument("--check", action="store_true", help="Validate zone metadata and geometry references")
    material = sub.add_parser("materials")
    material.add_argument("material_id", nargs="?")
    validate = sub.add_parser("validate")
    validate.add_argument("--source")
    index = sub.add_parser("index")
    index.add_argument("--output")
    draft = sub.add_parser("draft")
    draft.add_argument("request")
    make = sub.add_parser("make")
    make.add_argument("spec")
    history = sub.add_parser("history")
    history.add_argument("event_id", nargs="?")
    history.add_argument("--limit", type=int, default=20)
    history.add_argument("--geometry", action="store_true")
    for name in ("diff", "check", "approve", "apply"):
        cmd = sub.add_parser(name)
        cmd.add_argument("draft_id")
        if name == "diff":
            cmd.add_argument("--geometry", action="store_true")
        if name == "approve":
            cmd.add_argument("--reference", required=True, help="Reference to the user's explicit approval of this exact reviewed draft")
    rollback = sub.add_parser("rollback")
    rollback.add_argument("event_id")
    rollback.add_argument("--reference", required=True)
    work = sub.add_parser("work")
    work.add_argument("--task")
    work.add_argument("--zone")
    work.add_argument("--next")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    if hasattr(args, "limit") and not 1 <= args.limit <= 200:
        parser().error("--limit must be between 1 and 200")
    try:
        result = run(args)
        if args.output_json:
            write_json(args.output_json, result, repo=Path(args.repo))
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if isinstance(result, dict) and result.get("ok") is False else 0
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
