"""Check J courtyard furniture and all 416 comparisons with recorded G paths.

Run from the repository root. The adjacent west.py and lights.py are part of
this audit. The tests cover the released 2D artwork, not on-site conditions.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from lights import SITES, symbol_radius
from west import require, verify_west, compare_g

LAMP = "j-light-court-20261210"
BIN = "j-waste-court-20261210"
COURT = {LAMP: ((68.280, 267.650), .20), BIN: ((71.475, 268.491), .22)}
EPS = 1e-7


def inspect_court(doc):
    def ring(key, closed=True):
        records = [r for r in doc.records if r.element.get("id") == key
                   or r.element.get("data-part") == key]
        if not records:
            node = doc.ids[key]
            transform = doc.contexts[node][0]
        else:
            require(len(records) == 1, key)
            node, transform = records[0].element, records[0].matrix
        ((vertices, loop),) = z._linear_paths(node.get("d"))
        require(not closed or loop, key)
        return [z.transform_point(transform, p) for p in vertices]

    boundary = ring("zone-kl-z001-stage-a-edit-envelope-20261208")
    walk = ring("court-fixed-north-connection")
    a, b, c, _ = walk
    width, length = math.dist(a, b), math.dist(b, c)
    require(abs(width - 1.8) < 1e-5 and abs(length - 5.5) < 1e-5, "walk size")
    across = [(v-u) / width for u, v in zip(a, b)]
    along = [(v-u) / length for u, v in zip(b, c)]
    shadows = [(tuple(float(n.get(k)) for k in ("cx", "cy")), float(n.get("r")))
               for n in doc.objects["court-redesign-trees"] if n.get("data-part") == "crown-shadow"]
    require(shadows, "existing tree shadows")
    report = {}
    for key, (p, radius) in COURT.items():
        require(abs(symbol_radius(doc, key, p) - radius) < EPS, key)
        side = "west" if key == LAMP else "middle"
        curb = "proposal-north-garden-" + side + "-single-curb-"

        def margin(vertices, inside=False, loop=True):
            if loop:
                require(bool(z._point_inside(p, vertices, EPS)) == inside, key)
            return min(z._point_segment_distance(p, x, y) for x, y in z._edges(vertices, loop)) - radius

        gaps = dict(zone=margin(boundary, True), walk=margin(walk),
                    curb_base=margin(ring(curb+"base")),
                    curb_finish=margin(ring(curb+"finish", False), loop=False) - .067,
                    tree_shadow=min(math.dist(p, q)-r-radius for q, r in shadows),
                    accessible_reservation=margin(ring("accessible-full-reservation")),
                    service=margin(ring("service-apron")))
        require(min(gaps.values()) > 0, (key, gaps))
        require(gaps["walk"] > (.80 if key == LAMP else .21), "walk buffer")
        require(gaps["curb_base"] > .069 and gaps["tree_shadow"] > 1.33, "buffers")
        report[key] = {k: round(v, 6) for k, v in gaps.items()}

    centre = COURT[BIN][0]
    y = sum((v-u)*t for u, v, t in zip(b, centre, along))
    # A temporary service position on the walk, no permanent surface change.
    strip = [tuple(b[i]+u*across[i]+(y+v)*along[i] for i in (0, 1))
             for u, v in [(-.60, -.6), (-.00001, -.6), (-.00001, .6), (-.60, .6)]]
    require(all(z._segment_inside(i, j, walk, EPS) for i, j in z._edges(strip)), "service strip")
    slot = next(n for n in doc.objects[BIN] if n.get("data-part") == "opening")
    ((ends, _),) = z._linear_paths(slot.get("d"))
    require(all(sum((v-u)*t for u, v, t in zip(centre, pt, across)) < -.055
                for pt in ends), "bin opening must face the walk")
    return dict(clearances_m=report, walk_width_m=round(width, 6),
                temporary_service_space_m=[.60, 1.20], during_service_m=round(width-.6, 6))


def check(svg, archive):
    data = Path(svg).read_bytes()
    doc = z._Document(data)
    west = verify_west(svg, archive)
    disk_shapes = {**SITES, **COURT}
    for k, (p, radius) in disk_shapes.items():
        extent = symbol_radius(doc, k, p)
        require(0 < extent <= radius + EPS, k)
    circles = compare_g({k: ([p], r) for k, (p, r) in disk_shapes.items()}, archive)
    paired = west["archived_G"]
    measured = {**paired["nearest"], **circles["nearest"]}
    require(set(measured) == {k for k in doc.objects if k.startswith("j-")}, "J scope")
    require(paired["comparisons"] + circles["comparisons"] == 416, "G comparison count")
    return dict(map_sha256=sha256(data).hexdigest(), court=inspect_court(doc),
                fixtures=len(measured), comparisons=416, nearest_G=measured,
                minimum_gap_m=min(t["gap_m"] for t in measured.values()),
                limits="Static checks against archived G probes. No new route search, "
                       "emptying simulation or field validation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--g-review", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.svg, args.g_review), indent=2))
