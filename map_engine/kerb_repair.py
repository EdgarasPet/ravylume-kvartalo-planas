"""Convert verified short, unbranched end pairs to a reviewable Map Engine request."""
import math
import re
from xml.etree import ElementTree as ET

from . import edge_quality

POINT = re.compile(r"(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)")


def _pair(group):
    if len(group) != 2 or group.get("transform") or group.get("clip-path"):
        return None
    first, second = group
    if any(n.get("transform") or n.get("fill") != "none" or n.get("vector-effect")
           or n.tag.rsplit("}", 1)[-1] != "path" for n in group):
        return None
    d = first.get("d", "")
    if (d != second.get("d") or not re.fullmatch(r"M[\d. QLC\-]+", d)
            or first.get("stroke-width", "").removesuffix("px") != "0.15"
            or second.get("stroke-width", "").removesuffix("px") != "0.134"):
        return None
    points = list(POINT.finditer(d))
    if len(points) < 2:
        return None
    return d, [(m, tuple(map(float, m.groups()))) for m in (points[0], points[-1])]


def propose(data):
    root = ET.fromstring(data)
    groups = {n.get("data-object-id"): n for n in root.iter() if n.get("data-object-id")}
    edits = {}
    pairs = []

    def consider(code, ids, x, y, message, severity="review"):
        if code != "edge_gap" or len(ids) != 2:
            return
        a, b = (_pair(groups[key]) for key in ids)
        if not a or not b:
            return
        matches = [(m, p, n, q) for m, p in a[1] for n, q in b[1]
                   if .001 < math.dist(p, q) <= .075 and
                   math.dist(((p[0]+q[0])/2, (p[1]+q[1])/2), (x, y)) < .0001]
        if len(matches) != 1:
            return
        m, p, n, q = matches[0]
        target = f"{x:.6f} {y:.6f}"
        for key, point in zip(ids, (m, n)):
            edits.setdefault(key, []).append((point.start(), point.end(), target))
        pairs.append((x, y))

    edge_quality.scan(root, consider)
    operations = []
    for key, changes in sorted(edits.items()):
        d = groups[key][0].get("d")
        for start, end, target in sorted(changes, reverse=True):
            d = d[:start] + target + d[end:]
        for child in (0, 1):
            operations.append(dict(op="set_attributes", object_id=key, target=[child], attributes={"d": d}))
    return {"title": "Trumpų borto sandūrų sujungimas",
            "reason": f"{len(pairs)} poros. Abiejų galų poslinkis iki 3,75 cm. "
                      "Prieš taikant tikrinti gretimas dangas ir zonų ribas.",
            "operations": operations}
