"""Audit metric kerb returns, including bends shorter than the viewer's fit.

Reuse the paired concrete strokes. A repair keeps the two tie-ins fixed,
moves only the common centreline inside the concrete and never cuts a lawn.
Distances and fitting limits are drawing tolerances in metres.
"""
from collections import defaultdict
from cmath import phase
from math import degrees
import re
from xml.etree import ElementTree as ET

from shapely import LineString

from .kerb_repair import _pair, POINT

MAX_DRIFT = .055  # as in the viewer, below the .067 m face half-width
MIN_KINK = 5


def _network(root):
    ends = defaultdict(list)
    paths = {}
    parents = {child: parent for parent in root.iter() for child in parent}
    for group in root.iter():
        key = group.get("data-object-id")
        if not key or group.get("data-kind") in {"reference-line", "surface-restoration"}:
            continue
        pair = _pair(group)
        if not pair or group[1].get("stroke", "").replace(" ", "") not in {"#bcb9ae", "rgb(188,185,174)"}:
            continue
        node = group
        while node is not None:
            if (node.get("transform") or node.get("display") == "none"
                    or node.get("visibility") == "hidden" or node.get("opacity") == "0"):
                break
            node = parents.get(node)
        if node is not None:
            continue
        d = pair[0]
        pts = [complex(*map(float, m.groups())) for m in POINT.finditer(d)]
        if len(pts) < 2 or pts[0] == pts[-1]:
            continue
        paths[key] = d, pts
        for p in (pts[0], pts[-1]):
            ends[p].append(key)
    return paths, ends


def _sample(points):
    values = []
    for i in range(65):
        t = i / 64
        row = points
        while len(row) > 1:
            row = [(1-t)*a + t*b for a,b in zip(row, row[1:])]
        values.append((row[0].real, row[0].imag))
    return LineString(values)


def _fit(a, z, u, v, original):
    # Intersect the two tangent rays. Equal fractions of the two tangent
    # lengths preserve symmetry on a circular return and allow an ellipse.
    turn = (u/v).imag
    if abs(turn) < .01:
        return None
    corner = a + u * (((z-a)/v).imag / turn)
    if ((corner-a)/u).real <= 0 or ((z-corner)/v).real <= 0:
        return None
    for fraction in (.55228475, .52, .48, .44):
        controls = [a, a + fraction*(corner-a), z + fraction*(corner-z), z]
        curve = _sample(controls)
        if curve.is_simple and curve.hausdorff_distance(original) <= MAX_DRIFT:
            return controls
    return None


def _inspect(root, emit):
    paths, ends = _network(root)
    coverage = dict(junctions=sum(len(keys) == 2 for keys in ends.values()),
                    straight_returns=0, compact_returns=0)
    fixes = []
    for key, (d, pts) in paths.items():
        if not re.fullmatch(r"M[\d. -]+[QC][\d. -]+", d) or len(pts) != (3 if "Q" in d else 4):
            continue
        a, z = pts[0], pts[-1]
        if len(ends[a]) != 2 or len(ends[z]) != 2:
            continue
        left, right = [next(k for k in ends[p] if k != key) for p in (a, z)]
        if left == right or any(len(paths[k][1]) != 2 or "L" not in paths[k][0]
                                for k in (left, right)):
            continue
        u = a - next(p for p in paths[left][1] if p != a)
        v = next(p for p in paths[right][1] if p != z) - z
        if min(abs(u), abs(v)) < .4:
            continue
        coverage["straight_returns"] += 1
        original = _sample(pts)
        if not .40 <= original.length < 1.50:
            continue  # K31 already fairs longer Q returns in the viewer.
        coverage["compact_returns"] += 1
        if not 30 <= abs(degrees(phase(v/u))) <= 115:
            continue  # exclude shallow tapers and hairpins
        errors = [abs(degrees(phase((pts[1]-a)/u))), abs(degrees(phase((z-pts[-2])/v)))]
        if not MIN_KINK < max(errors) < 45:
            continue
        ids = [left, key, right]
        p = a if errors[0] > errors[1] else z
        emit("edge.return_tangent", ids, p.real, p.imag,
             f"Trumpas borto lankas jungiasi su tiese {max(errors):.1f}° lūžiu.")
        controls = _fit(a, z, u, v, original)
        if controls:
            fixes.append((ids, controls))
    return coverage, fixes


def scan(root, emit):
    return _inspect(root, emit)[0]


def propose(data, protected=()):
    """Draft only. Ignore a whole fixture if either supporting arm is protected."""
    _, fixes = _inspect(ET.fromstring(data), lambda *_: None)
    operations = []
    for ids, controls in fixes:
        if set(ids).intersection(protected):
            continue
        start, *rest = [f"{p.real:.9f} {p.imag:.9f}" for p in controls]
        d = "M" + start + " C" + " ".join(rest)
        for i in (0, 1):
            operations.append(dict(op="set_attributes", object_id=ids[1],
                                   target=[i], attributes={"d": d}))
    return operations
