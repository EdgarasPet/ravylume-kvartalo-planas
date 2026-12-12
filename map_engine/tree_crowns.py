"""Make species-specific relief for existing surveyed foliage. No new planting.

The generated SVG is static. Reading survey records and the point cloud is
an explicit, offline drafting step. The browser only references the artwork.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import cos, sin, tau
from pathlib import Path
import random
from xml.etree import ElementTree as ET

from . import tree_inventory, tree_lidar, tree_support
from .vegetation_materials import _gradient, _signature

BANK = "rv-registered-canopies"
# Shape, relative outer limit, number of lobes and relief palette. Ratios
# are drawing priors, not botanical allometry or local field measurements.
PROFILES = {
    "Liepa mažalapė": ("lime", .36, 9, "#b0c984 #8cb271 #699658 #46754b"),
    "Beržas karpotasis": ("birch", .27, 13, "#c5d99a #9cbe80 #79a36b #588465"),
    "Klevas platanalapis": ("sycamore", .40, 7, "#babb79 #94a15e #718956 #486742"),
    "Pušis paprastoji": ("pine", .28, 12, "#90b998 #65987c #447763 #315d50"),
    "Juodalksnis": ("alder", .31, 8, "#9dbe7d #7aa36d #5a865f #40694e"),
    "Baltalksnis": ("grey-alder", .32, 9, "#afc99d #87ac86 #699473 #4b755f"),
    "Ieva paprastoji": ("cherry", .38, 10, "#bfcc8b #9db770 #7b9d65 #517c52"),
    "Ąžuolas paprastasis": ("oak", .44, 7, "#acb975 #879f5b #668551 #476a45"),
    "Tuopa Juodoji": ("poplar", .25, 10, "#a9c88b #8cab71 #668d61 #457154"),
}


def _taper(x, z, region, radii):
    """Soften the *drawing* at the first road, hole or canopy boundary.

    The return distances remain available in scan. Independent hard clipping
    in the viewer still guards railings, holes and other lawn fragments.
    """
    from shapely import LineString, Point

    stem = Point(x, z)
    reach = max(radii) + .6
    if region.boundary.distance(stem) > reach:
        return radii
    limits = []
    for i, radius in enumerate(radii):
        t = i*tau/len(radii)
        ray = LineString([(x, z), (x+cos(t)*reach, z+sin(t)*reach)])
        hits = region.boundary.intersection(ray)
        gap = reach if hits.is_empty else stem.distance(hits)
        # Round into the margin ahead of a hard edge. Do not shift the stem.
        limits.append(min(radius, gap*.90))
    n = len(limits)
    for _ in range(2):
        limits = [min(v, (limits[i-1]+2*v+limits[(i+1) % n])/4)
                  for i, v in enumerate(limits)]
    return limits


def fit(root, rows, cloud, *, support=None):
    """Report each decision. Never promote a nearest neighbour to a unique pair."""
    support = support or tree_support.build(root)
    accepted, review = [], {}
    for row in rows:
        key, name = row["id"], row["name"]
        if row["kind"] != "same":
            review[key] = row["kind"]
            continue
        if name not in PROFILES:
            review[key] = "unknown-profile"
            continue
        hit = support.locate(row["x"], row["z"])
        other = support.locate(row["gx"], row["gz"])
        if hit.kind != "canopy":
            review[key] = hit.kind
            continue
        if hit.key != other.key or not hit.region.equals(other.region) or hit.clearance < .20:
            review[key] = "edge"
            continue
        scan = tree_lidar.measure(cloud, row, rows, PROFILES[name][1])
        if not scan:
            review[key] = "sparse"
            continue
        # A much taller neighbouring tree can obscure the entire subject.
        # Do not assign its height or leaf colour to the lower stem.
        tolerance = .30 if scan["shared"] else .50
        if not row["height"] or abs(scan["height"] - row["height"]) > max(4, row["height"]*tolerance):
            review[key] = "height"
            continue
        profile = _taper(row["x"], row["z"], hit.region, scan["radii"])
        accepted.append(dict(row, canopy=hit.key, scan=scan, profile=profile))
    return accepted, review


def _xy(a, b):
    return f"{a:.2f} {b:.2f}"


def _curve(points):
    """Continuous tangent between quadratic midpoints, closed without a seam."""
    out = []
    for i, (x, y) in enumerate(points):
        u, v = points[i-1]
        out.append(("M" if not i else "Q"+_xy(u, v)+" ")+_xy((x+u)/2, (y+v)/2))
    return "".join(out)+"Q"+_xy(*points[-1])+" "+out[0][1:]+"Z"


def _plant(row):
    species, _, lobes, _ = PROFILES[row["name"]]
    radii = row.get("profile", row["scan"]["radii"])
    seed = sha256(f"{row['id']}:{species}".encode()).hexdigest()[:12]
    rng = random.Random(seed)
    # Store only the graphic, with no names of people, editing metadata
    # or unverified dates. Original identity is used for stable variation.
    plant = ET.Element("g", {
        "data-tree-key": seed, "data-tree-profile": species,
        "transform": f"translate({row['x']:.2f} {row['z']:.2f})",
    })

    def ray(t):
        k = t*len(radii)/tau
        i = int(k)
        return radii[i % len(radii)]*(1-(k-i)) + radii[(i+1) % len(radii)]*(k-i)

    # Broadleaf crowns have rounded lobes. Pine clumps are divided more
    # deeply, with open notches and a cooler, smaller central whorl.
    pine = species == "pine"
    depth = .34 if pine else .19 if species in ("oak", "sycamore", "birch") else .12
    origin = rng.random()*tau
    peaks = []
    outline = []
    for i in range(lobes):
        t = origin + tau*i/lobes
        r = ray(t) * rng.uniform(.93, 1.06)
        peaks.append((t, r))
        for f, m in ((-.48, 1-depth), (-.18, 1), (.20, 1)):
            a = t + f*tau/lobes
            length = min(r, ray(a)) * m
            outline.append((length*cos(a), length*sin(a)))
    body = _curve(outline)
    radius = sum(radii)/len(radii)
    shift = min(.55, row["scan"]["height"]*.028, radius*.16)
    ET.SubElement(plant, "path", d=body, fill="#233e32", opacity=".36",
                  transform=f"translate({_xy(shift*.58, shift)})")
    ET.SubElement(plant, "path", d=body, fill=f"url(#rv-species-{species})")
    # Clustered sprays along each branch. Compound paths reduce SVG node
    # count. Their scale follows the surrounding radial returns.
    sprays = [[], [], []]
    for j, (t, r) in enumerate(peaks):
        sun = -.58*cos(t)-.82*sin(t)
        band = 0 if sun < -.33 else 1 if sun < .42 else 2
        for k in range(2 if j % 2 == 0 else 1):
            a = t + k*.19
            size = r * rng.uniform(.12, .195) * (1 if not k else .80)
            d = r * (rng.uniform(.56, .71) if not k else rng.uniform(.23, .42))
            arc = []
            for n in range(8):
                b = tau*n/8
                w = size*rng.uniform(.48, 1.34)
                u = d + cos(b)*w*(1.15 if pine else 1)
                v = sin(b)*w*(.63 if pine else 1)
                arc.append((u*cos(a)-v*sin(a), u*sin(a)+v*cos(a)))
            sprays[band].append(_curve(arc))
    for group, fill, opacity in zip(sprays, ("#284e3b", "#e4f0ba", "#f0fac6"),
                                    (".15", ".08", ".155"), strict=True):
        if group:
            ET.SubElement(plant, "path", {"d": "".join(group), "fill": fill,
                                         "opacity": opacity, "data-spray": ""})
    return plant


def collective_relief(cloud, region):
    """Height contours in a connected lawn cut, without assigning trunks."""
    import numpy as np
    from shapely import contains_xy, points, union_all, buffer
    from .surface_quality import _polygons

    west, north, east, south = region.bounds
    local = cloud[(cloud[:, 0] > west-7) & (cloud[:, 0] < east+7) &
                  (cloud[:, 1] > north-7) & (cloud[:, 1] < south+7)]
    x, z, h, codes = local.T
    ground = h[codes == 2]
    if len(ground) < 12:
        return []
    height = h - np.median(ground)
    high = (codes == 5) & (height >= 3) & (height <= 42) & contains_xy(region, x, z)
    cells = defaultdict(list)
    pitch = .6
    for a, b, top in zip(x[high], z[high], height[high]):
        cells[int(a//pitch), int(b//pitch)].append(top)
    peaks = [((a+.5)*pitch, (b+.5)*pitch, np.percentile(values, 90))
             for (a, b), values in sorted(cells.items()) if len(values) >= 3]
    if len(peaks) < 12:
        return []
    u, v, tops = np.asarray(peaks).T
    # Smooth a half-cell overlap, then tighten successive contours towards
    # the local high points. Preserve holes and stay off neighbouring paths.
    limit = region.buffer(-.22)
    result = []
    for threshold in np.unique(np.percentile(tops, [20, 54, 81])):
        sample = tops >= threshold
        hull = union_all(buffer(points(u[sample], v[sample]), .60, quad_segs=4))
        hull = hull.buffer(.24).buffer(-.42).intersection(limit)
        paths = []
        for area in _polygons(hull.simplify(.13, preserve_topology=True)):
            if area.area < 1:
                continue
            for ring in [area.exterior, *area.interiors]:
                paths.append(_curve(list(ring.coords)[:-1]))
        if paths:
            result.append("".join(paths))
        limit = hull.buffer(-.12)
    return result


def shared_cuts(support, rows, accepted, cloud):
    """Give mixed groups in an otherwise empty fragment one collective relief."""
    from shapely import Point
    from .surface_quality import _polygons

    relief = {}
    for key in sorted({r["canopy"] for r in accepted}):
        contours = []
        for region in _polygons(support.canopies[key]):
            if any(region.contains(Point(r["x"], r["z"])) for r in accepted):
                continue
            count = sum(region.contains(Point(r["x"], r["z"])) for r in rows)
            if count >= 2:
                contours.extend(enumerate(collective_relief(cloud, region)))
        if contours:
            relief[key] = contours
    return relief


def artwork(accepted, digest, relief=None):
    if not accepted:
        raise ValueError("No supported tree crowns")
    bank = ET.Element("g", {"id": BANK, "data-vegetation-material": "1",
                            "data-tile-hash": digest, "data-source-status": "proposal",
                            "data-source": "Klaipėdos miesto savivaldybės GIS · želdinių inventorius ir geodeziniai darbai. Lidar_DR_LT © Nacionalinė žemės tarnyba prie Aplinkos ministerijos, 2022 (CC BY 4.0). RAVYLUME lajų interpretacija."})
    stands = defaultdict(list)
    for row in accepted:
        stands[row["canopy"]].append(row)
    for name in sorted({r["name"] for r in accepted}):
        profile, _, _, shades = PROFILES[name]
        bank.append(_gradient("rv-species-"+profile, shades.split()))
    for key in sorted(stands):
        group = ET.SubElement(bank, "g", {"id": f"rv-stand-{key}", "data-stand": str(key)})
        for level, path in (relief or {}).get(key, []):
            colour, opacity = (("cool", ".94"), ("light", ".74"), ("light", ".66"))[level]
            ET.SubElement(group, "path", {"d": path, "data-canopy-relief": str(level),
                          "fill": f"url(#rv-leaf-{colour})", "fill-rule": "evenodd",
                          "opacity": opacity})
        for row in sorted(stands[key], key=lambda r: (r["scan"]["height"], r["id"])):
            group.append(_plant(row))
    return bank


def restore_lawns(root, rows, receivers):
    """Only opt in reviewed, untransformed lawns sharing a supported LAZ mass."""
    from copy import deepcopy
    from shapely import Point
    from .surface_quality import _shape, IDENTITY

    root = deepcopy(root)
    ops = []
    if not receivers:
        return root, ops
    support = tree_support.build(root)
    for identity in sorted(set(receivers)):
        owner = root.find(f'.//*[@data-object-id="{identity}"]')
        if owner is None or len(owner) != 1 or owner.get("transform") or owner[0].get("transform"):
            raise ValueError(f"Unregistered lawn: {identity}")
        surface = owner[0]
        if surface.get("fill") == "url(#surveyed-turf-819a78)":
            continue
        if surface.get("fill") != "url(#site-finish-lawn-_23859c76)":
            raise ValueError(f"Expected original lawn: {identity}")
        area = _shape(surface, IDENTITY)
        keys = [k for k, shape in support.raw.items() if shape.intersection(area).area > .001]
        if not keys or not all(any(support.raw[k].contains(Point(t["x"], t["z"]))
                                   and area.contains(Point(t["x"], t["z"]))
                                   and support.lawn.contains(Point(t["x"], t["z"]))
                                   for t in rows) for k in keys):
            raise ValueError("No matching planting and scan on this lawn")
        attributes = {"fill": "url(#surveyed-turf-819a78)"}
        ops.append(dict(op="set_attributes", object_id=identity, target=[0], attributes=attributes))
        surface.attrib.update(attributes)
    return root, ops


def proposal(root, bank):
    old = root.find(f'.//*[@id="{BANK}"]')
    if old is not None and old.get("data-vegetation-material") != "1":
        raise ValueError("Unrecognised tree artwork")
    ops = []
    if old is None or _signature(old) != _signature(bank):
        ops.append(dict(op="replace_definition", object_id="svg:"+BANK, create=old is None,
                        xml=ET.tostring(bank, encoding="unicode")))
    return dict(title="K60 · Esamų lajų reljefas pagal želdinių inventorių ir LiDAR",
                reason="Želdinio vieta tikrinama su geodeziniu tašku ir esama laja. Lajos dalys bei šešėliai išvedami iš aukštos augmenijos grįžtamųjų signalų. Spalvos ir atskirų lajų ribos apytikslės. Takų, vejų ir pasodinimų planas nekeičiamas.",
                operations=ops)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tile", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--restore-lawn", action="append", default=[])
    parser.add_argument("--out", type=Path, default=tree_inventory.WORK / "trees-request.json")
    args = parser.parse_args()
    svg = (tree_inventory.ROOT/"planas/map.svg").read_bytes()
    root = ET.fromstring(svg)
    cloud, digest = tree_lidar.read_tile(svg, args.tile, expected_hash=args.sha256)
    rows = tree_inventory.inventory(svg)
    root, lawns = restore_lawns(root, rows, args.restore_lawn)
    support = tree_support.build(root)
    trees, review = fit(root, rows, cloud, support=support)
    relief = shared_cuts(support, rows, trees, cloud)
    request = proposal(root, artwork(trees, digest, relief))
    request["operations"][:0] = lawns
    args.out.write_text(json.dumps(request, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(dict(trees=len(trees), review=review, operations=len(request["operations"]))))
