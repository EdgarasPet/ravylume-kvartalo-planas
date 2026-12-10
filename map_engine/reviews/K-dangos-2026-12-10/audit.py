"""Read-only joint audit for the K2/K3 publication. Run from the repository root."""
from hashlib import sha256
from pathlib import Path
import json
import math
import re
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY
from asphalt import check_asphalt
from walks import check_walks
from canopy import check_lawn

K1 = "de4c79484c227959aa3f36a5ec61d7d742cc0269d04c25f22d54a652f5d52bb7"
K2 = "e707147fc9a039af30cac435c8f6f2e101a82e463f47c4a1a2a8776914c2d55b"
SHA = "12532dfec016d81ebbafd4cff56813f54a4d4afc552de0bc310abd588f5a7ac5"
PAVING = "url(#walkway-bond)"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def court(doc, key, owners, chain):
    """Prove paired edges, opposite interiors and clearance of the full painted ribbon."""
    oid = "k2-court-" + key + "-underpaint-20261210"
    art = next(r for r in doc.records if r.owner == oid)
    require(art.matrix == IDENTITY and art.style["stroke"] == PAVING and art.visible
            and art.style["fill"] == "none" and art.style["stroke-linecap"] == "butt"
            and art.style["stroke-linejoin"] == "round" and float(art.style["stroke-width"]) == .12,
            key + " pen")
    ((axis, closed),) = z._linear_paths(art.element.get("d"))
    require(not closed and axis[1:-1] == chain[1:-1], key + " middle")
    for i, j in [(0, 1), (-1, -2)]:
        require(abs(math.dist(axis[i], chain[i]) - .14) < 1e-7 and
                z._point_segment_distance(axis[i], chain[i], chain[j]) < 1e-7, key + " end")
    shared = list(z._edges(chain, False))
    rest, sides = [], []
    for oid in owners:
        paths = []
        for r in doc.records:
            if r.owner != oid or r.style.get("fill") != PAVING or not r.visible:
                continue
            require(r.order > art.order and r.matrix == IDENTITY and r.opacity == 1, oid)
            for ring, closed in z._linear_paths(r.element.get("d")):
                require(closed, oid)
                paths.append(ring)
        edges = [(a,b) for p in paths for a,b in z._edges(p) if a != b]
        require(all(sum({p,q} == {a,b} for p,q in edges) == 1 for a,b in shared), key + " edge")
        rest.extend(e for e in edges if e not in shared and e[::-1] not in shared)
        tests = []
        for a,b in shared:
            n = (b[1]-a[1], a[0]-b[0])
            def hits(v):
                p = tuple((x+y)/2 + u*v/math.dist(a,b) for x,y,u in zip(a,b,n))
                return sum(z._point_inside(p,ring,1e-8) for ring in paths)
            tests.append([hits(-.03), hits(.03)])
        sides.append(tests)
    require(all(sorted(q) == [[0,1],[1,0]] for q in zip(*sides)), "paving on both sides")
    gap = min(z._segment_distance(a,b,p,q,1e-8) for a,b in z._edges(axis,False)
              for p,q in rest) - .06
    require(gap > .03, key + " clearance")
    return dict(graphic_m=sum(math.dist(*e) for e in z._edges(axis,False)),
                shared_edges=len(shared), margin_after_paint_m=gap)


def check(data):
    digest = sha256(data).hexdigest()
    require(digest == SHA, "Run in the documented revision")
    # Only plain, non-nested K groups are inserted. Reject a changed count or any other change.
    k2, n = re.subn(rb'<g data-object-id="k3-[^"]+".*?</g>', b'', data, flags=re.S)
    require(n == 1 and sha256(k2).hexdigest() == K2, "K2 baseline")
    old, n = re.subn(rb'<g data-object-id="k2-[^"]+".*?</g>', b'', k2, flags=re.S)
    require(n == 11 and sha256(old).hexdigest() == K1, "K1 baseline")
    doc = z._Document(data)
    roads = check_asphalt(doc)
    paving = check_walks(doc)
    paving["east"] = court(doc, "east",
        ["a851f9a6-cf2a-449a-8802-b460b4f1b665", "court-redesign-east-garden"],
        [(88.492,291.909),(91.409,289.734),(92.205,278.116),(89.659,276.418)])
    paving["exit"] = court(doc, "exit",
        ["court-redesign-walk-network","court-contour-south-lawn"],
        [(69.083579825,292.429144933),(67.288646585,292.294183224)])
    return dict(map_sha256=digest, restored_K1=K1, graphic_m=sum(v["graphic_m"] for v in
                [*roads.values(), *paving.values()]), asphalt=roads, walks=paving,
                canopy=check_lawn(doc))


if __name__ == "__main__":
    print(json.dumps(check(Path("planas/map.svg").read_bytes()), indent=2))
