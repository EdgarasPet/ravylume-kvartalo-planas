#!/usr/bin/env python3
"""Read-only painted-coverage review of the exact 2026-12-08 capacity release.

Run from any directory. The source must still equal the audited event's after
hash. The before SVG is reconstructed in memory from the durable ledger; no
temporary draft, source write, approval or rollback operation is used.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from map_engine.patches import _Document as ByteDocument, inspect_event
from map_engine.zones import _Document, _Shape, _shape, _shapes_overlap, validate_zone_change

EVENT = "event-20261208T074800Z-9563d96f4e0e482b"
BEFORE = "d08082b083f83034dd2dd2184bc2c06f2deda2b3d0a8bec01ea44d2764f39b5e"
AFTER = "acf3ae0b131e8ae43fdf0d5c4dc8c00d9f52fd23894ef62e6e82943c09550518"
WALK = "court-redesign-walk-network"
SERVICE = "court61-service-strip"
BUILDING = "auto-building-cf6d1711-42bc-528d-9bf4-4a081d1ea2a3"
EXTERNAL = (
    "court-fixed-north-connection", "court-fixed-east-walk",
    "court-fixed-south-walk", "court-fixed-east-north-connection",
    "court-fixed-east-middle-connection", "court-fixed-south-curb-base",
    "court-fixed-south-curb-finish",
)
# This is a reporting resolution for legacy six-decimal shared edges, NOT a
# change to the Engine's boundary epsilon, geometry or protected-anchor rules.
ROUNDING_REVIEW_LIMIT_M = 2e-6


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reconstruct_before(after, event):
    assert event["status"] == "committed"
    assert sha(after) == event["after_hash"] == AFTER
    result = after
    for change in reversed(event["changes"]):
        assert sha(result) == change["after_hash"]
        start = change["start"]
        old, new = change["before"].encode(), change["after"].encode()
        assert result[start:start + len(new)] == new
        result = result[:start] + old + result[start + len(new):]
        assert sha(result) == change["before_hash"]
    assert sha(result) == event["before_hash"] == BEFORE
    return result


def painted_shape(record):
    result = _shape(record)
    if result is None:
        return None
    # The Engine's disk enclosure extends beyond butt endpoints. For these
    # straight strokes use their exact full-width rectangle; treating dashes
    # as a solid strip remains conservative. Other unsupported enclosures are
    # never silently accepted if they intersect a protected painted shape.
    a, b, c, d, _, _ = record.matrix
    similarity = abs(a*a+b*b-c*c-d*d) < 1e-12 and abs(a*c+b*d) < 1e-12
    if (result.radius and similarity and len(result.parts) == 1
            and len(result.parts[0][0]) == 2 and not result.parts[0][2]
            and record.style.get("stroke-linecap", "butt") == "butt"):
        p, q = result.parts[0][0]
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = math.hypot(dx, dy)
        if length:
            nx, ny = -dy/length*result.radius, dx/length*result.radius
            points = [(p[0]+nx, p[1]+ny), (q[0]+nx, q[1]+ny),
                      (q[0]-nx, q[1]-ny), (p[0]-nx, p[1]-ny)]
            box = [min(x for x, _ in points), min(y for _, y in points),
                   max(x for x, _ in points), max(y for _, y in points)]
            return _Shape([(points, True, True)], 0., box, False)
    return result


def area(points):
    if len(points) < 3:
        return 0.
    x, y = points[0]
    return sum((p[0]-x)*(q[1]-y)-(q[0]-x)*(p[1]-y)
               for p, q in zip(points[1:], points[2:]))/2


def clip_convex(subject, boundary):
    sign = 1 if area(boundary) > 0 else -1
    for i, p in enumerate(boundary):
        q, r = boundary[(i+1) % len(boundary)], boundary[(i+2) % len(boundary)]
        assert sign*((q[0]-p[0])*(r[1]-q[1])-(q[1]-p[1])*(r[0]-q[0])) >= -1e-12
    points = subject
    for a, b in zip(boundary, boundary[1:]+boundary[:1]):
        incoming, points = points, []
        if not incoming:
            break
        def distance(p):
            return sign*((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))
        for p, q in zip(incoming, incoming[1:]+incoming[:1]):
            dp, dq = distance(p), distance(q)
            if dp >= 0:
                points.append(p)
            if (dp >= 0) != (dq >= 0):
                t = dp/(dp-dq)
                points.append((p[0]+t*(q[0]-p[0]), p[1]+t*(q[1]-p[1])))
    return points


def min_width(points):
    widths = []
    for p, q in zip(points, points[1:]+points[:1]):
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = math.hypot(dx, dy)
        if length > 1e-13:
            values = [(-dy*(r[0]-points[0][0])+dx*(r[1]-points[0][1]))/length for r in points]
            widths.append(max(values)-min(values))
    return min(widths, default=0.)


def coverage(before, after):
    prior = {r.key: r for r in before.records}
    changed = [r for r in after.records if r.visible and
               (r.key not in prior or before.signature(prior[r.key]) != after.signature(r))]
    protected = [r for r in after.records if
                 r.element.get("id") in EXTERNAL or r.owner == BUILDING or
                 (r.owner == SERVICE and 7 <= r.key[1] < 31)]
    slivers, blockers, comparisons = [], [], 0
    shapes = {r.key: painted_shape(r) for r in changed + protected}
    for record in changed:
        shape = shapes[record.key]
        if shape is None:
            continue
        for target in protected:
            # Only later-painted geometry can cover a retained painted target.
            if record.order <= target.order or shapes[target.key] is None:
                continue
            comparisons += 1
            obstacle = shapes[target.key]
            if not _shapes_overlap(shape, obstacle):
                continue
            hit = {"new_record": list(record.key), "new_part": record.element.get("data-part"),
                   "protected_record": list(target.key), "protected_id": target.element.get("id")}
            if shape.radius or obstacle.radius or shape.conservative or obstacle.conservative:
                blockers.append({**hit, "reason": "Unresolved conservative paint enclosure"})
                continue
            intersections = []
            for points, _, filled in shape.parts:
                for boundary, _, target_filled in obstacle.parts:
                    if not filled or not target_filled:
                        continue
                    try:
                        polygon = clip_convex(points, boundary)
                    except AssertionError:
                        blockers.append({**hit, "reason": "Intersecting target is not a convex exact polygon"})
                        continue
                    if polygon:
                        intersections.append({"area_m2": abs(area(polygon)), "minimum_width_m": min_width(polygon)})
            hit["intersections"] = intersections
            if any(x["minimum_width_m"] > ROUNDING_REVIEW_LIMIT_M for x in intersections):
                blockers.append(hit)
            else:
                slivers.append(hit)
    return {"changed_visible_records": len(changed), "protected_visible_records": len(protected),
            "later_paint_comparisons": comparisons, "material_coverage_blockers": blockers,
            "rounding_edge_intersections": slivers,
            "maximum_edge_intersection_width_m": max((x["minimum_width_m"] for r in slivers
                                                       for x in r["intersections"]), default=0.)}


def main():
    source = REPO / "planas/map.svg"
    after_bytes = source.read_bytes()
    event = inspect_event(REPO, EVENT)
    before_bytes = reconstruct_before(after_bytes, event)
    before, after = _Document(before_bytes), _Document(after_bytes)
    byte_before, byte_after = ByteDocument(before_bytes), ByteDocument(after_bytes)
    registry = json.loads((REPO / "map_engine/registry.json").read_text())
    old_records, new_records = ({r.key: r for r in doc.records} for doc in (before, after))
    underlay_key = (WALK, 1)
    underlay_identical = before.signature(old_records[underlay_key]) == after.signature(new_records[underlay_key])
    external_identical = all(byte_before.fragment(byte_before.resolve("svg:"+ref)) ==
                             byte_after.fragment(byte_after.resolve("svg:"+ref)) for ref in EXTERNAL)
    external_paint_identical = all(before.signature(old_records[r.key]) == after.signature(r)
                                   for r in after.records if r.element.get("id") in EXTERNAL)
    result = coverage(before, after)
    zone_check = validate_zone_change(before_bytes, after_bytes, registry, {"zone_id": "KL-Z001"})

    # Negative control: later paint covers an unchanged external walk. This
    # must fail even though all protected XML fragments still match exactly.
    external = after.resolve("svg:court-fixed-east-middle-connection")
    overlay = ('<g data-object-id="review-occlusion-negative"><path d="'+external.get("d")+
               '" fill="#000000"/></g>').encode()
    pos = after_bytes.rfind(b"</svg>")
    overlay_result = coverage(before, _Document(after_bytes[:pos]+overlay+after_bytes[pos:]))

    # Changing the historically retained underlay's paint still activates the
    # original geometry guards. No boundary epsilon/guard exception was added.
    node = byte_after.objects[WALK].children[1]
    fragment = byte_after.fragment(node)
    repainted = fragment.replace(b'fill="url(#walkway-bond)"', b'fill="#000000"', 1)
    assert repainted != fragment
    mutation = after_bytes[:node.start]+repainted+after_bytes[node.end:]
    underlay_guard = validate_zone_change(before_bytes, mutation, registry, {"zone_id": "KL-Z001"})
    controls = {"later_external_cover_detected": bool(overlay_result["material_coverage_blockers"]),
                "underlay_repaint_rejected_by_existing_guard": not underlay_guard["ok"]}
    ok = (external_identical and external_paint_identical and underlay_identical
          and zone_check["ok"] and not result["material_coverage_blockers"]
          and all(controls.values()) and sha(source.read_bytes()) == AFTER)
    report = {"ok": ok, "review": "Independent paint coverage and retained-underlay audit",
              "event_id": EVENT, "before_sha256": BEFORE, "after_sha256": AFTER,
              "baseline_recovered_from_durable_ledger_in_memory": True,
              "external_fragments_byte_identical": external_identical,
              "external_inherited_geometry_and_paint_identical": external_paint_identical,
              "underlay_geometry_paint_effects_visibility_identical": underlay_identical,
              "existing_zone_guard_passed": zone_check["ok"],
              "negative_controls": controls, "coverage": result,
              "review_resolution_m": ROUNDING_REVIEW_LIMIT_M,
              "limitations": [
                  "Paint coverage is scoped to the seven fixed external paths/curbs, 24 bin primitives and technical building.",
                  "Submicrometre intersections at legacy six-decimal shared edges are reported, not called exactly disjoint.",
                  "The reporting resolution does not modify SVG coordinates, Engine guard epsilon or registry policy.",
                  "Existing paint order is evaluated; clipping is conservatively ignored for coverage tests.",
                  "This review does not certify real-world boundaries, legal compliance, heights, access or vehicle manoeuvres."
              ]}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
