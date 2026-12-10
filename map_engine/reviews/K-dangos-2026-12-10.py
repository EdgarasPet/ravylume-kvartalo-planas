"""Reproduce the K1 graphics audit and list potentially shared patterned edges.

Run with Python 3.12 from the project root on revision b79f566f8ad044bb2ef87248b04b7adc65415323.
This script is read-only. It does not classify a matching edge as a defect.
"""
from collections import defaultdict, Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import math
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import local_name, transform_point, IDENTITY

J_HASH = "c8511b88b1a384c4b58a1c3d1f9ca521fa88dd9b2a9361b0739bb8804b55dc60"
K1_HASH = "de4c79484c227959aa3f36a5ec61d7d742cc0269d04c25f22d54a652f5d52bb7"
WALK = "be351347-ce0f-419a-9a55-614a2d6ddb37"
BAND = "facade-paving-ebd56251-7e6f-5cb8-b856-2edc111e3851"
FILLER = "k-facade-underpaint-20261210"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def verify_insert(source):
    """Remove only the new SVG group in memory to verify the exact J baseline."""
    token = ('<g data-object-id="' + FILLER + '"').encode()
    require(source.count(token) == 1, "K1 group")
    i = source.index(token)
    j = source.index(b"</g>", i) + 4
    require(sha256(source[:i] + source[j:]).hexdigest() == J_HASH, "J baseline changed")
    require(source[j:].startswith(('<g data-object-id="' + WALK + '"').encode()), "layer order")
    return j - i


def check_seam(doc):
    """Use local metric coordinates, reject unsupported transforms and shape changes."""
    def paths(identity):
        node = doc.objects[identity][0]
        require(doc.contexts[node][0] == IDENTITY, "unexpected transform")
        return z._linear_paths(node.get("d"))

    walk, band = paths(WALK), paths(BAND)
    seam = doc.objects[FILLER][0]
    surface = "url(#walkway-bond)"
    require(all(doc.objects[k][0].get("fill") == surface for k in [WALK, BAND]), "paving materials")
    require(doc.ids["walkway-bond"].get("patternUnits") == "userSpaceOnUse", "pattern phase")
    require(seam.get("stroke") == surface and seam.get("fill") == "none", "matching paint")
    require(seam.get("stroke-linejoin") == "round" and seam.get("stroke-linecap") == "butt", "joins")
    width = float(seam.get("stroke-width"))
    require(abs(width - .12) < 1e-8, "ink width")
    chain = walk[0][0][49:60]
    reverse = [band[0][0][index] for index in (2, 1, 0, 22, 21, 20, 19, 18, 17, 16, 15)]
    require(chain == reverse, "adjacent edges")
    ((axis, closed),) = paths(FILLER)
    require(not closed and axis[1:-1] == chain[1:-1], "inner vertices")
    for end, other in [(0, 1), (-1, -2)]:
        require(z._point_segment_distance(axis[end], chain[end], chain[other]) < 1e-6,
                "end not on edge")
        require(abs(math.dist(axis[end], chain[end]) - .10) < 1e-6, "end inset")
    shared = set(z._edges(chain, False))
    require(len(shared) == 10, "common edges")
    other = [(a, b) for vertices, _ in walk + band for a, b in z._edges(vertices)
             if a != b and (a, b) not in shared and (b, a) not in shared]
    gap = min(z._segment_distance(a, b, c, d, 1e-7) for a, b in z._edges(axis, False)
              for c, d in other) - width / 2
    require(gap > .032, "unexpected encroachment")
    return dict(paired_edges=len(shared), length_m=sum(math.dist(*e) for e in shared),
                graphic_m=sum(math.dist(*e) for e in z._edges(axis, False)),
                other_nonzero_edges=len(other), clearance_after_half_width_m=gap)


def review_candidates(doc):
    """Group matching ends of straight contour segments by pattern, owners and direction.

    Excludes open paths, curves, strokes without fills and areas using plain colors.
    Visibility of paint after clipping and overdraw requires a separate visual review.
    """
    edges = defaultdict(list)
    stats = Counter()
    for record in doc.records:
        fill = record.style.get("fill", "")
        if not record.visible or not fill.startswith("url(#"):
            continue
        stats["visible_pattern_records"] += 1
        if local_name(record.element.tag) != "path":
            stats["nonpath_records_skipped"] += 1
            continue
        try:
            parts = z._linear_paths(record.element.get("d"))
        except z.ZoneError:
            stats["nonlinear_records_skipped"] += 1
            continue
        for vertices, closed in parts:
            if not closed:
                stats["open_subpaths_skipped"] += 1
                continue
            points = [tuple(round(x, 6) for x in transform_point(record.matrix, p)) for p in vertices]
            for x, y in z._edges(points):
                if x != y:
                    edges[(fill, *sorted((x, y)))].append((record.owner, x, y))
    matches = defaultdict(list)
    for (fill, x, y), hits in edges.items():
        for (left, a, b), (right, c, d) in combinations(hits, 2):
            if left != right:
                matches[(fill, *sorted((left, right)), a == d)].append((math.dist(x, y), x, y))
    results = []
    for (paint, left, right, reverse), rows in matches.items():
        results.append(dict(paint=paint, owners=[left, right], opposite=reverse,
                            edge_matches=len(rows), summed_m=round(sum(t[0] for t in rows), 6),
                            longest_segment=max(rows)[1:], K1={left, right} == {WALK, BAND}))
    return dict(summary=dict(stats), candidate_groups=len(results),
                sorted_candidates=sorted(results, key=lambda item: -item["summed_m"]))


if __name__ == "__main__":
    svg = Path("planas/map.svg").read_bytes()
    require(sha256(svg).hexdigest() == K1_HASH, "Use the K1 revision named in this script")
    doc = z._Document(svg)
    count = len([n for n in ET.fromstring(svg).iter() if n.get("data-object-id")])
    require(count == 946, "group count")
    print(json.dumps(dict(map_sha256=K1_HASH, new_bytes=verify_insert(svg),
                          K1=check_seam(doc), review=review_candidates(doc)), indent=2))
