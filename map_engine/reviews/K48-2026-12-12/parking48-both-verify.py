"""Replay both ends of D against the archived F controls. Run from repo root.
python map_engine/reviews/K48-2026-12-12/parking48-both-verify.py --svg planas/map.svg
Requires shapely>=2 and numpy. Extracts no files and changes no map data.
"""

import argparse
import json
import tarfile
import xml.etree.ElementTree as ET
from hashlib import sha256
from math import atan2, ceil, cos, hypot, pi, remainder, sin
from pathlib import Path

import numpy as np
import shapely as S
from shapely.geometry import Polygon, shape

HERE = Path(__file__).parent
REFERENCE = Path("map_engine/reviews/F-network-model-2026-12-09")
STEP = 0.01
MARGIN = 0.112
SW = ((41.016841610427, 175.086162467410), (69.236328386630, 143.307072390951))
NE = ((82.563, 125.212), (67.998, 140.285))


def world(frame, x, y, angle=0):
    a, b = frame
    t = atan2(b[1] - a[1], b[0] - a[0])
    return (a[0] + x * cos(t) - y * sin(t), a[1] + x * sin(t) + y * cos(t), angle + t)


def stall(frame, left, right, depth):
    return Polygon(
        [
            world(frame, u, v)[:2]
            for u, v in [(left, 0), (right, 0), (right, -depth), (left, -depth)]
        ]
    )


def archive():
    index = json.loads((REFERENCE / "payload-index.json").read_bytes())
    payload = REFERENCE / index["archive"]
    if sha256(payload.read_bytes()).hexdigest() != index["archive_sha256"]:
        raise ValueError("F evidence package hash mismatch")
    need = {
        item["member"]: item["sha256"]
        for item in index["files"]
        if item["storage"] == "archive" and item["logical_path"].endswith(".json")
    }
    objects = {}
    with tarfile.open(payload, "r:gz") as f:
        for member in f:
            if member.name not in need:
                continue
            raw = f.extractfile(member).read()
            if sha256(raw).hexdigest() != need[member.name]:
                raise ValueError("F object hash mismatch")
            objects[member.name] = raw
    return {
        i["logical_path"].split(".map-work/")[-1]: objects[i["member"]]
        for i in index["files"]
        if i["member"] in objects
    }


def path_data(pose, ctrls, radius):
    x, y, t = pose
    pts = []
    for d, k in ctrls:
        if not abs(k) * radius <= 1 + 1e-8:
            raise ValueError("radius violation")
        ds = np.linspace(0, d, ceil(abs(d) / STEP) + 1)
        theta = t + ds * k
        cx = x + (np.sin(theta) - sin(t)) / k if k else x + ds * cos(t)
        cy = y - (np.cos(theta) - cos(t)) / k if k else y + ds * sin(t)
        pts.append(np.column_stack([cx, cy, theta, np.full_like(theta, d < 0)]))
        x, y, t = cx[-1], cy[-1], theta[-1]
    return np.concatenate(pts)


def bodies(points, model, margin=MARGIN):
    x, y, t, _ = points.T
    u, v = np.cos(t), np.sin(t)
    lo, le, hi, ri = model["model_rectangle_from_rear_axle_m"]
    corners = [
        (lo - margin, le - margin),
        (hi + margin, le - margin),
        (hi + margin, ri + margin),
        (lo - margin, ri + margin),
    ]
    return S.polygons(
        np.stack(
            [np.column_stack([x + a * u - b * v, y + a * v + b * u]) for a, b in corners], axis=1
        )
    )


def errors(p, q):
    return hypot(q[0] - p[0], q[1] - p[1]), abs(remainder(p[2] - q[2], 2 * pi))


OLD_NORTH = ((81.300478609770, 145.111495808145), (98.739649749612, 146.569340091776))
OLD_STOP = [77.0, 137.0, -0.82]
NEW_STOP = [79.23586867918505, 139.1605139860897, -0.82]


def opened_slot():
    # Bridge the archive's 0.6 mm avoidance inset at the vacated west end of the north row.
    return stall(OLD_NORTH, -0.0012, 2.50, 5.1012).buffer(0.00001)


