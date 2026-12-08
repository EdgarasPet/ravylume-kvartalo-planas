"""Independent reconstruction of the bounded stage-B terminal-car witness."""
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTH = 14.9419131623
WEST = 4.9759803923
EAST = 9.96593277
PAD = 0.111


def advance(p, distance, curvature):
    x, y, angle = p
    if abs(curvature) < 1e-12:
        return x + distance * math.cos(angle), y + distance * math.sin(angle), angle
    end_angle = angle + distance * curvature
    return (
        x + (math.sin(end_angle) - math.sin(angle)) / curvature,
        y + (math.cos(angle) - math.cos(end_angle)) / curvature,
        end_angle % (2 * math.pi),
    )


def corners(p):
    x, y, angle = p
    c, s = math.cos(angle), math.sin(angle)
    return [(x + u * c - v * s, y + u * s + v * c)
            for u, v in ((-.9-PAD, -.9-PAD), (3.6+PAD, -.9-PAD),
                         (3.6+PAD, .9+PAD), (-.9-PAD, .9+PAD))]


def overlaps(body, rect):
    x0, y0, x1, y1 = rect
    other = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    axes = [(1., 0.), (0., 1.)]
    for a, b in zip(body[:2], body[1:3]):
        axes.append((a[1] - b[1], b[0] - a[0]))
    for ax, ay in axes:
        first = [x * ax + y * ay for x, y in body]
        second = [x * ax + y * ay for x, y in other]
        if max(first) <= min(second) + 1e-10 or max(second) <= min(first) + 1e-10:
            return False
    return True


def angle_error(a, b):
    return abs((a-b+math.pi) % (2*math.pi) - math.pi)


def inside_final_head(point, head):
    x, y = point
    v = y-head
    if x < .15-1e-9 or x > WIDTH-.15+1e-9 or v < -6.-1e-9 or v > 14.+1e-9:
        return False
    if v < -5.15 and x < 1. and math.hypot(x-1., v+5.15) > .85+1e-9:
        return False
    if v < -5.15 and x > WIDTH-1. and math.hypot(x-(WIDTH-1.), v+5.15) > .85+1e-9:
        return False
    return True


def verify(case, side=None, direction=None):
    filename = f"terminal-bay-{side}-{direction}.json" if side else f"terminal-{case}.json"
    raw = json.loads((HERE / filename).read_text())
    head = float(case.removeprefix("head"))
    pitch = 2.5995
    obstacles = [(0., head+(pitch if side == "W" else 0.), WEST, head+15),
                 (EAST, head+(pitch if side == "E" else 0.), WIDTH, head+15)]
    collisions = outside = samples = 0
    bbox = [math.inf, math.inf, -math.inf, -math.inf]
    reconstruction_error = 0.
    p = tuple(raw["poses"][0])
    direction_runs = []
    for number, (distance, curvature) in enumerate(raw["controls"], 1):
        motion_direction = 1 if distance > 0 else -1
        if not direction_runs or direction_runs[-1]["direction"] != motion_direction:
            direction_runs.append({"direction": motion_direction, "distance_m": 0.})
        direction_runs[-1]["distance_m"] += abs(distance)
        steps = math.ceil(abs(distance) / .01)
        for i in range(steps+1):
            q = advance(p, distance*i/steps, curvature)
            body = corners(q)
            samples += 1
            outside += any(not inside_final_head(q, head) for q in body)
            collisions += any(overlaps(body, o) for o in obstacles)
            bbox[0] = min(bbox[0], *(x for x, y in body))
            bbox[1] = min(bbox[1], *(y-head for x, y in body))
            bbox[2] = max(bbox[2], *(x for x, y in body))
            bbox[3] = max(bbox[3], *(y-head for x, y in body))
        p = advance(p, distance, curvature)
        recorded = raw["poses"][number]
        reconstruction_error = max(reconstruction_error, math.dist(p[:2], recorded[:2]),
                                   angle_error(p[2], recorded[2]))
    if direction == "arrival":
        x0, x1 = (.15, WEST) if side == "W" else (EAST, WIDTH-.15)
        angle = 0. if side == "W" else math.pi
        goal = abs(p[1]-(head+pitch/2)) <= .075 and angle_error(p[2], angle) <= .02
        goal = goal and all(x0-1e-9 <= x <= x1+1e-9 and head-1e-9 <= y <= head+pitch+1e-9
                            for x, y in corners(p))
    else:
        goal = abs(p[0]-(WEST+EAST)/2) <= .25 and head+8 <= p[1] <= head+9
        goal = goal and angle_error(p[2], math.pi/2) <= .02
        goal = goal and direction_runs[0]["direction"] == direction_runs[-1]["direction"] == 1
    same_parked_pose = None
    if direction == "departure":
        arrival = json.loads((HERE / f"terminal-bay-{side}-arrival.json").read_text())
        same_parked_pose = raw["poses"][0] == arrival["poses"][-1]
        goal = goal and same_parked_pose
    return {"case": case, "bay": side, "direction": direction,
            "passed": not collisions and not outside and goal and reconstruction_error < 1e-6,
            "samples": samples, "collision_samples": collisions, "outside_samples": outside,
            "goal_passed": goal, "same_reached_parked_pose": same_parked_pose,
            "reconstruction_error_max": reconstruction_error,
            "reserved_body_envelope_bbox_uv_m": bbox, "direction_runs": direction_runs,
            "direction_changes": len(direction_runs)-1, "travel_length_m": raw["length_m"],
            "result_file": filename}


