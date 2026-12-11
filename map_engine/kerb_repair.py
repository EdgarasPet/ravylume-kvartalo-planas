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


def _junction(code, ids, groups, end):
    """Propose cuts only for unambiguous straight, metric kerb pairs."""
    from shapely import LineString, Point

    lines = {}
    for key in ids:
        pair = _pair(groups[key])
        if not pair or pair[0].count("L") != 1 or re.search("[QC]", pair[0]):
            return []
        pts = pair[1]
        if math.dist(pts[0][1], pts[1][1]) < 2 * edge_quality.LIMIT:
            return []
        lines[key] = sorted(pts, key=lambda e: math.dist(e[1], end))
    first, second = sorted(ids, key=lambda k: math.dist(lines[k][0][1], end))
    (m, p), (_, a) = lines[first]
    (n, q), (_, b) = lines[second]
    if math.dist(p, end) > 1e-6:
        return []
    branch, main = LineString([a, p]), LineString([q, b])
    u = (complex(*p) - complex(*a)) / branch.length
    v = (complex(*q) - complex(*b)) / main.length
    if abs((u / v).real) > .5:  # Avoid tapers and acute junctions.
        return []
    if code == "edge_overrun":
        hit = branch.intersection(main)
        if hit.geom_type != "Point" or hit.is_empty or not branch.crosses(main):
            return []
        # Stop just inside the concrete face, keeping 4 mm of overlap
        # along its normal so zooming cannot expose an antialias seam.
        setback = (.075 - .004) / abs((u / v).imag)
        target = branch.interpolate(branch.project(hit) - setback)
        return [(first, m, target.coords[0])]

    if math.dist(p, q) > edge_quality.LIMIT:
        return []
    def extend(start, tip, direction):
        z = complex(*tip) + edge_quality.LIMIT * direction
        return LineString([start, (z.real, z.imag)])

    hit = extend(a, p, u).intersection(extend(b, q, v))
    if hit.is_empty or hit.geom_type != "Point":
        return []
    if max(hit.distance(Point(p)), hit.distance(Point(q))) > edge_quality.LIMIT:
        return []
    return [(first, m, hit.coords[0]), (second, n, hit.coords[0])]


def propose(data, protected=()):
    root = ET.fromstring(data)
    groups = {n.get("data-object-id"): n for n in root.iter() if n.get("data-object-id")}
    # Scan in world space, but only offer edits where local coordinates
    # are identical. Never change just one face of a protected pair.
    locked = set(protected)
    for node in root.iter():
        if node.get("transform"):
            locked.update(n.get("data-object-id") for n in node.iter() if n.get("data-object-id"))
    edits = {}
    pairs = []

    def consider(code, ids, x, y, message, severity="review"):
        if locked.intersection(ids):
            return
        if code in ("edge_corner", "edge_overrun") and len(ids) == 2:
            joint = _junction(code, ids, groups, (x, y))
            for key, match, (tx, ty) in joint:
                edits.setdefault(key, []).append((match.start(), match.end(), f"{tx:.8f} {ty:.8f}"))
            if joint:
                pairs.append((x, y))
            return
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
        if len({start for start, _, _ in changes}) != len(changes):
            raise ValueError(f"Ambiguous kerb endpoint on {key}")
        d = groups[key][0].get("d")
        for start, end, target in sorted(changes, reverse=True):
            d = d[:start] + target + d[end:]
        for child in (0, 1):
            operations.append(dict(op="set_attributes", object_id=key, target=[child], attributes={"d": d}))
    # Defer a bend if its supporting straight is changing in this draft.
    # A subsequent pass can then use the newly verified directions.
    from .curve_quality import propose as tangent_returns
    bends = tangent_returns(data, locked.union(edits))
    operations.extend(bends)
    return {"title": "Trumpų borto sandūrų sujungimas",
            "reason": f"Jungčių skaičius {len(pairs)}. Tarpai iki 7,5 cm dalijami pusiau, "
                      "tiesūs kampai suvedami pagal ašis, T šakos ribojamos ties borto kraštu. "
                      f"Trumpų lankų suvestomis liestinėmis skaičius {len(bends)//2}. "
                      "Prieš taikant tikrinti gretimas dangas ir zonų ribas.",
            "operations": operations}