def audit(data, sw, ne, north, approach, edits):
    req = json.loads(data["f-network/final-requirements.json"])
    models = {v["id"]: v for v in json.loads(data["f-review/vehicle-dimensions.json"])["models"]}
    paths = {
        Path(k).stem: json.loads(v) for k, v in data.items() if k.startswith("f-network/routes/")
    }
    static = S.union_all([sw, ne, north, approach])
    approach_nearest = {}
    overlap = float(S.area(approach.intersection(S.union_all([sw, ne, north]))))
    if overlap > 1e-6:
        raise ValueError(f"Pedestrian approach overlaps parking by {overlap:.5f} m²")
    S.prepare(static)
    modified = {}
    for key, steps in edits.items():
        key_ctrls = [(u["signed_distance_m"], u["curvature_per_m"]) for u in paths[key]["controls"]]
        for i, j, c in steps:
            key_ctrls[i:j] = c
        modified[key] = key_ctrls

    def controls(key):
        p = paths[key]
        old = [(u["signed_distance_m"], u["curvature_per_m"]) for u in p["controls"]]
        if key in modified:
            return modified[key], True
        changed = False
        for part in reversed(p.get("part_boundaries", [])):
            if part["part_id"] not in modified:
                continue
            i, j = part["control_range"]
            old[i:j] = modified[part["part_id"]]
            changed = True
        return old, changed

    changed = {}
    # The old test stop occupied the middle of the new perpendicular row.
    # Shift its arrival AND the matching departure together, preserving heading.
    starts = {k: r["start_pose_world"] for k, r in paths.items()}
    stops = {k: r["end_pose_world"] for k, r in paths.items()}
    starts["CAR-north-D_W_N-departure"] = NEW_STOP
    stops["CAR-north-D_W_N-arrival"] = NEW_STOP
    ends = {}
    checks = {}
    count = 0
    failed = []
    comparison = {}
    xmin, ymin, xmax, ymax = static.bounds
    # Composite routes are reconstructed from the same corrected subpath controls.
    for q in req["required_routes"]:
        key = q["id"]
        r = paths[key]
        vehicle = models[r["vehicle_id"]]
        c, edited = controls(key)
        poses = path_data(starts[key], c, vehicle["minimum_rear_axle_radius_m"])
        count += len(poses)
        ends[key] = poses[-1]
        xy, heading = errors(poses[-1], stops[key])
        if max(xy, heading) > 1e-6:
            failed.append(key + " end")
        # The radial cut is conservative for the largest vehicle in the F package.
        near = (
            (poses[:, 0] > xmin - 8)
            & (poses[:, 0] < xmax + 8)
            & (poses[:, 1] > ymin - 8)
            & (poses[:, 1] < ymax + 8)
        )
        if np.any(near):
            b = bodies(poses[near], vehicle)
            # Distance is to the envelope after the 11.2 cm expansion.
            gap = float(np.min(S.distance(approach, b)))
            if gap < approach_nearest.get("expanded_body_gap_m", float("inf")):
                approach_nearest = {"route": key, "expanded_body_gap_m": gap}
            if S.intersects(static, b).any():
                failed.append(key + " blocks D")
            checks[key] = len(b)
        if not edited:
            continue
        # Three versus four new SW bays. Replay identical routes in both layouts.
        if len(section := poses[(poses[:, 0] < 60) & (poses[:, 1] > 155)]):
            car = bodies(section, vehicle, 0)
            comparison[key] = {
                str(n): round(float(min(S.distance(stall(SW, x, 42.50, 5.25), car))), 4)
                for n, x in [(4, -10.20), (3, -7.50)]
            }
        scenario = json.loads(data["f-network/scenarios/" + r["scenario_id"] + "/manifest.json"])
        free = shape(
            json.loads(data["f-network/" + scenario["geometry_file"].split("/f-network/")[-1]])
        )
        free = free.union(opened_slot())
        S.prepare(free)
        cars = bodies(poses, vehicle)
        allowed = bool(S.covers(free, cars).all())
        if not allowed:
            failed.append(key + " archive occupancy")
        rev = poses[:, 3] == 1
        if np.any(rev):
            zone = shape(scenario["allowed_reverse_region"])
            zone = zone.union(opened_slot())
            S.prepare(zone)
            if not S.covers(zone, cars[rev]).all():
                failed.append(key + " reverse")
        changed[key] = {
            "samples": len(poses),
            "distance_m": round(sum(abs(d) for d, _ in c), 3),
            "end_delta_m": xy,
            "end_delta_rad": heading,
            "reverse_samples": int(rev.sum()),
            "within_F_occupancy": allowed,
        }
    for link in req["required_links"]:
        xy, hd = errors(ends[link["from_route_id"]], starts[link["to_route_id"]])
        if xy > link["position_tolerance_m"] or hd > link["heading_tolerance_rad"]:
            failed.append(link["from_route_id"] + " linkage")
    print(
        "F routes",
        len(ends),
        "adjusted",
        len(changed),
        "linkages",
        len(req["required_links"]),
        failed,
        flush=True,
    )
    return {
        "relocated_stop": {
            "id": "D_W_N",
            "old": OLD_STOP,
            "new": NEW_STOP,
            "shift_m": errors(OLD_STOP, NEW_STOP)[0],
        },
        "affected": changed,
        "sw_comparison_m": comparison,
        "total_routes": len(ends),
        "links": len(req["required_links"]),
        "total_samples": count,
        "nearby_route_samples": checks,
        "approach": {
            "area_m2": round(approach.area, 5),
            "parking_overlap_m2": round(overlap, 8),
            "nearest_F_route": approach_nearest,
        },
        "failures": failed,
    }


