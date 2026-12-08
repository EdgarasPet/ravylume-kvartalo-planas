#!/usr/bin/env python3
"""Reproduce one proposed KL-Z001 accessible-bay manoeuvre, read-only.

Run with Python stdlib from any directory. The supplied repository provides its
already versioned polygon predicates; their hashes are included in the report.
No SVG, registry, approval, or repository source is written by this script.

This checks a specified ideal bicycle/rectangle model and specified obstacles.
It is not a real-vehicle swept-path certificate, accessibility certificate,
clearance to unknown street traffic, or proof of every parking manoeuvre.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


ORIGIN = (62.759, 271.847)
ANGLE = math.radians(4.3)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
TOL = 0.000002  # The source writes world coordinates to six decimal places.
RADIUS = 4.2
FRONT = 4.1  # Rear axle to front bumper: wheelbase 3.0 + front overhang 1.1.
BACK = 1.1
HALF_WIDTH = 1.0
CORNER_RADIUS = math.hypot(FRONT, HALF_WIDTH)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def uv(point):
    x, y = point[0] - ORIGIN[0], point[1] - ORIGIN[1]
    return (COS*x + SIN*y, -SIN*x + COS*y)


def world(point):
    u, v = point
    return (ORIGIN[0] + COS*u - SIN*v, ORIGIN[1] + SIN*u + COS*v)


def quad(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def box(points):
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def car(pose, padding=0.):
    x, y, theta = pose
    c, s = math.cos(theta), math.sin(theta)
    return [(x+a*c-b*s, y+a*s+b*c) for a, b in
            [(-BACK-padding, -HALF_WIDTH-padding),
             (FRONT+padding, -HALF_WIDTH-padding),
             (FRONT+padding, HALF_WIDTH+padding),
             (-BACK-padding, HALF_WIDTH+padding)]]


def advance(pose, distance, curvature):
    x, y, theta = pose
    if not curvature:
        return (x + distance*math.cos(theta), y + distance*math.sin(theta), theta)
    nt = theta + distance*curvature
    return (x + (math.sin(nt)-math.sin(theta))/curvature,
            y + (-math.cos(nt)+math.cos(theta))/curvature, nt)


def hull(points):
    points = sorted(set(points))
    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def half(seq):
        result = []
        for p in seq:
            while len(result) > 1 and cross(result[-2], result[-1], p) <= 0:
                result.pop()
            result.append(p)
        return result
    return half(points)[:-1] + half(reversed(points))[:-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--baseline', type=Path,
                        help='Before-change SVG; defaults to REPO/planas/map.svg')
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    repo, candidate = args.repo.resolve(), args.candidate.resolve()
    sys.path.insert(0, str(repo))
    from map_engine.zones import (_linear_paths, _Shape, _shape_inside,
                                  _polygons_overlap, _segment_distance, _edges)

    data = candidate.read_bytes()
    baseline_path = (args.baseline or repo / 'planas/map.svg').resolve()
    baseline_data = baseline_path.read_bytes()
    if sha(data) != args.expected_sha256:
        raise ValueError('Candidate hash differs from the explicitly requested candidate')
    root = ET.fromstring(data)
    baseline = ET.fromstring(baseline_data)
    objects = {e.get('data-object-id'): e for e in root.iter() if e.get('data-object-id')}
    original_objects = {e.get('data-object-id'): e for e in baseline.iter() if e.get('data-object-id')}
    parents = {child: parent for parent in root.iter() for child in parent}

    def points(node):
        cursor = node
        while cursor is not None:
            if cursor.get('transform'):
                raise ValueError('This scoped audit does not silently ignore SVG transforms')
            cursor = parents.get(cursor)
        if node.tag.rsplit('}', 1)[-1] != 'path':
            raise ValueError('Expected a linear SVG path for a scoped footprint')
        paths = _linear_paths(node.get('d', ''))
        if len(paths) != 1 or not paths[0][1]:
            raise ValueError('Expected one closed linear footprint')
        return [uv(p) for p in paths[0][0]]

    def part(oid, name):
        found = [e for e in objects[oid].iter() if e.get('data-part') == name]
        if len(found) != 1:
            raise ValueError(f'Expected exactly one {oid}:{name}, got {len(found)}')
        return found[0]

    def polygon(oid, name):
        return points(part(oid, name))

    def expect_rect(poly, expected, label):
        corners = quad(*expected)
        if len(poly) != 4 or any(min(math.dist(p, q) for q in corners) > TOL for p in poly):
            raise ValueError(f'{label} differs from the reviewed rectangular design')
        return box(poly)

    zone_node = next(e for e in root.iter() if e.get('id') == 'zone-kl-z001-boundary')
    old_zone = next(e for e in baseline.iter() if e.get('id') == 'zone-kl-z001-boundary')
    if zone_node.get('d') != old_zone.get('d'):
        raise ValueError('The fixed zone boundary changed')
    zone = points(zone_node)
    for oid in ['auto-building-cf6d1711-42bc-528d-9bf4-4a081d1ea2a3',
                'court-redesign-walk-network']:
        if ET.tostring(objects[oid]) != ET.tostring(original_objects[oid]):
            raise ValueError(f'The protected building or shared walk group changed: {oid}')

    a_id = 'court-refined-accessible-a'
    a = polygon(a_id, 'bay-surface')
    a_box = expect_rect(a, [8, 7, 13.2, 10.5], 'A vehicle bay')
    expect_rect(polygon(a_id, 'accessible-envelope'), [5, 5.5, 13.2, 10.5], 'A envelope')
    expect_rect(polygon(a_id, 'accessible-side-transfer'), [8, 5.5, 13.2, 7], 'A side transfer')
    expect_rect(polygon(a_id, 'accessible-rear-transfer'), [5, 5.5, 8, 10.5], 'A shared rear transfer')
    if any(e.get('data-part') == 'wheel-stop' for e in objects[a_id].iter()):
        raise ValueError('An unreviewed physical wheel stop was added to A')

    west = polygon('court-redesign-row-west', 'parking-surface')
    east = polygon('court-redesign-row-east', 'parking-surface')
    west_box = expect_rect(west, [8, 10.5, 13, 20.5], 'West ordinary row')
    east_box = expect_rect(east, [19.2, 5.5, 24.2, 20.5], 'East ordinary row')
    for oid, count in [('court-redesign-row-west', 4), ('court-redesign-row-east', 6)]:
        bays = [e for e in objects[oid].iter() if e.get('data-part') == 'bay-surface']
        if len(bays) != count:
            raise ValueError(f'{oid} does not have the reviewed bay count')

    # Rectangles enclose the complete neighbouring rows, not just parked cars.
    # Service apron and all pedestrian paths except the explicit entry crossing
    # are treated as unavailable for vehicle-body travel.
    obstacle_refs = [
        ('court-redesign-row-west', 'parking-surface'),
        ('court-redesign-row-east', 'parking-surface'),
        ('court61-service-strip', 'service-apron'),
        ('court-redesign-walk-network', 'west-walk'),
        ('court-redesign-walk-network', 'east-walk'),
        ('court-redesign-walk-network', 'south-walk'),
        ('court-redesign-walk-network', 'north-connection'),
        ('court-redesign-walk-network', 'east-north-connection'),
        ('court-redesign-walk-network', 'east-middle-connection'),
        ('court-redesign-garden-east-north', 'garden-footprint'),
    ]
    obstacles = [(f'{oid}:{name}', polygon(oid, name)) for oid, name in obstacle_refs]
    ne_box = box(obstacles[-1][1])
    if ne_box[3] > 4.9 + TOL:
        raise ValueError('The north-east planting occupies the east-row end reserve')

    southern = []
    for oid, expected in [
        ('court-redesign-garden-west-south', [8, 20.5, 13, 21.2]),
        ('court-redesign-garden-east-south', [19.2, 20.5, 24.2, 21.2]),
    ]:
        node = part(oid, 'end-disembark-surface')
        expect_rect(points(node), expected, oid)
        group = objects[oid]
        if len(list(group)) != 1 or node.get('fill') != 'url(#walkway-bond)' or node.get('stroke') not in {None, 'none'}:
            raise ValueError(f'{oid} contains an unreviewed shrub, border, or material')
        southern.append({'object_id': oid, 'bbox_uv': expected,
                         'nominal_clear_depth_m': .7, 'proposed_flush': True,
                         'height_and_legal_status': 'needs-verification'})

    def inside_zone(poly):
        return _shape_inside(_Shape([(poly, True, True)], 0., box(poly)), zone)

    def clashes(poly):
        return [name for name, obstacle in obstacles if _polygons_overlap(poly, obstacle, TOL)]

    def edge_clearance(poly):
        minimum = math.inf
        for _, other in obstacles:
            for p, q in _edges(poly):
                for r, s in _edges(other):
                    minimum = min(minimum, _segment_distance(p, q, r, s, TOL))
        return minimum

    # Signed lengths implement reverse motion; curvature is tied to the vehicle
    # orientation, not travel direction. Positive rotation follows SVG +V.
    controls = [
        (1, 0., 5.4, 'entry lead-in'),
        (1, 1/RADIUS, 3.6, 'forward'),
        (1, 0., .4, 'forward'),
        (1, 1/RADIUS, .8, 'forward'),
        (1, 0., .8, 'forward'),
        (1, -1/RADIUS, 3.6, 'forward'),
        (-1, 1/RADIUS, 2.4, 'reverse'),
        (-1, 0., .8, 'reverse'),
        (-1, -1/RADIUS, 1.6, 'reverse'),
    ]
    pose = (1.6, 2.75, 0.)
    start = pose
    for gear, curvature, length, _ in controls:
        pose = advance(pose, gear*length, curvature)
    if abs(pose[2]) > 1e-10:
        raise ValueError('The deterministic manoeuvre does not finish parallel to the bay')
    controls.append((-1, 0., pose[0]-9.1, 'final parking alignment'))
    pose = start
    records, failures = [], []
    samples, min_approach_gap, max_curve_pad = 0, math.inf, 0.
    all_points = []

    for index, (gear, curvature, length, label) in enumerate(controls):
        before = pose
        after = advance(before, gear*length, curvature)
        if curvature:
            count = max(1, math.ceil(length/.01))
            ds = length/count
            # Any intermediate body point is within this distance of its
            # corresponding point at the nearer sampled endpoint. Each sampled
            # oriented rectangle expanded by this value encloses that disk.
            pad = (1+CORNER_RADIUS*abs(curvature))*ds/2 + 1e-8
            max_curve_pad = max(max_curve_pad, pad)
            for step in range(count+1):
                p = advance(before, gear*length*step/count, curvature)
                actual, enclosure = car(p), car(p, pad)
                samples += 1
                all_points.extend(actual)
                hits = clashes(enclosure)
                if hits or not inside_zone(enclosure):
                    failures.append({'segment': index, 'sample': step, 'obstacles': hits,
                                     'outside_zone': not inside_zone(enclosure)})
                min_approach_gap = min(min_approach_gap, edge_clearance(actual))
        else:
            # Translation of a convex body sweeps exactly this convex hull.
            sweep = hull(car(before)+car(after))
            hits = clashes(sweep)
            if hits or not inside_zone(sweep):
                failures.append({'segment': index, 'obstacles': hits,
                                 'outside_zone': not inside_zone(sweep)})
            all_points.extend(sweep)
            samples += 2
            if label != 'final parking alignment':
                min_approach_gap = min(min_approach_gap, edge_clearance(sweep))
        records.append({'label': label, 'gear': 'forward' if gear > 0 else 'reverse',
                        'length_m': length, 'curvature_per_m': curvature,
                        'signed_rear_axle_radius_m': 1/curvature if curvature else None,
                        'start_rear_uv_heading_rad': list(before),
                        'end_rear_uv_heading_rad': list(after)})
        pose = after

    final = car(pose)
    final_box = box(final)
    final_fits = all(a_box[0]-TOL <= x <= a_box[2]+TOL and
                     a_box[1]-TOL <= y <= a_box[3]+TOL for x, y in final)
    if not final_fits:
        failures.append({'final_vehicle_does_not_fit_reviewed_A_bay': final_box})
    # The predicate must reject an obviously overlapping obstacle; no silent
    # vacuous pass if an imported geometry predicate changes incompatibly.
    if not _polygons_overlap(car(start), car(start), TOL):
        raise ValueError('Geometry predicate sanity check failed')
    if candidate.read_bytes() != data or baseline_path.read_bytes() != baseline_data:
        raise ValueError('A source changed during this read-only audit; rerun')

    report = {
        'schema_version': 1,
        'ok': not failures,
        'scope': 'One ideal proposed vehicle manoeuvre within KL-Z001; not a legal or real-vehicle certificate',
        'candidate': {'path': str(candidate), 'sha256': sha(data)},
        'baseline': {'path': str(baseline_path), 'sha256': sha(baseline_data)},
        'script_sha256': sha(Path(__file__).read_bytes()),
        'geometry_engine_sha256': {name: sha((repo/'map_engine'/name).read_bytes())
                                  for name in ['zones.py', 'geometry.py']},
        'coordinate_frame': {'origin': list(ORIGIN), 'angle_degrees': 4.3, 'units': 'meters',
                             'u': 'east along court', 'v': 'south along court'},
        'model': {'assumed_length_m': 5.2, 'assumed_body_width_m': 2., 'assumed_wheelbase_m': 3.,
                  'front_overhang_m': 1.1, 'rear_overhang_m': 1.1,
                  'minimum_rear_axle_radius_m': RADIUS,
                  'equivalent_ideal_steer_angle_degrees': math.degrees(math.atan(3/RADIUS)),
                  'mirror_width_included': False, 'vehicle_make_or_real_test': None},
        'method': {'straight_segments': 'Exact convex hull of endpoint vehicle rectangles',
                   'curved_segments': 'At most 0.01m rear-axle steps, with continuous-motion endpoint enclosure',
                   'maximum_curve_enclosure_padding_m': max_curve_pad,
                   'sampled_pose_count': samples, 'numeric_tolerance_m': TOL,
                   'original_search_margin_m': .1,
                   'minimum_checked_approach_gap_m': min_approach_gap,
                   'original_search_margin_note': 'Search assumption, not a claimed legal minimum; final vehicle rear meets the marked bay edge'},
        'layout': {'ordinary_spaces': 10, 'accessible_proposal_spaces': 1,
                   'west_row_uv': west_box, 'east_row_uv': east_box,
                   'accessible_vehicle_bay_uv': a_box, 'north_east_garden_bbox_uv': ne_box,
                   'ordinary_aisle_width_m': 6.2, 'aisle_at_A_m': 6.},
        'obstacles': [{'reference': name, 'bbox_uv': box(p)} for name, p in obstacles],
        'protected_source_checks': {'fixed_zone_unchanged': True, 'technical_building_unchanged': True,
                                    'shared_walk_group_unchanged': True, 'source_files_not_modified': True},
        'southern_end_margins': southern,
        'controls': records,
        'result': {'gear_direction_changes': 1,
                   'entry_lead_in_m': 5.4,
                   'manoeuvre_forward_m': sum(x[2] for x in controls if x[0]>0)-5.4,
                   'manoeuvre_reverse_m': sum(x[2] for x in controls if x[0]<0),
                   'final_rear_uv_heading_rad': list(pose),
                   'final_body_bbox_uv': final_box,
                   'final_body_world': [world(p) for p in final],
                   'entire_path_bbox_uv': box(all_points),
                   'final_vehicle_inside_A_bay': final_fits,
                   'failures': failures},
        'limitations': [
            'Ideal constant-curvature low-speed model; no steering-rate or driver-error model.',
            'Body width excludes mirrors; no named or measured production vehicle is certified.',
            'Starts with the vehicle already aligned inside the western entry; street-side approach and traffic are not modelled.',
            'The explicit entrance pedestrian crossing is traversed; real pedestrian priority and traffic management are not simulated.',
            'Other parking rows are treated as fully occupied rectangles; this does not prove every ordinary-bay manoeuvre.',
            'The A rear transfer shares existing walk/service paving; grades, ramp deployment, surface level and operating use remain unverified.',
            'The six-bin collection vehicle and crane reach are outside this model.',
            'Southern margin surfaces are declared proposed-flush; an SVG cannot establish actual built heights or statutory compliance.',
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({'ok': report['ok'], 'report': str(args.report.resolve()),
                      'candidate_sha256': sha(data), 'failures': failures[:5],
                      'minimum_checked_approach_gap_m': min_approach_gap,
                      'final_body_bbox_uv': final_box}, ensure_ascii=False))
    return 0 if report['ok'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
