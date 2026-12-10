"""Check J's eight external lights and east car-park wayfinding graphic.

Run from the repository root. Use --proposal for the I baseline. A candidate SVG
can be supplied with --map. Only reads source files, emits JSON on stdout.
This is a plan-scale geometry check, with 4 CSS px/m for fixed-width strokes.
It makes no photometric, field survey, underground utility or compliance claim.
"""
import argparse
import dataclasses
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import geometry as geom, zones as z

LIGHTS = {
    "ne": (86.80, 192.90), "north": (62.85, 163.55),
    "east": (130.40, 189.90), "stairs": (94.65, 215.60),
    "annex": (89.60, 252.55), "west": (7.30, 244.80),
    "crossing": (-10.20, 242.35), "south": (38.25, 273.22),
}
SITES = {f"j-light-{k}-20261210": (p, 0.24) for k, p in LIGHTS.items()}
SITES["j-parking-east-20261210"] = ((94.80, 192.45), 0.66)
PX_PER_M = 4.0
TREE_PREFIXES = ("court-redesign-trees", "h-foliage-", "stage-a-tree-")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def edge_gap(p, ring, closed=True):
    return min(z._point_segment_distance(p, a, b) for a, b in z._edges(ring, closed))


def inside(p, ring):
    return z._point_inside(p, ring, z._epsilon(ring))


def rings(r):
    subpaths = z._linear_paths(r.element.get("d", ""))
    require(subpaths and all(closed for _, closed in subpaths), r.key)
    return [[geom.transform_point(r.matrix, v) for v in vs] for vs, _ in subpaths]


def odd_inside(p, paths):
    return sum(inside(p, ring) for ring in paths) % 2 == 1


def box_gap(p, box):
    return math.hypot(max(box[0] - p[0], 0, p[0] - box[2]),
                      max(box[1] - p[1], 0, p[1] - box[3]))


def paint_shape(r):
    if r.style.get("vector-effect") == "non-scaling-stroke":
        require(r.matrix == geom.IDENTITY, r.key)
        width = z._number(r.style.get("stroke-width", "1")) / PX_PER_M
        style = dict(r.style, **{"vector-effect": "none", "stroke-width": str(width)})
        r = dataclasses.replace(r, style=style)
    return z._shape(r)


def shape_gap(p, shape):
    return min(0.0 if fill and inside(p, poly) else edge_gap(p, poly, closed)
               for poly, closed, fill in shape.parts) - shape.radius


def obstacle_gap(doc, p, r, shape, radius):
    gap = shape_gap(p, shape)
    # The engine encloses compound paths and curves conservatively. Resolve
    # even-odd holes and two specific quadratic kerb hulls if needed here.
    if gap <= radius and r.style.get("fill-rule") == "evenodd" and r.style.get("fill") != "none":
        paths = rings(r)
        gap = (0 if odd_inside(p, paths) else min(edge_gap(p, poly) for poly in paths)) - shape.radius
    if r.owner == "ec4d4d8b-1143-4e7f-aee0-443573806f9e":
        d = r.element.get("d")
        require("".join(c for c in d if c.isalpha()) == "MQQ" and r.style["fill"] == "none", r.key)
        nums = z._numbers(d.replace("M", " ").replace("Q", " "))
        pts = [geom.transform_point(r.matrix, v) for v in zip(nums[::2], nums[1::2])]
        require(len(pts) == 5, r.key)
        gap = min(0 if inside(p, t) else edge_gap(p, t) for t in (pts[:3], pts[2:])) - shape.radius
    # A roof field extends past its SVG clip. Its painted boundary cannot
    # be closer than the parent group's actual clipping polygon.
    clip_id = "clip-auto-building-4425e20f-9a10-596f-b64f-b106df9a1b4f"
    ref = f"url(#{clip_id})"
    if ("clip-path", ref) in r.effects:
        ancestor = r.element
        while ancestor.get("clip-path") != ref:
            ancestor = doc.parents[ancestor]
        clip = doc.ids[clip_id]
        require(clip.get("clipPathUnits", "userSpaceOnUse") == "userSpaceOnUse"
                and len(clip) == 1 and not clip.get("transform") and not clip[0].get("transform"),
                clip_id)
        ((ring, closed),) = z._linear_paths(clip[0].get("d"))
        require(closed, clip_id)
        poly = [geom.transform_point(doc.contexts[ancestor][0], v) for v in ring]
        if not inside(p, poly):
            gap = max(gap, edge_gap(p, poly))
    return gap - radius


def symbol_radius(doc, group_id, p):
    group = doc.objects[group_id]
    require(group.get("data-source-status") == "proposal", group_id)
    bound = 0
    for r in doc.records:
        if r.owner != group_id or not r.visible:
            continue
        shape = z._shape(r)
        if not shape:
            continue
        if geom.local_name(r.element.tag) == "circle":
            center = geom.transform_point(r.matrix, tuple(z._number(r.element.get(k, 0)) for k in ("cx", "cy")))
            a, b, c, d, _, _ = r.matrix
            tr = a*a + b*b + c*c + d*d
            scale = math.sqrt((tr + math.sqrt(max(0., tr*tr - 4*(a*d-b*c)**2))) / 2)
            extent = math.dist(center, p) + z._number(r.element.get("r")) * scale
        else:
            extent = max(math.dist(v, p) for path, _, _ in shape.parts for v in path)
        bound = max(bound, extent + shape.radius)
    return bound