def clearance(data, sw, ne, north, approach):
    models = {v["id"]: v for v in json.loads(data["f-review/vehicle-dimensions.json"])["models"]}
    free = shape(
        json.loads(data["f-network/scenarios/network-all-occupied-quarter/free-space.json"])
    )
    swrev = shape(
        json.loads(data["f-network/scenarios/final-CAR-north-D_W_S-departure/manifest.json"])[
            "allowed_reverse_region"
        ]
    )
    nerev = shape(
        json.loads(data["f-network/scenarios/final-CAR-north-D_W_N-departure/manifest.json"])[
            "allowed_reverse_region"
        ]
    )
    free = free.union(opened_slot())
    nerev = nerev.union(opened_slot())
    # Extra swing clearance at the western bays is available on the junction side.
    offsets = [3.40, 3.40, 3.25, 3.15]
    starts = [world(SW, -8.75 + 2.5 * j + 8.2, offsets[j]) for j in range(4)]
    ctrls = [[(-4, 0), (-4.2 * pi / 2, -1 / 4.2), (0.30 - h, 0)] for h in offsets]
    targets = [stall(SW, -10 + j * 2.50, -7.50 + j * 2.50, 5.10) for j in range(4)]
    model = models["CAR"]
    R = model["minimum_rear_axle_radius_m"]
    for frame, indices in ((NE, range(8)), (OLD_NORTH, range(1, 7))):
        for j in indices:
            if frame == NE:
                sign = -1 if j in (2, 3) else 1
            else:
                sign = 1 if j < 4 else -1
            starts.append(world(frame, 2.50 * j + 1.25 + sign * R, -8.18, 0 if sign == 1 else pi))
            ctrls.append([(-R * pi / 2, sign / R), (-2.78, 0)])
            targets.append(stall(frame, 2.5 * j, 2.5 * j + 2.5, 5.10))
    results = []
    for i, (p, c, target) in enumerate(zip(starts, ctrls, targets)):
        rev = swrev if i < 4 else nerev
        poses = path_data(p, c, R)
        b = bodies(poses, model)
        obstacles = S.union_all(
            [g for j, g in enumerate(targets) if j != i] + [sw if i >= 4 else ne]
        )
        if i >= 12:
            pad = stall(OLD_NORTH, 2.50 * (i - 11), 2.50 * (i - 10), 5.1012)
            space = free.union(pad)
            zone = rev.union(pad)
        else:
            space = free
            zone = rev.union(target)
        container = sw if i < 4 else ne if i < 12 else north
        S.prepare(space)
        S.prepare(zone)
        S.prepare(obstacles)
        out = path_data(poses[-1, :3], [(-d, k) for d, k in c[::-1]], R)
        back = bodies(out, model)
        checks = {
            "fits_drawing": container.buffer(1e-7).covers(target),
            "reverse_in_bounds": bool(S.covers(zone, b).all()),
            "arrives_inside": target.covers(b[-1]),
            "returns_to_start": max(errors(out[-1], p)) < 1e-7,
            "free_both_directions": bool(S.covers(space, b).all() and S.covers(space, back).all()),
            "pedestrian_approach_clear": bool(
                not S.intersects(approach, b).any() and not S.intersects(approach, back).any()
            ),
            "other_stalls_clear": bool(
                not S.intersects(obstacles, b).any() and not S.intersects(obstacles, back).any()
            ),
        }
        passed = all(checks.values())
        if not passed:
            print("FAIL", i, checks)
        results.append(
            {
                "id": (f"SW-{i + 1}" if i < 4 else f"NE-{i - 3}" if i < 12 else f"N-{i - 11}"),
                "ok": passed,
                "samples": len(b) + len(back),
                "checks": checks,
                "distance_to_other_stalls_m": round(
                    float(min(S.distance(obstacles, bodies(poses, model, 0)))), 4
                ),
                "expanded_body_gap_to_approach_m": round(
                    float(min(np.min(S.distance(approach, b)), np.min(S.distance(approach, back)))),
                    5,
                ),
                "start_xy_rad": p,
                "controls_m_inv_m": c,
            }
        )
    print("Local maneuvers", sum(row["ok"] for row in results), "of", len(results))
    return results


