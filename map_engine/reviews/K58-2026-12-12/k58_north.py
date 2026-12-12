"""Reproduce the northern proposal against K57, without changing map.svg."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from shapely import get_parts, union_all
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from map_engine.zones import _linear_paths


def require(ok, message):
    if not ok:
        raise ValueError(message)


def data(poly):
    require(poly.geom_type == "Polygon" and poly.is_valid and not poly.interiors, "Expected one solid ring")
    return "M" + " L".join(f"{x:.8f} {y:.8f}" for x, y in list(poly.exterior.coords)[:-1]) + " Z"


def stripe(old, adjoining, extent):
    """Fit the surveyed axis, pinning the two original corners and approach direction."""
    p, q = np.array(adjoining.exterior.coords)[[0, -2]]
    x0, y0 = (p+q)/2
    require(.118 < np.linalg.norm(p-q) < .122, "Expected the existing 12 cm paint")
    slope = (q[1]-p[1])/(q[0]-p[0])
    lo, top, hi, bottom = old.bounds
    require(bottom < y0 and y0-bottom < 1 and top < y0-15, "Not a short continuation gap")
    y = np.linspace(top+.4, bottom-.25, 115)
    cuts = [old.intersection(LineString([(lo, sy), (hi, sy)])) for sy in y]
    require(all(line.geom_type == "LineString" and not line.is_empty for line in cuts), "Ambiguous axis")
    x = np.array([line.centroid.x for line in cuts])
    # Constrained quartic. Using a dimensionless parameter keeps the fit well scaled.
    scale = y0-top
    def basis(t):
        return np.stack([t**i for i in range(2, 5)], axis=1)
    coef = np.linalg.lstsq(basis((y0-y)/scale), x-x0-(y0-y)*slope, rcond=None)[0]
    def axis(t):
        return x0+slope*t*scale+basis(t)@coef
    require(max(abs(axis((y0-y)/scale)-x)) < .21, "Unexpected departure from surveyed median")
    t = np.linspace(0, 1.03, 121)
    xy = np.column_stack((axis(t), y0-scale*t))
    derivative = slope*scale+sum(i*coef[i-2]*t**(i-1) for i in range(2, 5))
    normals = np.column_stack((np.full_like(t, scale), derivative))
    offsets = normals/np.linalg.norm(normals, axis=1)[:, None]*.06
    left, right = xy+offsets, xy-offsets
    left[0], right[0] = p, q
    result = Polygon(np.vstack((left, right[::-1]))).intersection(extent)
    require(result.intersection(adjoining).area < 1e-8, "Centre stripe overlap")
    require(result.boundary.intersection(adjoining.boundary).length > .118, "Open joint")
    require(result.boundary.intersection(extent.boundary.buffer(1e-7)).length > .11, "Unfinished outer end")
    return result


def stop_marks(extent):
    # Local centres read from the registered 2024 ortho in F-source-2026-12-09.
    # Three worn intermediate dashes are interpolated between clear groups.
    samples = [(71.38,120.04), (67.29,124.17), (63.29,128.46), (62.36,129.63),
               (57.44,135.84), (56.33,137.32), (55.15,138.89), (54.00,140.45),
               (52.82,142.07), (51.69,143.69)]
    x, y = np.array(samples).T
    fit = np.poly1d(np.polyfit(y-132, x, 3))
    require(max(abs(x-fit(y-132))) < .08, "Stop axis differs from ortho")
    axis = LineString([(fit(t-132), t) for t in np.linspace(118, 145, 145)])
    stations = [axis.project(Point(*p)) for p in samples]
    centres = np.linspace(stations[3], stations[-1], 10)
    require(.90 < centres[1]-centres[0]-1 < 1.05, "Unexpected dash period")
    intervals = [(0, stations[2])] + [(s-.5, s+.5) for s in centres]
    marks = [substring(axis, a, b).buffer(.10, cap_style="flat").intersection(extent)
             for a, b in intervals]
    require(all(.1999 < p.area < .2001 for p in marks[1:]), "Clipped stop dash")
    require(all(a.distance(b) > .9 for a, b in zip(marks, marks[1:])), "Overlapping stop marks")
    return marks


def request(root):
    objects = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    require("k58-north-material-edge" not in objects, "Already regenerated")
    def key(prefix):
        if prefix in objects:
            return prefix
        matches = [uid for uid in objects if uid.startswith(prefix)]
        require(len(matches) == 1, f"Ambiguous source {prefix}")
        return matches[0]
    def first(prefix):
        path = objects[key(prefix)][0]
        require(path.tag.endswith("}path") and not path.get("transform"), "Unexpected source primitive")
        return path
    def polygon(prefix):
        pieces = _linear_paths(first(prefix).get("d"))
        ring = max((Polygon(v) for v, closed in pieces if closed), key=lambda p:p.area)
        require(ring.is_valid, f"Invalid source {prefix}")
        return ring
    clip = root.find(".//*[@id='district']")[0]
    require(clip.tag.endswith("}circle"), "Different district mask")
    centre = Point(float(clip.get("cx")),float(clip.get("cy")))
    extent = centre.buffer(float(clip.get("r")), quad_segs=1024)
    ops = []

    # Fill only the missing part of the outer 80 cm. A 20 mm underlap
    # beneath the original material avoids anti-aliasing along the old chords.
    road = "267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"
    bands = [(road,51.402,75.38), ("15b4fdd6",81.783,101.774),
             ("fada1695",101.774,104.905), ("north-inner-slabs",104.905,118.4)]
    edge = extent.difference(extent.buffer(-.80))
    old = union_all([polygon(k) for k, _, _ in bands]+[polygon("cf44fbd4"),polygon("north-side-court")])
    paths = []
    asphalt = [polygon(road)]
    for prefix, x0, x1 in bands:
        limit = box(x0,117,x1,145)
        pieces = get_parts(edge.intersection(limit).difference(old))
        for gap in pieces:
            if gap.area < .001:
                continue
            require(gap.boundary.intersection(extent.boundary).length > .025, "Gap away from mask")
            require(gap.intersection(extent.buffer(-.75)).is_empty, "Gap too deep")
            cap = gap.buffer(.02,join_style="mitre").intersection(extent)
            require(cap.is_valid and not cap.interiors, "Unexpected underlay")
            if prefix == road:
                asphalt.append(cap)
            fill = first(prefix).get("fill")
            paths.append(f'<path d="{data(cap)}" fill="{fill}" stroke="none" data-source-object="{key(prefix)}"/>')
    uid = "k58-north-material-edge"
    xml = (f'<g data-object-id="{uid}" data-name="Šiaurinio krašto dangų tęsinys" '
           'data-kind="surface-restoration" data-source-status="proposal" '
           'data-source="K57 esamos medžiagos iki apskritimo, palyginta su 2024 m. ortofotografija. '
           'Tik grafinė apdaila.">' + "".join(paths) + "</g>")
    ops.append(dict(op="add_object", object_id=uid, before=key("north-side-court"), xml=xml))

    def edit(prefix, d, note=None):
        ops.append(dict(op="set_attributes",object_id=key(prefix),target=[0],attributes={"d":d}))
        if note:
            ops.append(dict(op="set_attributes",object_id=key(prefix),target="self",
                            attributes={"data-source-status":"proposal","data-source":note}))
    paint = []
    for north, south in [("paint-149aabfb","paint-619e27da"), ("paint-f7157283","paint-13c80d53")]:
        result = stripe(polygon(north),polygon(south),extent)
        paint.append(result)
        edit(north,data(result),"K57 atlaso ašis iki apskritimo. Pietinių linijų 0,12 m pločio tęsinys, išsaugotas platėjimas šiaurėje.")
    require(paint[0].distance(paint[1]) > .10, "Median strokes merge")
    bus = stop_marks(extent)
    edit("paint-bf19eeda"," ".join(map(data,bus)),
         "Klaipėdos 2024 m. ortofotografija. Projektinė 0,20 m juosta ir dešimt 1 m brūkšnių. Trys vidurinės padėtys interpoliuotos.")
    require(union_all(paint+bus).difference(union_all(asphalt)).area < .00001, "Paint outside road")

    # Align only the inner apron edge with the unchanged facade.
    facade = "facade-paving-0b052ede"
    wall = list(polygon("auto-building-0ce1").exterior.coords)
    walk = list(polygon(facade).exterior.coords)
    i = wall.index(walk[0])
    require(.05 < Point(wall[i+1]).distance(Point(walk[1])) < .14, "Check facade registration")
    corrected = Polygon([walk[0],wall[i+1],*walk[1:]])
    require(.70 < corrected.area-polygon(facade).area < .8, "Unexpected apron change")
    require(corrected.intersection(polygon("auto-building-0ce1")).area < .00001, "Apron under roof")
    edit(facade,data(corrected))
    return dict(title="K58 · Šiaurinės dangos ir ženklinimas",
                reason="Tęstinė dviguba linija, stotelės žymėjimas pagal 2024 m. ortofoto, fasado tako sandūra ir dangos ties apkirpimo lanku.",
                operations=ops)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    args = parser.parse_args()
    print(json.dumps(request(ET.parse(args.source).getroot()),ensure_ascii=False,indent=2))
