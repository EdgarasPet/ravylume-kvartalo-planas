"""K2, walkway underpaints. Run in the project root with the candidate SVG as first argument."""
from hashlib import sha256
from pathlib import Path
import json
import math
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY

WALK = "be351347-ce0f-419a-9a55-614a2d6ddb37"
SOUTH = "facade-paving-south-walk-0"
VERGE = "facade-paving-verge-end-1"
OUTSIDE = "walk-south-outside-0"
K1 = "k-facade-underpaint-20261210"
PAINT = "url(#walkway-bond)"
WALKS = [
    ("verge", SOUTH, VERGE, (41.84,248.936), (58.816,250.294)),
    ("bend", WALK, SOUTH, (58.95,250.205), (60.31,250.314)),
    ("apron", OUTSIDE, "maxima-covered-entry-apron", (16.264,244.046), (16.542,239.865)),
    ("corner", SOUTH, OUTSIDE, (20.874,248.77), (20.99,247.33)),
    ("joint", WALK, VERGE, (58.956,250.175), (58.99,249.75)),
]


def require(test, message):
    if not test:
        raise ValueError(message)


def check_walks(doc):
    required = {item["code"]: z._boundary(doc, item) for item in
                json.loads(Path("map_engine/registry.json").read_text())["zones"]
                if item.get("enforcement") == "required"}
    require({"KL-Z001","KL-Z002"} <= required.keys(), "required boundaries")
    require(doc.ids["walkway-bond"].get("patternUnits")=="userSpaceOnUse", "pattern coordinates")
    layer = doc.parents[doc.objects[WALK]]
    order = {el.get("data-object-id"): i for i, el in enumerate(layer)}
    require(order[K1]+1 == order[WALK], "old K1 placement")
    records = {r.owner: r for r in doc.records if r.visible}
    results = {}
    for key, left, right, a, b in WALKS:
        oid = f"k2-south-{key}-underpaint-20261210"
        anchor = K1 if left == WALK else left
        require(order[oid] < order[anchor] <= order[left] < order[right], "painting order")
        require(doc.objects[oid].get("data-render-role") == "surface-underpaint", "role")
        for owner in (oid,left,right):
            rec = records[owner]
            require(len(doc.objects[owner])==1 and doc.objects[owner][0] is rec.element and
                    rec.matrix==IDENTITY, "unexpected SVG shape or transform")
        length = math.dist(a,b)
        ux,uy = (b[0]-a[0])/length, (b[1]-a[1])/length

        def point(s,h=0):
            return a[0]+ux*s-uy*h, a[1]+uy*s+ux*h

        other, sides = [], []
        for owner in (left,right):
            rec = records[owner]
            require(rec.style["fill"]==PAINT and rec.style.get("stroke","none")=="none", "paint")
            rings = z._linear_paths(rec.element.get("d"))
            require(all(closed for _,closed in rings), "source not closed")
            edges = [(x,y) for ring,_ in rings for x,y in z._edges(ring) if x!=y]
            require(sum({x,y}=={a,b} for x,y in edges)==1, "missing or repeated edge")
            other.extend((x,y) for x,y in edges if {x,y}!={a,b})

            def inside(p):
                winding = 0
                for u,v in edges:
                    cross = (v[0]-u[0])*(p[1]-u[1])-(p[0]-u[0])*(v[1]-u[1])
                    if u[1] <= p[1] < v[1] and cross>0:
                        winding += 1
                    elif v[1] <= p[1] < u[1] and cross<0:
                        winding -= 1
                return bool(winding%2 if rec.style.get("fill-rule")=="evenodd" else winding)
            sides.append(tuple(inside(point(length/2,h)) for h in (-.04,.04)))
        require(sorted(sides)==[(False,True),(True,False)], "both surfaces on same side")

        node = doc.objects[oid][0]
        ((path,closed),) = z._linear_paths(node.get("d"))
        if key == "verge":
            require(closed and node.get("fill")==PAINT and node.get("stroke")=="none", "taper paint")
            expected = [point(1.8,-.012),point(5.4,-.06),point(length-.1,-.06),
                        point(length-.1,.06),point(5.4,.06),point(1.8,.012)]
            radius, inset, threshold = 0,1.9,.012
        else:
            require(not closed and node.get("stroke")==PAINT and node.get("fill")=="none"
                    and node.get("stroke-linecap")=="butt" and node.get("stroke-linejoin")=="round"
                    and float(node.get("stroke-width"))==.12, "stroke properties")
            expected = [point(.1),point(length-.1)]
            radius, inset, threshold = .06,.2,.038
        require(len(path)==len(expected) and all(math.dist(x,y)<1e-7 for x,y in zip(path,expected)),
                f"{oid} geometry")

        def gap(edges):
            return min(z._segment_distance(p,q,x,y,1e-7)
                       for p,q in z._edges(path,closed) for x,y in edges) - radius
        clearance = gap(other)
        require(clearance > threshold, "clearance")
        zones = {}
        for name,ring in required.items():
            zones[name] = gap(list(z._edges(ring)))
            require(zones[name]>0 and not any(z._point_inside(p,ring,1e-7) for p in path)
                    and not (closed and z._point_inside(ring[0],path,1e-7)), name)
        results[oid] = dict(shared_m=length, graphic_m=length-inset, nonshared_edges=len(other),
                            clearance_m=clearance, outside_zones_m=zones)
    return results


if __name__=="__main__":
    data = Path(sys.argv[1] if len(sys.argv)>1 else "planas/map.svg").read_bytes()
    checks = check_walks(z._Document(data))
    for oid in checks:
        token = ('<g data-object-id="'+oid+'"').encode()
        require(data.count(token)==1, oid)
        i = data.index(token)
        data = data[:i]+data[data.index(b"</g>",i)+4:]
    print(json.dumps(dict(walks=checks,graphic_m=sum(s["graphic_m"] for s in checks.values()),
                          sha256_without_5_walks=sha256(data).hexdigest()),indent=2))
