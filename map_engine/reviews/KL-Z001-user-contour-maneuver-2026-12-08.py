#!/usr/bin/env python3
"""Read-only, reproducible passenger-car audit of KL-Z001's user-contour 12-bay candidate.

Checks 12 complete internal arrival and 12 departure routes against footprints
read from the exact candidate SVG. Other 11 bay rectangles are wholly occupied.
Only the requested JSON report is written. This is a bounded 2D concept check,
not a certified vehicle swept-path or statutory accessibility assessment.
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
C, S = math.cos(ANGLE), math.sin(ANGLE)
TOL = 0.000002
R = 4.2
FRONT, BACK, HALF_WIDTH = 3.6, .9, .9
WHEELBASE = 2.7
BODY_RESERVE = .1
STEP = .01
CONTINUITY_PAD = .011
ENTRY = (1.6, 4.45, 0.)
EXIT_U = 4.25
ROW_IDS = {'W': 'court-redesign-row-west', 'E': 'court-redesign-row-east',
           'N': 'court-capacity-row-north'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def uv(p):
    x, y = p[0] - ORIGIN[0], p[1] - ORIGIN[1]
    return (C*x + S*y, -S*x + C*y)


def bounds(poly):
    return (min(x for x, _ in poly), min(y for _, y in poly),
            max(x for x, _ in poly), max(y for _, y in poly))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def body(pose, pad=0.):
    return local_rect(pose, -BACK-pad, -HALF_WIDTH-pad,
                      FRONT+pad, HALF_WIDTH+pad)


def local_rect(pose, x0, y0, x1, y1):
    x, y, theta = pose
    c, s = math.cos(theta), math.sin(theta)
    return [(x+a*c-b*s, y+a*s+b*c) for a, b in rect(x0, y0, x1, y1)]


def tyre_enclosures(pose):
    # Conservative 0.6 x 0.2 m tyre rectangles, 1.5 m track. Front tyres
    # use a circumcircle envelope, enclosing every steering angle.
    pad = CONTINUITY_PAD
    front_half = math.hypot(.3, .1) + pad
    result = []
    for transverse in (-.75, .75):
        result.append(local_rect(pose, -.3-pad, transverse-.1-pad,
                                 .3+pad, transverse+.1+pad))
        result.append(local_rect(pose, WHEELBASE-front_half, transverse-front_half,
                                 WHEELBASE+front_half, transverse+front_half))
    return result


def advance(pose, distance, curvature):
    x, y, theta = pose
    if not curvature:
        return (x+distance*math.cos(theta), y+distance*math.sin(theta), theta)
    nt = theta+distance*curvature
    return (x+(math.sin(nt)-math.sin(theta))/curvature,
            y+(-math.cos(nt)+math.cos(theta))/curvature, nt)


def endpoint(start, controls):
    for distance, curvature, _ in controls:
        start = advance(start, distance, curvature)
    return start


def turn_controls(sign=1, a=.53, b=1.08):
    return [(R*a, -sign/R, 'three-point: first forward arc'),
            (-R*b, sign/R, 'three-point: reverse arc'),
            (R*(math.pi-a-b), -sign/R, 'three-point: final forward arc')]


def entry_to_south(rear_u=15.3):
    return [(rear_u-R-ENTRY[0], 0., 'entry lead-in'),
            (R*math.pi/2, 1/R, 'entry right turn')]


def north_exit(pose):
    radius = 4.3 if pose[0] >= 16 else R
    turn_y = 5.55+radius
    out = [(pose[1]-turn_y, 0., 'north aisle alignment'),
           (radius*math.pi/2, -1/radius, 'turn west toward exit')]
    p = endpoint(pose, out)
    out.append((max(0., p[0]-11), 0., 'clear occupied north bay before exit merge'))
    angle = math.acos(1-1.1/(2*R))
    out += [(R*angle, 1/R, 'merge toward entrance centre'),
            (R*angle, -1/R, 'finish entrance alignment')]
    p = endpoint(pose, out)
    out.append((p[0]-EXIT_U, 0., 'finish at inner western mouth'))
    return out


def north_routes(index):
    if index == 1:
        arrival = entry_to_south(13.5) + [
            (-2.2, 0., 'reverse north through central aisle'),
            (-R*math.pi/2, 1/R, 'reverse directly into west north bay')]
        parked = endpoint(ENTRY, arrival)
        departure = [(R*math.pi/2, 1/R, 'forward from north bay into central aisle')]
        angle = math.acos(1-(15.3-13.5)/(2*8.4))
        departure += [(8.4*angle, -1/8.4, 'forward shift toward turnaround centre'),
                      (8.4*angle, 1/8.4, 'finish central shift')]
        p = endpoint(parked, departure)
        departure += [(14.105-p[1], 0., 'central turnaround approach')]
        departure += turn_controls(a=.5, b=1)
        departure += [(R*math.pi/2, -1/R, 'turn west toward exit')]
        p = endpoint(parked, departure)
        angle = math.acos(1-(p[1]-4.45)/18)
        departure += [(9*angle, 1/9, 'merge toward entrance centre'),
                      (9*angle, -1/9, 'finish entrance alignment')]
        p = endpoint(parked, departure)
        departure += [(p[0]-EXIT_U, 0., 'finish at inner western mouth')]
    else:
        parking_radius = 7.1
        stage_u, stage_v = 24.9-parking_radius, 2.25+parking_radius
        shift = stage_u-15.3
        angle = math.acos(1-shift/(2*R))
        advance_v = 2*R*math.sin(angle)
        arrival = entry_to_south(15.3) + [
            (stage_v+advance_v-8.65, 0., 'central reverse approach'),
            (-R*angle, -1/R, 'reverse shift toward east bay'),
            (-R*angle, 1/R, 'finish reverse shift'),
            (-parking_radius*math.pi/2, -1/parking_radius,
             'reverse directly into east north bay')]
        parked = endpoint(ENTRY, arrival)
        angle = math.acos(1-2.2/(2*R))
        delta_u = 2*R*math.sin(angle)
        departure = [(R*angle, -1/R, 'forward out of north bay'),
                     (R*angle, 1/R, 'finish forward alignment'),
                     (24.9-delta_u-EXIT_U, 0., 'forward to inner western mouth')]
    return arrival, parked, departure


def side_routes(side, index):
    y = 8.05+2.5*(index-1)
    sign = 1 if side == 'W' else -1
    parked_u = 5.80 if side == 'W' else 24.75
    approach_u = 15.65 if side == 'W' else 14.9
    if index == 2:
        # The shorter southern court removes the old reverse-park departure
        # witness. Park forward, then gently centre the body within its bay.
        turn_y = y-.2
        stage_u = 18.3 if side == 'W' else 12.25
        stage_v = turn_y-R
        shift = stage_u-15.3
        angle = math.acos(1-abs(shift)/(2*R))
        advance_v = 2*R*math.sin(angle)
        shift_sign = math.copysign(1, shift)
        arrival = entry_to_south(15.3) + [
            (stage_v+advance_v-8.65, 0., 'central reverse approach'),
            (-R*angle, -shift_sign/R, 'reverse shift toward forward-parking approach'),
            (-R*angle, shift_sign/R, 'finish reverse shift'),
            (R*math.pi/2, sign/R, 'forward turn toward target bay')]
        p = endpoint(ENTRY, arrival)
        parked_u = 8.5 if side == 'W' else 22.05
        radius = 35.
        angle = math.acos(1-.2/(2*radius))
        merge = [(radius*angle, -sign/radius, 'gentle forward shift to exact bay centre'),
                 (radius*angle, sign/radius, 'finish centred alignment'),
                 (abs(p[0]-parked_u)-2*radius*math.sin(angle), 0.,
                  'forward final alignment before wheel stop')]
        arrival += merge
        parked = endpoint(ENTRY, arrival)
        departure = [(-d, k, 'reverse centred alignment out of bay')
                     for d, k, _ in reversed(merge)]
        departure += [(-R*math.pi/2, sign/R, 'reverse quarter-turn into central aisle')]
        p = endpoint(parked, departure)
        shift = approach_u-p[0]
        angle = math.acos(1-abs(shift)/(2*R))
        turn_sign = 1 if shift < 0 else -1
        departure += [(R*angle, turn_sign/R, 'forward shift toward turnaround centre'),
                      (R*angle, -turn_sign/R, 'finish central shift')]
        p = endpoint(parked, departure)
        departure += [(14-p[1], 0., 'central turnaround approach')]
        departure += turn_controls(sign)
        departure += north_exit(endpoint(parked, departure))
    elif index == 1:
        arrival = entry_to_south(approach_u) + [
            (y+R-8.65, 0., 'drive past target bay'),
            (-R*math.pi/2, sign/R, 'reverse quarter-turn into bay')]
        p = endpoint(ENTRY, arrival)
        straight = abs(p[0]-parked_u)
        arrival += [(-straight, 0., 'reverse final alignment before wheel stop')]
        parked = endpoint(ENTRY, arrival)
        departure = [(straight, 0., 'forward out of bay'),
                     (R*math.pi/2, sign/R, 'forward turn into central aisle'),
                     (14-y-R, 0., 'central turnaround approach')]
        departure += turn_controls(sign)
        departure += north_exit(endpoint(parked, departure))
    else:
        arrival = entry_to_south(approach_u) + [(14-8.65, 0., 'central turnaround approach')]
        arrival += turn_controls(sign)
        p = endpoint(ENTRY, arrival)
        arrival += [(-(y-R-p[1]), 0., 'align north-facing for reverse parking'),
                    (-R*math.pi/2, -sign/R, 'reverse quarter-turn into bay')]
        p = endpoint(ENTRY, arrival)
        arrival += [(-abs(p[0]-parked_u), 0., 'reverse final alignment before wheel stop')]
        parked = endpoint(ENTRY, arrival)
        tangent_u = 15.3-sign*R
        departure = [(abs(tangent_u-parked_u), 0., 'forward out of bay'),
                     (R*math.pi/2, -sign/R, 'forward turn north')]
        departure += north_exit(endpoint(parked, departure))
    return arrival, parked, departure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    repo, candidate = args.repo.resolve(), args.candidate.resolve()
    sys.path.insert(0, str(repo))
    from map_engine.zones import _linear_paths, _Shape, _shape_inside, _polygons_overlap

    data = candidate.read_bytes()
    if sha(data) != args.expected_sha256:
        raise ValueError('Candidate does not match the explicitly requested SHA256')
    root = ET.fromstring(data)
    objects = {e.get('data-object-id'): e for e in root.iter() if e.get('data-object-id')}
    parents = {child: parent for parent in root.iter() for child in parent}

    def paths(node):
        cursor = node
        while cursor is not None:
            if cursor.get('transform'):
                raise ValueError('This audit does not silently ignore SVG transforms')
            cursor = parents.get(cursor)
        if node.tag.rsplit('}', 1)[-1] != 'path':
            raise ValueError('A scoped footprint must be a linear path')
        return [([uv(p) for p in poly], closed)
                for poly, closed in _linear_paths(node.get('d', ''))]

    def polygon(node):
        found = paths(node)
        if len(found) != 1 or not found[0][1]:
            raise ValueError('Expected one closed footprint')
        return found[0][0]

    def part(oid, name):
        found = [e for e in objects[oid].iter() if e.get('data-part') == name]
        if len(found) != 1:
            raise ValueError(f'Expected exactly one {oid}:{name}')
        return found[0]

    def expect_rect(poly, expected, label):
        corners = rect(*expected)
        if len(poly) != 4 or any(min(math.dist(p, q) for q in corners) > TOL for p in poly):
            raise ValueError(f'{label} differs from the reviewed design')

    floor_id = 'f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0'
    active_id = objects[floor_id].get('data-active-footprint-ref')
    if active_id != 'court-contour-drive-boundary':
        raise ValueError('Main floor does not designate the reviewed active drivable outline')
    active_node = next(e for e in root.iter() if e.get('id') == active_id)
    zone = polygon(active_node)
    if abs(bounds(zone)[3]-20.2) > TOL:
        raise ValueError('Active drivable outline does not end at V20.2')

    fixed_refs = [
        ('court61-service-strip', 'service-apron'),
        ('court-capacity-row-north', 'door-clear-strip'),
        ('court-capacity-row-north', 'north-edge-completion'),
        ('court-redesign-walk-network', 'north-connection'),
        ('court-contour-south-lawn', 'restored-lawn-footprint'),
        ('court-contour-south-lawn', 'south-direct-connector'),
    ]
    fixed = [(f'{oid}:{name}', polygon(part(oid, name))) for oid, name in fixed_refs]
    expect_rect(fixed[1][1], [8.19999, -.05, 25.99999, .7], '0.75 m north safety strip')
    if bounds(fixed[0][1])[2] > 4.55+TOL:
        raise ValueError('Service apron exceeds reviewed U4.55 edge')
    if bounds(fixed[4][1])[1] < 20.2-TOL:
        raise ValueError('New southern lawn starts north of the reviewed V20.2 line')

    # The user expressly reassigned U24.2..26 of the former east walk to the
    # parking court. Old connector nodes remain for unchanged outer anchors;
    # only the portions east of U26 remain physical pedestrian connectors.
    def clip_east(poly, u=26.):
        out = []
        for p, q in zip(poly, poly[1:]+poly[:1]):
            pin, qin = p[0] >= u, q[0] >= u
            if pin:
                out.append(p)
            if pin != qin:
                t = (u-p[0])/(q[0]-p[0])
                out.append((u, p[1]+t*(q[1]-p[1])))
        return out

    for name in ['east-north-connection', 'east-middle-connection']:
        poly = clip_east(polygon(part('court-redesign-walk-network', name)))
        if len(poly) < 3:
            raise ValueError('Expected an unchanged outer eastern connector')
        fixed.append((f'court-redesign-walk-network:{name}:retained-outer-part', poly))

    retired = [e for e in objects['court-redesign-walk-network'].iter()
               if e.get('data-part', '').startswith('retired-')]
    if len(retired) != 4 or any(e.get('fill', 'none') != 'none'
                               or e.get('stroke', 'none') != 'none' for e in retired):
        raise ValueError('Reviewed retired east/south walks or southern curb are still painted')

    # New curbs are closed filled polygons, not centreline strokes. Include
    # their entire base rectangles; decorative joints lie inside these bases.
    for side in ['W', 'E']:
        fixed.append((f'{ROW_IDS[side]}:rear-curb', polygon(part(ROW_IDS[side], 'rear-curb'))))
    southern_curbs = [e for e in objects['court-contour-south-lawn'].iter()
                      if e.get('data-part') == 'south-parking-curb']
    if len(southern_curbs) != 2:
        raise ValueError('Expected the two southern filled curb runs')
    for i, node in enumerate(southern_curbs):
        poly = polygon(node)
        if abs(bounds(poly)[1]-20.05)>TOL or abs(bounds(poly)[3]-20.2)>TOL:
            raise ValueError('Southern curb no longer has the reviewed driving edge V20.05')
        fixed.append((f'court-contour-south-lawn:south-parking-curb:{i}', poly))

    # Retained west service curb strokes, if any, are enclosed conservatively.
    # Invisible retired nodes do not remain physical barriers.
    old_curb = objects.get('c82651a6-37b9-4ed4-bbd7-f55e08f98948')
    if old_curb is not None:
        for i, node in enumerate(old_curb.iter()):
            if node.tag.rsplit('}', 1)[-1] != 'path' or node.get('stroke', 'none') == 'none':
                continue
            width = float(node.get('stroke-width', '0'))
            for poly, _ in paths(node):
                x0, y0, x1, y1 = bounds(poly)
                fixed.append((f'retained-west-service-curb:{i}',
                              rect(x0-width/2, y0-width/2, x1+width/2, y1+width/2)))

    bays, stops = {}, {}
    for side, oid in ROW_IDS.items():
        nodes = [e for e in objects[oid].iter() if e.get('data-part') == 'bay-surface']
        count = 2 if side == 'N' else 5
        if len(nodes) != count:
            raise ValueError(f'{side} count differs from the reviewed design')
        for node in nodes:
            index = int(node.get('data-bay-index'))
            key = f'{side}{index}'
            poly = polygon(node)
            expected = ([8.19999+8.9*(index-1), .7, 17.09999+8.9*(index-1), 3.3] if side == 'N'
                        else [4.55 if side == 'W' else 19.49999, 6.8+2.5*(index-1),
                              11.05 if side == 'W' else 25.99999, 6.8+2.5*index])
            expect_rect(poly, expected, key)
            bays[key] = poly
        stops[side] = [polygon(e) for e in objects[oid].iter()
                       if e.get('data-part') == 'wheel-stop']
        if len(stops[side]) != (0 if side == 'N' else 5):
            raise ValueError('Wheel-stop count changed from the reviewed geometry')

    # This additional conservative cap follows the actual east bay rear edge.
    # It excludes the historical base-floor protrusion near the roof; no
    # claimed route relies on it being driveable or on crossing the outer walk.
    east_limit = max(bounds(poly)[2] for key, poly in bays.items() if key.startswith('E'))
    zb = bounds(zone)
    fixed.append(('conservative-east-driving-limit-at-actual-bay-edge',
                  rect(east_limit, zb[1]-1, max(east_limit+1, zb[2]+1), zb[3]+1)))
    all_stops = [p for group in stops.values() for p in group]

    def overlap(a, b):
        aa, bb = bounds(a), bounds(b)
        if aa[2] <= bb[0]+TOL or bb[2] <= aa[0]+TOL or aa[3] <= bb[1]+TOL or bb[3] <= aa[1]+TOL:
            return False
        return _polygons_overlap(a, b, TOL)

    def inside(poly, container):
        return _shape_inside(_Shape([(poly, True, True)], 0., bounds(poly)), container)

    records, failures = [], []
    maximum_continuous_bound = 0.
    for key in bays:
        side, index = key[0], int(key[1:])
        arrival, parked, departure = (north_routes(index) if side == 'N'
                                       else side_routes(side, index))
        if not inside(body(parked), bays[key]):
            raise ValueError(f'{key}: final body does not fit its actual SVG bay')
        if side != 'N':
            bay_box = bounds(bays[key])
            if abs(parked[1]-(bay_box[1]+bay_box[3])/2)>TOL:
                raise ValueError(f'{key}: final vehicle is not on the bay centreline')
        forbidden = fixed + [(f'occupied:{k}', poly) for k, poly in bays.items() if k != key]
        for direction, start, controls in [('arrival', ENTRY, arrival), ('departure', parked, departure)]:
            pose, sample_count, bad = start, 0, []
            swept_bbox = [math.inf, math.inf, -math.inf, -math.inf]
            controls = [c for c in controls if abs(c[0]) > 1e-10]
            gears = [1 if d > 0 else -1 for d, _, _ in controls]
            changes = sum(a != b for a, b in zip(gears, gears[1:]))
            segments = []
            for segment, (distance, curvature, label) in enumerate(controls):
                if abs(curvature) > 1/R+1e-12:
                    raise ValueError('A radius tighter than the reviewed vehicle was used')
                count = max(1, math.ceil(abs(distance)/STEP))
                ds = abs(distance)/count
                # Bound speed of every corner of the 0.1 m expanded body per
                # unit rear-axle travel. A nearest sample is <= ds/2 away.
                corner_radius = math.hypot(FRONT+BODY_RESERVE, HALF_WIDTH+BODY_RESERVE)
                dynamic_bound = (1+corner_radius*abs(curvature))*ds/2+1e-8
                maximum_continuous_bound = max(maximum_continuous_bound, dynamic_bound)
                if dynamic_bound > CONTINUITY_PAD:
                    raise ValueError('Sample enclosures do not certify continuous travel')
                before = pose
                for step in range(count+1):
                    p = advance(before, distance*step/count, curvature)
                    envelope = body(p, BODY_RESERVE+CONTINUITY_PAD)
                    eb = bounds(envelope)
                    swept_bbox = [min(swept_bbox[0], eb[0]), min(swept_bbox[1], eb[1]),
                                  max(swept_bbox[2], eb[2]), max(swept_bbox[3], eb[3])]
                    hit = [name for name, obstacle in forbidden if overlap(envelope, obstacle)]
                    if not inside(envelope, zone):
                        hit.append('outside-active-drivable-outline')
                    # A low stop may lie beneath a vehicle overhang; tyres must
                    # never cross it. Clearance/height under a real car remains
                    # unverified. Front tyre boxes enclose all steering angles.
                    if all_stops:
                        for tyre in tyre_enclosures(p):
                            if any(overlap(tyre, obstacle) for obstacle in all_stops):
                                hit.append('tyre-crosses-wheel-stop')
                                break
                    if hit and len(bad) < 3:
                        bad.append({'segment': segment, 'sample': step, 'pose_uv_rad': p, 'hits': hit})
                    sample_count += 1
                pose = advance(before, distance, curvature)
                segments.append({'label': label, 'signed_distance_m': distance,
                                 'curvature_per_m': curvature, 'end_rear_axle_uv_rad': pose})
            if direction == 'departure' and (math.dist(pose[:2], (EXIT_U, 4.45)) > 1e-7
                                               or abs(math.sin(pose[2])) > 1e-8):
                raise ValueError(f'{key}: departure failed to reach the common inner mouth')
            record = {'bay': key, 'direction': direction, 'pass': not bad,
                      'start_rear_axle_uv_rad': start, 'end_rear_axle_uv_rad': pose,
                      'body_final_bbox_uv': bounds(body(parked)),
                      'swept_body_with_reserve_bbox_uv': swept_bbox,
                      'gear_changes': changes, 'samples': sample_count,
                      'distance_m': sum(abs(d) for d, _, _ in controls),
                      'reverse_distance_m': sum(-d for d, _, _ in controls if d < 0),
                      'segments': segments, 'failures': bad}
            records.append(record)
            print(f"{key} {direction}: {'PASS' if not bad else 'FAIL'}, {sample_count} poses", flush=True)
            failures += [{'bay': key, 'direction': direction, **b} for b in bad]

    report = {
        'result': 'PASS' if not failures else 'FAIL',
        'candidate_sha256': sha(data),
        'audit_script_sha256': sha(Path(__file__).read_bytes()),
        'polygon_library_sha256': sha((repo/'map_engine/zones.py').read_bytes()),
        'coordinate_frame': {'origin': ORIGIN, 'clockwise_angle_deg': 4.3, 'units': 'metres'},
        'vehicle': {'body_length_m': FRONT+BACK, 'body_width_m': 2*HALF_WIDTH,
                    'wheelbase_m': WHEELBASE, 'rear_overhang_m': BACK,
                    'front_overhang_m': FRONT-WHEELBASE,
                    'minimum_rear_axle_radius_m': R, 'mirrors_included': False,
                    'tyre_rectangle_m': [.6, .2], 'track_m': 1.5,
                    'front_tyre_steering_enclosure': 'circumcircle square for all steering angles'},
        'proof': {'body_clearance_reserve_m': BODY_RESERVE,
                  'constant_additional_continuity_enclosure_m': CONTINUITY_PAD,
                  'maximum_required_continuity_enclosure_m': maximum_continuous_bound,
                  'max_rear_axle_step_m': STEP, 'other_bays_fully_occupied': len(bays)-1,
                  'all_footprints_read_from_candidate': True,
                  'actual_active_drivable_outline_enforced': active_id,
                  'southern_grass_and_connector_forbidden_to_body': True,
                  'southern_filled_curb_driving_side_v': 20.05,
                  'east_conservative_driving_limit_u': east_limit,
                  'former_east_connector_scope': 'U24.2..26 explicitly reassigned by user; retained outer U>=26 is forbidden',
                  'north_safety_strip_forbidden_to_body': True,
                  'side_bay_vehicle_centres_used': True,
                  'second_side_bays_parked_forward_and_centred': True,
                  'wheel_stop_tyre_crossing_checked': True},
        'active_outline_bbox_uv': bounds(zone),
        'fixed_obstacles': [{'name': name, 'bbox_uv': bounds(poly)} for name, poly in fixed],
        'bay_count': len(bays), 'route_count': len(records),
        'routes_passed': sum(r['pass'] for r in records),
        'max_arrival_gear_changes': max(r['gear_changes'] for r in records if r['direction']=='arrival'),
        'max_departure_gear_changes': max(r['gear_changes'] for r in records if r['direction']=='departure'),
        'limitations': [
            'Ideal low-speed bicycle model with piecewise constant curvature; steering can change at rest.',
            'One 4.5 x 1.8 m passenger-car body; no mirrors, SUVs, vans, service or emergency vehicles.',
            'Each north arrival uses one uninterrupted reverse movement, without a preceding three-point turn.',
            'Lower side arrivals use a three-point turn; side bay 3 departures have one short alignment correction.',
            'Side bay 2 uses forward parking after a reverse approach and a gentle 0.20 m centring shift; departure uses three changes of travel direction.',
            'The shortened southern court changes the manoeuvres; this report does not transfer the older benchmark comfort finding.',
            'N1 faces east and needs a three-point turnaround after departure into the centre; N2 faces west and departs entirely forward.',
            'Existing road turn, traffic conflicts, pedestrians, visibility, gradients and vertical clearances are not simulated.',
            'Wheel stops are assumed low enough for bumper overhang; real vehicle underbody clearance remains unverified.',
            'This is a 2D capacity concept, not statutory compliance or accessibility certification.',
        ],
        'routes': records, 'failures': failures,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: report[k] for k in ['result', 'candidate_sha256', 'bay_count', 'route_count',
                                            'routes_passed', 'max_arrival_gear_changes',
                                            'max_departure_gear_changes', 'failures']}, indent=2))
    raise SystemExit(0 if not failures else 1)


if __name__ == '__main__':
    main()
