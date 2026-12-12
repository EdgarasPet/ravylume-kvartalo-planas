"""Replay local pedestrian and vehicle witnesses against the SVG. No files written."""

import argparse
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from itertools import pairwise
from math import pi
from pathlib import Path
from statistics import median

import shapely as S

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from map_engine import cycle_passages, walk_routes
from map_engine import parking_quality as pq
from map_engine.geometry import IDENTITY
from map_engine.surface_quality import _shape, court_bond_use

K48 = HERE.parent / "K48-2026-12-12"
spec = importlib.util.spec_from_file_location("parking48", K48 / "parking48-both-verify.py")
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stop(root):
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    key = "k49-liepojos-cycle-passage"
    require(key in groups, "No tagged Liepojos link")
    order = list(groups)
    require(
        order.index(key) > order.index("liepojos-cycle-profile-v1"),
        "Cycle profile conceals warnings",
    )
    [band] = cycle_passages._bands(groups[key])
    pads = [
        _shape(n, IDENTITY)
        for n in groups[key]
        if n.get("fill") == "url(#maxima-west-crossing-warning-tile)"
    ]
    require(
        len(pads) == 2 and all(band.intersection(g).area > 0.4 for g in pads),
        "Missing or detached warning pad",
    )
    line = S.LineString(
        [
            (69.198446, 128.960993),
            (67.243593, 130.965625),
            (68.424894, 132.117592),
            (70.061771, 135.985489),
            (69.587934, 137.442048),
            (67.362705, 140.440107),
        ]
    )
    require(all(line.intersects(g) for g in pads), "Probe misses the tactile surface")
    registry = json.loads(Path("map_engine/registry.json").read_bytes())["objects"]
    free, walk, features = walk_routes.ground(root, registry)
    require(free.covers(line.buffer(walk_routes.RADIUS)), "Pedestrian passage obstructed")
    require(band.difference(free).area < 0.001, "Crossing mouth narrowed")
    require(all(key != k for k, _ in walk), "Crossing became a route destination")
    require(
        not any(g.intersects(dict(features)["barrier"]) for g in pads),
        "Equipment intersects warning",
    )
    print(f"Stop: {line.length:.2f} m, 0.60 m continuous probe, two warning pads.")
    # Re-check all vehicle envelopes against the *current* pedestrian floor,
    # physical fixtures, steps, ramps, and kerbs, even where an archived edge
    # has been retired or a parking mask is temporarily opened for its target.
    current = S.union_all(
        [free, *(g for role, g in features if role in {"barrier", "kerb", "steps", "ramp"})]
    )
    S.prepare(current)
    return current


def rows(root):
    for group in pq._groups(root):
        for node in group:
            part = node.get("data-part")
            if part == "parking-surface" or (
                not part
                and node.get("fill") == "url(#court-bond)"
                and court_bond_use(group.get("data-kind"), part) == "parking"
            ):
                for p in pq._parts(node):
                    if p.area > 6:
                        yield group.get("data-object-id"), p


def axis(p):
    u, w, h = pq._rect(p)
    # A single perpendicular bay has the shorter side along its opening.
    return (u, w) if w >= 7 else (u * 1j, h)


def stations(root, surfaces):
    """Probe between neighbouring stripes. Include one terminal pitch at an open end."""
    stripes = {k: [] for k in surfaces}
    for group in pq._groups(root):
        for node in group:
            colour = node.get("stroke") if node.get("fill") == "none" else node.get("fill")
            if node.get("data-part") != "separator" and colour not in {
                "#faf4df",
                "rgb(250, 244, 223)",
            }:
                continue
            for mark in pq._parts(node):
                if not 0.04 <= mark.area <= 2:
                    continue
                u, w, h = pq._rect(mark)
                if not (1.8 <= w <= 6.8 and 0.035 <= h <= 0.28 and mark.area > 0.95 * w * h):
                    continue
                for key, p in surfaces.items():
                    ax, _ = axis(p)
                    if abs((ax / u).real) < 0.15 and p.intersection(mark).area >= 0.4 * mark.area:
                        stripes[key].append((complex(*mark.centroid.coords[0]) / ax).real)
    for key, p in surfaces.items():
        ax, length = axis(p)
        lo = min((complex(*pt) / ax).real for pt in p.exterior.coords)
        hi = lo + length
        ticks = sorted(stripes[key])
        pitch = median(b - a for a, b in pairwise(ticks)) if len(ticks) > 1 else length
        if not ticks:
            require(length < 4, f"{key}: missing paint")
            ticks = [lo, hi]
        if ticks[0] - lo >= 2:
            ticks.insert(0, max(lo, ticks[0] - pitch))
        if hi - ticks[-1] >= 2:
            ticks.append(min(hi, ticks[-1] + pitch))
        yield key, list(pairwise(ticks))


