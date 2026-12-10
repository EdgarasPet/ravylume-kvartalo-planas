"""Physical-plan readings only. No edit is implied by narrow residual polygons."""
import json,math
from pathlib import Path
import xml.etree.ElementTree as E
from shapely.geometry import Polygon,LineString,Point
from shapely.validation import explain_validity
from cyclefix import coords,axis,marks,NAME
import hashlib
src=Path('planas/map.svg').read_bytes()
root=E.fromstring(src)
m=json.loads(Path('map_engine/registry.json').read_bytes())
g=[x for x in root.iter() if x.get('data-object-id')]
def key(i):return g[i].get('data-object-id')
assert key(28)=='6d242168-1f4c-4bd2-b76e-ccdefe41ac69'
def poly(i):return Polygon(coords(g[i][0].get('d')))
def sample(i,a,b):
    edge=LineString([a,b])
    u,v=(b[1]-a[1])/edge.length,(a[0]-b[0])/edge.length
    p=poly(i)
    readings=[]
    for f in [.12,.25,.50,.75,.88]:
        x,y=edge.interpolate(f,normalized=True).coords[0]
        line=LineString([(x-10*u,y-10*v),(x+10*u,y+10*v)])
        hit=p.intersection(line)
        if hasattr(hit,'geoms'):hit=min(hit.geoms,key=Point(x,y).distance)
        assert hit.distance(Point(x,y)) < .0001 and hit.length < 9
        readings.append(round(hit.length,4))
    return dict(id=key(i),start=a,end=b,section_widths_m=readings,spread_m=round(max(readings)-min(readings),4))
out={'source':hashlib.sha256(src).hexdigest(),'method':'Five orthogonal cuts at 12/25/50/75/88% along each named drawing edge in metres. Local polygon width only, not clear passage, field data or a certification. Excludes curb height and context occlusion.', 'walk_sections':{}}
for i,a,b,name in [(85,2,3,'west_storefront'),(92,1,2,'south_diagonal'),(484,0,1,'ramp_outline'),(902,0,1,'north_link_including_returns')]:
    pts=coords(g[i][0].get('d'))
    out['walk_sections'][name]=sample(i,pts[a],pts[b])
d=g[28][0].get('d')
middle,l,r=axis(d)
def drift(p):return abs(l.distance(p)-r.distance(p))/2
before=[drift(poly(i).centroid) for i in range(262,283)]
after=[drift(s.centroid) for s in marks(d)]
out['north_cycle']={'id':key(28),'method':'Half absolute difference of shortest distances to the two reference outlines at stripe centroids. The actual new centres are derived from transverse intersections.','pitch_m':round(middle.length/21,4),'bars':21,'old_max_asymmetry_m':round(max(before),5),'new_max_asymmetry_m':round(max(after),5),'angles':[]}
for side,curve in [('left',l),('right',r)]:
 pts=list(curve.coords)
 for a,b,c in zip(pts,pts[1:],pts[2:]):
    v1=math.atan2(b[1]-a[1],b[0]-a[0]);v2=math.atan2(c[1]-b[1],c[0]-b[0])
    angle=abs(math.degrees(math.remainder(v1-v2,math.tau)))
    if angle>=20:out['north_cycle']['angles'].append(dict(side=side,xy=b,deflection_deg=round(angle,2)))
out['residuals']=[]
for i,x in enumerate(g):
 if m['objects'].get(key(i),{}).get('kind')!='walk' or len(x)!=1:continue
 path=x[0].get('d','')
 if path.count('M')!=1 or not path.endswith('Z'):continue
 sh=poly(i)
 if not sh.is_valid or sh.area<.03:
    out['residuals'].append(dict(id=key(i),area_m2=round(sh.area,6),diagnostic=explain_validity(sh),bbox=sh.bounds))
out['notes']='Do not use residuals as width samples or interpret them as missing links. Abrupt turns are recorded without automatic corner cutting.'
Path('.map-work/walks.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(out['walk_sections']);print(str(out['north_cycle'])[:390]);print(str(out['residuals'])[:550])
