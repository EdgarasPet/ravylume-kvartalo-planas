"""Ground details in metre coordinates. Keep the existing obstacle footprints.

The site adapter only registers unambiguous features common to both views.
The physical function of a round lid cannot be inferred from its colour.
"""
from math import hypot
from xml.etree import ElementTree as ET

from shapely import Point, Polygon

from .parking_quality import _parts


def _path(parent, points, fill):
    line = " L".join(f"{x:.6f} {y:.6f}" for x, y in points)
    ET.SubElement(parent, "path", d=f"M{line} Z", fill=fill)


def open_rim(parent, opening):
    """Inset faces follow the four existing inner edges, never the outer bbox."""
    if not opening.is_valid or opening.interiors or len(opening.exterior.coords) != 5:
        raise ValueError("A simple four-sided opening is required")
    inner = opening.buffer(-.14, join_style="mitre")
    if inner.is_empty or len(inner.exterior.coords) != 5 or not opening.contains(inner):
        raise ValueError("No room for an inset")
    # GEOS can reverse or cyclically shift a ring. Pair each corner by distance.
    outer = list(opening.exterior.coords[:-1])
    corners = [min(inner.exterior.coords[:-1], key=lambda q: hypot(q[0]-x,q[1]-y))
               for x, y in outer]
    if len(set(corners)) != 4 or not Polygon(corners).equals(inner):
        raise ValueError("Ambiguous inset")
    for i, a in enumerate(outer):
        b, c = outer[i-1], corners[i]
        lit = (a[0]-c[0]) + (a[1]-c[1]) + (b[0]-corners[i-1][0]) + (b[1]-corners[i-1][1]) > 0
        _path(parent, [a, b, corners[i-1], c], "#718777" if lit else "#31473e")
    _path(parent, corners, "#45584d")


def covers(parent, points, surface, obstacles, diameter=.79):
    """Draw flush, approximate lids, never place hardware outside the court."""
    radius = diameter/2
    drawn = []
    for x, y in points:
        centre = Point(x,y)
        if (not 0 < radius < 1 or not surface.contains(centre)
                or surface.boundary.distance(centre) < radius
                or any(centre.distance(item) < radius for item in obstacles)
                or any(centre.distance(item) < diameter for item in drawn)):
            raise ValueError("Overlapping cover or missing ground support")
        drawn.append(centre)
        for ratio, shade in [(1, "#454f50"), (.92, "#9a9383"), (.81, "#474e4c"), (.75, "#74746a")]:
            ET.SubElement(parent, "circle", cx=str(x), cy=str(y), r=f"{radius*ratio:.4f}", fill=shade)
        for step in range(-2,3):
            dy = radius*.20*step
            dx = ((radius*.59)**2-dy*dy)**.5
            ET.SubElement(parent, "path", d=f"M{x-dx:.4f} {y+dy:.4f} L{x+dx:.4f} {y+dy:.4f}",
                          stroke="#515651", fill="none", **{"stroke-width":".022"})


def loading_detail(root):
    key = "loading-court-detail-k59"
    group = ET.Element("g", {
        "data-object-id": key, "data-kind": "surface-detail",
        "data-name": "Krovos kiemo įgilinti konteinerių kraštai ir trys dangčiai",
        "data-source-status": "needs-verification",
        "data-source": "F-source-2026-12-09/ortho2024-loading.png ir atlas-loading.jpg. "
                       "Dangčių padėtys apytikrės, išorinis skersmuo 0,79 m pagal Wavin 283675442. "
                       "Modelis ir paskirtis nepatvirtinti. Vidaus šešėliai scheminiai."})
    objects = root.findall('.//*[@data-kind="container"]')
    shells = [next(_parts(n)) for g in objects for n in g if n.get("data-yard-part") == "container"]
    openings = [next(_parts(n)) for g in objects for n in g if n.get("data-yard-part") == "containerInterior"]
    if len(openings) != 2 or len(shells) != 2 or any(
            sum(s.contains(o) for s in shells) != 1 for o in openings):
        raise ValueError("Recheck both loading containers")
    for opening in openings:
        open_rim(group, opening)
    ground = root.find('.//*[@data-object-id="267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"]')[0]
    # 480 x 700 ortho crop: left/top = (49,222), resolution 20 px/m.
    locations = [(49+x/20,222+y/20) for x,y in [(357,315),(375,359),(364,532)]]
    covers(group, locations, max(_parts(ground), key=lambda s:s.area), shells)
    if root.find(f'.//*[@data-object-id="{key}"]') is not None:
        return []
    return [{"op":"add_object", "object_id":key, "xml":ET.tostring(group, encoding="unicode")}]
