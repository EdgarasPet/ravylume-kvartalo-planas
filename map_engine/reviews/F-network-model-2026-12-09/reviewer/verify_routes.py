#!/usr/bin/env python3
"""Independent F witness verifier; writes only an explicitly selected report.

No solver functions or generated free-space collision helpers are imported.
The network's source interpretation remains a separate reviewed input.  This
program verifies source binding, occupancy, rigid-body motion, and full polygons.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "f-network" / "runtime"))
from shapely.geometry import GeometryCollection, LineString, Point, Polygon, shape
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

MAX_STEP_M = 0.01
CONTINUITY_ENCLOSURE_M = 0.011
NUMERICAL_POSITION_M = 1e-6
NUMERICAL_ANGLE_RAD = 1e-6


class Rejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Rejected(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finite(value, label):
    require(isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value), f"{label}: finite number required")
    return float(value)


def pose(value, label="pose"):
    require(isinstance(value, (list, tuple)) and len(value) == 3,
            f"{label}: three rear-axle coordinates required")
    return tuple(finite(v, label) for v in value)


def angle_error(a, b):
    return abs(math.atan2(math.sin(a - b), math.cos(a - b)))


def pose_errors(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1]), angle_error(a[2], b[2])


def advance(start, distance, curvature):
    """Rear axle integration by midpoint heading and the analytic sinc chord.

    This differs algebraically from the solver's endpoint sine subtraction and
    remains well conditioned for small curvature and for negative travel.
    """
    turn = distance * curvature
    half = turn / 2
    sinc = math.sin(half) / half if abs(half) > 1e-8 else 1 - half * half / 6
    chord = distance * sinc
    middle = start[2] + half
    return (start[0] + chord * math.cos(middle),
            start[1] + chord * math.sin(middle), start[2] + turn)


def footprint(state, model, padding):
    front = model["front_extent_from_rear_axle_m"] + padding
    rear = model["rear_overhang_m"] + padding
    halfwidth = model["collision_width_m"] / 2 + padding
    c, s = math.cos(state[2]), math.sin(state[2])
    return Polygon([(state[0] + u*c - v*s, state[1] + u*s + v*c)
                    for u, v in [(-rear, -halfwidth), (front, -halfwidth),
                                 (front, halfwidth), (-rear, halfwidth)]])


def polygonal(value, label):
    g = shape(value)
    require(g.geom_type in {"Polygon", "MultiPolygon", "GeometryCollection"},
            f"{label}: polygonal geometry required")
    require(g.is_valid, f"{label}: invalid geometry")
    if g.geom_type == "GeometryCollection":
        require(all(p.geom_type in {"Polygon", "MultiPolygon"} for p in g.geoms),
                f"{label}: non-polygon collection")
    return g


def boundary_segments(g):
    polygons = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return [LineString([a, b]) for p in polygons
            for ring in [p.exterior, *p.interiors]
            for a, b in zip(list(ring.coords), list(ring.coords)[1:])]


@dataclass
class Bundle:
    network: dict
    models: dict
    hashes: dict
    source_geometry: dict | None = None

    def __post_init__(self):
        self.by_model = {m["id"]: m for m in self.models["models"]}
        require(len(self.by_model) == len(self.models["models"]), "duplicate vehicle IDs")
        for m in self.by_model.values():
            for key in ["body_length_m", "wheelbase_m", "front_overhang_m",
                        "rear_overhang_m", "front_extent_from_rear_axle_m",
                        "collision_width_m", "minimum_rear_axle_radius_m"]:
                require(finite(m[key], key) > 0, f"{key}: must be positive")
            require(abs(m["front_extent_from_rear_axle_m"] - m["wheelbase_m"]
                        - m["front_overhang_m"]) < 1e-8, "front extent mismatch")
            require(abs(m["front_extent_from_rear_axle_m"] + m["rear_overhang_m"]
                        - m["body_length_m"]) < 1e-8, "vehicle length mismatch")
        self.base = polygonal(self.network["drivable_without_parked_vehicles"], "base")
        self.occupied = {r["id"]: polygonal(r["geometry"], r["id"])
                         for r in self.network["occupied_parking"]}
        require(len(self.occupied) == len(self.network["occupied_parking"]),
                "duplicate occupied-parking IDs")
        occupied = unary_union(list(self.occupied.values()))
        expected = self.base.difference(occupied)
        recorded = polygonal(self.network["all_parking_occupied_free_space"], "recorded free")
        require(expected.symmetric_difference(recorded).area <= 1e-8,
                "recorded all-occupied free space differs from independent subtraction")
        self.obstacle_rows = list(self.network.get("physical_curbs", [])) + [
            r for r in self.network.get("non_driving_and_structural_obstacles", [])
            if r["category"] in {"physical-structure", "container-detail"}]
        for r in self.obstacle_rows:
            g = polygonal(r["geometry"], r["id"])
            require(g.intersection(self.base).area <= 1e-8,
                    f"base intersects retained physical obstacle: {r['id']}")
        require(self.network.get("units") == "m", "network units must be metres")
        self.source_error = 2 * finite(
            self.network.get("curve_flattening_tolerance_m", 0), "flattening error")
        require(0 <= self.source_error <= 0.01, "unexpected geometry error allowance")

    @classmethod
    def from_paths(cls, network_path, model_path, svg_path, geometry_path):
        # Parse and hash the same byte snapshots while other agents may regenerate files.
        blobs = {"map_hash": Path(svg_path).read_bytes(),
                 "geometry_sha256": Path(network_path).read_bytes(),
                 "vehicle_model_sha256": Path(model_path).read_bytes(),
                 "svg_geometry_sha256": Path(geometry_path).read_bytes()}
        hashes = {key: hashlib.sha256(data).hexdigest() for key, data in blobs.items()}
        network = json.loads(blobs["geometry_sha256"])
        models = json.loads(blobs["vehicle_model_sha256"])
        raw = json.loads(blobs["svg_geometry_sha256"])
        require(network["map_hash"] == hashes["map_hash"] == raw["map_hash"],
                "SVG/source geometry/network hash mismatch")
        require(network["svg_geometry_sha256"] == hashes["svg_geometry_sha256"],
                "network references stale source geometry")
        require(not raw.get("issues"), "source extraction contains unresolved issues")
        return cls(network, models, hashes, raw)


def check_bindings(record, bundle):
    for key in ["map_hash", "geometry_sha256", "vehicle_model_sha256"]:
        require(record.get(key) == bundle.hashes[key], f"{key}: missing or stale binding")


def make_free_space(bundle, scenario):
    vacant = scenario.get("vacant_parking_ids", scenario.get("vacant_bay_ids", []))
    if "vacant_parking_ids" in scenario and "vacant_bay_ids" in scenario:
        require(scenario["vacant_parking_ids"] == scenario["vacant_bay_ids"],
                "conflicting vacancy aliases")
    require(isinstance(vacant, list) and len(vacant) == len(set(vacant)),
            "vacant_parking_ids must be an explicit unique list")
    require(set(vacant) <= set(bundle.occupied), "unknown vacant-parking exception")
    if "occupied_bay_ids" in scenario:
        require(set(scenario["occupied_bay_ids"]) == set(bundle.occupied) - set(vacant),
                "declared occupied list silently drops parking")
    if "map_hash" in scenario:
        require(scenario["map_hash"] == bundle.hashes["map_hash"], "stale scenario map")
    if "parent_geometry_sha256" in scenario:
        require(scenario["parent_geometry_sha256"] == bundle.hashes["geometry_sha256"],
                "stale scenario parent geometry")
    rows = list(bundle.obstacle_rows)
    occupied = []
    for ident, g in bundle.occupied.items():
        if ident not in vacant:
            occupied.append(g)
            rows.append({"id": ident, "geometry": g.__geo_interface__, "category": "occupied-parking"})
    free = bundle.base.difference(unary_union(occupied))
    conditional = scenario.get("additional_obstacles", scenario.get("conditional_obstacles", []))
    for r in conditional:
        require(r.get("id") and r.get("source"), "additional obstacle needs ID and provenance")
        g = polygonal(r.get("geometry", r.get("polygon")), r["id"])
        rows.append({**r, "geometry": g.__geo_interface__})
        free = free.difference(g)
    if scenario.get("allowed_vehicle_region") is not None:
        free = free.intersection(polygonal(scenario["allowed_vehicle_region"], "allowed region"))
    if "geometry_file" in scenario:
        path = Path(scenario["geometry_file"])
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == scenario.get("geometry_file_sha256"), "stale scenario geometry file")
        recorded = polygonal(json.loads(data), "scenario geometry file")
        require(free.covers(recorded), "scenario geometry expands independently reconstructed free space")
        free = recorded
    require(free.is_valid and not free.is_empty, "scenario has no valid free-space region")
    return free, rows


def verify_route(route, bundle, scenario=None, requirement=None):
    out = {"id": route.get("id"), "vehicle_id": route.get("vehicle_id"),
           "scenario_id": route.get("scenario_id"), "status": "FAIL", "errors": []}
    try:
        check_bindings(route, bundle)
        require(route.get("vehicle_id") in bundle.by_model, "unknown vehicle model")
        model = bundle.by_model[route["vehicle_id"]]
        if scenario is None:
            require(route.get("scenario_id") == "all-current-parking-occupied",
                    "unknown scenario without manifest")
            scenario = {"id": route["scenario_id"], "vacant_parking_ids": []}
        require(scenario.get("id") == route.get("scenario_id"), "wrong scenario")
        if "geometry_file_sha256" in scenario:
            require(route.get("scenario_geometry_sha256") == scenario["geometry_file_sha256"],
                    "route references stale scenario geometry")
        free, obstacles = make_free_space(bundle, scenario)
        prepared = prep(free)
        reverse_region = None
        reverse_prepared = None
        if scenario.get("allowed_reverse_region") is not None:
            reverse_region = free.intersection(polygonal(scenario["allowed_reverse_region"], "reverse region"))
            # Empty is a deliberate strict policy: forward travel remains valid,
            # while no nonempty vehicle footprint can pass a reverse sample.
            reverse_prepared = prep(reverse_region)
        boundary_parts = boundary_segments(free)
        boundary_index = STRtree(boundary_parts)
        obstacle_geometries = [polygonal(r["geometry"], r["id"]) for r in obstacles]
        index = STRtree(obstacle_geometries)
        reserve = finite(route.get("clearance_reserve_m", model["proposed_clearance_reserve_m"]), "reserve")
        require(reserve >= model["proposed_clearance_reserve_m"], "reserve silently reduced")
        radius = model["minimum_rear_axle_radius_m"]
        rho = math.hypot(max(model["front_extent_from_rear_axle_m"], model["rear_overhang_m"]) + reserve,
                         model["collision_width_m"] / 2 + reserve)
        padding = reserve + CONTINUITY_ENCLOSURE_M + bundle.source_error
        start = state = pose(route.get("start_pose_world"), "start")
        goal = route.get("goal")
        require(isinstance(goal, dict), "explicit goal required")
        target = pose(goal.get("pose_world"), "goal")
        postol = finite(goal.get("position_tolerance_m"), "position tolerance")
        angtol = finite(goal.get("heading_tolerance_rad"), "heading tolerance")
        require(0 <= postol <= 1 and 0 <= angtol <= math.pi/4, "unbounded goal tolerance")
        controls = route.get("controls")
        require(isinstance(controls, list) and len(controls) > 0, "no movement witness controls")
        if route.get("acceptance_route") is True:
            require(route.get("search_result") in {"witness_found", "composed_witness"},
                    "failed or unverified search result cannot be an acceptance witness")
        segment_ends = route.get("segment_end_poses_world")
        if segment_ends is not None:
            require(len(segment_ends) == len(controls), "recorded segment endpoint count mismatch")
        if requirement is not None:
            require(requirement["id"] == route["id"], "requirement ID mismatch")
            if requirement.get("sha256") is not None:
                require(route.get("_input_file_sha256") == requirement["sha256"],
                        "required witness file bytes do not match manifest SHA")
            for key in ["vehicle_id", "scenario_id"]:
                require(requirement[key] == route[key], f"required {key} mismatch")
            ep, ea = pose_errors(start, pose(requirement["start_pose_world"]))
            require(ep <= NUMERICAL_POSITION_M and ea <= NUMERICAL_ANGLE_RAD, "required start changed")
            expected_goal = requirement["goal"]
            ep, ea = pose_errors(target, pose(expected_goal["pose_world"]))
            require(ep <= NUMERICAL_POSITION_M and ea <= NUMERICAL_ANGLE_RAD, "required goal changed")
            require(postol <= expected_goal["position_tolerance_m"] + 1e-12
                    and angtol <= expected_goal["heading_tolerance_rad"] + 1e-12,
                    "goal tolerances relaxed after scenario approval")
            if requirement.get("maneuver") in {"right-in", "right-out"}:
                require(bool(scenario.get("traffic_side_constraints_reviewed")),
                        "right-in/out lacks reviewed traffic-side constraint")
                require(scenario.get("allowed_vehicle_region") is not None or
                        bool(scenario.get("traffic_barrier_ids")),
                        "right-in/out lacks enforceable lane-side geometry")
                known = {r["id"] for r in obstacles}
                require(set(scenario.get("traffic_barrier_ids", [])) <= known,
                        "traffic barrier IDs not in actual obstacle set")
                require(not any(c.get("signed_distance_m", 0) < 0 for c in controls)
                        or reverse_region is not None,
                        "street-linked witness reverses without a bounded local reverse region")
        count = bad = 0
        reverse_bad = 0
        first_reverse_bad = None
        max_outside = 0.0
        first_bad = None
        min_sample_clearance = math.inf
        total = reverse = bound_max = max_step = max_curvature = reverse_run = 0.0
        reverse_run_lengths = []
        last_gear = route.get("initial_gear")
        require(last_gear in {None, -1, 1}, "invalid initial gear")
        gear_changes = steering_stops = 0
        explicit_stops = 0
        last_curvature = None
        endpoints = []
        for i, control in enumerate(controls):
            distance = finite(control.get("signed_distance_m"), f"control {i} distance")
            curvature = finite(control.get("curvature_per_m"), f"control {i} curvature")
            require(abs(distance) > 1e-10, f"control {i}: zero length controls not allowed")
            require(abs(curvature) <= 1/radius + 1e-12, f"control {i}: minimum radius violated")
            max_curvature = max(max_curvature, abs(curvature))
            gear = 1 if distance > 0 else -1
            changed_gear = last_gear is not None and gear != last_gear
            changed_steer = last_curvature is not None and abs(curvature-last_curvature) > 1e-12
            explicit_stops += int(i > 0 and control.get("stop_before") is True)
            require(not (changed_gear or changed_steer) or control.get("stop_before") is True,
                    f"control {i}: gear/steer discontinuity without declared stop")
            gear_changes += int(changed_gear)
            steering_stops += int(changed_steer)
            n = max(1, math.ceil(abs(distance) / MAX_STEP_M))
            step = abs(distance)/n
            bound = (1 + rho*abs(curvature))*step/2 + 1e-8
            require(bound <= CONTINUITY_ENCLOSURE_M, "continuous-motion padding insufficient")
            max_step, bound_max = max(max_step, step), max(bound_max, bound)
            segment_start = state
            for j in range(n+1):
                sample = advance(segment_start, distance*j/n, curvature)
                envelope = footprint(sample, model, padding)
                count += 1
                if distance < 0 and reverse_prepared is not None and not reverse_prepared.covers(envelope):
                    reverse_bad += 1
                    if first_reverse_bad is None:
                        outside_reverse = envelope.difference(reverse_region)
                        first_reverse_bad = {"control": i, "sample": j, "pose_world": list(sample),
                                             "outside_area_m2": outside_reverse.area,
                                             "outside_bounds": list(outside_reverse.bounds)}
                if not prepared.covers(envelope):
                    outside = envelope.difference(free)
                    bad += 1
                    max_outside = max(max_outside, outside.area)
                    if first_bad is None:
                        hits = [obstacles[int(k)]["id"] for k in index.query(envelope, predicate="intersects")]
                        first_bad = {"control": i, "sample": j, "pose_world": list(sample),
                                     "outside_area_m2": outside.area, "obstacle_ids": hits,
                                     "outside_bounds": list(outside.bounds)}
                else:
                    nearest = int(boundary_index.nearest(envelope))
                    min_sample_clearance = min(min_sample_clearance, envelope.distance(boundary_parts[nearest]))
            state = advance(segment_start, distance, curvature)
            endpoints.append(list(state))
            if segment_ends is not None:
                ep, ea = pose_errors(state, pose(segment_ends[i]))
                require(ep <= NUMERICAL_POSITION_M and ea <= NUMERICAL_ANGLE_RAD,
                        f"control {i}: recorded endpoint mismatch / discontinuity")
            total += abs(distance)
            reverse += max(-distance, 0)
            if distance < 0:
                reverse_run += -distance
            elif reverse_run > 0:
                reverse_run_lengths.append(reverse_run)
                reverse_run = 0
            last_gear, last_curvature = gear, curvature
        if reverse_run > 0:
            reverse_run_lengths.append(reverse_run)
        if route.get("end_pose_world") is not None:
            ep, ea = pose_errors(state, pose(route["end_pose_world"]))
            require(ep <= NUMERICAL_POSITION_M and ea <= NUMERICAL_ANGLE_RAD,
                    "recorded final pose mismatch")
        position_error, heading_error = pose_errors(state, target)
        out.update({"poses_checked": count, "bad_sample_count": bad,
                    "first_bad_sample": first_bad, "maximum_outside_area_m2": max_outside,
                    "reverse_region_violation_count": reverse_bad,
                    "first_reverse_region_violation": first_reverse_bad,
                    "allowed_reverse_region_checked": reverse_region is not None,
                    "start_pose_world": list(start), "end_pose_world": list(state),
                    "segment_end_poses_world": endpoints, "position_error_m": position_error,
                    "heading_error_rad": heading_error, "length_m": total, "reverse_m": reverse,
                    "gear_changes": gear_changes, "reverse_runs": len(reverse_run_lengths),
                    "reverse_run_lengths_m": reverse_run_lengths,
                    "maximum_reverse_run_m": max(reverse_run_lengths, default=0),
                    "max_abs_curvature_per_m": max_curvature,
                    "curvature_limit_per_m": 1/radius,
                    "curvature_limit_passed": True,
                    "declared_steering_stops": steering_stops,
                    "all_explicit_segment_stops_excluding_start": explicit_stops,
                    "maximum_sample_step_m": max_step, "continuity_bound_m": bound_max,
                    "continuity_enclosure_m": CONTINUITY_ENCLOSURE_M,
                    "geometry_error_allowance_m": bundle.source_error,
                    "clearance_reserve_m": reserve,
                    "minimum_sample_envelope_boundary_clearance_m": None if math.isinf(min_sample_clearance) else min_sample_clearance,
                    "final_gear": last_gear, "scenario_vacant_parking_ids": scenario.get("vacant_parking_ids", scenario.get("vacant_bay_ids", [])),
                    "scenario_geometry_sha256": scenario.get("geometry_file_sha256")})
        require(bad == 0, "full envelope leaves allowed area or intersects obstacle")
        require(reverse_bad == 0, "reverse full envelope leaves bounded local manoeuvre region")
        require(position_error <= postol + 1e-9, "goal position not reached")
        require(heading_error <= angtol + 1e-9, "goal heading not reached")
        required_gear = goal.get("required_final_gear")
        if requirement is not None:
            required_gear = requirement["goal"].get("required_final_gear", required_gear)
        require(required_gear in {None, -1, 1}, "invalid required final gear")
        require(required_gear is None or last_gear == required_gear, "wrong final gear")
        if requirement is not None and requirement.get("forward_only"):
            require(reverse == 0, "reverse movement forbidden in this scenario")
        if requirement is not None and "max_gear_changes" in requirement:
            require(gear_changes <= requirement["max_gear_changes"], "gear change budget exceeded")
        out["status"] = "PASS"
        out["acceptance_status"] = ("SCOPED_WITNESS_PASS" if requirement is not None
                                    and route.get("acceptance_route") is True else "DIAGNOSTIC_ONLY")
    except (Rejected, KeyError, TypeError) as error:
        out["errors"].append(str(error))
    return out


def verify_set(routes, bundle, manifest=None, progress=None):
    require(len({r.get("id") for r in routes}) == len(routes), "duplicate route IDs")
    scenarios, requirements = {}, {}
    if manifest is not None:
        check_bindings(manifest, bundle)
        resolved_scenarios = []
        for item in manifest["scenarios"]:
            if "geometry_file" not in item and ("file" in item or "scenario_manifest" in item):
                path = Path(item.get("file", item.get("scenario_manifest")))
                data = path.read_bytes()
                require(hashlib.sha256(data).hexdigest() == item.get("sha256"),
                        f"scenario manifest bytes changed: {path}")
                scenario = json.loads(data)
                require(scenario.get("id") == item.get("id"), "scenario reference ID mismatch")
                resolved_scenarios.append(scenario)
            else:
                resolved_scenarios.append(item)
        scenarios = {s["id"]: s for s in resolved_scenarios}
        requirements = {r["id"]: r for r in manifest["required_routes"]}
        require(len(requirements) == len(manifest["required_routes"]), "duplicate route requirements")
        require(len(scenarios) == len(manifest["scenarios"]), "duplicate scenarios")
        require(bool(requirements), "empty acceptance manifest")
    reports = []
    for r in routes:
        scenario = scenarios.get(r.get("scenario_id"))
        if manifest is not None and scenario is None:
            reports.append({"id": r.get("id"), "status": "FAIL", "errors": ["scenario absent from manifest"]})
        else:
            reports.append(verify_route(r, bundle, scenario, requirements.get(r.get("id"))))
        if progress is not None:
            progress(reports[-1])
    by_id = {r["id"]: r for r in reports}
    missing = sorted(set(requirements) - set(by_id))
    unaccepted = [ident for ident in requirements if ident in by_id and
                  by_id[ident].get("acceptance_status") != "SCOPED_WITNESS_PASS"]
    links = []
    for link in (manifest or {}).get("required_links", []):
        left, right = link["from_route_id"], link["to_route_id"]
        result = {"from_route_id": left, "to_route_id": right, "status": "FAIL"}
        if left in by_id and right in by_id and all(by_id[k]["status"] == "PASS" for k in [left, right]):
            ep, ea = pose_errors(pose(by_id[left]["end_pose_world"]), pose(by_id[right]["start_pose_world"]))
            result.update({"position_gap_m": ep, "heading_gap_rad": ea})
            if ep <= NUMERICAL_POSITION_M and ea <= NUMERICAL_ANGLE_RAD and by_id[left]["vehicle_id"] == by_id[right]["vehicle_id"]:
                result["status"] = "PASS"
        links.append(result)
    status = "PASS" if manifest is not None else "DIAGNOSTIC_ONLY"
    if missing or unaccepted or any(r["status"] != "PASS" for r in reports + links):
        status = "FAIL"
    return {"schema_version": 1, "verifier": "independent-f-rear-axle-polygon-v1",
            "status": status, "bindings": bundle.hashes,
            "missing_required_routes": missing, "unaccepted_required_routes": unaccepted,
            "routes": reports, "required_links": links,
            "scope": ["Conditional geometric witness for supplied reviewed network and named models.",
                      "Full rigid mirror/body rectangle plus declared reserve checked; every segment endpoint sampled.",
                      "Constant-curvature intervals covered by analytic nearest-sample motion enclosure.",
                      "No lifting/outrigger/boom simulation, survey accuracy, traffic legality or collision-free traffic scheduling claimed.",
                      "A failed bounded search is not an impossibility proof."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--network", required=True, type=Path)
    parser.add_argument("--source-geometry", required=True, type=Path)
    parser.add_argument("--map", required=True, type=Path)
    parser.add_argument("--models", type=Path, default=HERE / "vehicle-dimensions.json")
    parser.add_argument("--routes", type=Path, nargs="+", default=[])
    parser.add_argument("--requirements", type=Path)
    parser.add_argument("--scenario", type=Path, action="append", default=[],
                        help="Scenario manifest(s) for diagnostic witnesses without an acceptance manifest")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    require(args.output.resolve().is_relative_to(HERE), "review output must remain in f-review")
    try:
        bundle = Bundle.from_paths(args.network, args.models, args.map, args.source_geometry)
        manifest = json.loads(args.requirements.read_bytes()) if args.requirements else None
        route_paths = args.routes or ([Path(r["file"]) for r in manifest["required_routes"]] if manifest else [])
        require(bool(route_paths), "no witness files supplied")
        routes = []
        for path in dict.fromkeys(route_paths):
            data = path.read_bytes()
            record = json.loads(data)
            for route in (record if isinstance(record, list) else record.get("routes", [record])):
                routes.append({**route, "_input_file_sha256": hashlib.sha256(data).hexdigest()})
        if manifest is None and args.scenario:
            scenarios = {s["id"]: s for s in [json.loads(p.read_text()) for p in args.scenario]}
            reports = [verify_route(r, bundle, scenarios.get(r.get("scenario_id"))) for r in routes]
            result = {"schema_version": 1, "verifier": "independent-f-rear-axle-polygon-v1",
                      "status": "DIAGNOSTIC_ONLY" if all(r["status"] == "PASS" for r in reports) else "FAIL",
                      "bindings": bundle.hashes, "routes": reports,
                      "scope": "Diagnostics only: no independently reviewed complete required-routes manifest supplied."}
        else:
            result = verify_set(routes, bundle, manifest,
                                progress=lambda r: print(json.dumps({"route": r["id"], "status": r["status"],
                                                                     "poses": r.get("poses_checked"),
                                                                     "errors": r.get("errors", [])}), flush=True))
    except (Rejected, KeyError, TypeError, OSError, json.JSONDecodeError) as error:
        result = {"status": "FAIL", "errors": [str(error)]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result["verifier_sha256"] = digest(__file__)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"status": result["status"], "report": str(args.output),
                      "routes": len(result.get("routes", []))}))
    return 0 if result["status"] in {"PASS", "DIAGNOSTIC_ONLY"} else 1


if __name__ == "__main__":
    sys.exit(main())