def route(doc, records):
    walk = rings(records["be351347-ce0f-419a-9a55-614a2d6ddb37", 0])
    (link,) = rings(records["stage-b-north-pedestrian-link", 0])
    drive = rings(records["east-paver-drive", 0])
    a, b, c, d, _, f = link
    z._simple_polygon(link)
    result = {}
    for name, x, y, target in (("diagonal", a, f, walk), ("parking_head", c, d, drive)):
        require(odd_inside(x, target) and odd_inside(y, target), name)
        clearance = min(z._segment_distance(x, y, s, t, z._epsilon(poly))
                        for poly in target for s, t in z._edges(poly))
        require(clearance > 0, name)
        result[name + "_seam_inside_m"] = round(clearance, 6)
    result["opening_m"] = round(math.dist(c, d), 6)
    result["path_direction_deg"] = round(math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])), 6)
    require(result["opening_m"] == 1.8, "east connection")
    sign = "j-parking-east-20261210"
    if sign in doc.objects:
        paths = {r.element.get("data-part"): r for r in doc.records if r.owner == sign and r.visible}
        def vertices(role):
            r = paths[role]
            ((points, _),) = z._linear_paths(r.element.get("d"))
            return [geom.transform_point(r.matrix, v) for v in points]
        x, y = vertices("arrow-stem")
        u, tip, v = vertices("arrow-head")
        heading = math.degrees(math.atan2(y[1]-x[1], y[0]-x[0]))
        require(abs(heading - result["path_direction_deg"]) < 0.01 and
                math.dist(tip, y) < 0.005 and max(u[0], v[0]) < tip[0], "sign direction")
        result["arrow_direction_deg"] = round(heading, 6)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path, default=Path("planas/map.svg"))
    parser.add_argument("--proposal", action="store_true", help="Allow missing new graphics")
    args = parser.parse_args()
    data = args.map.read_bytes()
    doc = z._Document(data)
    registry = json.loads(Path("map_engine/registry.json").read_text(encoding="utf-8"))
    zones = {zone["code"]: z._boundary(doc, zone) for zone in registry["zones"]
             if zone.get("enforcement") == "required"}
    require({"KL-Z001", "KL-Z002"} <= set(zones), "work boundaries")
    district = doc.ids["district"][0]
    center = tuple(float(district.get(k)) for k in ("cx", "cy"))
    pattern = doc.ids["surveyed-turf-819a78"]
    require(pattern.get("viewBox") == "-85 90 240 240" and
            [float(pattern.get(k)) for k in ("x", "y", "width", "height")] == [-85, 90, 240, 240]
            and not pattern.get("patternTransform"), "turf mapping")
    # Count even invisible fragments of the original turf pattern as obstacles.
    foliage = [poly for node in pattern if geom.local_name(node.tag) == "path"
               for poly, _ in z._linear_paths(node.get("d"))]
    records = {r.key: r for r in doc.records if r.visible and not r.owner.startswith("j-")}
    trees, obstacles, grass = [], [], {}
    for key, r in records.items():
        if "turf" in r.style.get("fill", "") or "lawn" in r.style.get("fill", ""):
            try:
                grass[key] = rings(r)
                continue
            except z.ZoneError:
                pass  # Curved gardens are not eligible as support polygons.
        sh = paint_shape(r)
        if sh:
            obstacles.append((r, sh))
            if r.owner.startswith(TREE_PREFIXES):
                trees.append(sh)
    results = {}
    for name, (p, radius) in SITES.items():
        gaps = {k[0]: min(edge_gap(p, line) for line in poly) - radius
                for k, poly in grass.items() if odd_inside(p, poly)}
        require(gaps and min(gaps.values()) > 0, name + " lawn")
        work = {k: (1 - 2*inside(p, poly)) * edge_gap(p, poly) - radius for k, poly in zones.items()}
        boundary = float(district.get("r")) - math.dist(p, center) - radius
        tree = min(min(0 if inside(p, t) else edge_gap(p, t) for t in foliage),
                   min(shape_gap(p, sh) for sh in trees)) - radius
        other = min(math.dist(p, q) - radius - qr for oid, (q, qr) in SITES.items() if oid != name)
        paint, key = min((obstacle_gap(doc, p, r, sh, radius), r.key) for r, sh in obstacles
                         if box_gap(p, sh.bbox) < 5)
        require(min(tree, boundary, other, paint, *work.values()) > 0, name + " clearance")
        bound = None
        if name in doc.objects or not args.proposal:
            group = doc.objects[name]
            if name.startswith("j-light-"):
                require(group.get("data-base-ref") in gaps, name + " lawn reference")
                housing = next(r for r in doc.records if r.owner == name and r.visible and
                               r.element.get("data-part") == "housing")
                require(geom.local_name(housing.element.tag) == "circle" and
                        housing.matrix == geom.IDENTITY and
                        tuple(float(housing.element.get(k)) for k in ("cx", "cy", "r")) == (*p, 0.2),
                        name + " center and radius")
            bound = symbol_radius(doc, name, p)
            require(0 < bound <= radius + 1e-7, f"{name} graphic {bound} exceeds {radius} or is missing")
        results[name] = dict(center_m=p, reserved_radius_m=radius, graphic_radius_bound_m=bound,
                             lawn_gaps_m=gaps, zone_gaps_m=work, district_gap_m=boundary,
                             canopy_gap_m=tree, other_site_gap_m=other,
                             nearest_non_lawn_paint_m=paint, nearest_object=key)
    print(json.dumps(dict(map_sha256=hashlib.sha256(data).hexdigest(), css_px_per_m=PX_PER_M,
                          east_link=route(doc, records), sites=results), indent=2))


if __name__ == "__main__":
    main()
