"""One deterministic preflight for new drafts, the whole plan and publication.

Only declared, independently recoverable geometry is proposed. All writes still
pass through the Map Engine patch, constraint, preview and approval workflow.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from . import architecture_finish, auto_corridor, auto_edges, parking_repair
from .topology import Topology


def _locked(registry):
    owners = {
        key
        for zone in registry.get("zones", [])
        for field in ("protected_object_ids", "protected_footprint_ids")
        for key in zone.get(field, [])
    }
    for c in registry.get("constraints", []):
        if c.get("enforcement") != "required" and c.get("enforced") is not True:
            continue
        if c.get("type", c.get("check")) in {
            "locked",
            "protected",
            "geometry_locked",
            "allowed_operations",
        }:
            owners.update(c.get("object_ids", []))
            owners.update("svg:" + key for key in c.get("definition_ids", []))
            if c.get("object_id"):
                owners.add(c["object_id"])
            if c.get("definition_id"):
                owners.add("svg:" + c["definition_id"])
    return owners


def _finishes(data, protected):
    """Only restore missing fold strips belonging to our own roof patterns."""
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(data, parser=parser)
    parents = {child: parent for parent in root.iter() for child in parent}
    tiles = {
        "svg:" + t.get("id"): t
        for t in root.iter()
        if t.get("id") and t.get("data-finish-note") == architecture_finish.NOTE
    }
    result = {"checked": len(tiles), "operations": [], "review": []}
    for key, tile in sorted(tiles.items()):
        try:
            if (
                tile.tag != architecture_finish.SVG + "pattern"
                or (tile.text or "").strip()
                or any(
                    child.tag
                    not in (
                        architecture_finish.SVG + "rect",
                        architecture_finish.SVG + "circle",
                    )
                    or len(child)
                    or (child.text or "").strip()
                    or (child.tail or "").strip()
                    for child in tile
                )
            ):
                raise ValueError("Papildomas stogo elementas.")
            expected = architecture_finish.roof_pattern(tile)
            # An intact subsequence is evidence of a deletion. A changed
            # colour, a new ID, a moved strip or reordered art needs a human.
            remaining = iter(expected)
            for child in tile:
                if not any(
                    child.tag == e.tag and child.attrib == e.attrib for e in remaining
                ):
                    raise ValueError("Pakeista stogo siūlė.")
            if len(tile) == len(expected):
                continue
            parent = tile
            while parent is not None:
                if parent.get("data-object-id") in protected or (
                    parent.get("id") and "svg:" + parent.get("id") in protected
                ):
                    raise ValueError("Saugoma stogo medžiaga.")
                parent = parents.get(parent)
            result["operations"].append(architecture_finish._replace(expected, tile))
        except (ValueError, KeyError, TypeError) as exc:
            result["review"].append({"id": key, "reason": str(exc)})
    return result


RULES = {
    "kerbs": auto_edges.propose,
    "parking": parking_repair.propose,
    "cycle_corridors": auto_corridor.propose,
    "roof_patterns": _finishes,
}


def _stamp(item, nodes):
    # Stable across XML namespace choices and attribute order. A previous
    # inspection must not follow the same ID into a different geometry.
    def tree(e):
        return [e.tag, sorted(e.attrib.items()), [tree(child) for child in e]]

    ids = sorted(item.get("objects", [item["id"]]))
    record = [
        item["rule"],
        item.get("code"),
        ids,
        [round(item[k], 4) for k in ("x", "y") if k in item],
        [tree(nodes[key]) for key in ids if key in nodes],
    ]
    return hashlib.sha256(
        json.dumps(record, separators=(",", ":")).encode()
    ).hexdigest()


def scan(data, registry, *, full=True):
    """Never use the historical district clip as the scope of a whole-plan check."""
    from .patches import _safe_text

    _safe_text(data)
    protected = _locked(registry)
    groups = {}
    linked = []
    counts, fixes, review = {}, [], []
    for name, detect in RULES.items():
        result = detect(data, protected)
        counts[name] = result["checked"]
        linked.extend(result.get("linked", []))
        review.extend(dict(issue, rule=name) for issue in result["review"])
        for op in result["operations"]:
            key = op["object_id"]
            if key in protected or op["op"] not in {
                "set_attributes",
                "replace_object",
                "replace_definition",
            }:
                raise ValueError(f"Forbidden automatic repair: {key}")
            if groups.setdefault(key, name) != name:
                raise ValueError(f"Conflicting automatic repairs: {key}")
            fixes.append(op)
    if full:
        graph = Topology(data, registry)
        counts["shared_segments"] = len(graph.shared)
        for remnant in graph.stray_walks():
            x, y, xx, yy = remnant["bounds"]
            review.append(
                {
                    "id": remnant["object_id"],
                    "x": (x + xx) / 2,
                    "y": (y + yy) / 2,
                    "rule": "topology",
                    "reason": "Patikrinti siaurą dangos likutį virš važiuojamosios dalies.",
                }
            )
    if review:
        nodes = {
            g.get("data-object-id") or "svg:" + g.get("id"): g
            for g in ET.fromstring(data).iter()
            if g.get("data-object-id") or g.get("id")
        }
        for item in review:
            item["signature"] = _stamp(item, nodes)
            if "x" in item and "y" in item:
                item["view"] = f"#view={item['x'] - 3:.4f},{item['y'] - 3:.4f},6,6"
    return {
        "checked": counts,
        "operations": fixes,
        "owners": groups,
        "review": review,
        "linked": linked,
    }


def _assemble(data, registry, checks, *, touched=None):
    """Do not split a paired repair across the scope of an unrelated edit."""
    from .patches import _build

    operations = checks["operations"]
    if touched is not None:
        # A corner can have two owners. Never silently change just one of
        # them. Keep other independent generators available for this draft.
        allowed = set(touched)
        while True:
            previous = len(allowed)
            for pair in checks["linked"]:
                if not allowed.issuperset(pair):
                    allowed.difference_update(pair)
            if len(allowed) == previous:
                break
        operations = [op for op in operations if op["object_id"] in allowed]
    if not operations:
        return []
    fixed, _ = _build(
        data, {"title": "K63", "reason": "Preflight", "operations": operations}
    )
    again = scan(fixed, registry, full=False)
    targets = {op["object_id"] for op in operations}
    if set(again["owners"]) - (set(checks["owners"]) - targets):
        raise ValueError(
            "Automatic repairs did not converge. Review the interacting objects."
        )
    known = {item["signature"] for item in checks["review"]}
    if any(item["signature"] not in known for item in again["review"]):
        raise ValueError(
            "Automatic repairs created a new review item. Inspect the joint."
        )
    return operations


def prepare(candidate, request, changes, registry):
    """Append explicit repairs only within the authors' edit, before review."""
    checked = scan(candidate, registry, full=False)
    touched = {change["object_id"] for change in changes}
    extra = _assemble(candidate, registry, checked, touched=touched)
    if not extra:
        return request
    return dict(
        request,
        operations=request["operations"] + extra,
        automatic_repairs={
            op["object_id"]: checked["owners"][op["object_id"]] for op in extra
        },
    )


