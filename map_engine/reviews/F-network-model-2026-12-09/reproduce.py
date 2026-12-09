#!/usr/bin/env python3
"""Check preserved F bytes, materialize them safely, or independently replay controls.

The archive is immutable evidence, not a second editable map. No original route,
model, scenario, or source SVG bytes are rewritten. Runtime path resolution is
explicit and audited; only an in-memory requirements copy receives local paths.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
digest = lambda data: hashlib.sha256(data).hexdigest()
json_bytes = lambda value: (json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')) + '\n').encode()


def require(condition, message):
    if not condition:
        raise ValueError(message)


class Payload:
    def __init__(self):
        self.index = json.loads((HERE/'payload-index.json').read_bytes())
        archive_path = HERE/self.index['archive']
        require(digest(archive_path.read_bytes()) == self.index['archive_sha256'],
                'Archive SHA mismatch')
        self.records = self.index['files']
        self.by_original = {r['original_path']: r for r in self.records}
        self.by_logical = {r['logical_path']: r for r in self.records}
        require(len(self.by_logical) == len(self.records), 'Duplicate logical file')
        with tarfile.open(archive_path, 'r:gz') as archive:
            members = {m.name: m for m in archive.getmembers()}
            expected = {r['member'] for r in self.records if r['storage'] == 'archive'}
            require(set(members) == expected, 'Unexpected or missing archive member')
            self.objects = {}
            for name, member in members.items():
                require(member.isfile(), 'Only regular payload files are permitted')
                self.objects[name] = archive.extractfile(member).read()
        self.data = {}
        for record in self.records:
            logical = PurePosixPath(record['logical_path'])
            require(not logical.is_absolute() and '..' not in logical.parts,
                    'Unsafe logical path')
            data = (self.objects[record['member']] if record['storage'] == 'archive'
                    else (HERE/record['member']).read_bytes())
            require(len(data) == record['size_bytes'] and digest(data) == record['sha256'],
                    'Original byte binding failed: '+record['logical_path'])
            self.data[record['logical_path']] = data
        self.requirements_record = self.role('requirements')
        self.requirements = self.read(self.requirements_record)

    def role(self, role):
        records = [r for r in self.records if r['role'] == role]
        require(len(records) == 1, 'Expected one '+role)
        return records[0]

    def read(self, record):
        return json.loads(self.data[record['logical_path']])

    def original(self, path):
        require(path in self.by_original, 'Unbundled dependency: '+str(path))
        return self.by_original[path]

    def materialize(self, root):
        root.mkdir(parents=True, exist_ok=False)
        for logical, data in self.data.items():
            target = root/logical
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        # The vendored geometry helper only needs an empty package initializer.
        (root/'map_engine/__init__.py').touch()

    def normalize(self, requirements):
        """Resolve indirection; erase only storage paths, using their bound hashes."""
        value = copy.deepcopy(requirements)
        value['geometry_file'] = 'sha256:'+value['geometry_sha256']
        value['vehicle_model_file'] = 'sha256:'+value['vehicle_model_sha256']
        for route in value['required_routes']:
            route['file'] = 'sha256:'+route['sha256']
        scenarios = []
        for item in value['scenarios']:
            if 'geometry_file' not in item:
                record = self.original(item['scenario_manifest'])
                require(record['sha256'] == item['sha256'], 'Scenario reference SHA mismatch')
                scenario = self.read(record)
            else:
                scenario = copy.deepcopy(item)
            scenario['geometry_file'] = 'sha256:'+scenario['geometry_file_sha256']
            scenarios.append(scenario)
        value['scenarios'] = scenarios
        return value

    def prepare(self, root):
        requirements = copy.deepcopy(self.requirements)
        require(len(requirements['required_routes']) == 64, 'Expected 64 routes')
        require(len(requirements['required_links']) == 57, 'Expected 57 links')
        require(len(requirements['scenarios']) == 43, 'Expected 43 required scenarios')
        require(self.requirements_record['sha256'] == self.index['requirements_original_sha256'],
                'Original requirements SHA mismatch')
        for role, field in [('immutable-source-snapshot','map_hash'),
                            ('network-model','geometry_sha256'),
                            ('vehicle-model','vehicle_model_sha256')]:
            require(self.role(role)['sha256'] == requirements[field],
                    'Acceptance binding differs for '+role)
        require(self.read(self.role('network-model'))['svg_geometry_sha256'] ==
                self.role('svg-geometry')['sha256'], 'SVG extraction binding differs')
        for record in self.records:
            if record['role'] in ['accepted-route','composition-part']:
                route = self.read(record)
                for part in route.get('search_limits', {}).get('parts', []):
                    logical = '.map-work/f-network/routes/'+part['id']+'.json'
                    require(self.by_logical[logical]['sha256'] == part['route_sha256'],
                            'Composition part byte binding differs: '+part['id'])
        local = lambda record: str(root/record['logical_path'])
        scenario_audit = []
        resolved = []
        for item in requirements['scenarios']:
            record = self.original(item['scenario_manifest'])
            require(record['sha256'] == item['sha256'], 'Scenario bytes do not match acceptance input')
            scenario = self.read(record)
            require(scenario['id'] == item['id'], 'Scenario ID mismatch')
            geometry_record = self.original(scenario['geometry_file'])
            require(geometry_record['sha256'] == scenario['geometry_file_sha256'],
                    'Scenario geometry binding mismatch')
            effective = copy.deepcopy(scenario)
            effective['geometry_file'] = local(geometry_record)
            a, b = copy.deepcopy(scenario), copy.deepcopy(effective)
            a.pop('geometry_file'); b.pop('geometry_file')
            require(a == b, 'Non-path scenario change')
            resolved.append(effective)
            scenario_audit.append({'id': item['id'], 'original_sha256': record['sha256'],
                'original_geometry_path': scenario['geometry_file'],
                'resolved_geometry_path': effective['geometry_file'],
                'geometry_sha256': geometry_record['sha256'],
                'only_changed_field': 'geometry_file', 'all_other_fields_equal': True})
        requirements['scenarios'] = resolved
        route_audit = []
        routes = []
        for item in requirements['required_routes']:
            record = self.original(item['file'])
            require(record['sha256'] == item['sha256'], 'Route bytes do not match acceptance input')
            route = self.read(record)
            require(route['id'] == item['id'], 'Route ID mismatch')
            route['_input_file_sha256'] = record['sha256']
            routes.append(route)
            item['file'] = local(record)
            route_audit.append({'id': item['id'], 'original_sha256': record['sha256'],
                                'resolved_file': item['file'], 'raw_bytes_unchanged': True})
        for key, role in [('geometry_file','network-model'), ('vehicle_model_file','vehicle-model')]:
            requirements[key] = local(self.role(role))
        normalized_original = self.normalize(self.requirements)
        normalized_resolved = self.normalize(requirements)
        require(normalized_original == normalized_resolved,
                'Requirements changed beyond storage indirection')
        audit = {'status':'PASS', 'method':'Original bytes preserved; resolve scenario references and geometry paths only.',
            'original_requirements_sha256':self.requirements_record['sha256'],
            'effective_requirements_sha256':digest(json_bytes(requirements)),
            'normalized_original_sha256':digest(json_bytes(normalized_original)),
            'normalized_effective_sha256':digest(json_bytes(normalized_resolved)),
            'normalized_semantics_equal':True, 'routes':route_audit, 'scenarios':scenario_audit,
            'scope':'No controls, poses, goals, occupancy IDs, constraints, dimensions, margins, geometry or links changed.',
            'unused_original_search_paths':'Scenario grid/segments paths are historical search-cache provenance only. Replay does not open them.'}
        review_path = HERE/'reviewer/final64-independent-replay.json'
        if review_path.exists():
            review = json.loads(review_path.read_bytes())
            require(review['status'] == 'PASS', 'Original independent review did not pass')
            require(review['requirements_sha256'] == self.requirements_record['sha256'],
                    'Independent review references a different requirements manifest')
            require(review['input_witness_sha256'] ==
                    {r['id']:r['original_sha256'] for r in route_audit},
                    'Independent review references different witness bytes')
            require(review['scenario_manifest_sha256'] ==
                    {s['id']:s['original_sha256'] for s in scenario_audit},
                    'Independent review references different scenario bytes')
            audit['independent_review_original_byte_binding'] = 'PASS'
            audit['independent_review_sha256'] = digest(review_path.read_bytes())
        return requirements, routes, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify raw hashes and relocation semantics; no numerical replay')
    parser.add_argument('--verify', action='store_true', help='Run all 64 witnesses and 57 links with the independent verifier')
    parser.add_argument('--rebuild-geometry', action='store_true', help='Re-extract actual SVG and rebuild network using original source code')
    parser.add_argument('--output', type=Path, help='New writable output directory outside this frozen package')
    args = parser.parse_args()
    out = (args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix='ravylume-f-')))
    require(not out.is_relative_to(HERE), 'Output must remain outside the immutable package')
    out.mkdir(parents=True, exist_ok=True)
    root = out/'materialized-originals'
    require(not root.exists(), 'Use a fresh output directory; existing materialized evidence is not overwritten')
    payload = Payload()
    payload.materialize(root)
    requirements, routes, audit = payload.prepare(root)
    (out/'resolved-requirements.json').write_bytes(json_bytes(requirements))
    (out/'relocation-audit.json').write_bytes(json_bytes(audit))
    summary = {'status':'PASS','original_byte_bindings':len(payload.records),
        'required_routes':len(routes),'required_links':len(requirements['required_links']),
        'semantic_relocation':'PASS','output':str(out)}
    if args.rebuild_geometry:
        for script in ['extract_geometry.py','build_network.py']:
            subprocess.run([sys.executable,str(root/'.map-work/f-network'/script)], cwd=root, check=True)
        results = {}
        for role in ['svg-geometry','network-model']:
            record = payload.role(role)
            actual = digest((root/record['logical_path']).read_bytes())
            require(actual == record['sha256'], 'Rebuilt '+role+' is not byte-identical')
            results[role] = actual
        (out/'geometry-rebuild.json').write_bytes(json_bytes({'status':'PASS','hashes':results}))
        summary['geometry_rebuild'] = 'PASS'
    if args.verify:
        verifier_file = HERE/'reviewer/verify_routes.py'
        require(verifier_file.exists(), 'Independent verifier is absent')
        spec = importlib.util.spec_from_file_location('f_independent_verifier', verifier_file)
        verifier = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = verifier
        spec.loader.exec_module(verifier)
        path = lambda role: root/payload.role(role)['logical_path']
        bundle = verifier.Bundle.from_paths(path('network-model'),path('vehicle-model'),
            path('immutable-source-snapshot'),path('svg-geometry'))
        result = verifier.verify_set(routes, bundle, requirements,
            progress=lambda row:print(json.dumps({'route':row['id'],'status':row['status'],
                'poses':row.get('poses_checked'),'errors':row.get('errors',[])}),flush=True))
        result['verifier_sha256'] = digest(verifier_file.read_bytes())
        result['original_requirements_sha256'] = payload.index['requirements_original_sha256']
        result['relocation_audit_sha256'] = digest((out/'relocation-audit.json').read_bytes())
        (out/'independent-replay.json').write_bytes(json_bytes(result))
        require(result['status'] == 'PASS', 'Independent replay failed; inspect output report')
        summary['independent_replay'] = 'PASS'
    (out/'check-summary.json').write_bytes(json_bytes(summary))
    print(json.dumps(summary,indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError,KeyError,OSError,json.JSONDecodeError,subprocess.CalledProcessError) as error:
        print(json.dumps({'status':'FAIL','error':str(error)}),file=sys.stderr)
        sys.exit(1)
