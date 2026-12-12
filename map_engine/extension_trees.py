"""Surveyed vegetation outside the original Liepojos disc.

For a new checkout run prepare(root, path_to_23_56_20_laz) once, with laspy
and lazrs installed. Only that explicit step contacts the municipal layers in
tree_inventory.LAYERS. The registered origin and the original SVG never move.
The checked-in plan renders offline without these raw sources.
"""

import hashlib
import json
from collections import Counter
from xml.etree import ElementTree as ET

import numpy as np
from shapely import Point, box

from . import tree_crowns, tree_inventory, tree_lidar, tree_support
from .geometry import path_bounds
from .surface_quality import _polygons
from .vegetation_materials import _gradient

WORK = tree_inventory.WORK / "survey-west-62-rect"
CENTRE = (-26.5, 196)
# Reserve room for the 10 m LiDAR neighbourhood and reciprocal point matches.
LIMITS = box(CENTRE[0] - 90, CENTRE[1] - 90, CENTRE[0] + 90, CENTRE[1] + 90)
TILE = "35799abbefff6f94ab5b0edc71ebe799be9717a29f325675e1c4e55097ada8cf"
SAMPLE = "f22486f5016026a6ec8e40b5abeab75d6bc9c02aeabeccabc98cb2efa0c864ab"
KEY = "west-survey-crowns"
CLIP = "rv-west-lawn-cut"


def _sample_frame(root):
    meta = json.loads(root.findtext("{*}metadata") or "{}")
    meta["center"] = CENTRE
    frame = ET.Element("svg")
    ET.SubElement(frame, "metadata").text = json.dumps(meta)
    return ET.tostring(frame)


def _check(cloud):
    # Reject a stale sample from a different drawing origin or tile window.
    if hashlib.sha256(cloud.astype("<f8", copy=False).tobytes()).hexdigest() != SAMPLE:
        raise ValueError("Check west LiDAR sample and registration")


def prepare(root, filename, *, work=WORK):
    """Reuse K60 registration, dual point-source checks and halo around the new cut."""
    frame = _sample_frame(root)
    cloud, _ = tree_lidar.read_tile(frame, filename, expected_hash=TILE)
    _check(cloud)
    tree_inventory._refresh(frame, work=work)
    np.save(work / "cloud.npy", cloud, allow_pickle=False)


def _inventory(frame, data):
    """Cover the rectangular survey with overlapping K60 queries, never tiled artwork."""
    origin, centre = tree_inventory._registration(frame)
    if data["bounds"] != tree_inventory._bounds(centre):
        raise ValueError("Check west GIS sample and registration")
    # _pair limits reported stems to its disc, but checks uniqueness against
    # the complete input. Use the same records for every disc so points on
    # the seams do not lose competing neighbours or acquire duplicate crowns.
    unique = {}
    for dx in (-50, 50):
        for dy in (-50, 50):
            point = (centre[0] + dx, centre[1] + dy)
            for row in tree_inventory._pair(origin, point, data["layers"]):
                unique[row["id"]] = row
    return list(unique.values())


def _boundary(areas):
    # Keep every island and every interior gap. The clip covers shadows too.
    return "".join(
        "M" + "L".join(f"{x:.4f} {z:.4f}" for x, z in list(ring.coords)[:-1]) + "Z"
        for p in areas
        for ring in [p.exterior, *p.interiors]
    )


def _clumps(contour):
    """Local light for each stand. collective_relief emits its holes after each shell."""
    bounds = None
    cluster = ""
    for subpath in contour.split("M")[1:]:
        ring = "M" + subpath
        x0, z0, x1, z1 = path_bounds(ring)
        if (
            bounds
            and bounds[0] <= x0
            and bounds[1] <= z0
            and bounds[2] >= x1
            and bounds[3] >= z1
        ):
            cluster += ring
            continue
        if cluster:
            yield cluster
        cluster, bounds = ring, (x0, z0, x1, z1)
    if cluster:
        yield cluster


