"""Select exactly64 practical F route witnesses and preserve rejected diagnostics."""
import json,math,copy,hashlib,shutil
from pathlib import Path
import run_search as r
import route_tools as t
D=Path(__file__).resolve().parent;base=r.build_scenario();west=r.build_scenario(traffic_side='external-west');oldscope=json.loads((D/'finite-route-scope.json').read_text());required=list(oldscope['required_route_ids']);selected={};links=[]

def take(ident,z=base):
 q=t.load(ident,z);assert q['search_result']=='witness_found',(ident,q['search_result']);selected[ident]=q;return q

def combine(ident,veh,parts,z=base,reverse=None,portals=None):
 q=t.compose(ident,veh,parts,z,reverse,portals);assert q is not None,ident;selected[ident]=q;return q

def link(a,b):links.append({'from_route_id':a,'to_route_id':b,'position_tolerance_m':1e-6,'heading_tolerance_rad':1e-6})

# Parking targets use final actual reached poses, not the centre of a tolerance box.
for b in [*(f'W{k}'for k in range(1,5)),*(f'E{k}'for k in range(1,9)),'A1']:
 z=r.build_scenario(b,True)
 for phase in ['arrival','departure']:
  ident=f'CAR-A-{b}-{phase}';q=take(ident,z);q['target_bay']=b;q['final_pose_must_fit_target_parking_surface']=True if phase=='arrival' else False
  (D/'routes'/f'{ident}.json').write_text(json.dumps(q,indent=2)+'\n')
 link('CAR-south-gate-A-arrival',f'CAR-A-{b}-arrival');link(f'CAR-A-{b}-arrival',f'CAR-A-{b}-departure');link(f'CAR-A-{b}-departure','CAR-A-south-gate-departure')

# All these retained connections are entirely forward in the current direction.
for ident in ['CAR-main-street-continuation','CAR-south-gate-A-arrival','CAR-A-south-gate-departure','CAR-south-gate-B-arrival','CAR-B-south-gate-departure','CAR-local-S-outbound','CAR-local-S-inbound','CAR-local-E-outbound','CAR-local-E-inbound']:
 q=take(ident);assert all(c['signed_distance_m']>0 for c in q['controls']),ident;q['goal']['required_final_gear']=1
# B terminal remains linked to its actual historical reached endpoint.
z=t.local_scenario('B-head',base,[96,195,115,223]);take('CAR-B-terminal',z);link('CAR-south-gate-B-arrival','CAR-B-terminal');link('CAR-B-terminal','CAR-B-south-gate-departure')

# North arrivals and exits must visit the explicit gate poses inside the real crossing.
configs=[('D_W_S','CAR-north-D_W_S-departure-local',[32,163,58,192]),('D_W_N','CAR-north-D_W_N-departure-local',[65,126,101,154]),('D_N_E','CAR-north-D_N_E-departure-local',[65,126,101,154]),('FRONT_E','CAR-FRONT-E-turn-wide',[45,177,85,194]),('WEST_INNER','CAR-north-WEST_INNER-departure-local',[5,214,24,242])]
for node,lid,bounds in configs:
 arrival='CAR-north-'+node+'-arrival';departure='CAR-north-'+node+'-departure'
 combine(arrival,'CAR',[t.load('CAR-N-in-stub',base),t.load('CAR-N-to-'+node,base)],portals=['NORTH_IN'])
 z=t.local_scenario('return-'+node,base,bounds);l=t.load(lid,z)
 combine(departure,'CAR',[l,t.load('CAR-'+node+'-true-N-out-connector',base),t.load('CAR-N-out-stub',base)],reverse=z['free'],portals=['NORTH_OUT'])
 link(arrival,departure)

