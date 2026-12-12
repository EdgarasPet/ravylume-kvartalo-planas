"""Surveyed two-outlet cabinets. A parking symbol alone never requests hardware."""
import math
from xml.etree import ElementTree as ET

from shapely import Polygon

from .geometry import IDENTITY
from .surface_quality import _shape
from .zones import _linear_paths

# Ortho 2024 F, row 33. First unit at the hatched gap, next two at dividers.
HEAD = "09816ecd-b9aa-48a5-abdd-250a332635ec"
GRASS = "1245b855-9b29-4929-ad7a-d5287ec8b942"
PAD = "b6da09d3-911d-42a4-a7bc-9226d20337d6"
PREFIX = "ev-pair-row33-"
WIDTH, DEPTH, SETBACK = .86, .46, .335


def _xy(z):
    return z.real, z.imag


def _station(index, point, unit):
    # Local +y faces the stalls. The rectangular base includes both side guards.
    angle = math.degrees(math.atan2(unit.imag, unit.real))
    group = ET.Element("g", {
        "data-object-id": f"{PREFIX}{index}", "data-kind": "fixture",
        "data-name": f"Įkrovimo stotelė · vietos {index*2-1} ir {index*2}",
        "data-source-status": "needs-verification",
        "data-source": "Klaipėdos ortofotografija 2024 F, K61 ev.md. "
                       "Padėtis apytikslė. Dviejų jungčių korpuso matmenų pavyzdys "
                       "„Kempower Satellite“. Modelis ir apsaugų forma nepatvirtinti.",
        "data-physical-role": "ev-charger", "data-outlets": "2",
        "transform": f"translate({point.real:.6f} {point.imag:.6f}) rotate({angle:.6f})",
    })

    def rect(x, y, w, h, fill, part="detail", **attrs):
        ET.SubElement(group, "rect", {
            "data-part": part, "x": str(x), "y": str(y), "width": str(w),
            "height": str(h), "fill": fill, **attrs})

    rect(-.4, -.193, WIDTH, DEPTH, "#29363a", "shadow", opacity=".28", rx=".028")
    rect(-WIDTH/2, -DEPTH/2, WIDTH, DEPTH, "#8d9189", "base")
    rect(-.415, -.214, .83, .428, "#d0cfc3")
    for direction in [-1, 1]:
        side = ET.SubElement(group, "g", transform=f"scale({direction} 1)")
        # Two guards and two docked leads stay within the physical pad.
        ET.SubElement(side, "path", {
            "data-part": "detail", "d": "M.31 -.2 H.405 V.2 H.31 Z", "fill": "#434e50"})
        ET.SubElement(side, "path", {
            "data-part": "detail", "d": "M.335 -.177 H.379 V.177 H.335 Z", "fill": "#f0eee3"})
        ET.SubElement(side, "path", {
            "data-part": "detail", "d": "M.124 -.108 C.309 -.167 .298 .154 .19 .127",
            "stroke-width": ".04", "stroke": "#273439", "fill": "none"})
        ET.SubElement(side, "path", {
            "data-part": "connector", "d": "M.134 .043 L.216 .094 L.207 .177 L.12 .142 Z",
            "fill": "#4ed8c0", "stroke": "#233d43", "stroke-width": ".019"})
    rect(-.15, -.15, .30, .30, "#20383f", "housing")
    rect(-.127, -.13, .254, .205, "#a9c1be", rx=".012")
    rect(-.127, -.13, .254, .031, "#ebf2ed")
    rect(-.096, .095, .192, .032, "#61eed1")
    for y in [-.065, -.025, .015]:
        rect(-.078, y, .156, .018, "#466164")
    return group


def cabinet_operations(root):
    """Project the observed gap and dividers onto their shared head kerb."""
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}

    def ring(key):
        group = groups[key]
        if group.get("transform") or group[0].get("transform"):
            raise ValueError(f"{key} must be in world coordinates")
        (pts, closed), = _linear_paths(group[0].get("d"))
        if not closed:
            raise ValueError(f"Unclosed boundary {key}")
        return [complex(x, y) for x, y in pts]

    a, b = ring(HEAD)[:2]
    if a == b:
        raise ValueError("Missing EV row head kerb")
    u = (b-a)/abs(b-a)
    left, right = ring("row33-1"), ring("row33-2")
    gap = (left[2] + right[3])/2
    anchors = [gap]
    for j in (2, 4):
        corners = ring(f"paint-row33-2-{j}")[:4]
        anchors.append(sum(corners)/4)
    centres = [a + u * complex(((z-a)/u).real, -SETBACK) for z in anchors]
    if groups[PAD].get("transform") or groups[PAD][0].get("transform"):
        raise ValueError("Review transformed EV paving")
    paving = _shape(groups[PAD][0], IDENTITY)
    grass = Polygon([_xy(p) for p in ring(GRASS)])
    ops = []
    for i, centre in enumerate(centres, 1):
        obj = _station(i, centre, u)
        key = obj.get("data-object-id")
        pad = Polygon([_xy(centre + u*complex(x*WIDTH/2, y*DEPTH/2))
                       for x, y in [(-1,-1), (1,-1), (1,1), (-1,1)]])
        if (not paving.contains(pad) or pad.distance(grass) < .75 or
                (i > 1 and ((centre - centres[i-2])/u).real < 4)):
            raise ValueError(f"Review EV pad, route and bay assignment at {key}")
        if key in groups:
            existing = groups[key]
            if (existing.get("data-kind") != "fixture"
                    or existing.get("data-physical-role") != "ev-charger"
                    or existing.get("data-outlets") != "2"
                    or len(existing.findall('.//*[@data-part="connector"]')) != 2
                    or existing.find('./*[@data-part="base"]') is None
                    or existing.get("transform") != obj.get("transform")):
                raise ValueError(f"Review modified EV hardware at {key}")
            continue
        ops.append({"op": "add_object", "object_id": key, "xml": ET.tostring(obj, encoding="unicode")})
    return ops