report = {
    "schema_version": 1,
    "record_type": "stage-b-bounded-terminal-car-comparison",
    "baseline_sha256": "1d017c9a5f8647bb0d4a169a53829632accf9f2dcca8f09c4547d20d2b2055a9",
    "scope": "One north-terminal U-turn plus first-west and first-east bay arrival/departure; no exhaustive all-38-bay or street-entry assessment.",
    "vehicle": {"length_m": 4.5, "width_m": 1.8, "wheelbase_m": 2.7,
                "rear_overhang_m": .9, "front_overhang_m": .9,
                "minimum_rear_axle_radius_m": 4.2, "maximum_steer_deg": math.degrees(math.atan(2.7/4.2)),
                "mirrors_included": False},
    "frame": {"origin_world": [97.554, 202.194], "angle_deg": 3.625250998,
              "west_bays_u_m": [0., WEST], "drive_u_m": [WEST, EAST],
              "east_bays_u_m": [EAST, WIDTH], "current_length_m": 49.3908330867},
    "conditions": {"occupied_bays": "All remaining full bay rectangles occupied, aggregated into two solid strips.",
                   "pedestrian_paths": "Excluded from the driving head; no pedestrian interaction model.",
                   "curbs": "Final outer head V -6.15..0, north curb 0.15 m inward gives clear V -6.00; lateral clear U 0.15..14.7919131623. Inner north corners R0.85 centred at (1,-5.15) and (13.9419131623,-5.15).",
                   "comparison_geometry": "Initial 0/3/5/6 m comparison used rectangular heads with a 0.15 m internal north curb, so its nominal 6 m case had 5.85 m clear depth. The selected witness was separately verified against the actual 6.00 m clear rounded head. Bay searches used the actual rounded geometry.",
                   "terminal_bay_pitch_m": 2.5995,
                   "start_uv_heading": [(WEST+EAST)/2, 8., 1.5*math.pi],
                   "goal": "Forward outbound within U midpoint +/-0.25 m, V 8..9 m, heading south +/-0.02 rad."},
    "method": {"search": "Bounded hybrid A*, ideal reversible bicycle, weighted heuristic; no optimality claim.",
               "position_grid_m": .16, "heading_grid_deg": 3., "primitive_length_m": 4.2*math.pi/30,
               "curvatures_per_m": [-1/4.2, -.5/4.2, 0., .5/4.2, 1/4.2],
               "gear_change_limit": 3, "node_limit": 250000, "terminal_bay_node_limit": 500000,
               "search_reserve_m": .14, "dense_rear_axle_step_max_m": .01,
               "body_reserve_m": .10, "between_sample_enclosure_m": .011,
               "independent_dense_pad_m": PAD,
               "continuity_bound_m": .005*(1+math.hypot(3.7,1.)/4.2)},
    "comparison": [],
    "chosen_head_depth_m": 6.,
    "limitations": ["A failed bounded/discretized search is not proof of impossibility.",
                    "Found paths are feasible witnesses in the stated drawing model, not optimal or universally comfortable manoeuvres.",
                    "Only the first west and first east bay were tested for arrival/departure; no all-38-bay, real street-entry, larger vehicle, door opening, slopes or real-world compliance claim.",
                    "Steering can change at primitive boundaries without rate constraints; drawings and candidate boundaries still require separate validation."],
}
for case in ("baseline", "36", "head3", "head5", "head6"):
    raw = json.loads((HERE / f"terminal-{case}.json").read_text())
    report["comparison"].append({k: raw[k] for k in
        ("id", "result", "expanded", "states", "gear_changes", "length_m") if k in raw})
report["independent_verification"] = verify("head6")
report["terminal_bay_verification"] = [verify("head6", side, direction)
    for side in ("W", "E") for direction in ("arrival", "departure")]
report["source_hashes"] = {name: hashlib.sha256((HERE/name).read_bytes()).hexdigest()
                            for name in ("terminal_search.cpp", "bay_search.cpp", "terminal_verify.py", "terminal-head6.json",
                                         "terminal-bay-W-arrival.json", "terminal-bay-W-departure.json",
                                         "terminal-bay-E-arrival.json", "terminal-bay-E-departure.json")}
assert report["independent_verification"]["passed"]
assert all(x["passed"] for x in report["terminal_bay_verification"])
(HERE / "terminal-maneuver-review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
print(json.dumps(report["independent_verification"], ensure_ascii=False, indent=2))
print(json.dumps(report["terminal_bay_verification"], ensure_ascii=False, indent=2))