def _draw(root, lawn, rows, cloud):
    """Keep ambiguous stems in the LiDAR neighbourhood without assigning species."""
    areas = sorted(_polygons(lawn), key=lambda p: p.bounds)
    regions = dict(enumerate(areas, start=1))
    # Here classified vegetation returns supply the crown evidence. The new
    # receiving areas are the actual walk-free lawn fragments, not a repeated tile.
    support = tree_support.Support(lawn.envelope, lawn, lawn, {}, {}, regions)
    names = {name.casefold(): name for name in tree_crowns.PROFILES}
    rows = [dict(r, name=names.get(r["name"].casefold(), r["name"])) for r in rows]
    accepted, review = tree_crowns.fit(root, rows, cloud, support=support)
    group = ET.Element(
        "g",
        {
            "data-object-id": KEY,
            "data-kind": "vegetation-graphic",
            "data-name": "Vakarinio sklypo lajos ir aukštų želdinių grupės",
            "data-source-status": "needs-verification",
            "data-new-plantings": "0",
            "data-source": "Klaipėdos miesto savivaldybės GIS · inventorizacija ir geodeziniai darbai. "
            "Lidar_DR_LT © Nacionalinė žemės tarnyba prie Aplinkos ministerijos, 2022 "
            "(CC BY 4.0). RAVYLUME lajų ir šešėlių interpretacija.",
            "data-tile-hash": TILE,
            "pointer-events": "none",
        },
    )
    defs = ET.SubElement(group, "defs")
    clip = ET.SubElement(defs, "clipPath", id=CLIP, clipPathUnits="userSpaceOnUse")
    ET.SubElement(clip, "path", d=_boundary(areas), **{"clip-rule": "evenodd"})
    art = ET.SubElement(group, "g", {"clip-path": f"url(#{CLIP})"})
    count = 0
    for area in areas:
        if area.area < 4:
            continue
        outline = None
        for level, path in enumerate(tree_crowns.collective_relief(cloud, area)):
            # An envelope of measured returns also represents stands with
            # no reliable stem pair. Never seed invented individual trees.
            if level == 0:
                # All three paths need analytic geometry in the zone audit.
                count += 1
                outline = {"d": path, "fill-rule": "evenodd"}
                ET.SubElement(
                    art,
                    "path",
                    outline,
                    fill="#233e32",
                    opacity=".35",
                    transform="translate(.27 .46)",
                )
                ET.SubElement(
                    art,
                    "path",
                    outline,
                    fill="#537a5b",
                    opacity=".93",
                    **{"data-canopy-relief": "0"},
                )
            else:
                palette = "cool" if level == 1 else "light"
                for cluster in _clumps(path):
                    ET.SubElement(
                        art,
                        "path",
                        {
                            "d": cluster,
                            "data-canopy-relief": str(level),
                            "fill": f"url(#rv-leaf-{palette})",
                            "fill-rule": "evenodd",
                            "opacity": ".86",
                        },
                    )
        if outline:
            ET.SubElement(
                art,
                "path",
                outline,
                fill="url(#rv-leaves)",
                opacity=".73",
                **{"data-rv-leaves": ""},
            )
    keys = {g.get("data-tree-key") for g in root.iter() if g.get("data-tree-key")}
    gradients = {g.get("id") for g in root.iter() if g.get("id")}
    species = Counter()
    for row in sorted(accepted, key=lambda r: (r["scan"]["height"], r["id"])):
        plant = tree_crowns._plant(row)
        key = plant.get("data-tree-key")
        if key in keys:
            review[row["id"]] = "already-rendered"
            continue
        keys.add(key)
        name = row["name"]
        profile, _, _, shades = tree_crowns.PROFILES[name]
        gradient = f"rv-species-{profile}"
        if gradient not in gradients:
            local = f"rv-west-species-{profile}"
            if local not in gradients:
                defs.append(_gradient(local, shades.split()))
                gradients.add(local)
            for path in plant:
                if path.get("fill") == f"url(#{gradient})":
                    path.set("fill", f"url(#{local})")
        species[name] += 1
        art.append(plant)
    stats = {
        "trees": sum(species.values()),
        "species": dict(species),
        "lawn_fragments_with_relief": count,
        "review_on_lawn": dict(
            Counter(
                review[r["id"]]
                for r in rows
                if r["id"] in review and lawn.contains(Point(r["x"], r["z"]))
            )
        ),
    }
    return (group if len(art) else None), stats


def planting(root, lawn, *, work=WORK):
    """Return one static SVG group and counts. Pass only new lawn minus all hardscape."""
    if (
        lawn.geom_type not in {"Polygon", "MultiPolygon"}
        or not lawn.is_valid
        or lawn.is_empty
    ):
        raise ValueError("Expected valid polygonal lawn minus hardscape")
    if not LIMITS.covers(lawn):
        raise ValueError("West survey does not cover this lawn")
    if (
        root.find(f'.//*[@data-object-id="{KEY}"]') is not None
        or root.find(f'.//*[@id="{CLIP}"]') is not None
    ):
        raise ValueError("West tree drawing already exists")
    rows = _inventory(
        _sample_frame(root), json.loads((work / tree_inventory.CACHE).read_bytes())
    )
    cloud = np.load(work / "cloud.npy", allow_pickle=False)
    _check(cloud)
    return _draw(root, lawn, rows, cloud)
