"""Close the western lawn only between its existing painted boundary and the district edge."""

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from math import atan2, ceil, cos, dist, remainder, sin, tau
from pathlib import Path

from shapely import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from map_engine.geometry import IDENTITY
from map_engine.surface_quality import _shape
from map_engine.zones import _linear_paths

DRIVE = "3453c0fe-c9e8-46e5-bf61-d45e75abd9e8"
ROAD = "267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"
KERB = "9a4323fa-6c5d-4d1a-9335-e5352f3bc4c9"
BORDER = "7b019244-b700-4ebf-a685-b844a9a10e74"
KEY = "k58-centre-west-lawn"


def arc(a, b, origin, radius):
    # Reuse the two digitized endpoints. Interior points are sampled every
    # 0.40 m at most (0.20 mm chord error at the district's 100 m radius).
    if max(abs(dist(p, origin) - radius) for p in (a, b)) > 0.001:
        raise ValueError("Both endpoints must already be on the survey rim")
    x, y = origin
    angle = atan2(a[1] - y, a[0] - x)
    delta = remainder(atan2(b[1] - y, b[0] - x) - angle, tau)
    n = ceil(abs(delta) * radius / 0.4)
    for i in range(1, n):
        t = angle + delta * i / n
        yield x + radius * cos(t), y + radius * sin(t)


def lawn(root):
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    circle = next(n[0] for n in root.iter() if n.get("id") == "district")
    center = float(circle.get("cx")), float(circle.get("cy"))
    radius = float(circle.get("r"))
    [((start, north), closed)] = _linear_paths(groups[BORDER][0].get("d"))
    if closed or _linear_paths(groups[DRIVE][1].get("d"))[0][0][:2] != [start, north]:
        raise ValueError("Lawn and driveway no longer have an exact common edge")
    # Match the end of the physical kerb and reuse every vertex of the
    # road's own edge from the common corner to the survey rim.
    south = tuple(map(float, groups[KERB][0].get("d").split()[-2:]))
    [ring] = [
        pts
        for pts, closed in _linear_paths(groups[ROAD][0].get("d"))
        if closed and start in pts and south in pts
    ]
    edge = ring[ring.index(start) : ring.index(south) + 1]
    if len(edge) < 2 or len(edge) > 100:
        raise ValueError("Review updated tie-in")
    points = [*edge, *arc(south, north, center, radius), north]
    area = Polygon(points)
    if not area.is_valid or not 110 < area.area < 125:
        raise ValueError("Review the identified sector")
    for key, index in ((DRIVE, 1), (ROAD, 0)):
        pavement = _shape(groups[key][index], IDENTITY)
        if area.intersection(pavement).area > 1e-6:
            raise ValueError("Pavement overlap")
    print(f"West lawn {area.area:.4f} m², {dist(start, north):.3f} m shared edge")
    if KEY in groups:
        actual = _shape(groups[KEY][0], IDENTITY)
        if actual.symmetric_difference(area).area > 1e-4:
            raise ValueError("Ground no longer follows the declared rim")
    d = "M" + " L".join(f"{x:.7f} {y:.7f}" for x, y in points) + " Z"
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--request", type=Path)
    args = parser.parse_args()
    src = args.svg.read_bytes()
    root = ET.fromstring(src)
    d = lawn(root)
    if args.request:
        from map_engine.patches import _build

        reason = "Esama naudotojo vejos linija 7b019244 sutampa su įvažos kraštu. Užpildas iki Liepojos gatvės krašto ir kvartalo ribos pagal 2024 m. ortofotografiją. Danga po medžių lajomis apytikslė."
        xml = f'<g data-object-id="{KEY}" data-name="Vakarinio pakraščio veja" data-kind="lawn" data-source-status="proposal" data-source="{reason}"><path d="{d}" fill="url(#surveyed-turf-819a78)" stroke="none"/></g>'
        request = {
            "title": "K58 · vakarinio pakraščio veja",
            "reason": reason,
            "operations": [{"op": "add_object", "object_id": KEY, "before": DRIVE, "xml": xml}],
        }
        candidate, _ = _build(src, request)
        lawn(ET.fromstring(candidate))
        if args.request.exists() or args.request.suffix != ".json":
            raise ValueError("Use a new scratch JSON path")
        args.request.write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding="utf-8")
    elif not any(n.get("data-object-id") == KEY for n in root.iter()):
        raise ValueError("Missing west lawn")


if __name__ == "__main__":
    main()
