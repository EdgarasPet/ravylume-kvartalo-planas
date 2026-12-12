"""Synthetic L pilot. Emit a standalone SVG, without touching any map or registry."""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from . import drawing as draw
from .entrance_quality import WALK_DEPTH

MATERIALS = {"road": "service-pavement", "walk": "walkway-pavers", "lawn": "lawn-main",
             "parking": "parking-pavers", "drive": "drive-pavers"}
RIM = .15


def _patterns(parent, angle):
    """Reuse the actual registered metre-sized tiles. Rotate bonds with the street."""
    registry, source = draw._read_sources(Path(__file__).resolve().parents[1])
    fills = {}
    for kind, material in MATERIALS.items():
        fill = fills[kind] = draw._material(registry, source, material)
        tile = next(e for e in source.iter() if e.get("id") == fill[5:-1])
        for node in tile.iter():
            node.tag = node.tag.rsplit("}", 1)[-1]
        if kind in {"walk", "parking", "drive"}:
            tile.set("patternTransform", f"rotate({angle + (45 if kind == 'drive' else 0):.10f})")
        parent.append(tile)
    return fills


def generate(start=(0, 0), end=(40, 0), *, road_width=6.5, walk_width=2., bays=6,
             bay_width=draw.BAY_WIDTH, bay_depth=draw.BAY_DEPTH, driveway_width=5.) -> bytes:
    """Straight road centreline in SVG metres. Negative normal holds row and driveway.

    Two lawn shoulders share any surplus length. Never truncate a bay or infer
    a second access across the road. The opposite frontage is schematic.
    """
    start, end = draw._point(start, "start"), draw._point(end, "end")
    length = math.dist(start, end)
    if type(bays) is not int or not 1 <= bays <= 250:
        raise draw.DrawingError("bays must be an integer from 1 to 250")
    for value in (road_width, walk_width, bay_width, bay_depth, driveway_width):
        draw._number(value, "section dimension", positive=True)
    row = bays * bay_width
    shoulder = (length - row - driveway_width) / 2
    if shoulder <= RIM or min(road_width, driveway_width) <= RIM:
        raise draw.DrawingError("No room for the complete row, driveway and both kerbed shoulders")
    if min(bay_width, bay_depth) <= 2 * draw.PAINT_WIDTH:
        raise draw.DrawingError("Insufficient room for the markings")
    facade = length - walk_width
    if facade <= 4 or walk_width < WALK_DEPTH + RIM:
        raise draw.DrawingError("The side path and entrance require a longer frontage or wider walk")
    angle = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    frame = draw._frame(start, angle)
    r = road_width / 2
    back, wall = -r - bay_depth, r + walk_width
    near, far = row + shoulder, row + shoulder + driveway_width
    corners = draw._rect(frame, 0, back, length, wall + 4)
    xs, ys = zip(*corners)
    bounds = (min(xs)-.3, min(ys)-.3, max(xs)-min(xs)+.6, max(ys)-min(ys)+.6)
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=" ".join(map(str, bounds)))
    ET.SubElement(root, "title").text = "RAVYLUME · Bandomoji gatvės atkarpa"
    fills = _patterns(ET.SubElement(root, "defs"), angle)

    def group(name, kind):
        return ET.SubElement(root, "g", {
            "data-object-id": "pilot-" + name, "data-kind": kind, "data-name": "Pilot " + name,
            "data-source": "Synthetic street section", "data-source-status": "proposal",
        })

    def kerb(name, points):
        owner = group(name, "kerb")
        coords = " ".join(f"{x},{y}" for x, y in points)
        for stroke, width in (("#74736c", RIM), (draw.KERB, RIM - .018)):
            ET.SubElement(owner, "polyline", points=coords, fill="none", stroke=stroke,
                          **{"stroke-width": str(width), "stroke-linecap": "butt", "stroke-linejoin": "round"})

    # Split the long road edge at the very same stations as the adjacent
    # polygons. T contacts alone would be insufficient for topology propagation.
    mouth = [frame(x, -r) for x in (0, row, near, far, length)]
    front = [frame(0, r), frame(length, r)]
    draw._polygon(group("road", "road"), mouth + front[::-1], fills["road"])
    # A pedestrian branch alongside the building gives the entrance a genuine
    # local destination. Neither carriageway nor parking is a walking link.
    draw._polygon(group("walk", "walk"), front + [frame(x, wall) for x in (length, facade, 0)],
                  fills["walk"])
    draw._polygon(group("side-walk", "walk"), draw._rect(frame, facade, wall, length, wall + 4),
                  fills["walk"])
    for name, kind, a, b in (("lawn-a", "lawn", row, near), ("drive", "drive", near, far),
                             ("lawn-b", "lawn", far, length)):
        draw._polygon(group(name, kind), draw._rect(frame, a, back, b, -r), fills[kind])

    parking = group("parking", "parking")
    for key, value in (("count", bays), ("bay-width", bay_width), ("bay-depth", bay_depth)):
        parking.set("data-proposal-" + key, str(value))
    draw._polygon(parking, draw._rect(frame, 0, back, row, -r), fills["parking"],
                  **{"data-part": "parking-surface"})
    paint = draw.PAINT_WIDTH
    for i in range(bays + 1):
        left = max(0., min(row - paint, i * bay_width - paint / 2))
        draw._polygon(parking, draw._rect(frame, left, back + RIM/2, left + paint, -r),
                      draw.PAINT, **{"data-part": "separator"})

    kerb("kerb", front)
    kerb("rear", [frame(0, back), frame(row, back)])
    kerb("island", [frame(row, back), mouth[1], mouth[2], frame(near, back)])
    kerb("return", [frame(far, back), mouth[3], mouth[4]])

    base = draw._rect(frame, 0, wall, facade, wall + 4)
    path = "M" + " L".join(f"{x} {y}" for x, y in base) + " Z"
    ET.SubElement(group("building", "building"), "path", d=path, fill="#b9bfba")
    draw._wall_threshold(group("entrance", "door"),
                         dict(building="pilot-building", wall_start=base[0], wall_end=base[1],
                              offset=facade/2, width=1.2), root, {})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", nargs=2, type=float, default=(0, 0))
    parser.add_argument("--end", nargs=2, type=float, default=(40, 0))
    parser.add_argument("--bays", type=int, default=6)
    for name, default in (("road-width", 6.5), ("walk-width", 2.), ("bay-width", draw.BAY_WIDTH),
                          ("bay-depth", draw.BAY_DEPTH), ("driveway-width", 5.)):
        parser.add_argument("--" + name, type=float, default=default)
    parser.add_argument("--output", type=Path, required=True, help="New, standalone .svg file")
    options = vars(parser.parse_args())
    output = options.pop("output")
    if output.suffix.lower() != ".svg":
        parser.error("Expected an .svg output file")
    try:
        svg = generate(**options)
        with output.open("xb") as target:
            target.write(svg)
    except (draw.DrawingError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
