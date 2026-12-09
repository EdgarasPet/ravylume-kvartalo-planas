"""Finite F transport geometry model, reproducible from actual SVG leaves."""
import sys,json,hashlib,math,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'runtime'))
from shapely.geometry import shape,mapping,GeometryCollection,Polygon,box
from shapely.ops import unary_union
from shapely import make_valid
RAW=json.loads((HERE/'svg-geometry.json').read_text());leaves=RAW['leaves'];district=shape(RAW['clip_geometries']['district'])
DRIVEFILLS={'url(#court-weave)','url(#court-bond)','url(#site-finish-pavement-_234c5c64)','url(#site-finish-pavement-_2362717a)'}
ROW_OWNERS={'row33-0','row33-1','row33-2','row33-3','row33-4','inner-court-west-bays','east-paver-west','east-paver-east','proposal-d-west-parking-surface','proposal-d-north-parking-surface','3e3ac520-4d4b-4d2c-98c7-f7be6dba8295'}
FLOOR_KINDS={'road','parking','drive','walk','cycle','lawn','garden','paved-surface','pavement','pavement-seam','walkway','building','roof','wall','ramp','stairs'}
NONDRIVE_KINDS={'walk','cycle','lawn','garden','paved-surface','pavement','pavement-seam','walkway','building','roof','wall','ramp','stairs'}
PHYSICAL_SERVICE={'service-yard-container-1','service-yard-stairs','service-yard-side-landing','service-yard-landing-guard','service-yard-left-landing-guard','service-yard-rail-0','service-yard-rail-1'}
road=GeometryCollection();base=GeometryCollection();surfaces=[];obstacles=[];curbs=[];bays=[];classifications=[];masks=[]

def area_only(g):
 if g.geom_type in ['Polygon','MultiPolygon']:return g
 if hasattr(g,'geoms'):return unary_union([area_only(x) for x in g.geoms])
 return GeometryCollection()

def record(l,g,category,detail):return {'id':l['id'],'owner':l['owner'],'part':l['part'],'category':category,'detail':detail,'source_status':l['source_status'],'geometry':mapping(g),'area_m2':g.area,'source_element_sha256':l['source_element_sha256']}
for l in leaves:
 g=area_only(shape(l['fill_geometry']));kind=l['kind'];fill=l['fill'];part=l['part'] or '';owner=l['owner'];cat='annotation-or-no-filled-area'
 if not g.is_empty:
  car=(kind in {'road','drive','parking'} and (fill in DRIVEFILLS or kind in {'road','drive'})) or owner=='service-yard-apron'
  if part in {'accessible-full-reservation','accessible-rear-access','accessible-side-access'}:car=False
  nondrive=(kind in NONDRIVE_KINDS or 'turf' in fill or 'lawn' in fill or fill=='url(#walkway-bond)') and not car
  # Decorative parking marks are not road extent. Actual bay surfaces remain in base until occupied overlay.
  if kind=='parking' and fill not in DRIVEFILLS:car=False
  if car:
   road=road.union(g);base=base.union(g);surfaces.append(record(l,g,'vehicle-surface','Current declared road/drive/parking source or proposal surface.'));cat='vehicle-surface'
  elif nondrive:
   road=road.difference(g);cat='non-driving-surface';obstacles.append(record(l,g,'non-driving-surface','Current visible pedestrian/grass/building/architectural surface.'))
  if car or nondrive:masks.append((l['order'],g,l))
  if owner in ROW_OWNERS and (fill=='url(#court-bond)'):
   bays.append(record(l,g,'occupied-parking-row','Entire row surface is occupied for through-routing.'))
  elif part=='bay-surface':
   b=record(l,g,'occupied-bay','Entire exact current bay rectangle occupied except selected target.');b['bay_index']=l['bay_index'];bays.append(b)
  elif owner=='court-concept13-accessible-a' and part=='accessible-full-reservation':
   b=record(l,g,'occupied-accessible-reservation','Entire parking+access reservation forbidden for other cars.');bays.append(b)
  if kind in {'building','roof','wall','ramp','stairs','container'} or owner in PHYSICAL_SERVICE:
   obstacles.append(record(l,g,'physical-structure','Preserved actual drawn structure; unverified service container remains conservative obstacle.'))
  if owner=='court61-service-strip' and l['tag']=='polygon' and fill!='url(#walkway-bond)':
   obstacles.append(record(l,g,'container-detail','Part of source-backed underground-container station, never assumed wheeled bin.'))
 # Metric curbs use drawn full physical outline. NSS centre-lines are zero-width barriers, not metres inferred from screen paint.
 iscurb=kind in {'kerb','wall','ramp','stairs','landing-outline'} or ('curb' in part and 'retired' not in part) or owner=='c82651a6-37b9-4ed4-bbd7-f55e08f98948'
 if iscurb:
  c=g
  if l['stroke']!='none':
   line=shape(l['line_geometry']);w=float(re.sub('px$','',l['stroke_width']))
   if l['vector_effect']=='non-scaling-stroke':
    p=line.buffer(.0005,cap_style='round',join_style='round');detail='NSS metric width unknown; source centre-line retained as no-crossing barrier, numerical0.0005m enclosure only.'
   else:
    caps={'round':'round','square':'square','butt':'flat'};joins={'round':'round','bevel':'bevel','miter':'mitre'}
    p=line.buffer(w/2,cap_style=caps.get(l['raw_attributes'].get('stroke-linecap','butt'),'flat'),join_style=joins.get(l['raw_attributes'].get('stroke-linejoin','miter'),'mitre'))
    detail='Current literal non-NSS stroke envelope in SVG user units.'
   c=c.union(p)
  else:detail='Actual current filled kerb polygon.'
  if not c.is_empty:curbs.append((l,c,detail))
 classifications.append({'id':l['id'],'class':cat})

