"""Measure existing parking rows in site metres. No design-compliance claims."""
from pathlib import Path
import math,re,json,hashlib,sys,statistics
from xml.etree import ElementTree as E
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
from itertools import pairwise
from collections import defaultdict
base=Path('planas/map.svg')
work=Path('.map-work')
def groups(data):return {n.get('data-object-id'):n for n in E.fromstring(data).iter() if n.get('data-object-id')}
def pts(n):
 d=n.get('d')
 if not d or re.search('[a-zA-Z]',re.sub('[MLZ]','',d)):raise ValueError(str(d)[:90])
 a=list(map(float,re.findall(r'-?(?:\d+(?:\.\d*)?|\.\d+)',d)))
 return list(zip(a[::2],a[1::2]))
def dims(q):
 b=list(q.minimum_rotated_rectangle.exterior.coords)
 return sorted(math.dist(a,b) for a,b in pairwise(b))[::2]
def mark(n):
 ps=pts(n)
 if len(ps)==2: a,b=ps; w=float(n.get('stroke-width').replace('px','')); length=math.dist(a,b)
 else:
  q=Polygon(ps); w,length=dims(q)
  a,b=max(pairwise(list(q.minimum_rotated_rectangle.exterior.coords)),key=lambda ab:math.dist(*ab))
 p=LineString(ps).centroid if len(ps)==2 else q.centroid
 return (p.x,p.y),math.atan2(b[1]-a[1],b[0]-a[0]),w,length
def rng(v):
 return [round(f(v),5) for f in [min,statistics.median,max]] if v else []
def get_rows(gs):
 rows=[]
 for sid,prefix in [('row33-0','paint-row33-0-'),('row33-1',None),('row33-2','paint-row33-2-'),('row33-3','paint-row33-3-'),('row33-4','paint-row33-4-'),('inner-court-west-bays','paint-row47-inner-court-west-line-'),('3e3ac520-4d4b-4d2c-98c7-f7be6dba8295','paint-service-row-'),('east-paver-west','paint-east-paver-west-'),('east-paver-east','paint-east-paver-east-'),('court-redesign-row-west',None),('court-redesign-row-east',None),('proposal-d-west-parking-surface',None),('proposal-d-north-parking-surface',None)]:
  surface=Polygon(pts(gs[sid][0]))
  lines=[]
  if prefix: lines=[(k,g[0])for k,g in gs.items() if k.startswith(prefix)]
  if sid.startswith('court-redesign-'):lines=[(sid+'#'+n.get('data-boundary'),n) for n in gs[sid] if n.get('data-part')=='separator']
  if sid.startswith('proposal-d-'):
   for k,g in gs.items():
    if k==sid.replace('surface','completion-marks'):lines.extend((k+'#'+str(i),n) for i,n in enumerate(g))
    if re.fullmatch(r'paint-[a-f0-9-]{36}',k) and len(g) and g[0].get('fill')=='#faf4df' and g[0].get('d','').count('L')==3:
     pol=Polygon(pts(g[0]))
     if surface.buffer(.01).covers(pol.centroid) and 4.8<dims(pol)[1]<5:lines.append((k,g[0]))
  values=[mark(n) for _,n in lines]
  item={'id':sid,'surface_bounds_short_long_m':[round(v,5) for v in dims(surface)],'separator_ids':[k for k,n in lines],'separator_count':len(values),'surface_sha256':hashlib.sha256(gs[sid][0].get('d').encode()).hexdigest()}
  if values:
   t=math.atan2(sum(math.sin(2*v[1]) for v in values),sum(math.cos(2*v[1])for v in values))/2
   x,y=math.cos(t),math.sin(t)
   stations=sorted(-p[0]*y+p[1]*x for p,ang,w,l in values)
   steps=[b-a for a,b in pairwise(stations)]
   depths=[]
   for p,ang,w,l in values:
    line=LineString([(p[0]-x*18,p[1]-y*18),(p[0]+x*18,p[1]+y*18)])
    depths.append(line.intersection(surface).length)
   item.update(separator_pitch_m=rng(steps),interior_pitch_m=rng(steps[1:-1]),surface_depth_at_marks_m=rng(depths),paint_length_m=rng([v[3] for v in values]),paint_width_m=rng([v[2] for v in values]),max_angle_delta_deg=round(max(abs(math.degrees(math.asin(math.sin(v[1]-t))))for v in values),4))
  rows.append(item)
 return rows
def audit(p):
 data=p.read_bytes();gs=groups(data)
 return dict(svg_sha256=hashlib.sha256(data).hexdigest(),rows=get_rows(gs),special_reservation_a_m=[round(x,4)for x in dims(Polygon(pts(gs['court-concept13-accessible-a'][0])))])
def main():
 candidate=Path(sys.argv[1]) if len(sys.argv)>1 else max(work.glob('drafts/*/candidate.svg'),key=lambda p:p.stat().st_mtime)
 a,b=audit(base),audit(candidate)
 report={'method':'SVG metres. Triples denote minimum, median, maximum. Pitch projects centroids onto normal to doubled-angle mean separator orientation. Depth is a surface cross-section through each painted mark, never the paint length. Short/long dimensions are enclosing oriented rectangles, not usable clearances. Terminal edge offsets and special reservations may differ intentionally. No legal, surveyed or swept-path certification.','references':['map_engine/DESIGN-DNA.md sections A/B/C/D','map_engine/reviews/KL-Z002-stage-b-north-end-2026-12-08.md'],'before':a,'candidate':b,'changed_rows':[x['id'] for x,y in zip(a['rows'],b['rows']) if x!=y]}
 (work/'parking-audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
 print('changed',report['changed_rows'],b['svg_sha256'])
 for row in b['rows']:print(row['id'],row['separator_count'],row.get('separator_pitch_m'),row.get('surface_depth_at_marks_m'),row.get('max_angle_delta_deg'))
if __name__=='__main__':main()
