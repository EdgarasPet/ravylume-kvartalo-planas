"""Fit EV paint to existing row dividers. Never write the map or move a bay."""

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from itertools import pairwise
from pathlib import Path

from shapely import LineString, Polygon, union_all

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from map_engine.zones import _linear_paths

# Explicit survey classification. Do not infer use from a parked vehicle.
SIGNS = [
    "a7225a82-b483-5805-8037-d5bd3be7989d",
    "0a08696a-b851-50d0-bd63-5371ed36f0f2",
    "cfab12b3-a4c4-5ccb-be9e-6747307a64b4",
    "996b2fad-8979-5396-a2fa-085d811a1d5b",
    "c43f0a1a-1efa-520e-8c3b-ab7be30ac05e",
    "2039de7c-6b50-5dad-96d5-7ef3f6c4a11f",
]
HATCH = [
    "d1afdd6e-6d15-50d5-8155-43c0a936977d",
    "3c81f713-0f3d-5857-bc7d-bca58be5aff3",
    "739d6e71-cb22-5c42-99e0-3a1da30637f9",
    "7f5c5073-14c5-5f84-a956-0e14a67a8b76",
    "679c90db-0bd1-5037-a7ba-2481db64f8c7",
    "1db3ed0e-8a50-5b36-96f1-223bb5202b49",
    "69b26c9e-9163-5ca7-a246-3f47f6ee94c6",
]


def text(ps):
    return "M" + " L".join(f"{z.real:.5f} {z.imag:.5f}" for z in ps) + " Z"


def xy(z):
    return (z.real, z.imag)


def bounds(ps):
    x = [z.real for z in ps]
    y = [z.imag for z in ps]
    return complex((min(x) + max(x)) / 2, (min(y) + max(y)) / 2), max(x) - min(x)


def stripes(court, n):
    """Equally spaced 45 degree paint, cut to the inset of the real gap."""
    a, b, _c, d = court
    axis = (b - a) / abs(b - a)
    width = abs(b - a)
    depth = abs(d - a)
    inset = Polygon([xy((p - a) / axis) for p in court]).buffer(-0.11, join_style="mitre")
    for j in range(n):
        pos = (width + depth) * (0.11 + 0.78 * j / (n - 1))
        strip = LineString([(pos + depth, depth), (pos - depth, -depth)]).buffer(0.085)
        clipped = strip.intersection(inset)
        if clipped.area < 0.06 or clipped.geom_type != "Polygon":
            raise ValueError("Invalid hatch")
        yield [a + axis * complex(x, y) for x, y in list(clipped.exterior.coords)[:-1]]


def calibrate(root):
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}

    def paths(key):
        node = groups[key]
        if node.get("transform") or node[0].get("transform"):
            raise ValueError("Expected world-space paint")
        rings = _linear_paths(node[0].get("d"))
        if any(not closed for _, closed in rings):
            raise ValueError(key)
        return [[complex(x, y) for x, y in pts] for pts, _ in rings]

    def outline(key):
        return Polygon([xy(z) for z in paths(key)[0]])

    def op(item, d, fill):
        return {
            "op": "set_attributes",
            "object_id": "paint-" + item,
            "target": [0],
            "attributes": {"d": d, "fill": fill},
        }

    left, right = [paths("row33-" + str(j))[0][:4] for j in (1, 2)]
    borders = [outline("paint-row33-2-" + str(i)) for i in range(6)]
    u = (right[1] - right[0]) / abs(right[1] - right[0])
    centers = [(complex(*p.centroid.coords[0]) - right[0]) / u for p in borders]
    # Markers are centered between the actual painted edges, not on the
    # digitized photograph's estimated cell width.
    slots = [(left[0], (left[1] - left[0]) / abs(left[1] - left[0]), 0, abs(left[1] - left[0]))]
    slots.extend((right[0], u, x.real, y.real) for x, y in pairwise(centers))
    clear = min(s - r for _, _, r, s in slots)
    span = min(1.86, clear - 0.40)
    if span < 1.6:
        raise ValueError("Check narrow stall")
    offsets = []
    gaps = []
    proposals = []
    hatch = [left[1], right[0], right[3], left[2]]
    hatch_area = Polygon([xy(z) for z in hatch])
    for key, (a, ux, x0, x1) in zip(SIGNS, slots):
        rings = paths("paint-" + key)
        if len(rings) != 6:
            raise ValueError("Unknown EV design")
        origin, old_width = bounds([(z - a) / ux for z in rings[0]])
        target = complex((x0 + x1) / 2, -2.05)
        if abs(target - origin) > 0.60:
            raise ValueError("Confirm changed assignment")
        offsets.append(abs(target - origin))
        gaps.append(outline("paint-" + key).distance(union_all([hatch_area, *borders])))
        d = " ".join(
            text(a + ux * (target + ((z - a) / ux - origin) * span / old_width) for z in ring)
            for ring in rings
        )
        proposals.append(op(key, d, "rgb(250, 244, 223)"))
    spill = 0
    for key, ps in zip(HATCH, stripes(hatch, len(HATCH)), strict=True):
        spill += (
            outline("paint-" + key).difference(hatch_area.buffer(-0.10, join_style="mitre")).area
        )
        proposals.append(op(key, text(ps), "#eb9474"))
    stats = {"max_offset_m": max(offsets), "min_gap_m": min(gaps), "hatch_outside_inset_m2": spill}
    return proposals, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--request", type=Path)
    args = parser.parse_args()
    svg = args.svg.read_bytes()
    proposals, stats = calibrate(ET.fromstring(svg))
    print("Source", stats)
    if args.request:
        from map_engine.patches import _build

        request = {
            "title": "K58 · įkrovimo vietų ženklinimas",
            "reason": "Šeši įkrovimo simboliai centruojami pagal esamus tarpus. Septynios įstrižainės trumpinamos pagal tarpo kontūrą. 2024 m. ortofotografijoje matomas rausvas atspalvis parinktas apytiksliai. Vietų skaičius ir dangos nesikeičia.",
            "operations": proposals,
        }
        candidate, _ = _build(svg, request)
        _, stats = calibrate(ET.fromstring(candidate))
        print("Candidate", stats)
    if (
        stats["max_offset_m"] > 0.001
        or stats["min_gap_m"] < 0.16
        or stats["hatch_outside_inset_m2"] > 1e-6
    ):
        raise ValueError("EV paint is not centered or touches the hatched gap")
    if args.request:
        if args.request.suffix != ".json" or args.request.exists():
            raise ValueError("Use a new scratch JSON path")
        args.request.write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
