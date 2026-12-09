"""Portable bounded D/E exterior G audit; requires Shapely and sibling g_geometry.py."""
import sys
sys.dont_write_bytecode=True
import json,math
from shapely.geometry import shape,LineString,Point,box
from shapely.ops import unary_union,nearest_points
from g_geometry import load_inputs,parse_arguments
g,m,leaf_index,geometries,bindings,out=load_inputs(parse_arguments())
L=g['leaves']
O={};OL={}
for l in L:
    if l.get('fill_geometry') and l.get('fill')!='none':
        q=shape(l['fill_geometry'])
        if not q.is_empty:
            O.setdefault(l['owner'],[]).append(q);OL.setdefault(l['owner'],[]).append(l)
O={k:unary_union(v)for k,v in O.items()}
structures=unary_union([shape(x['geometry'])for x in m['non_driving_and_structural_obstacles']if x['category']=='physical-structure'])
curbs=unary_union([shape(x['geometry'])for x in m['physical_curbs']])
parking=unary_union([shape(x['geometry'])for x in m['occupied_parking']])
leaf_by_id={l['id']:l for l in L}
lawns=unary_union([shape(x['geometry'])for x in m['non_driving_and_structural_obstacles']if x['category']=='non-driving-surface' and (leaf_by_id[x['id']]['kind']=='lawn' or 'lawn' in leaf_by_id[x['id']]['fill'])])
Dids=['dc3c85e0-f973-4783-b145-e10d2d42c757','be351347-ce0f-419a-9a55-614a2d6ddb37','north-recess-court-d-20261209','north-side-court-d-20261209','north-inner-slabs-d2-20261209','north-east-paver-band-d2-20261209']
Eid='60887bca-f47c-4a6a-a0de-451a0daabefc'
D=unary_union([O[x]for x in Dids]).difference(structures).difference(O['north-east-observed-grass-d2-20261209'])
wall_lines=unary_union([shape(l['line_geometry'])for l in L if l['owner']=='north-observed-height-wall-d2-20261209'])
D=D.difference(wall_lines.buffer(.1505))
E=O[Eid].difference(structures)
def interface(a,b):
    x,y=O[a],O[b];i=x.intersection(y)
    return {'a':a,'b':b,'distance_m':x.distance(y),'overlap_area_m2':i.area,'shared_boundary_length_m':x.boundary.intersection(y.boundary).length,'intersection_length_m':i.length,'nearest_points':[list(t.coords)[0]for t in nearest_points(x,y)],'interpretation':'2D drawn support/contact only; no grade, door or public-access conclusion'}
def witness(name,floor,coords,scope):
    line=LineString(coords);r=.3005
    distances={'floor_boundary':line.distance(floor.boundary),'structure':line.distance(structures),'curb_model':line.distance(curbs),'occupied_parking':line.distance(parking),'lawn_model':line.distance(lawns)}
    ok=floor.covers(line) and all(v>=r for v in distances.values())
    return {'id':name,'scope':scope,'coordinates':coords,'length_m':line.length,'centreline_inside_floor':floor.covers(line),'clearances_m':distances,'proved_disc_diameter_m':.60 if ok else None,'curve_reserve_m':.0005,'passed':ok,'proof':'Polyline is contained in the selected floor; every point is at least 0.3005 m from its complement boundary and each listed obstacle. Thus a radius 0.30 m disc corridor plus the 0.0005 m extraction reserve fits. This is a finite 2D geometric witness, not a normative width or dynamic pedestrian simulation.'}
def inventory(owner):
    q=O[owner];return {'owner':owner,'kind':OL[owner][0]['kind'],'name':OL[owner][0]['name'],'source_status':OL[owner][0]['source_status'],'area_m2':q.area,'bbox':list(q.bounds),'leaf_hashes':[{'id':l['id'],'sha256':l['source_element_sha256']}for l in OL[owner]]}
Dinterfaces=[interface(Dids[0],Dids[1]),interface(Dids[1],Dids[4]),interface(Dids[2],Dids[3]),interface(Dids[4],Dids[5])]
Eplatforms=['e-liepojos2-east-concrete-20261209','e-liepojos2-south-metal-20261209','e-liepojos4-north-concrete-20261209','e-liepojos6-east-concrete-20261209']
Einterfaces=[interface(Eid,x)for x in Eplatforms]
witnesses=[witness('D-exterior-west-to-south',D,[(75.5,174),(81.5,180),(84.1,185),(86.6,188),(88.3,190),(90,192)],'Selected exterior path; stops before B north-link transition, which is covered by the separate G B audit.'),witness('D-courtyard-internal-west-of-wall',D,[(101,148),(104,149),(106,156),(106,159)],'Internal actual ground west of the real L wall; does not assert an unbarred entry across the western edge.'),witness('E-east-exterior',E,[(51,270),(50.5,277),(50.3,280),(49.9,290),(49,300),(47.5,315)],'Known exterior eastern route around Nr.4 toward visible Nr.6; avoids under-building connectors and entry platforms.'),witness('E4-north-stair-approach-only',E,[(33.5,276),(33.5,277.5),(33.5,278)],'Exterior approach ends before documented concrete steps; stair and door passage not certified.')]
wall_footprint=O['e-liepojos4-north-foundations-20261209']
platform_free=O['e-liepojos4-north-concrete-20261209'].difference(wall_footprint)
sections=[]
for owner,y,x0,x1,geo in [('e-liepojos2-east-concrete-20261209',279,11,15,O['e-liepojos2-east-concrete-20261209']),('e-liepojos4-north-concrete-20261209',279,31,38,platform_free),('e-liepojos6-east-concrete-20261209',315,43,47,O['e-liepojos6-east-concrete-20261209'])]:
    cut=geo.intersection(LineString([(x0,y),(x1,y)]));parts=list(cut.geoms)if hasattr(cut,'geoms')else[cut]
    sections.append({'owner':owner,'section_y':y,'segments':[{'coordinates':list(q.coords),'width_m':q.length}for q in parts if q.geom_type=='LineString'],'limit':'Single horizontal drawing cross-section, not minimum usable width, surveyed clearance or step-free access.'})
