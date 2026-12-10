"""K2. Check the graphic over the 37-index canopy, given the old and candidate map SVGs."""
from pathlib import Path
import sys
import json
from hashlib import sha256
sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY

OID = 'k2-court-canopy-37-join-20261210'
INNER = 'h-foliage-court-co-a'
OUTER = 'h-foliage-e433bc4c-outer'
BANK = 'court-contour-south-lawn'
TURF = 'e433bc4c-565a-401f-b545-dc2fc7ca830d'


def require(value, text):
    if not value:
        raise ValueError(text)


def rings(el):
    require(el.tag.endswith('path'), "linear shapes required")
    paths = z._linear_paths(el.get('d'))
    require(all(closed for _, closed in paths), "closed paths only")
    return [p for p,_ in paths]


def gap(one, two):
    return min(z._segment_distance(a,b,x,y,1e-8)
               for a,b in z._edges(one) for x,y in z._edges(two))


def check_lawn(doc):
    registry = json.loads(Path('map_engine/registry.json').read_text())
    zone = next(item for item in registry['zones'] if item.get('code')=='KL-Z001')
    envelope = z._boundary(doc, zone)
    group = doc.objects[OID]
    canopy = rings(doc.ids["surveyed-turf-819a78"][37])[0]
    source = doc.ids["surveyed-turf-819a78"]
    require(source.get("patternUnits")=="userSpaceOnUse" and source.get("viewBox")=="-85 90 240 240"
            and [float(source.get(k)) for k in ("x","y","width","height")]==[-85,90,240,240]
            and not source.get("patternTransform"), "canopy phase")
    require(group.get("data-new-plantings")=="0" and group.get("data-physical-footprint-change")=="none",
            "no planting changes")
    order = {el.get("data-object-id"):i for i,el in enumerate(doc.parents[group])}
    require(order[BANK] < order[OID] and order[OID]+1==order[INNER], "paint order")
    base = rings(group[0])[0]
    require(len(group)==5, "five source layers")
    for i,el in enumerate(group):
        require(doc.contexts[el][0]==IDENTITY, "unexpected transform")
        for name in ("data-source-canopy-path","data-part","fill","fill-opacity","stroke"):
            require(el.get(name)==doc.objects[INNER][i].get(name)==doc.objects[OUTER][i].get(name),
                    "original H layer settings")
        require(el.get("data-source-canopy-path")=="37" and el.get("stroke")=="none", "source shape")
        (path,) = rings(el)
        z._simple_polygon(path)
        require(all(z._segment_inside(x,y,base,1e-7) for x,y in z._edges(path)), "detail leaves base")
    def get(part):
        return next(el for el in doc.objects[BANK] if el.get('data-part')==part)
    lawn = get('restored-lawn-footprint')
    require(lawn.get('fill')==doc.objects[TURF][0].get("fill")=="url(#surveyed-turf-819a78)", "turf")
    a,b,c = (67.423199,292.505258),(67.217037,295.247126),(86.961303,296.731705)
    left,right = rings(doc.objects[TURF][0])[0],rings(lawn)[0]
    require(left[2:5]==[a,b,(71.544538,295.572513)] and right[1:4]==[c,b,a], "source lawn edges")
    require(z._cross(b,c,left[4])>=0, "outside grass must meet, or overlap, the narrow joint")
    # The vertical seam coincides exactly. The southern edges overlap by less than 1 micrometre.
    require(all(z._point_inside(pt,left,1e-7) or z._point_inside(pt,right,1e-7) for pt in base), "lawn")
    others = [(x,y) for poly in (left,right) for x,y in z._edges(poly)
              if (x,y) not in {(a,b),(b,a),(c,b),(b,left[4])}]
    exterior_gap = min(z._segment_distance(x,y,p,q,1e-8)
                       for x,y in z._edges(base) for p,q in others)
    require(exterior_gap>.10, "too close to lawn exterior")
    for outline in (canopy,envelope):
        require(all(z._segment_inside(x,y,outline,1e-7) for x,y in z._edges(base)), "outside work area or canopy")
    result = dict(graphic_area_m2=abs(z._area(base)), zone_gap_m=gap(base,envelope),
                  canopy_edge_m=gap(base,canopy), lawn_outer_m=exterior_gap,
                  path_gap_m=gap(base,rings(get("west-south-diagonal-connection"))[0]),
                  curb_gap_m=gap(base,rings(get("south-parking-curb"))[0]),
                  outer_H_gap_m=gap(base,rings(doc.objects[OUTER][0])[0]))
    require(result["zone_gap_m"]>.00048 and result["canopy_edge_m"]>.14 and
            result["path_gap_m"]>.084 and result["curb_gap_m"]>.179 and
            result["outer_H_gap_m"]>.0045, "zone, canopy, walkway or H clearance")
    return result


if __name__=="__main__":
    before,after=[Path(path).read_bytes() for path in sys.argv[1:3]]
    data=check_lawn(z._Document(after))
    token=('<g data-object-id="'+OID+'"').encode()
    require(after.count(token)==1,"single new object")
    start=after.index(token)
    require(after[:start]+after[after.index(b"</g>",start)+4:]==before,"unexpected baseline changes")
    data["before_sha256"]=sha256(before).hexdigest()
    data["after_sha256"]=sha256(after).hexdigest()
    print(json.dumps(data,indent=2))
