"""Replay exported walking traces against painted ground and check roof attachment.

Run with python -m map_engine.building_quality [--svg FILE] [--quality FILE].
This tests continuity in the drawing, not surveyed elevations or accessibility.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from math import dist, isfinite
from pathlib import Path
import xml.etree.ElementTree as ET

from shapely import LineString, Point, Polygon, union_all

from . import crossing_ports, entrance_quality, route_obstacles, walk_routes
from .entrance_quality import SEAM, _world
from .surface_quality import _shape, _sheets

ROOT = Path(__file__).resolve().parents[1]
# Exported points are rounded to five decimal places in metres.
ROUNDING = 1e-5


def check_layers(root, registry, approaches, counts, issues):
    parents = {child: parent for parent in root.iter() for child in parent}
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    order = {k: i for i, k in enumerate(groups)}

    def shape(group):
        if len(group):
            return _shape(group[0], _world(group[0], parents), sample_curves=True)
        return None

    # Use the roof outline, before subtracting sheltered passages for routing.
    roofs = {}
    for key, role, obstacle in route_obstacles.obstacles(root, registry):
        if role == "building":
            roof = shape(groups[key])
            roofs[key] = obstacle if roof is None else roof
    counts["buildings"] = len(roofs)

    # Legacy roof-*-finish groups predate explicit ownership. Match the whole
    # footprint once, never assign each item to whichever roof is nearest.
    families = {}
    for k, group in groups.items():
        if k.startswith("roof-") and k.endswith("-finish"):
            area = shape(group)
            hosts = [h for h, roof in roofs.items() if area is not None
                     and area.buffer(SEAM).covers(roof) and roof.buffer(SEAM).covers(area)]
            families[k[:-len("finish")]] = hosts[0] if len(hosts) == 1 else None

    canopies = {}
    for k, group in groups.items():
        source = registry.get(k, {}).get("source")
        role = source.get("role") if isinstance(source, dict) else None
        render = group.get("data-render-role")
        canopy = role == "entryCanopy" or any("data-entry-canopy" in c.attrib for c in group)
        if canopy or role == "roofMargin" or render == "lower-roof":
            area = shape(group)
            hosts = {h for h, roof in roofs.items() if area is not None
                     and roof.boundary.intersection(area.buffer(SEAM)).length > .10}
            if not hosts:
                issues.append(f"{k}: detached roof edge")
            if canopy:
                canopies[k] = (area, hosts)
            counts["attached_layers"] += 1
        family = next((p for p in families if k.startswith(p) and not k.startswith(p+"access-")), None)
        if family or "data-roof-owner" in group.attrib or render == "schematic-roof-detail":
            owner = group.get("data-roof-owner", families.get(family))
            if owner not in roofs or order[owner] >= order[k] or not len(group):
                issues.append(f"{k}: missing or obscured roof owner {owner}")
                continue
            support = roofs[owner].buffer(SEAM)
            for i, child in enumerate(group):
                matrix = _world(child, parents)
                part = (_shape(child, matrix, sample_curves=True) if family
                        else route_obstacles._graphic(child, matrix))
                if part is None or part.is_empty or not support.covers(part):
                    issues.append(f"{k}[{i}]: outside roof {owner} or unsupported geometry")
                counts["roof_parts"] += 1

    # Bind a canopy only to a declared opening on the wall it actually touches.
    # An opening centre alone is insufficient if one jamb remains exposed.
    matched = set()
    for door in approaches:
        if door.profile not in {"sliding", "plain"} or not door.lead:
            continue
        node = groups[door.key]
        host = node.get("data-host-building")
        x, y, u, v = map(float, node.get("data-door-axis").split())
        dx, dy = door.lead[-1][0] - door.x, door.lead[-1][1] - door.y
        strip = Polygon([(x, y), (u, v), (u+dx, v+dy), (x+dx, y+dy)])
        covers = {k for k, (area, hosts) in canopies.items()
                  if host in hosts and area.buffer(SEAM).covers(strip)}
        # A plain opening may be uncovered on another side of this building.
        # If its approach meets a canopy, both jambs still have to fit under it.
        expects_cover = any(host in hosts and (
            door.profile == "sliding" or area.intersection(strip).area > SEAM ** 2
        ) for area, hosts in canopies.values())
        if not covers and expects_cover:
            issues.append(f"{door.key}: canopy misses opening")
        matched.update(covers)
    counts["canopies"] = len(matched)
    for k in sorted(canopies.keys() - matched):
        issues.append(f"{k}: no matching opening")


def replay(door, field, trace, floor, landings):
    """Check the actual rounded export, independently of mesh path selection."""
    free, walk, features = floor
    points = trace.get("points", [])
    n = len(door.lead)
    if (n < 2 or trace.get("lead_points") != n or len(points) <= n
            or any(len(p) != 2 or not all(map(isfinite, p)) for p in points)
            or any(dist(p, q) > ROUNDING for p, q in zip(points, door.lead))):
        return "lead does not follow opening"
    route = LineString(points)
    tail = LineString(points[n-1:]).buffer(walk_routes.RADIUS)
    if tail.difference(free).area > 1e-6:
        return "walking envelope leaves free ground"
    lead = LineString(points[:n]).buffer(walk_routes.RADIUS, cap_style="flat")
    blocks = {"barrier", "ground_kerb" if door.via == "steps" else "kerb"}
    if any(lead.intersection(g).area > 1e-6 for role, g in features if role in blocks):
        return "obstructed lead"
    via = {role for role, g in features if role in {"steps", "ramp"}
           and route.intersection(g).length > .10}
    if door.via in {"steps", "recess"}:
        via.add(door.via)
    if field == "route_no_steps" and ("steps" in via or any(
            tail.intersection(g).area > 1e-6 for role, g in features if role == "steps")):
        return "step-free envelope touches stairs"
    if field == "route_stairs" and not any(
            role == "steps" and LineString(points[n-1:]).intersection(g).length > .10
            for role, g in features):
        return "alternate bypasses stairs"
    if sorted(via) != trace.get("via") or abs(route.length - trace["length"]) > .006:
        return "itinerary disagrees with geometry"
    target = trace.get("target")
    if trace.get("status") == "crossing":
        if target not in landings or dist(points[-1], landings[target]) > ROUNDING:
            return "misses crossing landing"
    elif trace.get("status") == "local":
        if not any(k == target and g.distance(Point(points[-1])) <= ROUNDING for k, g in walk):
            return "misses local walk"
    else:
        return "missing route"


def audit(svg, registry, report):
    digest = hashlib.sha256(svg).hexdigest()
    issues, counts = [], Counter()
    if report.get("map_hash") != digest:
        return {"ok": False, "issues": ["quality report belongs to another SVG"]}
    root = ET.fromstring(svg)
    doors = entrance_quality.inspect_approaches(root)
    check_layers(root, registry, doors, counts, issues)
    masks = []
    sheets = list(_sheets(root, masks, routing=True))
    floor = walk_routes.ground(root, registry, layers=(sheets, masks))
    landings = crossing_ports.landings(crossing_ports.ports(root, sheets=sheets), floor[0])
    rows = {r["id"]: r for r in report["openings"]}
    if len(rows) != len(report["openings"]) or rows.keys() != {d.key for d in doors}:
        issues.append("opening inventory mismatch")
    for door in doors:
        row = rows.get(door.key, {})
        if door.status != "ok" or row.get("profile") != door.profile or not row.get("mounted"):
            issues.append(f"{door.key}: disconnected opening or wrong profile")
        if door.profile == "loading":
            if any(k.startswith("route") for k in row):
                issues.append(f"{door.key}: loading gate given pedestrian route")
            continue
        for field in ("route", "route_no_steps", "route_stairs"):
            trace = row.get(field, {})
            if field == "route_stairs" and field not in row:
                continue
            if field == "route_no_steps" and trace.get("status") == "unresolved" and not trace.get("points"):
                counts["unresolved_no_steps"] += 1
                continue
            try:
                error = replay(door, field, trace, floor, landings)
            except (TypeError, KeyError, ValueError):
                error = "malformed route"
            if error:
                issues.append(f"{door.key}/{field}: {error}")
            else:
                counts[field] += 1
    return {"ok": not issues, "map_hash": digest, "counts": dict(counts), "issues": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=ROOT / "planas/map.svg")
    parser.add_argument("--quality", type=Path, help="Reuse a matching exported quality report")
    parser.add_argument("--registry", type=Path, default=ROOT / "map_engine/registry.json")
    args = parser.parse_args()
    svg, registry = args.svg.read_bytes(), json.loads(args.registry.read_bytes())
    if args.quality:
        report = json.loads(args.quality.read_bytes())
    else:
        from . import quality
        report = quality.audit(svg, registry)
    result = audit(svg, registry["objects"], report)
    print(json.dumps(result, indent=2))
    return int(not result["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