report={'schema_version':1,'record_type':'G-bounded-D-E-exterior-pedestrian-read-only-review','map_sha256':g['map_hash'],'extraction_sha256':bindings['svg_geometry_sha256'],'network_model_sha256':bindings['network_model_sha256'],'input_bindings':bindings,'canonical_writes':False,'units':'m','curve_flattening_tolerance_m':g['curve_flattening_tolerance_m'],'scope':'Selected positive interfaces and conservative disc-corridor witnesses for known D/E exterior or courtyard ground only; no full all-pairs network or pedestrian dynamics.','inventory':[inventory(x)for x in Dids+[Eid]+Eplatforms+['e-liepojos4-north-foundations-20261209']],'interfaces':Dinterfaces+Einterfaces,'witnesses':witnesses,'selected_platform_cross_sections':sections,'D_required_separations':{'low_roof_owner':'north-recess-walk-d-20261209','low_roof_area_m2':O['north-recess-walk-d-20261209'].area,'low_roof_excluded_from_all_walk_witnesses':True,'wall_owner':'north-observed-height-wall-d2-20261209','wall_coordinates':[[110.448,145.419],[109.523,156.986],[122.424,158.483]],'wall_handling':'No crossing; 0.30 m graphic strip + numerical reserve additionally excluded. Actual wall height/thickness is unmeasured.','western_courtyard_interface':{'shared_floor_edge_m':Dinterfaces[1]['shared_boundary_length_m'],'barrier_owner':'1dfb82c5-15c9-463c-b6d1-0cf7cb1631ae','barrier_coordinates':[[99.636,149.653],[99.872,146.664]],'decision':'The two ground fills have a 2.9983 m contact, but the coincident retained curb is a no-crossing barrier in the model. Do not claim a verified level/open/public courtyard entrance, and do not remove it without source evidence.'}},'E_source_limits':['Nr.2 east landing 493193/531809 is a concrete platform; actual door and vertical transition not confirmed.','Nr.2 south 478907/517342 metal ramp/terrace has source support; height, slope, exact door and accessibility remain unknown.','Nr.4 north has concrete approach/stair components and three separate 2707 wall/foundation pieces; these are not merged into one walkable platform.','Nr.6 east 493192/531822 is only partly visible inside the original circle. No continuation or step count beyond the clip is inferred.','Historic axes 33050/12361 and outside paving do not prove passage under the Nr.2–4 or Nr.4–6 connectors; all such roof projections remain excluded.','Small 4–6 facade seam is a graphic fill, not a new pedestrian connection.'],'E4_decorative_ribbon':{'owner':'facade-paving-a2428f9f-8a2e-5fd3-9480-1e097bfdc907','distance_to_main_walk_m':O['facade-paving-a2428f9f-8a2e-5fd3-9480-1e097bfdc907'].distance(O[Eid]),'decision':'Decorative narrow facade paving is not a promised route; no source-based mandate to bridge the gap.'},'limitations':['A 0.60 m witness diameter is an explicitly selected finite geometry probe; it is not legal or recommended accessible-route width.','F curb input retains NSS source centre-lines as barriers with a 0.0005 m numerical enclosure; it does not turn screen stroke width into measured curb width.','The floor union does not certify surveyed grades, ownership/public rights, doors or visibility at every viewport.','Existing parking rectangles are treated occupied for these selected corridors; other traffic and pedestrians are not simulated.','No requirement to invent new under-building routes follows from unknown source facts.'],'source_reviews':['map_engine/reviews/D2-source-correction-2026-12-09.md','map_engine/reviews/E-residential-source-correction-2026-12-09.md','map_engine/reviews/E-source-2026-12-09/source-review.json'],'reviewed_visual_evidence':['map_engine/reviews/E-after-native-full-2026-12-09.png'],'summary':'Known exterior drawing continuity has positive finite witnesses. D courtyard entry level/barrier and E raised entrances/under-building openings remain explicitly unverified rather than silently connected.'}
(out/'d-e-exterior-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'witnesses':[{k:w[k]for k in ['id','length_m','passed','clearances_m']}for w in witnesses],'D_west_interface':report['D_required_separations']['western_courtyard_interface'],'E4_ribbon':report['E4_decorative_ribbon'],'sections':sections},ensure_ascii=False,indent=2))
