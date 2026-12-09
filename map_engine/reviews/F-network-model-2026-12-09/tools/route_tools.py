"""Pure helpers for final route composition; no implicit search or writes on import."""
import json,math,copy,shutil
from pathlib import Path
import run_search as r
from shapely.geometry import shape,Polygon,box,mapping,GeometryCollection
D=Path(__file__).resolve().parent

def advance(p,d,k):
 x,y,t=p;n=t+d*k
 return [x+d*math.cos(t),y+d*math.sin(t),t] if abs(k)<1e-14 else [x+(math.sin(n)-math.sin(t))/k,y+(math.cos(t)-math.cos(n))/k,n%(2*math.pi)]
def merge(cs):
 result=[]
 for c in cs:
  if result and abs(result[-1]['curvature_per_m']-c['curvature_per_m'])<1e-12 and result[-1]['signed_distance_m']*c['signed_distance_m']>0:result[-1]['signed_distance_m']+=c['signed_distance_m']
  else:result.append(dict(c))
 return result

def main_source_polygon():
 src=D.parents[1]/'map_engine/reviews/F-source-2026-12-09';orig=json.loads((src/'gis-local-index.json').read_text())['local_origin_lks94'];g=GeometryCollection()
 for ft in json.loads((src/'gis-selected-surfaces.json').read_text())['features']:
  if ft['attributes']['OBJECTID']==472846:
   for ring in ft['geometry']['rings']:g=g.symmetric_difference(Polygon([(x-orig[0],orig[1]-y)for x,y in ring]))
 assert not g.is_empty;return g

def local_scenario(ident,base,bounds):
 region=box(*bounds).difference(main_source_polygon().buffer(.001));free=base['free'].intersection(region);z=r.exportgeom('local-final-'+ident,free)
 m={k:v for k,v in base.items()if k not in ['dir','free','grid','segments','id','geometry_file','geometry_file_sha256','allowed_vehicle_region','generator_sha256']};z.update(m);z.update({'id':'local-final-'+ident,'parent_geometry_sha256':r.sha(r.MODELP),'allowed_vehicle_region':mapping(region),'allowed_reverse_region':mapping(z['free']),'source_mainroad_reverse_forbidden':'Exact TOPO/3/472846 entirely excluded from local maneuver space.','local_window_bounds':bounds})
 write_manifest(z);return z

def write_manifest(z):
 p=z['dir']/'manifest.json';p.write_text(json.dumps({k:v for k,v in z.items()if k not in ['free','dir']},indent=2)+'\n');return p

def bind(q,scenario,ident=None):
 q=copy.deepcopy(q);q.update({'id':ident or q['id'],'map_hash':r.MODEL['map_hash'],'geometry_sha256':r.sha(r.MODELP),'scenario_geometry_sha256':scenario['geometry_file_sha256'],'vehicle_model_sha256':r.sha(r.VEHP),'scenario_id':scenario['id'],'scenario_manifest':str(scenario['dir']/'manifest.json')});q['controls']=merge(q['controls']);end=q['start_pose_world']
 for c in q['controls']:end=advance(end,c['signed_distance_m'],c['curvature_per_m'])
 q['end_pose_world']=end;q['length_m']=sum(abs(c['signed_distance_m'])for c in q['controls']);q['reverse_m']=sum(-c['signed_distance_m']for c in q['controls']if c['signed_distance_m']<0)
 (D/'routes'/f"{q['id']}.json").write_text(json.dumps(q,indent=2)+'\n');return q

def load(ident,scenario=None):
 q=json.loads((D/'routes'/f'{ident}.json').read_text());return bind(q,scenario)if scenario is not None and q['search_result']=='witness_found'else q

def compose(ident,vehicle,parts,base,reverse_region=None,portal_ids=None):
 if any(q['search_result']!='witness_found'for q in parts):return None
 for a,b in zip(parts,parts[1:]):
  x=a['end_pose_world'];y=b['start_pose_world'];err=math.hypot(x[0]-y[0],x[1]-y[1]);ang=abs((x[2]-y[2]+math.pi)%(2*math.pi)-math.pi)
  assert err<1e-6 and ang<1e-6,(a['id'],b['id'],err,ang)
 parts=copy.deepcopy(parts)
 for part in parts:part['controls']=merge(part['controls'])
 cs=[c for q in parts for c in q['controls']];d=D/'scenarios'/('final-'+ident);d.mkdir(exist_ok=True);z={k:v for k,v in base.items()if k not in ['dir','free']};z.update({'id':'final-'+ident,'part_route_ids':[q['id']for q in parts],'allowed_reverse_region':mapping(reverse_region)if reverse_region is not None else mapping(GeometryCollection()),'required_portal_ids':portal_ids or []});(d/'manifest.json').write_text(json.dumps(z,indent=2)+'\n')
 q={'schema_version':1,'id':ident,'map_hash':r.MODEL['map_hash'],'geometry_sha256':r.sha(r.MODELP),'scenario_geometry_sha256':base['geometry_file_sha256'],'vehicle_model_sha256':r.sha(r.VEHP),'vehicle_id':vehicle,'scenario_id':z['id'],'scenario_manifest':str(d/'manifest.json'),'initial_gear':1,'search_result':'witness_found','start_pose_world':parts[0]['start_pose_world'],'controls':cs,'goal':parts[-1]['goal'],'search_limits':{'method':'Exact composed local maneuver and forward-only connectors. All joins tolerance1e-6m/rad and checked independently.','parts':[{'id':a['id'],'route_sha256':r.sha(D/'routes'/f"{a['id']}.json"),'limits':a.get('search_limits')}for a in parts]},'required_portal_ids':portal_ids or [],'part_boundaries':[]}
 p=q['start_pose_world'];n=0
 for part in parts:
  begin=n
  for c in part['controls']:p=advance(p,c['signed_distance_m'],c['curvature_per_m']);n+=1
  q['part_boundaries'].append({'part_id':part['id'],'start_pose_world':part['start_pose_world'],'end_pose_world':p,'control_range':[begin,n]})
 q['end_pose_world']=p;q['length_m']=sum(abs(c['signed_distance_m'])for c in cs);q['reverse_m']=sum(-c['signed_distance_m']for c in cs if c['signed_distance_m']<0)
 target=D/'routes'/f'{ident}.json';hist=D/'superseded-route-candidates';hist.mkdir(exist_ok=True)
 if target.exists():shutil.copy2(target,hist/target.name)
 target.write_text(json.dumps(q,indent=2)+'\n');return q