# Actual external western mouth, with local turn wholly outside mainstreet.
take('CAR-west-external-arrival',west);z=t.local_scenario('west-external-turn',west,[-46,195,-27,225]);combine('CAR-west-external-departure','CAR',[t.load('CAR-west-external-turn-local',z),t.load('CAR-west-external-forward-connector',west)],z=west,reverse=z['free'],portals=['WEST_EXTERNAL_MOUTH']);link('CAR-west-external-arrival','CAR-west-external-departure')

# Source-based container stop and forward continuation to a real source-extent portal.
for v in ['CAR','LCV','RIGID']:
 a=v+'-south-CONTAINERS-arrival';d=v+'-south-CONTAINERS-departure'
 combine(a,v,[t.load(v+'-S-in-stub',base),t.load(v+'-S-to-CONTAINERS',base)],portals=['SOUTH_IN_'+v])
 combine(d,v,[t.load(v+'-CONTAINERS-to-local-S',base)],portals=['LOCAL_S_OUT']);link(a,d)

# Generic CAR loading approach preserves its existing north-facing stop.
# Split the original forward arrival at the exact source-derived southern gate pose.
gates=json.loads((D/'exact-gate-portals.json').read_text())['portals'];cararrival=json.loads((D/'routes/CAR-south-LOADING-arrival.json').read_text());target=gates['CAR-S']['incoming'];p=cararrival['start_pose_world'];found=None
for i,c in enumerate(cararrival['controls']):
 d,k=c['signed_distance_m'],c['curvature_per_m'];n=max(1,math.ceil(abs(d)/.10))
 for j in range(n+1):
  pp=t.advance(p,d*j/n,k);err=math.hypot(pp[0]-target[0],pp[1]-target[1])+abs((pp[2]-target[2]+math.pi)%(2*math.pi)-math.pi)
  if err<1e-7:found=(i,d*j/n,pp);break
 if found:break
 p=t.advance(p,d,k)
assert found is not None,'source-derived CAR south portal not found in parent control path'
i,dist,pp=found;leg=copy.deepcopy(cararrival);leg['id']='CAR-S-to-LOADING-final';leg['start_pose_world']=pp;leg['controls']=[dict(cararrival['controls'][i],signed_distance_m=cararrival['controls'][i]['signed_distance_m']-dist)]+cararrival['controls'][i+1:];leg['controls']=[c for c in leg['controls']if abs(c['signed_distance_m'])>1e-10];leg=t.bind(leg,base);leg['goal']['required_final_gear']=1;(D/'routes'/f"{leg['id']}.json").write_text(json.dumps(leg,indent=2)+'\n')
combine('CAR-south-LOADING-arrival','CAR',[t.load('CAR-S-in-stub',base),leg],portals=['SOUTH_IN_CAR'])
z=t.local_scenario('return-LOADING-CAR',base,[55,229,80,265.5]);combine('CAR-south-LOADING-departure','CAR',[t.load('CAR-south-LOADING-departure-local',z),t.load('CAR-south-LOADING-departure-gate-connector',base),t.load('CAR-S-portal-out-stub',base)],reverse=z['free'],portals=['SOUTH_OUT_CAR']);link('CAR-south-LOADING-arrival','CAR-south-LOADING-departure')

# LCV/RIGID rear-loading positions: one local back-in, forward departure.
loading=t.local_scenario('LOADING-back-in',base,[50,229,83,266])
for v in ['LCV','RIGID']:
 backing=t.load(v+'-loading-back-in-local',loading)
 combine(v+'-south-LOADING-arrival',v,[t.load(v+'-S-in-stub',base),t.load(v+'-S-to-service-approach',base),backing],reverse=loading['free'],portals=['SOUTH_IN_'+v])
 dep_parts=[t.load(v+'-loading-forward-to-S-out',base),t.load(v+'-S-portal-out-stub',base)]if v=='LCV'else[t.load(v+'-loading-forward-to-local-S',base)]
 combine(v+'-south-LOADING-departure',v,dep_parts,portals=['SOUTH_OUT_'+v]if v=='LCV'else['LOCAL_S_OUT']);link(v+'-south-LOADING-arrival',v+'-south-LOADING-departure')
 for stop in ['LOADING','CONTAINERS']:
  ident=v+'-north-'+stop+'-arrival';required.append(ident)
  parts=[t.load(v+'-N-in-stub',base)]
  if stop=='LOADING':parts +=[t.load(v+'-N-to-southern-service-approach',base),backing]
  else:parts +=[t.load(v+'-N-to-CONTAINERS',base)]
  combine(ident,v,parts,reverse=loading['free']if stop=='LOADING'else None,portals=['NORTH_IN']);link(ident,v+'-south-'+stop+'-departure')

