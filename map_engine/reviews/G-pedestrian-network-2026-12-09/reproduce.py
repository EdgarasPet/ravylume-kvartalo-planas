"""Check immutable G review bytes and optionally replay against the published F payload."""
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--check',action='store_true')
 p.add_argument('--replay',action='store_true')
 p.add_argument('--f-package',type=Path)
 p.add_argument('--output',type=Path)
 p.add_argument('--svg',type=Path)
 args=p.parse_args()
 manifest=json.loads((HERE/'file-manifest.json').read_text())
 for rec in manifest['files']:
  path=HERE/rec['path'];data=path.read_bytes()
  assert len(data)==rec['size_bytes'] and hashlib.sha256(data).hexdigest()==rec['sha256'],'Byte binding failed: '+rec['path']
 result={'status':'PASS','review_files_verified':len(manifest['files']),'baseline_map_sha256':manifest['baseline_map_sha256']}
 if args.replay:
  if args.f_package is None:p.error('--replay requires --f-package')
  out=args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix='ravylume-g-'))
  assert not out.is_relative_to(HERE),'Replay output must be outside frozen G package'
  out.mkdir(parents=True,exist_ok=True)
  for script in ['audit_paths.py','b-c-audit.py','crossings-audit.py','d-e-audit.py']:
   cmd=[sys.executable,str(HERE/script),'--f-package',str(args.f_package.resolve()),'--output',str(out)]
   if args.svg is not None:cmd+=['--svg',str(args.svg.resolve())]
   child=subprocess.run(cmd,text=True,capture_output=True)
   (out/(script+'.log')).write_text(child.stdout+child.stderr)
   assert child.returncode==0,'Replay failed: '+script
  a=json.loads((out/'a-corridor-results.json').read_text());b=json.loads((out/'b-c-corridor-results.json').read_text());c=json.loads((out/'crossings-results.json').read_text());d=json.loads((out/'d-e-exterior-audit.json').read_text())
  assert len(a['routes'])==6 and all(v['pass']for v in a['routes'].values())
  failed=[k for k,v in b['routes'].items()if not v['pass']]
  assert len(b['routes'])==13 and failed==['c_west_north_walk_to_north_entry_approach'],'Unexpected C endpoint status'
  assert all(v['proof']['pass']for v in c['zebra_links'].values())
  assert c['cycle_links']['south_marked_road_crossing']['actual_drawn_ground_proof']['pass']
  assert not c['cycle_links']['south_marked_road_crossing']['restricted_cycle_road_domain_proof']['pass']
  assert all(c['cycle_links'][k]['pass']for k in ['north_red_south_join','north_red_north_join'])
  assert len(d['witnesses'])==4 and all(v['passed']for v in d['witnesses'])
  result.update({'replay':'PASS','positive_corridor_witnesses':26,'positive_cycle_interfaces':2,'unverified_C_endpoint_retained':True,'restricted_colour_model_failure_retained':True})
  (out/'replay-summary.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