def openings(root, data, surfaces, common):
    center = max(S.get_parts(common.buffer(-1.012)), key=lambda p: p.area)
    S.prepare(center)
    S.prepare(common)
    req = json.loads(data["f-network/final-requirements.json"])
    for side in ("incoming", "outgoing"):
        for pose in [req["north_portals"][side + "_pose"], req["south_portals"]["CAR-S"][side]]:
            require(center.covers(S.Point(pose[:2])), f"Gate {pose} disconnected")
    counts = {}
    other = []
    for key, xs in stations(root, surfaces):
        p = surfaces[key]
        ax, _ = axis(p)
        y = (complex(*p.centroid.coords[0]) / ax).imag
        valid = {-1, 1}
        cuts = []
        for left, right in xs:
            x = (left + right) / 2
            z = complex(x, y) * ax
            a, b = z - 6j * ax, z + 6j * ax
            cut = S.LineString([(a.real, a.imag), (b.real, b.imag)]).intersection(p)
            require(
                not cut.is_empty and cut.geom_type == "LineString", f"{key}: ambiguous frontage"
            )
            cuts.append(cut)
            for sign in list(valid):
                tip = complex(*cut.coords[-1 if sign == 1 else 0])
                start = tip + sign * 0.1j * ax
                end = tip + sign * 2.7j * ax
                ray = S.LineString([(start.real, start.imag), (end.real, end.imag)])
                if not common.covers(ray) or not center.covers(S.Point(end.real, end.imag)):
                    valid.remove(sign)
        require(valid and xs, f"{key}: disconnected aisle")
        counts[key] = len(xs)
        if key in {
            "proposal-d-west-parking-surface",
            "proposal-d-north-parking-surface",
            "k17-northeast-terminal-bay",
        }:
            continue
        sign = min(valid)
        for j, ((left, right), cut) in enumerate(zip(xs, cuts), 1):
            tip = complex(*cut.coords[-1 if sign == 1 else 0])
            axis_end = tip + sign * ax
            frame = [(tip.real, tip.imag), (axis_end.real, axis_end.imag)]
            half = (right - left) * 0.5
            slot = p.intersection(
                S.Polygon(
                    [
                        k.world(frame, u, v)[:2]
                        for u, v in [(-half, 1), (-half, -6), (half, -6), (half, 1)]
                    ]
                )
            )
            other.append((key, j, frame, slot))
    print("Both gates, connected row-front probes:", counts)
    print(f"{sum(counts.values())} probes over {len(counts)} rows (not a certified bay count).")

    return other


