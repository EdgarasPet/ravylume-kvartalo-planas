"""Architecture paint rules. Generate a review request, never modify the live SVG.

Metric repeats and existing outlines stay in the source drawing. Shading and
joining strips are illustrative. No new roof openings or wall axes are inferred.
"""
from __future__ import annotations

import json
from copy import deepcopy
from math import atan2, degrees
from pathlib import Path
import xml.etree.ElementTree as ET

from shapely import LineString

from .entrance_quality import SEAM, _world
from .surface_quality import _shape
from .geometry import IDENTITY, local_name

SVG = "{http://www.w3.org/2000/svg}"
NOTE = "Scheminė dangos siūlių šviesa ir šešėlis. Medžiaga ir siūlių žingsnis vietoje nepatvirtinti."


def _strip(tile, along_y, offset, width, colour, opacity):
    bounds = {"x": offset, "y": "0", "width": width, "height": tile.get("height")}
    if not along_y:
        bounds = {"x": "0", "y": offset, "width": tile.get("width"), "height": width}
    ET.SubElement(tile, SVG+"rect", {**bounds, "fill": colour, "fill-opacity": opacity,
                                    "data-finish": "fold"})


def roof_pattern(original):
    """Use paired interior strokes so a tile boundary cannot halve the seam."""
    tile = deepcopy(original)
    if tile.get("patternUnits") != "userSpaceOnUse" or not len(tile) or local_name(tile[0].tag) != "rect":
        raise ValueError("Expected a metric roof tile with a base colour")
    width, height = float(tile.get("width")), float(tile.get("height"))
    if min(width, height) < .30 or tile.get("viewBox"):
        raise ValueError("Unsupported roof tile scale")
    tile.set("data-finish-note", NOTE)
    # Retain grain and base colour. Only replace linework on recognised materials.
    tile[:] = [p for p in tile if local_name(p.tag) in {"rect", "circle"} and not p.get("data-finish")]
    if tile.get("id") == "maxima-seams":
        # Existing membrane has two courses per repeat and one short end lap.
        pitch = height / 2
        _strip(tile, False, "0", f"{pitch:g}", "#eaf1ed", ".075")
        _strip(tile, True, "0", ".026", "#344748", ".27")
        for start in [0, pitch]:
            _strip(tile, False, f"{start:g}", ".036", "#354847", ".33")
            _strip(tile, False, f"{start+.036:g}", ".024", "#f7fff7", ".46")
    else:
        along_y = width < height
        pitch = min(width, height)
        _strip(tile, along_y, "0", ".036", "#273638", ".45")
        _strip(tile, along_y, ".036", ".026", "#eef4e9", ".34")
        _strip(tile, along_y, ".062", f"{pitch*.22:g}", "#f6fff4", ".033")
        _strip(tile, along_y, f"{pitch*.84:g}", f"{pitch*.16:g}", "#17262b", ".042")
    return tile


def _canopy_tile(axis, key):
    """Align the panel joints to the existing two leaves, clear of the arrows."""
    (x, y), (xx, yy) = axis.coords
    angle = degrees(atan2(yy-y, xx-x))
    pitch = axis.length / 2
    if pitch < .30:
        raise ValueError("Too narrow for a sliding pair")
    transform = f"translate({x} {y}) rotate({angle:.6f}) translate(-.0175 0)"
    tile = ET.Element(SVG+"pattern", {
        "id": "entry-screen-" + key, "width": f"{pitch:.6f}", "height": "1.20",
        "patternUnits": "userSpaceOnUse", "patternTransform": transform,
        "data-source-note": NOTE,
    })
    ET.SubElement(tile, SVG+"rect", width=tile.get("width"), height="1.20", fill="#9cafa9")
    _strip(tile, True, "0", ".035", "#405858", ".64")
    _strip(tile, True, ".035", ".026", "#e7f2ef", ".81")
    _strip(tile, True, ".061", ".14", "#ffffff", ".06")
    _strip(tile, True, f"{pitch-.08:.6f}", ".08", "#34494b", ".10")
    return tile


def _replace(tile, current):
    # Embed in the map's default namespace, avoiding generated prefixes in HTML.
    tile = deepcopy(tile)
    for n in tile.iter():
        n.tag = local_name(n.tag)
    op = dict(op="replace_definition", object_id="svg:"+tile.get("id"),
              xml=ET.tostring(tile, encoding="unicode"))
    if current is None:
        op["create"] = True
    return op


def propose(root):
    parents = {c: p for p in root.iter() for c in p}
    defs = {n.get("id"): n for n in root.iter() if n.get("id")}
    changes, updates = {}, []
    for key, n in defs.items():
        if local_name(n.tag) == "pattern" and (key == "maxima-seams" or key.startswith(
                ("grain-roof-ce1-", "roof-surface-i-", "north-covered-roof-"))):
            changes[key] = roof_pattern(n)
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    axes = []
    for door in groups.values():
        profile = door.get("data-door-profile")
        if profile in {"plain", "sliding"}:
            x, y, xx, yy = map(float, door.get("data-door-axis").split())
            if _world(door, parents) != IDENTITY:
                raise ValueError("Transformed door needs a world axis")
            axes.append((profile, LineString([(x, y), (xx, yy)])))
    for key, group in groups.items():
        for i, face in enumerate(group):
            if "data-entry-canopy" not in face.attrib:
                continue
            matrix = _world(face, parents)
            area = _shape(face, matrix, sample_curves=True)
            edge = area.boundary.buffer(SEAM) if area is not None else None
            matches = [(p, a) for p, a in axes if edge is not None and edge.covers(a)]
            if len(matches) != 1 or matrix != IDENTITY:
                raise ValueError(f"{key}: no unique matching canopy edge")
            profile, axis = matches[0]
            # A surveyed single or unclassified opening has no known centre
            # joint. Keep its original finish after checking both jambs.
            if profile == "plain":
                continue
            tile = _canopy_tile(axis, key)
            name = tile.get("id")
            changes[name] = tile
            paint = {"fill": f"url(#{name})", "stroke": "#516562"}
            if any(face.get(k) != v for k, v in paint.items()):
                updates.append(dict(op="set_attributes", object_id=key, target=[i], attributes=paint))
    ops = [_replace(t, defs.get(k)) for k, t in changes.items()
           if k not in defs or ET.tostring(t) != ET.tostring(defs[k])]
    return dict(title="K59 · Stogų ir įėjimų grafinė apdaila", reason=NOTE, operations=ops+updates)


if __name__ == "__main__":
    print(json.dumps(propose(ET.parse(Path("planas/map.svg")).getroot()), ensure_ascii=False, indent=2))