# Three explicitly documented drawn vehicle crossings: road-backed footprints only.
a=math.radians(4.3);co,si=math.cos(a),math.sin(a)
def aw(u,v):return [62.759+u*co-v*si,271.847+u*si+v*co]
crossing_specs=[('north-main-vehicle-crossing',box(16,177,34,197),'Declared northern street-to-parking crossing; physical curbs remain obstacles.'),('south-main-vehicle-crossing',box(-34,229,-5,250),'Declared southern street-to-local-road crossing; physical curbs remain obstacles.'),('A-entry-pedestrian-crossing',Polygon([aw(0,.05),aw(19.1,.05),aw(19.1,5.05),aw(0,5.05)]),'Existing A concept header; only actual vehicle-base overlap through the continuous pedestrian crossing; assumed empty for vehicle witness.')]
crossings=[]
for ident,win,note in crossing_specs:
 g=base.intersection(win);road=road.union(g);crossings.append({'id':ident,'scope_window':mapping(win),'actual_road_backed_geometry':mapping(g),'reason':note})

# The physically open north crossing is a separate cycle surface, deliberately
# absent from both flanking vehicle fills. Source-verified crossing alone is added.
north_owner='4e877112-1378-410e-8bc4-0b7aeb477a77'
north_leaves=[l for l in leaves if l['owner']==north_owner]
assert len(north_leaves)==1
north_cross=shape(north_leaves[0]['fill_geometry'])
assert abs(north_cross.area-16.7761955)<1e-8
road=road.union(north_cross)
crossings.append({'id':'north-exact-shared-cycle-crossing','source_object_ids':[north_owner],'actual_road_backed_geometry':mapping(north_cross),'reason':'Exact isolated current cycle crossing quad between real curb ends; root actual3D and registered ortho confirm open vehicle crossing. Cycle/pedestrian priority and vertical levels not certified. No lawn, building or occupied bay area added.','area_m2':north_cross.area})

# Do not infer traversability from a painted architectural/proposal overlap.
physical=unary_union([shape(r['geometry']) for r in obstacles if r['category'] in {'physical-structure','container-detail'}])
road=road.difference(physical)

# New surfaces can intentionally cover old local curb fragments; retain every remaining centreline/metric envelope and source ID.
visible_curbs=[]
for l,g,note in curbs:
 if l['owner']=='88505005-c9f4-41b7-b78e-a8957768da12':
  # The entire scoped mouth is open asphalt in2024 ortho and official472846.
  # Nearby interpreted2436 is context only, NOT asserted as this full line's code.
  continue
 def intentional_overlay(q):
  # Audited A13 local replacement and B head/crossing are explicit proposals.
  return (q['owner'].startswith('court-') or q['owner'] in {'f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0','east-paver-drive'}) and q['source_status']=='proposal'
 later=unary_union([m for order,m,q in masks if order>l['order'] and intentional_overlay(q) and m.intersects(g)])
 v=g.difference(later).intersection(district)
 if not v.is_empty:visible_curbs.append(record(l,v,'visible-physical-curb',note))
curbunion=unary_union([shape(r['geometry']) for r in visible_curbs])
road=area_only(road.difference(curbunion).intersection(district))
occupied=unary_union([shape(b['geometry']) for b in bays]);free=area_only(road.difference(occupied))
(HERE/'network-model.json').write_text(json.dumps({'schema_version':1,'map_hash':RAW['map_hash'],'svg_geometry_sha256':hashlib.sha256((HERE/'svg-geometry.json').read_bytes()).hexdigest(),'units':'m','curve_flattening_tolerance_m':RAW['curve_flattening_tolerance_m'],'source_extent':mapping(district),'source_extent_is_not_a_physical_wall':True,'vehicle_surfaces':surfaces,'non_driving_and_structural_obstacles':obstacles,'physical_curbs':visible_curbs,'occupied_parking':bays,'explicit_vehicle_crossings':crossings,'drivable_without_parked_vehicles':mapping(road),'all_parking_occupied_free_space':mapping(free),'classifications':classifications,'nonphysical_boundary_exceptions':[{'owner':'88505005-c9f4-41b7-b78e-a8957768da12','reason':'2024 west-mouth ortho shows continuous open asphalt and dashed paint; official472846 vehicle surface; no transverse physical curb confirmed. Neighbouring2436 is context, not a full-line attribution.'}],'curb_retirement_policy':'No generic paint-order erasure. Only explicit accepted A13/B-head proposal surface replacement masks apply; all other source curb envelopes retained conservatively.','limitations':['Source semantics reviewed in map_engine/reviews/F-source-2026-12-09; historical/current/proposal limitations retained.','No beige courtyard is automatically vehicle surface.','NSS line physical thickness is unknown; retained centreline barrier is not measured curb width.','Road-source extent clipping is a model boundary, not a road dead-end.','Visible ground classification follows current paint order; specific crossing scopes are explicit.']},ensure_ascii=False,separators=(',',':'))+'\n')
components=sorted(list(free.geoms) if hasattr(free,'geoms') else [free],key=lambda g:-g.area)
summary={'map_hash':RAW['map_hash'],'drivable_area_m2':road.area,'occupied_parking_area_m2':occupied.area,'free_area_m2':free.area,'source_surface_count':len(surfaces),'occupied_groups':len(bays),'visible_curb_leaves':len(visible_curbs),'components':[{'area_m2':g.area,'bbox':list(g.bounds)} for g in components if g.area>.05]}
(HERE/'network-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