assert len(required)==64 and set(required)==set(selected),(len(required),set(required)-set(selected))
for ident,q in selected.items():
 q['acceptance_route']=True;q['search_result']='witness_found';q['coordinate_frame']='SVG metres; x east,y south; rear axle pose; positive yaw clockwise';q['clearance_reserve_m']=.1;q['continuous_guard_m']=.011
 q['goal']['required_final_gear']=-1 if ident.startswith('CAR-A-')and ident.endswith('arrival')else q['goal'].get('required_final_gear',1)
 if q['goal']['required_final_gear'] is None:q['goal']['required_final_gear']=1
 if 'from_portal_id'not in q:q['from_portal_id']=q['id']+'-start'
 if 'to_portal_id'not in q:q['to_portal_id']=q['id']+'-end'
 (D/'routes'/f'{ident}.json').write_text(json.dumps(q,indent=2)+'\n')

scenarios={};rows=[]
for ident in required:
 p=D/'routes'/f'{ident}.json';q=json.loads(p.read_text());sp=Path(q['scenario_manifest']);scenarios[q['scenario_id']]={'id':q['scenario_id'],'scenario_manifest':str(sp),'sha256':r.sha(sp)};rows.append({'id':ident,'file':str(p),'sha256':r.sha(p),'vehicle_id':q['vehicle_id'],'scenario_id':q['scenario_id'],'start_pose_world':q['start_pose_world'],'goal':q['goal'],'required_portal_ids':q.get('required_portal_ids',[]),'acceptance_route':True})
manifest={'schema_version':1,'map_hash':r.MODEL['map_hash'],'geometry_sha256':r.sha(r.MODELP),'geometry_file':str(r.MODELP),'vehicle_model_sha256':r.sha(r.VEHP),'vehicle_model_file':str(r.VEHP),'scope':'64 finite source-defined F witnesses; exact north/south gates; source-extent continuation is not a cul-de-sac.','expected_route_count':64,'required_routes':rows,'scenarios':list(scenarios.values()),'required_links':links,'north_portals':json.loads((D/'true-north-portal-scope.json').read_text()),'south_portals':gates,'service_stops':json.loads((D/'service-final-stops.json').read_text()),'source_topology_correction':'map_engine/reviews/F-topology-correction-2026-12-09; inner west pedestrian end remains excluded, outer diagonal corridor remains connected.','scope_history':'historical-29d/finite-route-scope.json retains original60 and withdrawn broad nonconnection. Root explicitly restored both real entries for LCV/RIGID and authorised forward LOCAL_S continuation.','limitations':['Ideal low-speed bicycle model, empty moving traffic/pedestrian crossings; all non-target parking footprints occupied.','Source projection error not a field survey; containers use their exact drawing bboxes plus0.25m sensitivity envelope.','Steering changes require explicit stops; no steering-rate or driver tracking model beyond0.10m reserve.','Underground container lifting, outriggers, height and local waste-truck identity are not checked.','A lower bays and front/inner parking returns require explicit low-speed reversing and multiple gear changes; not described as unrestricted or effortless flow.']}
(D/'final-requirements.json').write_text(json.dumps(manifest,indent=2)+'\n');print('FINAL',len(rows),'routes',len(links),'links',len(scenarios),'scenarios',r.sha(D/'final-requirements.json'),flush=True)
