"""Read-only geometry extraction from discovered actual SVG objects for F.
Leaves retain source IDs/order/style; no registry, ledger or SVG is changed.
"""
import sys,json,hashlib,math,re,xml.etree.ElementTree as ET
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1]
sys.path[:0]=[str(HERE/'runtime'),str(REPO)]
from shapely.geometry import Polygon,MultiPolygon,LineString,Point,box,mapping,GeometryCollection
from shapely.ops import unary_union,polygonize
from shapely import make_valid
from svgpathtools import parse_path,Line,CubicBezier,QuadraticBezier,Arc
from map_engine.geometry import compose,parse_transform,transform_point,IDENTITY,element_style
SRC=REPO/'planas/map.svg';data=SRC.read_bytes();sha=hashlib.sha256(data).hexdigest()
assert sha=='c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0',sha
DISC=json.loads((HERE/'network-object-discovery.json').read_text());META={r['id']:r for r in DISC['objects']}
root=ET.fromstring(data);TOL=.0005;issues=[]

def flatseg(seg,tolerance=TOL):
 if isinstance(seg,Line):return [seg.start,seg.end]
 def rec(t0,t1,depth=0):
  a,b=seg.point(t0),seg.point(t1);ch=LineString([(a.real,a.imag),(b.real,b.imag)])
  if isinstance(seg,(CubicBezier,QuadraticBezier)):
   # Every point lies in the cropped Bezier control hull; distance to the
   # closed chord segment is convex, hence bounded by its control vertices.
   points=seg.cropped(t0,t1).bpoints()
   err=max(ch.distance(Point(q.real,q.imag)) for q in points)
  elif isinstance(seg,Arc):
   # Ellipse second-derivative norm <=max(rx,ry); interpolation remainder.
   da=math.radians(seg.delta)*(t1-t0)
   err=max(abs(seg.radius.real),abs(seg.radius.imag))*da*da/8
  else:raise ValueError('Unproved curve type '+type(seg).__name__)
  if err<=tolerance:return [a,b]
  if depth>=30:raise ValueError('Cannot prove curve chord bound')
  m=(t0+t1)/2;return rec(t0,m,depth+1)[:-1]+rec(m,t1,depth+1)
 return rec(0.,1.)

