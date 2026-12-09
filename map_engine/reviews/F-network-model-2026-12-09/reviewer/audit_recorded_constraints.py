#!/usr/bin/env python3
"""Audit frozen replay records without rerunning dense geometric sampling.

The caller supplies byte-verified raw dictionaries (the portable bundle's
reproduce adapter resolves their historical paths). This function checks the
recorded control boundaries, real portal poses and executed constraint bindings.
"""
import math
from collections import Counter


def _error(a, b):
    return (math.hypot(a[0]-b[0], a[1]-b[1]),
            abs(math.atan2(math.sin(a[2]-b[2]), math.cos(a[2]-b[2]))))


def audit(requirements, replay, routes, scenarios):
    required = {r['id']: r for r in requirements['required_routes']}
    by_result = {r['id']: r for r in replay['routes']}
    by_route = {r['id']: r for r in routes}
    by_scenario = {s['id']: s for s in scenarios}
    assert set(required) == set(by_result) == set(by_route)
    assert replay['status'] == 'PASS'
    portals = {'NORTH_IN': requirements['north_portals']['incoming_pose'],
               'NORTH_OUT': requirements['north_portals']['outgoing_pose']}
    for vehicle in ('CAR', 'LCV', 'RIGID'):
        south = requirements['south_portals'][vehicle+'-S']
        portals['SOUTH_IN_'+vehicle] = south['incoming']
        portals['SOUTH_OUT_'+vehicle] = south['outgoing']
    portals['LOCAL_S_OUT'] = required['CAR-local-S-outbound']['goal']['pose_world']
    portals['WEST_EXTERNAL_MOUTH'] = required['CAR-west-external-departure']['goal']['pose_world']
    rows = []
    for ident, req in required.items():
        r, check = by_route[ident], by_result[ident]
        s = by_scenario[r['scenario_id']]
        assert check['status'] == 'PASS' and check['bad_sample_count'] == 0
        assert check['reverse_region_violation_count'] == 0
        assert check['scenario_geometry_sha256'] == s['geometry_file_sha256']
        assert replay['input_witness_sha256'][ident] == req['sha256']
        assert r.get('required_portal_ids', []) == req.get('required_portal_ids', [])
        endpoints = [check['start_pose_world'], *check['segment_end_poses_world']]
        parts = r.get('part_boundaries', [])
        at = 0
        part_rows = []
        for part in parts:
            a, b = part['control_range']
            assert a == at and a < b <= len(r['controls'])
            start_error = _error(endpoints[a], part['start_pose_world'])
            end_error = _error(endpoints[b], part['end_pose_world'])
            assert max(*start_error, *end_error) <= 1e-6
            part_rows.append({'id': part['part_id'], 'control_range': [a, b],
                              'maximum_pose_error': max(*start_error, *end_error)})
            at = b
        if parts:
            assert at == len(r['controls'])
        gate_rows = []
        for gate in req.get('required_portal_ids', []):
            expected = portals[gate]
            matches = [i for i, p in enumerate(endpoints) if max(_error(p, expected)) <= 1e-6]
            assert matches, (ident, gate, 'actual integrated portal missing')
            gate_rows.append({'portal': gate, 'control_boundary_indices': matches,
                              'expected_pose_world': expected})
        lane_ids = s.get('traffic_barrier_ids', [])
        if lane_ids:
            assert s.get('traffic_side_constraints_reviewed') is True
            assert s.get('allowed_vehicle_region') is not None
            actual_ids = {o['id'] for o in s.get('additional_obstacles', [])}
            assert set(lane_ids) <= actual_ids
        reverse_mode = 'no_reverse_controls'
        if check['reverse_m'] > 0:
            if check['allowed_reverse_region_checked']:
                assert s.get('allowed_reverse_region') is not None
                reverse_mode = 'explicit_full_body_reverse_region'
            else:
                # Only the A parking maneuvers use their whole bounded scenario
                # as the local maneuver area, rather than a separate reverse mask.
                assert ident.startswith('CAR-A-') and s['id'].startswith('A-')
                assert s.get('allowed_vehicle_region') is not None
                reverse_mode = 'whole_bounded_A_scenario_full_body_containment'
        rows.append({'id': ident, 'status': 'PASS', 'scenario_id': s['id'],
                     'scenario_geometry_sha256': s['geometry_file_sha256'],
                     'lane_barrier_ids': lane_ids, 'reverse_constraint': reverse_mode,
                     'portals': gate_rows, 'composed_parts': part_rows})
    return {'status': 'PASS', 'method': 'Audit of immutable completed replay records; no new dense samples.',
            'route_count': len(rows), 'link_count': len(replay['required_links']),
            'poses_already_checked': sum(r['poses_checked'] for r in replay['routes']),
            'model_counts': dict(Counter(r['vehicle_id'] for r in routes)),
            'routes_with_source_lane_barriers': sum(bool(r['lane_barrier_ids']) for r in rows),
            'required_portal_checks': sum(len(r['portals']) for r in rows),
            'composed_part_checks': sum(len(r['composed_parts']) for r in rows),
            'reverse_constraint_counts': dict(Counter(r['reverse_constraint'] for r in rows)),
            'rows': rows,
            'notes': ['The frozen verifier intersects allowed_vehicle_region and subtracts actual lane obstacles before checking every expanded vehicle polygon.',
                      'Explicit reverse masks apply to the entire vehicle polygon. A internal routes use their whole bounded A-only scenario for the same body containment.',
                      'The stale south_portals.CAR-N historical record is not used: NORTH_IN/NORTH_OUT resolve exclusively from north_portals.',
                      'LOCAL_S and external-west terminals prove only the source extent, not travel outside it.']}
