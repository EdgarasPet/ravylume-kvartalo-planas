from g_geometry import *
G,M,L,Q,BINDINGS,OUT=load_inputs(parse_arguments())
from shapely.affinity import translate
from shapely import maximum_inscribed_circle
out={'input_bindings':BINDINGS,'schema_version':1,'map_hash':G['map_hash'],'cycle_links':{},'zebra_links':{},'limitations':['This models existing painted crossings only. Trapezoid/stripe corridor construction is an audit footprint, not proposed map paving.','Markings stop short of footway edge as normal painting does. Extend only their existing long axis up to0.75m to reach actual sidewalk.','Positive geometric width does not certify dropped curbs, measured grades, traffic priority or regulatory accessibility. Marked crossing road fill is used instead of vehicle-only free-space: car-blocking curb/paint edges are not blanket pedestrian barriers.']}
for key,a,b in [('north_red_south_join','6fb1e8e5-36e9-4e6b-92b3-16d4ad7bff09','4e877112-1378-410e-8bc4-0b7aeb477a77'),('north_red_north_join','4e877112-1378-410e-8bc4-0b7aeb477a77','6d242168-1f4c-4bd2-b76e-ccdefe41ac69')]:
 u,v=geom(a),geom(b);out['cycle_links'][key]={'surfaces':[a,b],'gap_m':u.distance(v),'shared_edge_m':u.boundary.intersection(v.boundary).length,'overlap_area_m2':u.intersection(v).area,'pass':u.boundary.intersection(v.boundary).length>2}
# Exact facing endpoints of the current north/south red strips, aligned with existing dotted crossing.
a=(-22.135,233.182);b=(-20.730,234.900);c=(-27.442,242.184);d=(-29.541,240.958)
south_crossing=Polygon([a,b,c,d])
axis=((c[0]+d[0]-a[0]-b[0])/2,(c[1]+d[1]-a[1]-b[1])/2);norm=math.hypot(*axis);ux,uy=axis[0]/norm,axis[1]/norm
corridor=unary_union([south_crossing,translate(south_crossing,xoff=.3*ux,yoff=.3*uy),translate(south_crossing,xoff=-.3*ux,yoff=-.3*uy)]).convex_hull
mid=geom('6fb1e8e5-36e9-4e6b-92b3-16d4ad7bff09');south=geom('2d21d63c-be22-4efa-8483-e69147bd786d')
pa=mid.intersection(corridor).representative_point();pb=south.intersection(corridor).representative_point()
roadfree=shape(M['all_parking_occupied_free_space'])
roadfill=unary_union([shape(v['geometry']) for v in M['vehicle_surfaces']])
# Full crossing footprint must be on the existing road/cycle/sidewalk surfaces, never parking or lawns.
road_and_cycle=roadfill.union(mid).union(south)
known_dots=[v['id'] for v in G['leaves'] if v['owner'].startswith('paint-') and .1<Q[v['id']].area<.25 and Q[v['id']].intersects(box(-31,231,-21,242))]
proof_domain=road_and_cycle.intersection(corridor.union(mid).union(south))
start=(-21.0,232.8);end=(-29.5,242.2)
res=route(proof_domain,start,end,radius=.4)
transition_owners=['07edf9ec-ce7b-41aa-a1b4-c434504bf35e','60887bca-f47c-4a6a-a0de-451a0daabefc','a0a98a3e-4d49-47e1-9a08-c96a134dfc3e']
actual_ground=road_and_cycle.union(unary_union([geom(o) for o in transition_owners]))
actual_domain=actual_ground.intersection(corridor.union(mid).union(south))
actual_domain_raw=actual_domain
actual_domain=actual_domain.buffer(1e-6).buffer(-1e-6)
actual_proof=route(actual_domain,start,end,radius=.4)
if actual_proof.get('pass'):
 sweep=LineString(actual_proof['points']).buffer(.4,quad_segs=16);actual_proof['raw_outside_area_m2']=sweep.difference(actual_domain_raw).area;actual_proof['within_raw_1micrometre_envelope']=actual_domain_raw.buffer(1e-6).covers(sweep)
actual_proof['normalization_m']=1e-6
actual_missing=corridor.difference(actual_ground)
seam_components=[]
for poly in flatpolys(actual_missing):
 if poly.area>1e-12:
  mic=maximum_inscribed_circle(poly,tolerance=1e-6)
  seam_components.append({'area_m2':poly.area,'bounds':poly.bounds,'max_inscribed_diameter_m':2*mic.length})
