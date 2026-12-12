"""Pair two Klaipėda point surveys in metres without modifying the plan.

Reading the inventory is offline. Only the explicit --refresh command fetches
the public layers, and keeps the selected fields outside the repository.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import ceil, floor, hypot, isfinite
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".map-work"
CACHE = "tree-inventory-lks94.json"
RADIUS = 100
MATCH = 1.0
CLUSTER = 0.5
LAYERS = (
    ("Zelldiniai_2011_2024/MapServer/181",
     "OBJECTID,Zeldinio_rusis,Aukštis,Skersmuo,Invent_data"),
    ("Medziai_geod_darbai_20230519/MapServer/1", "OBJECTID"),
)


def _registration(svg_bytes):
    meta = json.loads(ET.fromstring(svg_bytes).findtext("{*}metadata") or "{}")
    if meta.get("coordinateSystem") != "LKS94 / EPSG:3346" or meta.get("units") != "meters":
        raise ValueError("Expected SVG registration in LKS94 metres")
    east, north = map(float, meta["origin"])
    x, z = map(float, meta["center"])
    if not all(map(isfinite, (east, north, x, z))):
        raise ValueError("Invalid SVG registration")
    return (east, north), (east + x, north - z)


def _bounds(center):
    # Include both legs of a reciprocal match even at the edge of the disc.
    x, y = center
    r = RADIUS + 2 * MATCH
    return [floor(x - r), floor(y - r), ceil(x + r), ceil(y + r)]


def _points(data, fields):
    if data.get("error") or data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError("Missing or incomplete municipal point response")
    sr = data.get("spatialReference", {})
    if (sr.get("latestWkid", sr.get("wkid")) != 3346
            or data.get("geometryType") != "esriGeometryPoint"):
        raise ValueError("Expected a LKS94 point layer")
    points = {}
    for feature in data["features"]:
        geo = feature["geometry"]
        e, n = geo["x"], geo["y"]
        attrs = {key: feature["attributes"][key] for key in fields.split(",")}
        oid = attrs["OBJECTID"]
        if type(oid) is not int or oid in points or not (isfinite(e) and isfinite(n)):
            raise ValueError("Invalid point or duplicate municipal OBJECTID")
        for field in ("Aukštis", "Skersmuo", "Invent_data"):
            value = attrs.get(field)
            if value is not None and (type(value) not in (int, float) or not isfinite(value)):
                raise ValueError(f"Invalid municipal {field}")
        points[oid] = (e, n, attrs)
    return points


def _pair(origin, center, layers):
    trees, survey = (_points(data, fields)
                     for data, (_, fields) in zip(layers, LAYERS, strict=True))
    east, north = origin
    cx, cy = center
    rows = []
    for oid, (e, n, attrs) in trees.items():
        if hypot(e - cx, n - cy) > RADIUS:
            continue
        # A nearest point alone is insufficient. Count candidates both ways
        # using full survey precision before rounding local drawing coordinates.
        candidates = [(hypot(e - p, n - q), p, q, gid)
                      for gid, (p, q, _) in survey.items()]
        dist, p, q, gid = min(candidates)
        near = sum(d <= MATCH for d, *_ in candidates)
        second = sum(hypot(p - u, q - v) <= MATCH for u, v, _ in trees.values())
        close = sorted(key for key, (u, v, _) in trees.items()
                       if key != oid and hypot(e - u, n - v) < CLUSTER)
        kind = "rev" if dist > MATCH else "same" if near == second == 1 and not close else "amb"
        stamp = attrs["Invent_data"]
        year = None if stamp is None else datetime.fromtimestamp(stamp / 1000, timezone.utc).year
        rows.append(dict(
            id=oid, name=(attrs["Zeldinio_rusis"] or "").strip(),
            diam=attrs["Skersmuo"], height=attrs["Aukštis"], year=year,
            x=round(e - east, 5), z=round(north - n, 5),
            gx=p - east, gz=north - q, gid=gid, dist=dist,
            kind=kind, near=near, second=second, close=close,
        ))
    if not rows:
        raise ValueError("Inventory has no trees in the registered disc")
    for row in rows:
        row["others"] = sorted(other["id"] for other in rows
                               if other["id"] != row["id"] and other["gid"] == row["gid"]
                               and max(row["dist"], other["dist"]) <= MATCH)
    return sorted(rows, key=lambda row: (row["z"], row["x"], row["id"]))


def inventory(svg_bytes, *, work=WORK) -> list[dict]:
    """Return registered inventory rows. Only 'same' denotes a unique spatial pair."""
    origin, center = _registration(svg_bytes)
    cache = work / CACHE
    if cache.exists():
        data = json.loads(cache.read_bytes())
        if data.get("bounds") != _bounds(center):
            raise ValueError("Point cache belongs to a different area. Run --refresh")
        layers = data["layers"]
    else:
        # Original review captures predate the minimized combined cache.
        files = [work / name for name in ("greenb0_18160.json", "greenb4_160.json")]
        if not all(file.is_file() for file in files):
            raise FileNotFoundError("Run python -m map_engine.tree_inventory --refresh")
        if _bounds(center) != [319473, 6181104, 319678, 6181309]:
            raise ValueError("Original K60 captures are valid only in the Liepojos area")
        layers = [json.loads(file.read_bytes()) for file in files]
    return _pair(origin, center, layers)


def _refresh(svg_bytes, *, work=WORK):
    origin, center = _registration(svg_bytes)
    bounds = _bounds(center)
    layers = []
    for layer, fields in LAYERS:
        params = urlencode(dict(
            f="json", geometry=",".join(map(str, bounds)), geometryType="esriGeometryEnvelope",
            spatialRel="esriSpatialRelIntersects", inSR=3346, outSR=3346, outFields=fields,
        ))
        url = f"https://maps.klaipeda.lt/arcgis/rest/services/{layer}/query?{params}"
        with urlopen(Request(url, headers={"User-Agent": "RAVYLUME tree review"}), timeout=30) as reply:
            points = _points(json.load(reply), fields)
        layers.append({
            "geometryType": "esriGeometryPoint", "spatialReference": {"wkid": 3346},
            "features": [{"geometry": {"x": x, "y": y}, "attributes": attrs}
                         for x, y, attrs in points.values()],
        })
    _pair(origin, center, layers)  # Reject bad data before replacing either source.
    work.mkdir(parents=True, exist_ok=True)
    tmp = work / (CACHE + ".tmp")
    tmp.write_text(json.dumps(dict(bounds=bounds, layers=layers)), encoding="utf-8")
    tmp.replace(work / CACHE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Download both point samples")
    args = parser.parse_args()
    svg = (ROOT / "planas/map.svg").read_bytes()
    if args.refresh:
        _refresh(svg)
    rows = inventory(svg)
    digest = json.dumps(rows, sort_keys=True, allow_nan=False).encode()
    print(len(rows), dict(Counter(r["kind"] for r in rows)), sha256(digest).hexdigest())
