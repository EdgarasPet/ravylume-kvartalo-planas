"""Read-only, district-wide search for unpainted areas in metric SVG geometry.

Reports candidates, not errors. Check the actual renderer for strokes, masks,
tile transparency, antialiasing and effects before changing any geometry.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from shapely import Point, union_all
from shapely.affinity import affine_transform

ROOT = Path(__file__).resolve().parents[3]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from map_engine.geometry import IDENTITY, compose, local_name, parse_transform
from map_engine.surface_quality import _polygons, _shape


def geometry(node, matrix):
    tag = local_name(node.tag)
    if tag in {"circle", "ellipse"}:
        x = float(node.get("cx", "0"))
        y = float(node.get("cy", "0"))
        rx = float(node.get("rx", node.get("r", "0")))
        ry = float(node.get("ry", node.get("r", "0")))
        matrix = compose(matrix, (rx, 0., 0., ry, x, y))
        a, b, c, d, tx, ty = matrix
        disk = Point(0, 0).buffer(1., quad_segs=1024 if max(rx, ry) > 25 else 24)
        return affine_transform(disk, (a, c, b, d, tx, ty))
    return _shape(node, matrix, sample_curves=True)


def audit(data, minimum=.001, limit=20):
    if not math.isfinite(minimum) or minimum < 0 or limit < 0:
        raise ValueError("Expected non-negative minimum area and result limit")
    root = ET.fromstring(data)
    clips = {n.get("id"): n for n in root.iter() if local_name(n.tag) == "clipPath"}
    skipped = Counter()
    fills = []

    def boundary(key, matrix):
        node = clips.get(key)
        if node is None or node.get("clipPathUnits", "userSpaceOnUse") != "userSpaceOnUse":
            return None
        transform = compose(matrix, parse_transform(node.get("transform")))
        pieces = [geometry(c, compose(transform, parse_transform(c.get("transform")))) for c in node]
        if not pieces or any(g is None for g in pieces):
            return None
        return union_all(pieces)

    district = boundary("district", IDENTITY)
    if district is None or district.is_empty:
        raise ValueError("Expected metric #district clip path")

    def visit(node, matrix=IDENTITY, clip=None, fill="black", opacity=1.):
        tag = local_name(node.tag)
        if tag in {"defs", "pattern", "clipPath", "metadata", "title", "symbol", "mask", "desc"}:
            return
        if (node.get("visibility") in {"hidden", "collapse"} or node.get("display") == "none"
                or float(node.get("opacity", "1")) <= 0):
            return
        matrix = compose(matrix, parse_transform(node.get("transform")))
        fill = node.get("fill", fill)
        opacity = float(node.get("fill-opacity", opacity))
        ref = node.get("clip-path", "none")
        if ref not in {"none", "url(#district)"}:
            region = boundary(ref.removeprefix("url(#").removesuffix(")"), matrix)
            if region is None:
                skipped["unknown_clip"] += 1
                return
            clip = region if clip is None else clip.intersection(region)
        if node.get("mask") not in {None, "none"}:
            skipped["mask"] += 1
            return
        if tag in {"svg", "g", "a"}:
            for child in node:
                visit(child, matrix, clip, fill, opacity)
        elif fill not in {"none", "transparent"} and opacity > 0:
            try:
                shape = geometry(node, matrix)
            except ValueError:
                shape = None
            if shape is None:
                skipped[tag] += 1
            elif not shape.is_empty:
                fills.append(shape if clip is None else shape.intersection(clip))

    visit(root)
    # Ignore tiny discrepancies between the original circular clip and its
    # tessellated source polygons. Keep any significant missing edge wedges.
    region = district.buffer(-.025)
    residual = region.difference(union_all(fills, grid_size=.00001))
    holes = [g for g in _polygons(residual) if g.area >= minimum and g.area > 1e-8]
    holes.sort(key=lambda g: (-g.area, g.bounds))
    items = []
    for gap in (holes[:limit] if limit else holes):
        point = gap.representative_point()
        items.append({"area_m2": round(gap.area, 7), "bounds": [round(n, 5) for n in gap.bounds],
                      "probe": [round(point.x, 5), round(point.y, 5)],
                      "at_district_edge": gap.distance(region.boundary) < .001})
    return {"map_hash": hashlib.sha256(data).hexdigest(), "fills": len(fills),
            "unsupported_or_open": dict(sorted(skipped.items())), "minimum_m2": minimum,
            "count": len(holes), "total_m2": round(sum(g.area for g in holes), 7), "gaps": items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", type=Path, default=ROOT / "planas/map.svg")
    parser.add_argument("--proposal", type=Path, help="Optional request to evaluate in memory")
    parser.add_argument("--min-area", type=float, default=.001, help="Square metres")
    parser.add_argument("--limit", type=int, default=20, help="Use 0 for all results")
    args = parser.parse_args()
    data = args.svg.read_bytes()
    if args.proposal:
        from map_engine.patches import _build
        data, _ = _build(data, json.loads(args.proposal.read_bytes()))
    print(json.dumps(audit(data, args.min_area, args.limit), ensure_ascii=False))


if __name__ == "__main__":
    main()