def row_shapes(svg, requests):
    """Read simple planar paths only, rejecting transforms or curved replacements."""
    import re

    groups = {
        g.get("data-object-id"): g for g in ET.fromstring(svg).iter() if g.get("data-object-id")
    }
    for request in requests:
        for item in json.loads(request.read_text(encoding="utf-8-sig"))["operations"]:
            if item["op"] == "remove_object":
                groups.pop(item["object_id"], None)
            elif item["op"] in ("add_object", "replace_object"):
                groups[item["object_id"]] = ET.fromstring(item["xml"])
            else:
                raise ValueError("Provide the complete SVG to replay this request type")
    keys = [
        "proposal-d-west-parking-surface",
        "k17-northeast-terminal-bay",
        "proposal-d-north-parking-surface",
        "k48-liepojos-approach",
    ]
    if any(k in groups for k in ("k18-west-parallel-bay", "k48-northeast-parallel-bays")):
        raise ValueError("A superseded parallel bay is still present in the input")
    rows = []
    hashes = {}
    for key in keys:
        g = groups[key]
        path = g[0].get("d", "")
        if g.get("transform") or g[0].get("transform") or not re.fullmatch(r"[MLZ 0-9.\-]+", path):
            raise ValueError("Unrecognized footprint " + key)
        coords = [(float(x), float(y)) for x, y in re.findall(r"[ML]([-0-9.]+) ([-0-9.]+)", path)]
        geom = Polygon(coords)
        if not geom.is_valid:
            raise ValueError(key)
        hashes[key] = sha256(path.encode()).hexdigest()
        rows.append(geom)
    return rows[0], rows[1], rows[2], rows[3], hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--requests", nargs="*", type=Path, default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    src = args.svg.read_bytes()
    sw, ne, north, approach, hashes = row_shapes(src, args.requests)
    data = archive()
    changes = (HERE / "parking48-both-controls.json").read_bytes()
    f = audit(data, sw, ne, north, approach, json.loads(changes))
    local = clearance(data, sw, ne, north, approach)
    ok = not f["failures"] and all(row["ok"] for row in local)
    report = {
        "ok": ok,
        "scope": "K48: two D row ends, archived F occupancy, static geometry test. No on-site traffic or legal certification.",
        "limitations": [
            "Three D rows and the pedestrian approach updated in F. Other objects remain those of F. D_W_N test stop moved from an occupied bay to the same aisle on arrival and departure.",
            "All F end poses, links and intersections with both D ends and the approach replayed. Full F occupied floor and reverse permissions rechecked for changed routes.",
            "A local parking probe begins in the aisle. Reverse allowance adds only its target plus 1.2 mm at archived F seams. Departure exactly retraces arrival forwards.",
            "CAR is 4.50 by 1.80 m without mirrors. No simultaneous moving obstacles.",
        ],
        "svg_sha256": sha256(src).hexdigest(),
        "request_sha256": {
            path.name: sha256(path.read_bytes()).hexdigest() for path in args.requests
        },
        "footprint_sha256": hashes,
        "edits_sha256": sha256(changes).hexdigest(),
        "step_m": STEP,
        "body_margin_m": MARGIN,
        "minimum_car_rear_axle_radius_m": 4.2,
        "F_replay": f,
        "maneuvers": local,
    }
    result = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