def _reviewed_scan(repo, data, registry):
    from . import patches

    checks = scan(data, registry)
    notes = patches._path(repo, "map_engine/automation_reviews.json")
    known = json.loads(notes.read_bytes()) if notes.is_file() else {}
    review = checks["review"]
    for item in review:
        if item["signature"] in known:
            item["note"] = known[item["signature"]]
    return checks


def draft_findings(repo, data, registry):
    """Stop unresolved geometry before approval. Keep precise review links."""
    checks = _reviewed_scan(repo, data, registry)
    pending = [item for item in checks["review"] if not item.get("note")]
    original = set()
    if pending:
        # Allow isolated corrections to a partially repaired source. The
        # publication gate always checks the entire plan, including old findings.
        from . import patches

        base = patches._path(repo, patches.SOURCE).read_bytes()
        original = {item["signature"] for item in scan(base, registry)["review"]}
    errors = [
        {"code": "automation_review", "message": item["reason"], "finding": item}
        for item in pending
        if item["signature"] not in original
    ]
    if checks["owners"]:
        errors.append(
            {
                "code": "automation_pending",
                "message": "Liko pasiūlytų pataisų. Patikrinkite susijusius objektus.",
                "repairs": checks["owners"],
            }
        )
    return errors


def run(repo: Path, *, draft=False, check=False, zone=None):
    from . import patches

    repo = patches._repo(repo)
    data = patches._path(repo, patches.SOURCE).read_bytes()
    registry = patches._registry(repo)
    checks = _reviewed_scan(repo, data, registry)
    review = checks["review"]
    pending = sum(not bool(i.get("note")) for i in review)
    operations = _assemble(data, registry, checks)
    summary = {
        "map_hash": patches._sha(data),
        "checked": checks["checked"],
        "repairs": checks["owners"],
        "operations": len(operations),
        "review": review,
        "unreviewed": pending,
        "ok": not check or not (operations or pending),
    }
    if draft and operations:
        request = {
            "title": "Automatinė plano patikra",
            "reason": "Tik atkuriami elementai pagal esamas atramas.",
            "operations": operations,
        }
        if not zone and any(
            z.get("enforcement") == "required" for z in registry.get("zones", [])
        ):
            from .zones import validate_zone_change

            # Reuse the exact envelope guard. A single named boundary is
            # still checked in full by create_draft, including both states.
            preview, _ = patches._build(data, request)
            guard = validate_zone_change(data, preview, registry, request)
            affected = [
                key
                for error in guard["errors"]
                if error["code"] == "zone_required"
                for key in error["zone_ids"]
            ]
            if len(affected) == 1:
                zone = affected[0]
        if zone:
            request["zone_id"] = zone
            summary["zone_id"] = zone
        proposal = patches.create_draft(
            repo, request, expected_hash=summary["map_hash"]
        )
        summary["draft"] = proposal
        summary["ok"] = proposal["status"] == "validated" and not pending
    return summary
