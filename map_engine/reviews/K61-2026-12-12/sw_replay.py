"""Static SW-11…19 full-trip witnesses. Hypothetical bay windows, never a traffic permit."""

import argparse
import cmath
import hashlib
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import shapely as S

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "K49-L-2026-12-12"))
from stop_parking import K48, k, require, rows, stop, trials
from map_engine.geometry import IDENTITY
from map_engine.surface_quality import _shape


def route_controls(routes, edits, key):
    """Apply the archived K48 corrections, including edits to component routes."""
    route = routes[key]
    seq = [(u["signed_distance_m"], u["curvature_per_m"]) for u in route["controls"]]
    if key in edits:
        for i, j, changes in edits[key]:
            seq[i:j] = changes
    else:
        for part in reversed(route.get("part_boundaries", [])):
            if part["part_id"] in edits:
                i, j = part["control_range"]
                seq[i:j] = route_controls(routes, edits, part["part_id"])
    return seq


def tangent(p, q, radius):
    """Forward arc, common internal tangent and counter-arc between two exact poses."""
    a = complex(*p[:2]) + 1j * radius * cmath.exp(1j * p[2])
    b = complex(*q[:2]) - 1j * radius * cmath.exp(1j * q[2])
    length = math.sqrt(abs(b - a) ** 2 - (2 * radius) ** 2)
    bearing = cmath.phase(b - a) + math.atan2(2 * radius, length)
    first = math.remainder(bearing - p[2], math.tau) * radius
    last = math.remainder(bearing - q[2], math.tau) * radius
    require(first >= 0 and last >= 0, "No forward tangent")
    return [(first, 1 / radius), (length, 0), (last, -1 / radius)]


def replay(svg):
    print("SVG SHA-256", hashlib.sha256(svg).hexdigest())
    root = ET.fromstring(svg)
    data = k.archive()
    model = next(m for m in json.loads(data["f-review/vehicle-dimensions.json"])["models"]
                 if m["id"] == "CAR")
    radius = model["minimum_rear_axle_radius_m"]
    routes = {Path(n).stem: json.loads(v) for n, v in data.items() if n.startswith("f-network/routes/")}
    edits = json.loads((K48 / "parking48-both-controls.json").read_bytes())
    portals = json.loads(data["f-network/final-requirements.json"])["north_portals"]
    ends = {end: json.loads(data[
        f"f-network/scenarios/final-CAR-north-D_W_{end}-departure/manifest.json"
    ]) for end in ("N", "S")}
    north_mask = k.shape(ends["N"]["allowed_reverse_region"]).union(k.opened_slot())
    old_mask = north_mask.union(k.shape(ends["S"]["allowed_reverse_region"]))

    # Keep K49's occupied floor, pedestrian and fixture exclusions. Also test
    # today's four protected lane markings and the new median including its rim.
    sw, ne, north, apron, _ = k.row_shapes(svg, [])
    floor = k.shape(json.loads(data["f-network/scenarios/network-all-occupied-quarter/free-space.json"]))
    blockers = S.union_all([*dict(rows(root)).values(), apron])
    common = max(S.get_parts(floor.union(k.opened_slot()).difference(blockers)), key=lambda g: g.area)
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    edges = [s.split("/")[0] for s in ends["N"]["traffic_barrier_ids"]]
    require(len(set(edges)) == 4, "Unexpected lane constraints")
    paint = [_shape(groups[key][0], IDENTITY, sample_curves=True) for key in edges]
    median = _shape(groups["k61-north-grass-median"][0], IDENTITY, sample_curves=True)
    current = S.union_all([stop(root), median.buffer(.08), *paint])
    S.prepare(current)
    S.prepare(common)

    def leg(start, seq, goal, free, reverse, name, portal=None):
        poses = k.path_data(start, seq, radius)
        require(max(k.errors(poses[-1], goal)) < 1e-6, name + " endpoint")
        if portal:
            require(any(max(k.errors(p, portals[portal])) < 1e-6 for p in poses), name + " gate")
        bodies = k.bodies(poses, model)
        require(S.covers(free, bodies).all(), name + " occupancy")
        require(not S.intersects(current, bodies).any(), name + " live obstacles")
        backing = bodies[poses[:, 3] > 0]
        require(S.covers(reverse, backing).all(), name + " reverse scope")
        return backing

    # Reuse the north road entry up to the last straight before the aisle.
    # Shared forward connectors bypass no reverse controls. The F departure
    # still uses its actual K48 stop pose and original north reverse scope.
    incoming, outgoing = ("CAR-north-D_W_N-" + s for s in ("arrival", "departure"))
    prefix = route_controls(routes, edits, incoming)[:11]
    start = routes[incoming]["start_pose_world"]
    splice = k.path_data(start, prefix, radius)[-1]
    a, b = [k.world(k.SW, x, 3.08) for x in (18, 41)]
    seq = prefix + tangent(splice, a, radius)
    require(not len(leg(start, seq, a, common, north_mask, "arrival", "incoming_pose")),
            "Entry must stay forward")
    seq = tangent(b, k.NEW_STOP, radius) + route_controls(routes, edits, outgoing)
    leg(b, seq, routes[outgoing]["end_pose_world"], common, north_mask, "exit", "outgoing_pose")

    verified = set()
    for name, frame, j, target, pose, turn in trials(model, {k.SW: sw, k.NE: ne, k.OLD_NORTH: north}):
        if frame != k.SW or not 6 <= j <= 14:
            continue
        require(sw.buffer(1e-7).covers(target), name + " footprint")
        s = 2.5 * j
        # The trial window can only restrict the existing empty aisle. Only
        # this target opens, with the K49 seam allowance at its mouth alone.
        limit = S.Polygon([k.world(frame, s + x, y)[:2]
                           for x, y in [(-2.5, 0), (10, 0), (10, 5.5), (-2.5, 5.5)]])
        patch = target.union(k.stall(frame, s, s + 2.5, -.0012))
        space = common.union(patch)
        local = common.intersection(limit).union(patch)
        archived = old_mask.union(patch)
        for mask in (space, local, archived):
            S.prepare(mask)
        parked = k.path_data(pose, turn, radius)[-1]
        require(target.covers(k.bodies(parked[None, :], model)[0]), name + " parked")
        station = s + 1.25 + radius
        reach = [(station - 18, 0)] + turn
        leave = [(-d, c) for d, c in turn[::-1]] + [(41 - station, 0)]
        backing = leg(a, reach, parked, space, local, name + " in")
        require(not len(leg(parked[:3], leave, b, space, local, name + " out")),
                name + " exit must stay forward")
        missed = np.count_nonzero(~S.covers(archived, backing))
        print(f"{name}: outside F terminal windows {missed}/{len(backing)}, outside trial window 0")
        verified.add(name)
    require(verified == {f"SW-{i}" for i in range(11, 20)}, "Missing trials")
    print("9/9 static north-to-stall-to-north chains. Local reverse windows are hypothetical.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    replay(parser.parse_args().svg.read_bytes())
