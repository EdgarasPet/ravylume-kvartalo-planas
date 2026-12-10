"""Check the proposed NW furniture and archived pedestrian clearances.

Run with Python from the repository root. The audit is read-only. All lengths
are in local plan metres. These static envelopes do not certify real doors,
ramps, slopes, manoeuvring, simultaneous use, regulations or site conditions.
"""
import argparse
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import sys

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from map_engine.geometry import IDENTITY, element_bounds, local_name
from map_engine.zones import (
    _Document, _edges, _linear_paths, _point_inside, _point_segment_distance,
    _segment_distance, _segment_inside, _shape,
)

EPS = 1e-9
# The drawing stores six decimal places. Allow two micrometres in rotated axes.
TOL = 2e-6
SOURCES = {
    "walk": "be351347-ce0f-419a-9a55-614a2d6ddb37",
    "wall": "auto-building-4425e20f-9a10-596f-b64f-b106df9a1b4f",
    "canopy": "7c9519b5-bd0d-41f8-80ef-e5966073748b",
    "north_parking": "row33-0",
    "road": "15b4fdd6-9d78-43ba-855b-3f20d017f720",
    "west_parking": "row33-3",
    "ramp": "maxima-return-ramp-deck",
    "west_entry": "maxima-covered-entry-apron",
    "kerb": "de7ad722-389f-4089-a96e-03e9dbacf27d",
    "north_door_box": "door-7",
    "west_door_box": "door-2",
}
ORIGIN = (31.726, 202.020)
LENGTH = math.hypot(6.978, -8.754)
U = (6.978 / LENGTH, -8.754 / LENGTH)
V = (U[1], -U[0])
RACKS = (3.20, 4.85, 6.50)
BENCH = "j-bench-20261210"
SYMBOL = "j-cycle-mark-20261210"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def coord(u, v):
    return tuple(o + u * a + v * b for o, a, b in zip(ORIGIN, U, V))


def local(p):
    return tuple(sum((x - o) * a for x, o, a in zip(p, ORIGIN, axis)) for axis in (U, V))


def box(x, y, xx, yy):
    return [(x, y), (xx, y), (xx, yy), (x, yy)]


def rect(u, v, uu, vv):
    return [coord(x, y) for x, y in box(u, v, uu, vv)]


def gap(first, second, closed=True):
    return min(_segment_distance(a, b, c, d, EPS)
               for a, b in _edges(first, closed) for c, d in _edges(second))


def separate(a, b):
    return (gap(a, b) > EPS and not _point_inside(a[0], b, EPS)
            and not _point_inside(b[0], a, EPS))


def read_sources(doc):
    """Bind the coordinates used here independently of unrelated map changes."""
    floor, obstacles, values = [], {}, []
    for name, key in sorted(SOURCES.items()):
        group = doc.objects[key]
        require(doc.contexts[group][0] == IDENTITY, key)
        if "door" in name:
            obstacles[name] = box(*element_bounds(group))
            continue
        node = group[0]
        require(doc.contexts[node][0] == IDENTITY, key)
        values.append(node.get("d"))
        paths = [p for p, _ in _linear_paths(node.get("d"))]
        if name == "walk":
            floor = paths
        else:
            require(len(paths) == 1, key)
            obstacles[name] = paths[0]
    require(sha256("\n".join(values).encode()).hexdigest() ==
            "8ee24c9b94c97c312f6f5e9e98c2063c4def36e6d3c340fa2cdc03d716b1c4f1",
            "Changed reference path. Review the new geometry.")
    for name, centre in (("north_door_box", (27.928, 204.022)),
                         ("west_door_box", (23.314, 240.045))):
        require(_point_inside(centre, obstacles[name], EPS), name)
    return floor, obstacles