def rawpaths(e,tolerance=TOL):
 tag=e.tag.split('}')[-1]
 if tag=='path':
  path=parse_path(e.get('d',''));out=[]
  for sub in path.continuous_subpaths():
   pts=[]
   for seg in sub:
    q=flatseg(seg,tolerance);pts+=q if not pts else q[1:]
   if len(pts)>1:out.append(([(p.real,p.imag) for p in pts],sub.isclosed()))
  return out
 if tag in {'polygon','polyline'}:
  vals=list(map(float,re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',e.get('points',''))));return [(list(zip(vals[::2],vals[1::2])),tag=='polygon')]
 if tag=='line':return [([(float(e.get('x1',0)),float(e.get('y1',0))),(float(e.get('x2',0)),float(e.get('y2',0)))],False)]
 if tag=='rect':
  x,y,w,h=[float(e.get(k,0)) for k in ['x','y','width','height']]
  # Physical rounded rectangle retained as conservative outer rectangle for now.
  return [([(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)],True)]
 if tag in {'circle','ellipse'}:
  x,y=[float(e.get(k,0)) for k in ['cx','cy']];rx=float(e.get('r',e.get('rx',0)));ry=float(e.get('r',e.get('ry',0)))
  n=max(32,math.ceil(math.pi/math.acos(max(-1,min(1,1-tolerance/max(rx,ry,.001))))))
  return [([(x+rx*math.cos(2*math.pi*i/n),y+ry*math.sin(2*math.pi*i/n)) for i in range(n+1)],True)]
 return []

def area_geom(paths,rule):
 rings=[]
 for pts,_ in paths:
  if len(set(pts))>=3:
   p=make_valid(Polygon(pts))
   if not p.is_empty and p.area>1e-12:rings.append((p,pts))
 if not rings:return GeometryCollection()
 if len(rings)==1:return rings[0][0]
 if rule=='evenodd':
  g=GeometryCollection()
  for p,_ in rings:g=g.symmetric_difference(p)
  return g
 # Nonzero fill rule: planar faces selected by signed winding of all subpaths.
 lines=unary_union([LineString(pts+[pts[0]] if pts[-1]!=pts[0] else pts) for _,pts in rings]);chosen=[]
 for f in polygonize(lines):
  q=f.representative_point();w=0
  for _,pts in rings:
   for a,b in zip(pts,pts[1:]+pts[:1]):
    z=(b[0]-a[0])*(q.y-a[1])-(q.x-a[0])*(b[1]-a[1])
    if a[1]<=q.y<b[1] and z>0:w+=1
    elif b[1]<=q.y<a[1] and z<0:w-=1
  if w:chosen.append(f)
 return unary_union(chosen)

IDS={e.get('id'):e for e in root.iter() if e.get('id')}
clip_cache={}
def clip_geometry(ident):
 if ident in clip_cache:return clip_cache[ident]
 node=IDS[ident]
 if node.get('clipPathUnits','userSpaceOnUse')!='userSpaceOnUse':raise ValueError('objectBoundingBox clip requires explicit treatment: '+ident)
 def recurse(e,matrix=IDENTITY):
  matrix=compose(matrix,parse_transform(e.get('transform')))
  if e.tag.split('}')[-1]=='use':
   ref=e.get('href',e.get('{http://www.w3.org/1999/xlink}href',''))
   return recurse(IDS[ref.lstrip('#')],matrix)
  ps=[([transform_point(matrix,p) for p in pts],closed) for pts,closed in rawpaths(e)]
  gs=[area_geom(ps,e.get('clip-rule',e.get('fill-rule','nonzero')))] if ps else []
  gs.extend(recurse(c,matrix) for c in e)
  return unary_union(gs)
 g=recurse(node);clip_cache[ident]=g;return g

leaves=[];owner_counts={}
def walk(e,matrix=IDENTITY,style=None,owner=None,clips=()):
 tag=e.tag.split('}')[-1]
 if tag in {'defs','metadata','title','desc'}:return
 matrix=compose(matrix,parse_transform(e.get('transform')));style=element_style(e,style)
 # Frobenius norm is a safe upper bound on the transform spectral norm.
 scale=math.sqrt(sum(matrix[j]*matrix[j] for j in [0,1,2,3]))
 tolerance=TOL/max(scale,1e-12)
 if style.get('display')=='none' or style.get('opacity') in ['0','0.0']:return
 oid=e.get('data-object-id')
 if oid:owner=oid
 elif e.get('id') and 'svg:'+e.get('id') in META:owner='svg:'+e.get('id')
 cp=e.get('clip-path')
 if cp:
  if matrix!=IDENTITY:raise ValueError('Clip declared under nonidentity frame requires explicit treatment')
  clips=clips+(cp,)
 if tag in {'path','polygon','polyline','rect','circle','ellipse','line'} and owner in META:
  k=owner_counts.get(owner,0);owner_counts[owner]=k+1
  try:paths=[([transform_point(matrix,p) for p in pts],closed) for pts,closed in rawpaths(e,tolerance)]
  except Exception as ex:issues.append({'id':owner,'leaf':k,'error':str(ex)});paths=[]
  fill=style.get('fill','black');stroke=style.get('stroke','none');geom=area_geom(paths,style.get('fill-rule','nonzero')) if fill!='none' and float(style.get('fill-opacity','1'))!=0 else GeometryCollection()
  line=unary_union([LineString(pts+([pts[0]] if closed and pts[-1]!=pts[0] else [])) for pts,closed in paths if len(pts)>1])
  for ref in clips:
   cl=clip_geometry(ref[5:-1]);geom=geom.intersection(cl);line=line.intersection(cl)
  # Geometry is in exact current user units; curves have explicitly bounded flattening.
  rec={'id':f'{owner}/leaf/{k}','owner':owner,'kind':META[owner]['kind'],'name':META[owner]['name'],'source_status':META[owner]['source_status'],'tag':tag,'order':len(leaves),'part':e.get('data-part'),'bay_index':e.get('data-bay-index'),'svg_id':e.get('id'),'fill':fill,'stroke':stroke,'stroke_width':style.get('stroke-width','0'),'vector_effect':style.get('vector-effect'),'clip_paths':clips,'fill_geometry':mapping(geom),'line_geometry':mapping(line),'raw_attributes':dict(e.attrib),'source_element_sha256':hashlib.sha256(ET.tostring(e)).hexdigest()}
  leaves.append(rec)
 for child in e:walk(child,matrix,style,owner,clips)
walk(root)
report={'schema_version':1,'map_hash':sha,'source':'planas/map.svg','coordinate_units':'m','curve_flattening_tolerance_m':TOL,'curve_error_proof':'Bezier cropped control-hull distance; ellipse second derivative chord bound maxradius*dangle^2/8; tolerance divided by transform Frobenius norm.','rect_rounding_policy':'outer-rectangle for conservative obstacles; review flagged if rounded drivable rectangle encountered','discovered_objects':len(META),'leaves':leaves,'clip_geometries':{k:mapping(v) for k,v in clip_cache.items()},'issues':issues}
(HERE/'svg-geometry.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':'))+'\n')
print(json.dumps({'map_hash':sha,'leaves':len(leaves),'issues':issues,'clip_paths':sorted(set(c for l in leaves for c in l['clip_paths']))},ensure_ascii=False))
