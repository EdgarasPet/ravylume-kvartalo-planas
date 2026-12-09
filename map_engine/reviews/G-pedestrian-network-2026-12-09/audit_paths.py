from g_geometry import *
G,M,L,Q,BINDINGS,OUT=load_inputs(parse_arguments())
Aids={f'{o}/leaf/{n}' for o,n in [
 ('a851f9a6-cf2a-449a-8802-b460b4f1b665',0),('fb9a0582-ec81-4dbc-925e-c34b358653b5',0),
 ('court-clean-right-edge',0),('court-clean-right-edge',1),('court-redesign-walk-network',0),('court-redesign-walk-network',4),('court-redesign-walk-network',5),('court-redesign-walk-network',12),('court-redesign-walk-network',13),('court-contour-south-lawn',45),('court-concept13-accessible-a',0),('court-redesign-east-garden',0),('court-13-space-east-south-walk',0),('016bd838-1271-4f06-a402-38e2e5278d1b',0)]}
# Reconstruct selected walkway floors with later ground lawns overlaid. Building solids and occupied bays remain hard obstacles.
domain=GeometryCollection(); lawn_overlays=[]
for v in G['leaves']:
 q=Q[v['id']]
 if v['id'] in Aids:domain=domain.union(q)
 elif q.area>0 and any(t in v['fill'] for t in ['turf','lawn']) and q.intersects(domain):
  lawn_overlays.append(v['id']);domain=domain.difference(q)
parking=[]
for v in M['occupied_parking']:
 if v['owner']=='court-concept13-accessible-a':continue
 parking.append(shape(v['geometry']))
parking.append(geom('court-concept13-accessible-a',1))
occupied=unary_union(parking)
structures=unary_union([Q[v['id']] for v in G['leaves'] if v['kind']=='building'])
curbs=unary_union([shape(v['geometry']) for v in M['physical_curbs'] if v['owner']!='svg:kretingos51-survey-stairs'])
domain=domain.difference(occupied).difference(structures).difference(curbs)
raw_domain=domain
# Source endpoints differ by less than one micrometre at two declared same-width seams.
# Closing at 1e-6 m resolves only rounding slits, never a physical gap.
normalization_m=1e-6
domain=domain.buffer(normalization_m,quad_segs=12).buffer(-normalization_m,quad_segs=12)
# Destination is an exterior approach area north of documented stair edges, not a claimed door or level entrance.
paths={
 'a_transfer_to_kretingos51_stair_approach':((72.4,278.55),(110.15,261.90),.30),
 'a_transfer_to_north_footway':((72.4,278.55),(73.5,265.8),.30),
 'a_transfer_to_south_footway':((72.4,278.55),(76.0,299.6),.30),
 'a_east_margin_north_to_middle':((88.2,275.6),(87.3,287.0),.30),
 'a_east_margin_to_kretingos51_stair_approach':((87.3,287.0),(110.15,261.90),.30),
}
res={k:route(domain,*args[:2],radius=args[2]) for k,args in paths.items()}
for item in res.values():
 if item['pass']:
  sweep=LineString(item['points']).buffer(item['radius_m'],quad_segs=16)
  item['raw_outside_area_m2']=sweep.difference(raw_domain).area
  item['within_raw_1micrometre_envelope']=raw_domain.buffer(normalization_m).covers(sweep)
# 1.2m illustrative floor corridor to the approach, never an accessibility compliance claim.
res['a_transfer_to_kretingos51_stair_approach_width1_2']=route(domain,(72.4,278.55),(110.15,261.90),radius=.6)
item=res['a_transfer_to_kretingos51_stair_approach_width1_2']
if item['pass']:
 sweep=LineString(item['points']).buffer(item['radius_m'],quad_segs=16)
 item['raw_outside_area_m2']=sweep.difference(raw_domain).area
 item['within_raw_1micrometre_envelope']=raw_domain.buffer(normalization_m).covers(sweep)
output={'normalization_m':normalization_m,'normalization_area_change_m2':domain.symmetric_difference(raw_domain).area,'schema_version':1,'map_hash':G['map_hash'],'input_bindings':BINDINGS,'selected_floor_leaves':sorted(Aids),'later_lawn_overlays':lawn_overlays,'all_parking_occupied':True,'accessible_parking_obstacle_leaf':'court-concept13-accessible-a/leaf/1','floor_area_m2':domain.area,'limitations':['2D geometric path to exterior documented stair approach; exact served door, stair dimensions and step-free continuity unconfirmed.','0.6m/1.2m corridor widths are geometric audit probes, not legal accessibility standards.','Actual parked bay blocked; transfer/rear reservation floor remains a pedestrian candidate.','Physical curb polygons conservatively blocked; documented destination stair lines excluded only because route ends outside them.'],'routes':res}
(OUT/'a-corridor-results.json').write_text(json.dumps(output,indent=2))
print(json.dumps({'floor_area_m2':domain.area,'routes':res},indent=2))
# Diagram is diagnostic only, never modifies map artwork.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(12,10))
for poly in flatpolys(domain):
 x,y=poly.exterior.xy;ax.fill(x,y,color='#ccd8bf',edgecolor='#5b7049',lw=.5)
 for h in poly.interiors:x,y=h.xy;ax.fill(x,y,color='white',edgecolor='#888',lw=.3)
for poly in flatpolys(occupied.intersection(box(63,257,126,310))):
 x,y=poly.exterior.xy;ax.fill(x,y,color='#aaa',alpha=.6)
for v in owned('svg:kretingos51-survey-stairs'):
 q=shape(v['line_geometry']);x,y=q.xy;ax.plot(x,y,'k-',lw=.8)
for i,(k,v) in enumerate(res.items()):
 if v['pass']:
  xx,yy=zip(*v['points']);ax.plot(xx,yy,'-',lw=1.8,label=k)
ax.set_aspect('equal');ax.set_xlim(63,123);ax.set_ylim(310,257);ax.grid(alpha=.15);ax.legend(fontsize=7);ax.set_title('A pedestrian geometry: occupied bays, lawns, building solids and curbs excluded')
fig.savefig(OUT/'a-corridor-diagnostic.png',dpi=180,bbox_inches='tight');plt.close(fig)