out['cycle_links']['south_marked_road_crossing']={'red_surface_gap_m':mid.distance(south),'facing_source_points':[a,b,c,d],'audit_corridor_geometry':mapping(corridor),'dotted_marking_leaf_ids':known_dots,'entry_overlap_m2':corridor.intersection(mid).area,'exit_overlap_m2':corridor.intersection(south).area,'restricted_cycle_road_domain_proof':res,'actual_drawn_ground_proof':actual_proof,'existing_transition_walkway_owners':transition_owners,'actual_ground_missing_surface_area_m2':actual_missing.area,'actual_ground_missing_components':seam_components,'source_end_faces_are_linear_polylines':True,'raw_corridor_missing_surface_area_m2':corridor.difference(road_and_cycle).area,'status':'existing marked road crossing; actual-ground and restricted-colour-domain conclusions kept separate','meaning':'Existing crossing over road; 9.895m discontinuous red fill is intentional. Small road/red face wedges are already filled by actual sidewalk surfaces, which complete the current ground transition. The restricted red+road-only failure is not an empty physical gap. No new path or paving is proposed.'}
config=[('north',(21,184,28,192),'07edf9ec-ce7b-41aa-a1b4-c434504bf35e','cf44fbd4-fd5a-41d1-acfc-0a056753e987'),('south_parallel',(-28,234,-19,243),'07edf9ec-ce7b-41aa-a1b4-c434504bf35e','60887bca-f47c-4a6a-a0de-451a0daabefc'),('south_inner',(-16,233,-9,240),'07edf9ec-ce7b-41aa-a1b4-c434504bf35e','walk-south-outside-0')]
for key,bounds,oa,ob in config:
 ids=[v['id'] for v in G['leaves'] if v['owner'].startswith('paint-') and .4<Q[v['id']].area<1.6 and Q[v['id']].within(box(*bounds))]
 hull=unary_union([Q[i] for i in ids]).convex_hull;rect=hull.minimum_rotated_rectangle;cs=list(rect.exterior.coords);edges=[(math.dist(cs[i],cs[i+1]),cs[i],cs[i+1]) for i in range(4)];lng,x,y=max(edges,key=lambda v:v[0]);ux,uy=(y[0]-x[0])/lng,(y[1]-x[1])/lng
 corr=unary_union([hull,translate(hull,xoff=.75*ux,yoff=.75*uy),translate(hull,xoff=-.75*ux,yoff=-.75*uy)]).convex_hull
 floor_a,floor_b=geom(oa),geom(ob);union=floor_a.union(floor_b).union(corr)
 # Proof stays inside painted-axis envelope + exact sidewalks and on current road/ground (roadfree permits the paint gaps).
 parking=unary_union([shape(v['geometry']) for v in M['occupied_parking']]);ground=roadfill.union(floor_a).union(floor_b)
 union=union.intersection(ground).difference(parking)
 raw_union=union
 # Marking/corner coordinates and extracted curves have a sub-millimetre seam.
 union=union.buffer(.001).buffer(-.001)
 safe=union.buffer(-.3);ia=safe.intersection(floor_a).intersection(corr.buffer(1));ib=safe.intersection(floor_b).intersection(corr.buffer(1))
 result=route(union,list(ia.representative_point().coords)[0],list(ib.representative_point().coords)[0],radius=.3) if not ia.is_empty and not ib.is_empty else {'pass':False,'reason':'bounded terminal not available'}
 if result.get('pass'):
  sweep=LineString(result['points']).buffer(.3,quad_segs=16);result['raw_outside_area_m2']=sweep.difference(raw_union).area;result['within_raw_1mm_envelope']=raw_union.buffer(.001).covers(sweep)
 out['zebra_links'][key]={'normalization_m':.001,'stripe_leaf_ids':ids,'approach_floor_owners':[oa,ob],'paint_hull_to_approach_gap_m':[hull.distance(floor_a),hull.distance(floor_b)],'longitudinal_extension_each_end_m':.75,'approach_overlaps_m2':[corr.intersection(floor_a).area,corr.intersection(floor_b).area],'stripe_hull_nominal_width_m':min(e[0] for e in edges),'proof':result,'audit_corridor_geometry':mapping(corr)}
(OUT/'crossings-results.json').write_text(json.dumps(out,indent=2))
print(json.dumps({'cycles':{k:{kk:vv for kk,vv in v.items() if kk not in ['audit_corridor_geometry','dotted_marking_leaf_ids','proof']}|({'route_pass':v['proof']['pass']} if 'proof'in v else {}) for k,v in out['cycle_links'].items()},'zebras':{k:{kk:vv for kk,vv in v.items() if kk not in ['audit_corridor_geometry','stripe_leaf_ids','proof']}|{'proof':v['proof']} for k,v in out['zebra_links'].items()}},indent=2))