def trials(model, footprints):
    # Reuse the checked K48 controls, but compute all body envelopes anew.
    old = json.loads((K48 / "parking48-both-verify.json").read_bytes())
    for item in old["maneuvers"]:
        ident = item["id"]
        kind, n = ident.split("-")
        if kind == "NE":
            # The stop-facing row now has parallel bays. Replay their own turns below.
            continue
        frame, base = {"SW": (k.SW, -5), "N": (k.OLD_NORTH, 0)}[kind]
        j = base + int(n)
        target = k.stall(frame, j * 2.50, (j + 1) * 2.50, 5.10)
        yield ident, frame, j, target, item["start_xy_rad"], item["controls_m_inv_m"]
    radius = model["minimum_rear_axle_radius_m"]
    for j in range(17):
        sign = -1 if j in (4, 5) else 1
        h = 3.08 if j < 15 else 3.50
        start = k.world(k.SW, 1.25 + 2.50 * j + sign * radius, h, 0 if sign == 1 else pi)
        controls = [(-radius * pi / 2, -sign / radius), (0.30 - h, 0)]
        target = k.stall(k.SW, j * 2.50, (j + 1) * 2.50, 5.10)
        yield f"SW-{j + 5}", k.SW, j, target, start, controls

    # K61. Anchor the three parallel slots to the existing 20 m stop kerb.
    # Their aisle face continues the end of the perpendicular row across
    # the pedestrian inlet. Facing the last car SW keeps it inside the map.
    face = S.LineString([k.NE[0], k.world(k.NE, 23, 0)[:2]])
    depth = face.distance(S.Point(k.SW[1]))
    pitch = 20 / 3
    frame = tuple(k.world(k.NE, x, -depth)[:2] for x in (20, 0))
    require(abs(footprints[k.NE].area - 20 * depth) < 1e-6, "Stop row depth")
    for j in range(3):
        target = k.stall(frame, j * pitch, (j + 1) * pitch, depth)
        sign = 1 if j < 2 else -1
        x = j * pitch + (1.98 if sign == 1 else pitch - 1.98)
        parked = k.world(frame, x, -1.32, 0 if sign == 1 else pi)
        # Ease out, reverse at opposite lock, then follow a pair of
        # counter-arcs into the aisle. Arrival reverses the complete path.
        turn = sign / radius
        exit_controls = [
            (0.60, turn),
            (-1.10, -turn),
            (radius - 1.70, turn),
            (radius, -turn),
            (1.0, 0),
        ]
        start = k.path_data(parked, exit_controls, radius)[-1, :3]
        controls = [(-d, c) for d, c in reversed(exit_controls)]
        yield f"NE-{j + 1}", k.NE, j, target, start, controls


def turns(data, common, footprints, current):
    model = next(
        m
        for m in json.loads(data["f-review/vehicle-dimensions.json"])["models"]
        if m["id"] == "CAR"
    )
    masks = [
        k.shape(
            json.loads(
                data[f"f-network/scenarios/final-CAR-north-D_W_{end}-departure/manifest.json"]
            )["allowed_reverse_region"]
        )
        for end in ("N", "S")
    ]
    reverse = S.union_all([*masks, k.opened_slot()])
    radius = model["minimum_rear_axle_radius_m"]
    extra = []
    seen = set()
    for name, frame, j, target, start, controls in trials(model, footprints):
        row = footprints[frame]
        require((frame, j) not in seen and row.buffer(1e-7).covers(target), name + " footprint")
        seen.add((frame, j))
        poses = k.path_data(start, controls, radius)
        back = k.path_data(poses[-1, :3], [(-d, c) for d, c in controls[::-1]], radius)
        require(max(k.errors(back[-1], start)) < 1e-7, name + " exit")
        arrival = k.bodies(poses, model)
        departure = k.bodies(back, model)
        require(target.covers(arrival[-1]), name + " pose")
        # Only the target is opened. Bridge the archive's 0.6 mm avoidance inset.
        patch = target.buffer(0.0012)
        space = common.union(patch)
        S.prepare(space)
        require(
            S.covers(space, arrival).all() and S.covers(space, departure).all(), name + " occupancy"
        )
        require(
            not S.intersects(current, arrival).any() and not S.intersects(current, departure).any(),
            name + " current obstacle",
        )
        zone = reverse.union(patch)
        S.prepare(zone)
        if not S.covers(zone, arrival).all():
            extra.append(name)
    expected = {(k.SW, j) for j in range(-4, 17)}
    expected.update((k.OLD_NORTH, j) for j in range(1, 7))
    expected.update((k.NE, j) for j in range(3))
    require(seen == expected, f"Unexpected D manoeuvres: {seen ^ expected}")
    print(f"D: {len(seen)} local arrivals and retraced exits. Outside F endpoint windows:", extra)