def read_g(archive):
    """Read the four G result files, verifying their stored digests and baseline."""
    archive = Path(archive) if archive else ROOT / "map_engine/reviews/G-pedestrian-network-2026-12-09"
    manifest = json.loads((archive / "file-manifest.json").read_bytes())
    routes = {}

    def read(name):
        payload = (archive / name).read_bytes()
        ref = next(r for r in manifest["files"] if r["path"] == name)
        require(len(payload) == ref["size_bytes"] and sha256(payload).hexdigest() == ref["sha256"], name)
        data = json.loads(payload)
        require(data.get("map_hash", data.get("map_sha256")) == manifest["baseline_map_sha256"], name)
        return data

    def add(name, item, reserve):
        require(item["pass"], name)
        routes[name] = (item["points"], item["radius_m"] + reserve)

    for file in ("a-corridor-results.json", "b-c-corridor-results.json"):
        group = read(file)
        for name, item in group["routes"].items():
            if item["pass"]:
                add(name, item, group["normalization_m"])
            else:
                require(name == "c_west_north_walk_to_north_entry_approach", name)
    for item in read("d-e-exterior-audit.json")["witnesses"]:
        require(item["passed"], item["id"])
        radius = item["proved_disc_diameter_m"] / 2 + item["curve_reserve_m"]
        routes[item["id"]] = (item["coordinates"], radius)
    crossing = read("crossings-results.json")
    for name, item in crossing["zebra_links"].items():
        add("zebra_" + name, item["proof"], item["normalization_m"])
    south = crossing["cycle_links"]["south_marked_road_crossing"]
    add("south_cycle", south["actual_drawn_ground_proof"], .001)
    require(len(routes) == 26, "Changed G witness count")
    return routes


def compare_g(shapes, archive=None):
    """Compare {name: (polygon or single centre as a list of points, radius)}.

    The test uses archived centreline paths, disc radii and small reserves.
    It does not rerun the original search or infer a route under the canopy.
    """
    routes = read_g(archive)
    require(shapes, "Empty equipment set")
    nearest = {}
    for name, (q, radius) in shapes.items():
        require((len(q) == 1 or len(q) >= 3) and math.isfinite(radius) and radius >= 0, name)
        require(all(len(p) == 2 and all(math.isfinite(x) for x in p) for p in q), name)
        distances = {}
        for key, (axis, reserve) in routes.items():
            if len(q) == 1:
                distance = min(_point_segment_distance(q[0], a, b) for a, b in _edges(axis, False))
            else:
                require(not any(_point_inside(p, q, EPS) for p in axis), (name, key))
                distance = gap(axis, q, closed=False)
            distances[key] = distance - radius - reserve
            require(distances[key] > EPS, (name, key, distances[key]))
        key = min(distances, key=distances.get)
        nearest[name] = {"route": key, "gap_m": round(distances[key], 6)}
    return {"witnesses": len(routes), "comparisons": len(routes) * len(shapes), "nearest": nearest}


def check_paint(doc, key, bounds, rack_u=None):
    """Use round stroke widths and true radii for circles in the local frame."""
    require(doc.objects[key].get("data-source-status") == "proposal", key)
    lo, bottom, hi, top = bounds
    feet, bars, count = [], [], 0
    for record in doc.records:
        if record.owner != key:
            continue
        require(record.visible and record.matrix == IDENTITY, key)
        node = record.element
        if local_name(node.tag) == "circle":
            points = [(float(node.get("cx")), float(node.get("cy")))]
            radius = float(node.get("r")) + _shape(record).radius
            if math.isclose(radius, .08):
                feet.append(points[0])
        else:
            ink = _shape(record)
            require(ink is not None, key)
            points = [p for ring, _, _ in ink.parts for p in ring]
            radius = ink.radius
            if rack_u is not None and len(points) == 2:
                bars.append((points, radius))
        count += 1
        for p in points:
            u, v = local(p)
            require(lo - TOL <= u - radius and u + radius <= hi + TOL and
                    bottom - TOL <= v - radius and v + radius <= top + TOL, (key, p, radius))
    require(count, key)
    if rack_u is not None:
        ends = [coord(rack_u, v) for v in (1.10, 2.00)]
        require(len(feet) == 2 and all(min(math.dist(p, f) for f in feet) < TOL for p in ends), key)
        require(any(abs(2*r - .087) < TOL and all(
            min(math.dist(p, q) for q in points) < TOL for p in ends) for points, r in bars), key)
    return count


