"""Portable G geometry helpers. Requires Shapely; reads immutable F payload bytes."""
import argparse,hashlib,heapq,importlib.util,json,math,sys
from pathlib import Path
sys.dont_write_bytecode=True
from shapely.geometry import shape,Point,LineString,Polygon,box,mapping,GeometryCollection
from shapely.ops import unary_union,nearest_points
from shapely.prepared import prep
MAP_SHA='c09b89fc0936883cd48c62d8c4406e6578318a7657a00b633edab66769f4dcd0'
GEO_SHA='7fc0960326ad7f56de23477d975af0f4bd1409ffc2473ff9a5edf7b0cde80944'
NETWORK_SHA='b55f16873d89aad152f5ab993229ee85307a282dc93d6cbaa9472d357401c47f'
def parse_arguments():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--f-package',type=Path,required=True,help='Published F-network-model-2026-12-09 package')
 p.add_argument('--output',type=Path,required=True,help='Writable diagnostic output directory outside frozen F package')
 p.add_argument('--svg',type=Path,help='Optional baseline SVG; if provided its exact baseline SHA must match')
 return p.parse_args()
def load_inputs(args):
 global G,M,L,Q
 f=args.f_package.resolve();out=args.output.resolve()
 assert not out.is_relative_to(f),'Output must be outside frozen F evidence'
 spec=importlib.util.spec_from_file_location('f_reproduce',f/'reproduce.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 payload=mod.Payload() # verifies archive, every member, every preserved file byte SHA and size
 gr=payload.role('svg-geometry');mr=payload.role('network-model');sr=payload.role('immutable-source-snapshot')
 assert gr['sha256']==GEO_SHA,'Wrong SVG geometry binding'
 assert mr['sha256']==NETWORK_SHA,'Wrong network binding'
 assert sr['sha256']==MAP_SHA,'Wrong preserved SVG snapshot'
 G=payload.read(gr);M=payload.read(mr)
 assert G['map_hash']==MAP_SHA and M['map_hash']==MAP_SHA
 assert M['svg_geometry_sha256']==GEO_SHA
 if args.svg is not None:assert hashlib.sha256(args.svg.read_bytes()).hexdigest()==MAP_SHA,'Current SVG differs from baseline; do not relabel old proofs for new geometry'
 L={v['id']:v for v in G['leaves']};Q={k:shape(v['fill_geometry']) for k,v in L.items()}
 bindings={'map_sha256':MAP_SHA,'svg_geometry_sha256':GEO_SHA,'network_model_sha256':NETWORK_SHA,'F_payload_archive_sha256':payload.index['archive_sha256'],'all_archive_bytes_verified':True,'optional_current_svg_verified':args.svg is not None,'source':'Published immutable F payload; no local absolute dependency'}
 out.mkdir(parents=True,exist_ok=True)
 return G,M,L,Q,bindings,out
def owned(owner):return [v for v in G['leaves'] if v['owner']==owner]
def geom(owner,n=0):return Q[f'{owner}/leaf/{n}']
def flatpolys(q):
 if q.geom_type=='Polygon':return [q]
 if hasattr(q,'geoms'):return [p for v in q.geoms for p in flatpolys(v)]
 return []

def route(domain,start,end,radius=.3,step=.15):
 safe=domain.buffer(-radius,quad_segs=12); pg=prep(safe)
 x0,y0,x1,y1=safe.bounds
 def pos(k):return (x0+k[0]*step,y0+k[1]*step)
 def cell(p):return (round((p[0]-x0)/step),round((p[1]-y0)/step))
 def valid(k):return pg.covers(Point(pos(k)))
 def near_cell(p):
  a=cell(p);cs=[(a[0]+i,a[1]+j) for i in range(-4,5) for j in range(-4,5)]
  cs.sort(key=lambda c:math.dist(pos(c),p))
  return next((c for c in cs if valid(c) and pg.covers(LineString([p,pos(c)]))),None)
 s=near_cell(start);t=near_cell(end)
 if s is None or t is None:return {'pass':False,'reason':'endpoint unavailable','start_free':safe.covers(Point(start)),'end_free':safe.covers(Point(end))}
 ownerS=next((i for i,p in enumerate(flatpolys(safe)) if p.covers(Point(start))),None);ownerT=next((i for i,p in enumerate(flatpolys(safe)) if p.covers(Point(end))),None)
 if ownerS!=ownerT:return {'pass':False,'reason':'different eroded components','start_component':ownerS,'end_component':ownerT}
 h=lambda k:math.dist(k,t)*step
 todo=[(h(s),0,s)];dist={s:0};parent={};done=set();cache={}
 while todo:
  f,d,a=heapq.heappop(todo)
  if a in done:continue
  done.add(a)
  if a==t:break
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
   b=(a[0]+dx,a[1]+dy)
   if b not in cache:cache[b]=valid(b)
   if not cache[b] or b in done:continue
   nd=d+step*math.hypot(dx,dy)
   if nd<dist.get(b,float('inf')) and pg.covers(LineString([pos(a),pos(b)])):
    dist[b]=nd;parent[b]=a;heapq.heappush(todo,(nd+h(b),nd,b))
 if t not in done:return {'pass':False,'reason':'no grid route','visited':len(done)}
 path=[t]
 while path[-1]!=s:path.append(parent[path[-1]])
 pts=[tuple(start)]+[pos(k) for k in reversed(path)]+[tuple(end)]
 # Exact shortcut test: every retained segment is contained in the eroded domain.
 simple=[pts[0]];i=0
 while i<len(pts)-1:
  j=len(pts)-1
  while j>i+1 and not pg.covers(LineString([pts[i],pts[j]])):j-=1
  simple.append(pts[j]);i=j
 line=LineString(simple);sweep=line.buffer(radius,quad_segs=16)
 return {'pass':domain.buffer(1e-8).covers(sweep),'radius_m':radius,'width_m':2*radius,'length_m':line.length,'minimum_boundary_clearance_m':line.distance(domain.boundary),'out_of_domain_area_m2':sweep.difference(domain).area,'points':simple,'visited':len(done),'component_area_m2':flatpolys(safe)[ownerS].area}

