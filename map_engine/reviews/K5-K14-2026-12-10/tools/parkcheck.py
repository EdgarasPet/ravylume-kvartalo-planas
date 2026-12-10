"""Check D painted axes with respect to real row limits; measure isolated EV paving."""
from pathlib import Path
import json,sys,math,hashlib
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
from parking_audit import pts,groups,get_rows,dims
src=Path(sys.argv[1]).read_bytes()
g=groups(src)
report={'sha256':hashlib.sha256(src).hexdigest(),'D':{}}
for row in get_rows(g):
    k=row['id']
    if not k.startswith('proposal-d-'):continue
    a,b=pts(g[k][0])[:2]
    axis=LineString([a,b]);n=int(g[k].get('data-proposal-count'))
    def strip(name):
        key,_,j=name.partition('#')
        return Polygon(pts(g[key][int(j or 0)]))
    marks=[strip(i) for i in row['separator_ids']]
    stations=sorted(axis.project(s.centroid) for s in marks)
    stations2=[0]+stations[1:-1]+[axis.length]
    extents=[tuple(round(axis.project(s.centroid)+sgn*dims(s)[0]/2,6) for sgn in [-1,1]) for s in marks]
    assert len(stations)==n+1 and all(abs(t-2.5*i)<1e-6 for i,t in enumerate(stations2))
    assert max(abs(a-b) for a,b in zip([min(extents)[0],max(extents)[1]],[0,axis.length]))<1e-6
    report['D'][k]={'length_m':round(axis.length,6),'nominal_bays':n,'physical_pitch_m':2.5,'paint_centres_m':[round(x,6) for x in stations],'terminal_paint_bounds_m':[min(extents),max(extents)]}
def surf(k):return Polygon(pts(g[k][0]))
q=surf('row33-1')
h=[(k,surf(k)) for k in ['paint-d1afdd6e-6d15-50d5-8155-43c0a936977d', 'paint-3c81f713-0f3d-5857-bc7d-bca58be5aff3', 'paint-739d6e71-cb22-5c42-99e0-3a1da30637f9', 'paint-7f5c5073-14c5-5f84-a956-0e14a67a8b76', 'paint-679c90db-0bd1-5037-a7ba-2481db64f8c7', 'paint-1db3ed0e-8a50-5b36-96f1-223bb5202b49', 'paint-69b26c9e-9163-5ca7-a246-3f47f6ee94c6']]
assert h[0][0].startswith('paint-d1afdd6e') and h[-1][0].startswith('paint-69b26')
u=unary_union([s for k,s in h])
t=surf('row33-2')
dx,dy,far_right,far_left=pts(g['row33-1'][0])[:4]
along=LineString([dx,dy])
unit=[(y-x)/along.length for x,y in zip(dx,dy)]
def interval(s):
    pp=[x*unit[0]+y*unit[1] for x,y in s.exterior.coords]
    return min(pp),max(pp)
gap=min(interval(s)[0] for k,s in h)-interval(q)[1]
def projected(c):return tuple(x+u*2.5 for x,u in zip(c,unit))
extension=Polygon([projected(dx),projected(far_left),far_right,dy])
report['row33-1']={'minimum_rotated_rectangle_m':dims(q),'hatch_min_distance_m':q.distance(u),'hatch_ids':[k for k,s in h],'adjacent_row_distance_m':q.distance(t),'gap_measured_on_axis_m':gap,'hatch_overlap_after_2_5_m_extension_to_right_m2':extension.intersection(u).area}
assert report['row33-1']['hatch_overlap_after_2_5_m_extension_to_right_m2']>.05
print(json.dumps(report,indent=2))