def verify_west(svg="planas/map.svg", archive=None):
    raw = Path(svg).read_bytes()
    doc = _Document(raw)
    floor, obstacles = read_sources(doc)
    occupied = {}
    counts = {}
    for index, u in enumerate(RACKS, 1):
        key = f"j-rack-{index}-20261210"
        counts[key] = check_paint(doc, key, (u-.08, 1.02, u+.08, 2.08), u)
        # Two 2.00 × 0.70 m bicycles with 0.45 m centreline offsets.
        occupied[key] = rect(u-.80, .55, u+.80, 2.55)
        for offset in (-.45, .45):
            bike = rect(u+offset-.35, .55, u+offset+.35, 2.55)
            for v in (1.10, 2.00):
                require(gap([coord(u, v)], bike) >= .10 - TOL, key)
    counts[BENCH] = check_paint(doc, BENCH, (8.35, .65, 10.15, 1.25))
    counts[SYMBOL] = check_paint(doc, SYMBOL, (1.05, .78, 2.10, 2.28))
    occupied[BENCH] = rect(8.35, .65, 10.15, 1.95)  # Add 0.70 m for seated legs.
    fixtures = {**occupied, SYMBOL: rect(1.05, .78, 2.10, 2.28)}
    areas = {**fixtures, "bypass": rect(-1.60, 2.75, 11.80, 4.95)}
    for first, second in combinations(areas, 2):
        require(separate(areas[first], areas[second]), (first, second))

    def paved(points, closed):
        require(all(_segment_inside(a, b, floor[0], EPS) for a, b in _edges(points, closed)),
                "Outside NW paving")
        for hole in floor[1:]:
            require(separate(points, hole), "Additional paving subpath")
        return min(gap(points, ring, closed) for ring in floor)

    matrix = {}
    for name, ring in areas.items():
        row = {"paving_margin": paved(ring, True)}
        for label, source in obstacles.items():
            require(separate(ring, source), (name, label))
            row[label] = gap(ring, source)
        require(row["paving_margin"] > .04, name)
        matrix[name] = row
    rack_keys = [key for key in occupied if key != BENCH]
    for label, minimum in {"wall": .549, "kerb": 2.998, "canopy": 2.83,
                           "north_door_box": 5.24, "west_door_box": 40.23, "ramp": 46.05}.items():
        require(min(matrix[k][label] for k in rack_keys) > minimum, label)
    require(matrix[BENCH]["kerb"] > 3.42 and matrix["bypass"]["kerb"] > .32, "Bypass clearance")

    # A 1.80 m diameter disc links the open approach to the eastern walk.
    # Stop before the canopy. No ground-use inference from a roof projection.
    axis = [(27.928, 201.15), coord(-1.60, 3.85), coord(11.80, 3.85),
            (37.8, 191.7), (39.4, 191.864), (43.2, 192.139)]
    radius = .90
    distances = {"paving": paved(axis, False)}
    for label, ring in {**obstacles, **occupied}.items():
        require(not any(_point_inside(p, ring, EPS) for p in axis), label)
        distances[label] = gap(axis, ring, closed=False)
    require(min(distances.values()) > radius, "Approach disc blocked")
    require(min(distances[k] for k in occupied) >= 1.30 - TOL, "Equipment gap")
    return {
        "map_sha256": sha256(raw).hexdigest(),
        "checked_leaves": counts,
        "bypass_width_m": 2.20,
        "gaps_m": {k: {a: round(b, 6) for a, b in v.items()} for k, v in matrix.items()},
        "approach_radius_m": radius,
        "approach_axis": axis,
        "axis_gaps_m": {k: round(d, 6) for k, d in distances.items()},
        "archived_G": compare_g({k: (p, 0) for k, p in fixtures.items()}, archive),
        "limits": "Kerb distances use its axis. Six static bikes and a seated person are assumptions. "
                  "The route stops outside the canopy. No certification of doors, real accessibility, "
                  "site conditions or moving traffic. G uses archived witnesses only.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--g-review", type=Path, help="Directory of the archived G review")
    args = parser.parse_args()
    print(json.dumps(verify_west(args.svg, args.g_review), indent=2))
