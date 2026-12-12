"""Calibrate observed road approaches. Only the site adapter selects paint IDs.

All dimensions here are project conventions in metres, not regulatory minima.
Dash counts require an observation. Never split a long stripe on length alone.
"""

from xml.etree import ElementTree as ET

import numpy as np
from shapely import LineString, Point, Polygon, union_all
from shapely.ops import substring

from .cycle_corridor import coords, path
from .parking_quality import _parts, _rect


def approach(previous, observed, solid, stop, asphalt, *, dash_count, gap=1.0):
    """Continue an established straight sequence to an independently known end cap."""
    if dash_count < 1 or gap <= 0 or not observed.is_valid or not solid.is_valid:
        raise ValueError("Check approach evidence")
    tangent, length, width = _rect(previous)
    if abs(length - 3) > .01 or abs(width - .12) > .005:
        raise ValueError("Expected the adjacent 3 m approach dash")
    length, width = round(length, 2), round(width, 2)
    axis = LineString([previous.centroid, stop.centroid])
    if not axis.length or not axis.buffer(.2).covers(union_all([observed, solid])):
        raise ValueError("Approach is not straight or has a different stop")
    u = complex(*axis.coords[1]) - complex(*axis.coords[0])
    if abs((u / (tangent * axis.length)).imag) > .01:
        raise ValueError("Lane tangent has changed")

    def extent(shape):
        samples = [axis.project(Point(p)) for p in shape.convex_hull.exterior.coords]
        return min(samples), max(samples)

    pitch = length + gap
    first, last = extent(observed)
    start, end = extent(solid)
    if max(abs(first - pitch + length / 2),
           abs(last - pitch * dash_count - length / 2),
           abs(start - pitch * dash_count - length / 2 - gap)) > .35:
        raise ValueError("Observed dash count or station conflicts with the approach")
    if end - start < pitch or axis.length - end > 1:
        raise ValueError("End of stripe is not near the stop")

    def paint(a, b):
        strip = substring(axis, a, b).buffer(width / 2, cap_style="flat")
        if not asphalt.covers(strip) or strip.distance(stop) < .05:
            raise ValueError("Stripe collides with stop or leaves the asphalt")
        return strip

    dashes = [paint(pitch * i - length / 2, pitch * i + length / 2)
              for i in range(1, dash_count + 1)]
    return dashes, paint(pitch * dash_count + length / 2 + gap, end)


def triangle_row(triangles, crossing, *, pitch=1, width=.38, depth=.48):
    """Retain the row's centre and facing, align its teeth on the crossing axis."""
    if len(triangles) < 3 or width >= pitch or min(pitch, width, depth) <= 0:
        raise ValueError("Invalid yield row")
    origin = np.mean([p.centroid.coords[0] for p in triangles], axis=0)
    u = np.subtract(crossing.coords[-1], crossing.coords[0])
    if np.linalg.norm(u) < 1:
        raise ValueError("Short crossing")
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    if (np.array(crossing.centroid.coords[0]) - origin) @ v < 0:
        v *= -1
    out = []
    for old in triangles:
        rank = sum((np.array(p.centroid.coords[0]) - old.centroid.coords[0]) @ u < 0
                   for p in triangles)
        p = origin + u * pitch * (rank - (len(triangles) - 1) / 2)
        base = p - v * depth / 3
        new = Polygon([base - u * width / 2, p + v * (2 * depth / 3), base + u * width / 2])
        if (len(old.exterior.coords) != 4 or old.hausdorff_distance(new) > .1
                or new.distance(crossing) < .5 or any(new.intersects(q) for q in out)):
            raise ValueError("Check yield row orientation, position and clearances")
        out.append(new)
    return out


def linked_paint(groups, operations):
    """Derive clipped paint from its uncut owner, including pending edits in this request."""
    changes = {(op["object_id"], tuple(op["target"])): op["attributes"]["d"]
               for op in operations if op["op"] == "set_attributes" and "d" in op["attributes"]}
    for key, group in groups.items():
        for i, copy in enumerate(group):
            owner = copy.get("data-source-object-id")
            if not owner or not copy.get("data-paint-id"):
                continue
            original = groups.get(owner)
            if (owner != copy.get("data-paint-id") or original is None or len(original) != 1
                    or original[0].get("data-paint-id") != owner or not original[0].get("d")
                    or not copy.get("clip-path") or (key, (i,)) in changes
                    or any(el.get("transform") for el in (original, original[0], group, copy))):
                raise ValueError(f"Ambiguous paint projection {key} / {owner}")
            d = changes.get((owner,(0,)), original[0].get("d"))
            if copy.get("d") != d:
                yield dict(op="set_attributes", object_id=key, target=[i], attributes={"d": d})


def proposal(data):
    """Registered 2024 orthophoto, southbound approach and central driveway."""
    root = ET.fromstring(data)
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}

    def ref(prefix):
        keys = [prefix] if prefix in groups else [k for k in groups if k.startswith(prefix)]
        if len(keys) != 1 or len(groups[keys[0]]) != 1:
            raise ValueError(f"Check source {prefix}")
        group = groups[keys[0]]
        if any(n.get("transform") or n.get("mask") or n.get("display") == "none"
               for n in (group, group[0])):
            raise ValueError(f"Indirect paint {prefix}")
        return group

    def poly(prefix):
        return Polygon(coords(ref(prefix)[0]))

    ops = []

    def edit(group, pieces, note):
        before = union_all(list(_parts(group[0])))
        if before.hausdorff_distance(union_all(pieces)) < .00005:
            return
        d = " ".join(path(list(p.exterior.coords)[:-1], True) for p in pieces)
        key = group.get("data-object-id")
        ops.extend([
            dict(op="set_attributes", object_id=key, target=[0], attributes={"d": d}),
            dict(op="set_attributes", object_id=key, target="self",
                 attributes={"data-source-status": "proposal", "data-source": note}),
        ])

    # Evidence from the ortho along the last dash axis. A distinct trough at
    # 24.75–25.25 m separates the two bright runs, the solid starts near 29.25 m.
    merged = ref("paint-617c98")
    terminal = ref("paint-d456e7")
    dashes, line = approach(
        poly("paint-167816"), union_all(list(_parts(merged[0]))),
        Polygon(coords(terminal[0])), poly("paint-3c86d79"),
        poly("267159c3-5fa7-4ecb-9237-4b5a52f8a1cf").buffer(0), dash_count=2,
    )
    note = ("Klaipėdos 2024 m. ortofotografija. Du atskiri brūkšniai prieš ištisinę liniją. "
            "Projektinis 3 m ilgis, 1 m tarpai ir 0,12 m plotis pagal gretimą eilę.")
    edit(merged, dashes, note)
    edit(terminal, [line], note)
    crossing = LineString([poly("paint-e94b69").centroid, poly("paint-f92d27").centroid])
    for names in ("a91e14 01d4d8 1a3dc3", "44f457 ab1eb1 a2dda6"):
        refs = [ref("paint-" + key) for key in names.split()]
        row = triangle_row([Polygon(coords(g[0])) for g in refs], crossing)
        for group, piece in zip(refs, row):
            edit(group, [piece], "Klaipėdos 2024 m. ortofotografija. Trys trikampiai pagal "
                 "esamos perėjos kryptį ir eilės centrą. Projektinis žingsnis 1 m.")
    ops.extend(linked_paint(groups, ops))
    return {"title": "Liepojos g. ženklinimo ritmas", "reason": note, "operations": ops}
