"""Bind searches to exact drawing/model geometry and export replayable controls."""
import sys,json,hashlib,math,subprocess,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE/'runtime'))
import numpy as np
from shapely.geometry import shape,Polygon,LineString,box,mapping
from shapely.ops import unary_union
from shapely import contains_xy,prepare
MODELP=HERE/'network-model.json';MODEL=json.loads(MODELP.read_text());VEHP=HERE.parent/'f-review/vehicle-dimensions.json';VEHS=json.loads(VEHP.read_text())['models'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
RAW=json.loads((HERE/'svg-geometry.json').read_text());ROUTEOUT=HERE/'routes';ROUTEOUT.mkdir(exist_ok=True)

def polycoords(g):
 if g.geom_type=='Polygon':return [list(g.exterior.coords)]+[list(r.coords) for r in g.interiors]
 return [ring for q in g.geoms for ring in polycoords(q)]

def exportgeom(name,free):
 # <=0.0005m certified curve approximation error is absorbed separately from body reserve.
 free=free.buffer(-.0006)
 d=HERE/'scenarios'/name;d.mkdir(parents=True,exist_ok=True)
 statefile=d/'free-space.json';statefile.write_text(json.dumps(mapping(free),separators=(',',':'))+'\n')
 ox,oy,res=-50.,115.,.20;nx,ny=1030,1040;xs=ox+(np.arange(nx)+.5)*res;ys=oy+(np.arange(ny)+.5)*res
 # Cell centres sampled in a half-diagonal erosion: all accepted cells lie inside free.
 centre=free.buffer(-math.sqrt(2)*res/2-.000001);prepare(centre);grid=contains_xy(centre,xs[None,:],ys[:,None]).astype('uint8');grid.tofile(d/'center-grid.bin')
 segs=[]
 for ring in polycoords(free):
  for p,q in zip(ring,ring[1:]):
   if p!=q:segs.append([*p,*q])
 with (d/'boundary-segments.txt').open('w')as f:
  f.write(str(len(segs))+'\n');f.writelines(' '.join(f'{v:.14g}'for v in s)+'\n'for s in segs)
 return {'free':free,'dir':d,'grid':str(d/'center-grid.bin'),'segments':str(d/'boundary-segments.txt'),'ox':ox,'oy':oy,'res':res,'nx':nx,'ny':ny,'geometry_file':str(statefile),'geometry_file_sha256':sha(statefile),'curve_error_safety_inset_m':.0006}

def build_scenario(vacant=None,internal_a=False,suffix='',traffic_side='quarter'):
 name=('A-'+vacant if vacant else 'network-all-occupied-'+traffic_side)+suffix
 d=HERE/'scenarios'/name
 if (d/'manifest.json').exists():
  z=json.loads((d/'manifest.json').read_text())
  if z['parent_geometry_sha256']==sha(MODELP) and z.get('generator_sha256')==sha(Path(__file__)):z['free']=shape(json.loads(Path(z['geometry_file']).read_text()));z['dir']=d;return z
 road=shape(MODEL['drivable_without_parked_vehicles']);bays=MODEL['occupied_parking'];vacant_ids=[]
 if vacant:
  if vacant=='A1':vacant_ids=[b['id']for b in bays if b['owner']=='court-concept13-accessible-a']
  else:
   owner='court-redesign-row-'+('west'if vacant[0]=='W'else'east');vacant_ids=[b['id']for b in bays if b['owner']==owner and b.get('bay_index')==vacant[1:]]
  assert len(vacant_ids)==1,(vacant,vacant_ids)
 occ=unary_union([shape(b['geometry'])for b in bays if b['id']not in vacant_ids]);free=road.difference(occ)
 if internal_a:
  # Search scope includes the actual header connection west of original court fill.
  # This is only an intersection with already verified vehicle free space.
  a=math.radians(4.3);region=Polygon([(62.759+u*math.cos(a)-v*math.sin(a),271.847+u*math.sin(a)+v*math.cos(a))for u,v in [(-4,-2),(25,-2),(25,21),(-4,21)]]);free=free.intersection(region)
 # Root-reviewed additional obstacle uncertainty scenario: projection bbox +0.25m.
 conditional=[];traffic=[];lane_region=None
 if not internal_a:
  for ident,owner in [('north-source-projection','f-service-yard-container-north-20261209'),('south-source-projection','service-yard-container-1')]:
   bodies=[shape(q['geometry'])for q in MODEL['non_driving_and_structural_obstacles']if q['owner']==owner and q['category']=='physical-structure'];assert bodies,owner
   bounds=unary_union(bodies).bounds
   x0,y0,x1,y1=bounds;g=box(x0-.25,y0-.25,x1+.25,y1+.25);free=free.difference(g);conditional.append({'id':ident,'polygon':mapping(g),'projection_uncertainty_m':.25,'owner':owner,'source':'Actual source SVG container; map_engine/reviews/F-source-2026-12-09/source-review.json and F-container-projections-2026-12-09.json;0.25m is declared sensitivity envelope, not measured error distribution'})
  # Source continuous median and its north continuation; no-cross traffic geometry.
  stripe_ids={'paint-13c80d53-7f9f-51ae-bb65-13ab95b6814b','paint-619e27da-95e7-5e67-9c5e-9ca34f6af8b9','paint-149aabfb-0b3e-5dcc-89b1-1efff01bd909','paint-f7157283-f06d-5ab1-9139-91d8dd7ec03d'}
  for l in RAW['leaves']:
   if l['owner'] in stripe_ids:
    free=free.difference(shape(l['fill_geometry']))
    traffic.append({'id':l['id'],'owner':l['owner'],'polygon':l['fill_geometry'],'source':'Actual SVG filled continuous centre line / continuation. Root3D confirms double solid at north gate. Operational no-cross constraint, not physical curb or legal certification.'})
  # A lane-side restriction closes both source-extent ends: no looping around
  # short paint gaps or the end of a saved centre stripe. It only removes space.
  stripe=unary_union([shape(q['polygon'])for q in traffic]);samples=[]
  for yy in np.arange(118.7,227.6,.25):
   cross=stripe.intersection(LineString([(-90,float(yy)),(100,float(yy))]))
   if not cross.is_empty:samples.append((float(yy),cross.bounds[2]+.01))
  ys0=np.arange(118.7,227.6,.25);xs0=np.interp(ys0,[q[0]for q in samples],[q[1]for q in samples]);side_line=[(float(xx),float(yy))for xx,yy in zip(xs0,ys0)]
  side_line=[(side_line[0][0]+.9*(side_line[0][1]-100),100)]+side_line+[(side_line[-1][0]-.97*(400-side_line[-1][1]),400)]
  quarter=Polygon(side_line+[(300,400),(300,100)])
  lane_region=quarter if traffic_side=='quarter'else box(-100,100,300,400).difference(quarter)
  free=free.intersection(lane_region)
 z=exportgeom(name,free);z.update({'id':name,'map_hash':MODEL['map_hash'],'parent_geometry_sha256':sha(MODELP),'generator_sha256':sha(Path(__file__)),'vacant_bay_ids':vacant_ids,'occupied_bay_ids':[b['id']for b in bays if b['id']not in vacant_ids],'conditional_obstacles':conditional,'traffic_constraints':traffic,'additional_obstacles':conditional+traffic,'allowed_vehicle_region':mapping(region if internal_a else lane_region),'traffic_side_constraints_reviewed':not internal_a,'traffic_barrier_ids':[q['id']for q in traffic],'traffic_side':None if internal_a else traffic_side,'lane_region_method':None if internal_a else 'Source-stripe rightmost edge sampled every0.25m with10mm inward restriction; small gaps interpolated; tangent continued to source extent. Operational side restriction, not extra physical curb or legal certification.','internal_a_only':internal_a,'occupancy_policy':'Full exact current bay or declared occupied row footprints; target exception only.'})
 keep={k:v for k,v in z.items()if k not in ['free','dir']};(z['dir']/'manifest.json').write_text(json.dumps(keep,indent=2)+'\n');return z

def run(case,scenario,vehicle,start,goal,exact=True,reverse=True,initialdir=1,postol=.20,angtol=.02,maxnodes=350000,gears=3,seconds=50,finaldir=0,lattol=None,requirefirst=False):
 v=next(x for x in VEHS if x['id']==vehicle);p=scenario['dir']/(case+'.input');dest=ROUTEOUT/(case+'.json');rawdest=ROUTEOUT/(case+'.raw.json')
 vals=[case,scenario['grid'],scenario['segments'],scenario['ox'],scenario['oy'],scenario['res'],scenario['nx'],scenario['ny'],v['front_extent_from_rear_axle_m'],v['rear_overhang_m'],v['collision_width_m']/2,v['minimum_rear_axle_radius_m'],.14,*start,*goal,postol,angtol,maxnodes,gears,int(reverse),initialdir,int(exact),seconds,finaldir,postol if lattol is None else lattol,int(requirefirst)]
 p.write_text('\n'.join(map(str,vals))+'\n');proc=subprocess.run([str(HERE/'network_search'),str(p),str(rawdest)],text=True,capture_output=True,timeout=seconds+35)
 raw=json.loads(rawdest.read_text());raw.update({'schema_version':1,'map_hash':MODEL['map_hash'],'geometry_sha256':sha(MODELP),'scenario_geometry_sha256':scenario['geometry_file_sha256'],'vehicle_model_sha256':sha(VEHP),'vehicle_id':vehicle,'initial_gear':initialdir,'scenario_id':scenario['id'],'scenario_manifest':str(scenario['dir']/'manifest.json'),'search_result':raw.pop('result'),'goal':{'pose_world':goal,'position_tolerance_m':1e-6 if exact else postol,'heading_tolerance_rad':1e-6 if exact else angtol,'lateral_tolerance_m':1e-6 if exact else (postol if lattol is None else lattol),'required_final_gear':finaldir if finaldir else None},'search_limits':{'position_grid_m':.16,'heading_grid_deg':3,'primitive_length_m':v['minimum_rear_axle_radius_m']*math.pi/30,'curvature_options_per_m':[q/v['minimum_rear_axle_radius_m']for q in [-1,-.5,0,.5,1]],'node_limit':maxnodes,'gear_change_limit':gears,'time_limit_s':seconds,'heuristic_weight':2.,'reverse_distance_cost_multiplier':1.30,'steering_transition_cost_m_equivalent':.35,'required_initial_motion_forward':requirefirst,'search_body_reserve_m':.14,'dense_review_body_reserve_m':.1,'dense_review_max_step_m':.01},'solver_sha256':sha(HERE/'network_search.cpp')})
 dest.write_text(json.dumps(raw,indent=2)+'\n');print(case,raw['search_result'],raw.get('expanded'),raw.get('seconds'),flush=True);return raw

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('case');args=p.parse_args();a=math.radians(4.3);aw=lambda u,v:[62.759+u*math.cos(a)-v*math.sin(a),271.847+u*math.sin(a)+v*math.cos(a)]
 if args.case=='A-W1':run('CAR-A-W1-arrival',build_scenario('W1',True),'CAR',[*aw(1.1,2.525),a],[*aw(9.15,11.3),a],seconds=50)
 elif args.case=='street-A':run('CAR-street-A-backward',build_scenario(),'CAR',[*aw(1.1,2.525),a],[-22,227,-.82],exact=False,reverse=False,initialdir=-1,postol=5.,angtol=.03,seconds=50)
 elif args.case=='street-loading':run('CAR-street-loading-arrival',build_scenario(),'CAR',[-22,227,-.82],[63.2,237,-1.505],seconds=50)