def update_fronts(root, network, common, blockers):
    # Reopen only pixels formerly occupied by a longer parking polygon on the
    # archived drivable floor. Keep the existing raised pedestrian apron intact.
    old = S.union_all(
        [
            k.shape(row["geometry"])
            for row in network["occupied_parking"]
            if row["owner"] in {"row33-3", "row33-4"}
        ]
    )
    drivable = k.shape(network["drivable_without_parked_vehicles"])
    fill = old.buffer(0.0012).intersection(drivable)
    # Retire an F sliver only if its source object actually left the drawing.
    key = "maxima-covered-entry-apron-edge49-0"
    if not any(n.get("data-object-id") == key for n in root.iter()):
        piece = next(
            k.shape(o["geometry"])
            for o in network["non_driving_and_structural_obstacles"]
            if o["owner"] == key
        )
        require(piece.area < 0.018, "Unknown apron change")
        road = next(
            k.shape(o["geometry"])
            for o in network["vehicle_surfaces"]
            if o["owner"] == "c4eb90dd-3d60-43e3-8556-c3ca868981d6"
        )
        patch = piece.buffer(0.0012).intersection(road)
        for group in ("physical_curbs", "non_driving_and_structural_obstacles"):
            for o in network[group]:
                if o["owner"] != key:
                    require(
                        not patch.intersects(k.shape(o["geometry"])), "Unresolved F obstruction"
                    )
        fill = fill.union(patch)
    return common.union(fill.difference(blockers))


def sweep(model, frame, target, common, current):
    radius = model["minimum_rear_axle_radius_m"]
    # Fixed geometric candidates. Check full car rectangles on arrival and departure.
    space = common.union(target.buffer(0.0012))
    S.prepare(space)
    for offset, shift in ((3.08, 0), (2.75, -0.10), (3.50, 0.15)):
        for sign in (1, -1):
            start = k.world(frame, sign * (radius + shift), offset, 0 if sign == 1 else pi)
            controls = [(-radius * pi / 2, -sign / radius), (radius - offset - 3.78, 0)]
            poses = k.path_data(start, controls, radius)
            arrival = k.bodies(poses, model)
            if not target.covers(arrival[-1]) or not S.covers(space, arrival).all():
                continue
            if S.intersects(current, arrival).any():
                continue
            back = k.path_data(poses[-1, :3], [(-d, c) for d, c in controls[::-1]], radius)
            if (
                max(k.errors(back[-1], start)) < 1e-7
                and S.covers(space, k.bodies(back, model)).all()
                and not S.intersects(current, k.bodies(back, model)).any()
            ):
                return True
    return False


def other_turns(root, data, common, blockers, targets, current):
    model = next(
        m
        for m in json.loads(data["f-review/vehicle-dimensions.json"])["models"]
        if m["id"] == "CAR"
    )
    common = update_fronts(root, json.loads(data["f-network/network-model.json"]), common, blockers)
    failed = []
    for key, j, frame, slot in targets:
        if not sweep(model, frame, slot, common, current):
            failed.append((key, j, frame[0]))
    print(f"Other local turns: {len(targets) - len(failed)}/{len(targets)}. Unconfirmed: {failed}")
    require(not failed, "Parking manoeuvre check incomplete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument(
        "--all-turns", action="store_true", help="Sweep all inferred slots outside D"
    )
    args = parser.parse_args()
    svg = args.svg.read_bytes()
    root = ET.fromstring(svg)
    current = stop(root)
    issues = []
    audit = pq.scan(root, lambda code, *a, **kw: issues.append(code))
    require(not issues, f"Parking warnings: {issues}")
    print("Regular paint:", audit)
    sw, ne, north, approach, _ = k.row_shapes(svg, [])
    surfaces = dict(rows(root))
    data = k.archive()
    expected = {
        o["owner"] for o in json.loads(data["f-network/network-model.json"])["occupied_parking"]
    }
    require(expected <= surfaces.keys(), f"Missing rows {expected - surfaces.keys()}")
    floor = k.shape(
        json.loads(data["f-network/scenarios/network-all-occupied-quarter/free-space.json"])
    )
    blockers = S.union_all([*surfaces.values(), approach])
    common = max(
        S.get_parts(floor.union(k.opened_slot()).difference(blockers)), key=lambda p: p.area
    )
    targets = openings(root, data, surfaces, common)
    turns(data, common, {k.SW: sw, k.NE: ne, k.OLD_NORTH: north}, current)
    if args.all_turns:
        other_turns(root, data, common, blockers, targets, current)


if __name__ == "__main__":
    main()
