from g_geometry import *
G,M,L,Q,BINDINGS,OUT=load_inputs(parse_arguments())
ids={f'{o}/leaf/{n}' for o,n in [
 ('be351347-ce0f-419a-9a55-614a2d6ddb37',0),('dc3c85e0-f973-4783-b145-e10d2d42c757',0),('b6da09d3-911d-42a4-a7bc-9226d20337d6',0),('0ea6d938-7237-47b3-8bc0-5c4300b9941d',0),('facade-paving-south-walk-0',0),('walk-south-outside-0',0),('annex-pave0',0),('maxima-return-ramp-deck',0),('maxima-covered-entry-apron',0),('stage-b-north-pedestrian-link',0),('stage-b-north-pedestrian-link',1),('6a4abe4e-b8ba-4716-9d44-2ae171ce4478',0),('b69837a7-800d-4176-8fe7-b3cce586df38',0)]}
d=GeometryCollection();overlays=[]
for v in G['leaves']:
 q=Q[v['id']]
 if v['id'] in ids:d=d.union(q)
 elif q.area>0 and any(t in v['fill'] for t in ['turf','lawn']) and q.intersects(d):overlays.append(v['id']);d=d.difference(q)
occupied=unary_union([shape(v['geometry']) for v in M['occupied_parking']])
canopies=['7c9519b5-bd0d-41f8-80ef-e5966073748b','maxima-south-attached-canopy']
structures=unary_union([Q[v['id']] for v in G['leaves'] if v['kind']=='building' and v['owner'] not in canopies])
# In F a floor was caught by the token 'curb' in its part name. G must treat the actual walkway fill as floor.
curb_entries=[v for v in M['physical_curbs'] if v['id'] not in ids and L.get(v['id'],{}).get('kind')!='stairs']
curb_shapes=[]
for v in curb_entries:
 q=shape(v['geometry'])
 if v['owner']=='161d38cf-bd60-4e94-ace0-9d7a17491f85':q=q.difference(geom('stage-b-north-pedestrian-link',0).union(geom('stage-b-north-pedestrian-link',1)))
 curb_shapes.append(q)
curbs=unary_union(curb_shapes)
d=d.difference(occupied).difference(structures).difference(curbs)
raw=d;d=d.buffer(1e-6,quad_segs=12).buffer(-1e-6,quad_segs=12)
regions={
 'b_north_head':(104.7,195.0,106.0,196.5),
 'b_facade_north':(91.5,194.0,94.0,196.0),
 'b_facade_mid':(91.0,210.0,94.5,212.0),
 'b_east_stair_approach':(93.7,222.0,96.0,225.0),
 'b_south_end':(88.5,253.0,93.0,255.5),
 'c_west_door_approach':(21.3,239.0,22.9,241.0),
 'c_west_north_walk':(24.2,210.0,25.8,212.0),
 'c_north_entry_approach':(25.0,200.5,28.5,203.0),
 'c_south_ramp':(16.0,245.0,19.5,246.5),
 'c_south_outer_walk':(15.0,248.0,19.0,250.0),
 'c_south_east_walk':(58.0,251.0,60.0,254.5),
 'annex_east_approach':(88.1,229.0,91.0,232.0),
 'annex_west_approach':(68.9,241.0,70.1,245.0),
 'c_north_door19_approach':(88.0,195.0,89.5,196.3),
 'c_north_door21_approach':(91.2,195.2,92.4,196.5),
}
points={}
for k,b in regions.items():
 q=d.buffer(-.3,quad_segs=12).intersection(box(*b));points[k]=list(q.representative_point().coords)[0] if not q.is_empty else None
checks=[('b_north_link','b_north_head','b_facade_north'),('b_head_to_facade_mid','b_north_head','b_facade_mid'),('b_facade_mid_to_stairs','b_facade_mid','b_east_stair_approach'),('b_stairs_to_south_end','b_east_stair_approach','b_south_end'),('c_west_covered_entry_to_ramp','c_west_door_approach','c_south_ramp'),('c_west_covered_entry_to_north_walk','c_west_door_approach','c_west_north_walk'),('c_west_north_walk_to_north_entry_approach','c_west_north_walk','c_north_entry_approach'),('c_south_ramp_to_outer_walk','c_south_ramp','c_south_outer_walk'),('c_south_outer_to_east','c_south_outer_walk','c_south_east_walk'),('annex_east_to_b_south','annex_east_approach','b_south_end'),('annex_west_to_east_by_existing_south_walk','annex_west_approach','annex_east_approach'),('c_door19_to_b_head','c_north_door19_approach','b_north_head'),('c_door21_to_b_head','c_north_door21_approach','b_north_head')]
res={}
for key,a,b in checks:
 if points[a] is None or points[b] is None:res[key]={'pass':False,'reason':'no0.6m endpoint witness in bounded approach region','missing':[k for k in [a,b] if points[k] is None]};continue
 v=route(d,points[a],points[b],radius=.3);v['from_region']=a;v['to_region']=b
 if v['pass']:
  sweep=LineString(v['points']).buffer(.3,quad_segs=16);v['raw_outside_area_m2']=sweep.difference(raw).area;v['within_raw_1micrometre_envelope']=raw.buffer(1e-6).covers(sweep)
 res[key]=v
out={'input_bindings':BINDINGS,'schema_version':1,'map_hash':G['map_hash'],'selected_floor_leaves':sorted(ids),'later_lawn_overlays':overlays,'excluded_from_physical_curbs_as_ground_floors':[v['id'] for v in M['physical_curbs'] if v['id'] in ids],'canopies_are_overhead_exceptions':canopies,'covered_imported_curb_policy':'161d38cf-bd60-4e94-ace0-9d7a17491f85 retained as source, covered part only removed from current physical curb domain per KL-Z002-stage-b-north-end-2026-12-08.md','normalization_m':1e-6,'floor_area_m2':d.area,'endpoint_regions':regions,'endpoint_points':points,'routes':res,'limitations':['Occupied parking rows remain obstacles. Route width0.6m is an illustrative geometric proof, not a normative width.','Known or depicted stairs can support pedestrian topology but do not establish step-free accessibility.','Exact door use/opening and annex entries still require source confirmation; endpoints are exterior approach regions.','Overhead canopies at known exterior entrance aprons are not ground obstacles; every other building fill retained conservatively.']}
(OUT/'b-c-corridor-results.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'points':points,'routes':{k:{kk:vv for kk,vv in v.items() if kk not in ['points','visited']} for k,v in res.items()}},indent=2))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(12,9))
for p in flatpolys(d):
 x,y=p.exterior.xy;ax.fill(x,y,color='#ccd8bf',edgecolor='#5b7049',lw=.5)
 for h in p.interiors:x,y=h.xy;ax.fill(x,y,color='white',edgecolor='#888',lw=.3)
for i,(k,p) in enumerate(points.items()):
 if p is not None:ax.plot(*p,'o',ms=2);ax.text(p[0],p[1],k,fontsize=5)
for k,v in res.items():
 if v['pass']:xx,yy=zip(*v['points']);ax.plot(xx,yy,lw=1)
ax.set_aspect('equal');ax.set_xlim(10,115);ax.set_ylim(261,188);ax.grid(alpha=.15);ax.set_title('B/C current ground approach domain: conservative occupied parking/solids/curbs')
fig.savefig(OUT/'b-c-corridor-diagnostic.png',dpi=180,bbox_inches='tight');plt.close(fig)
