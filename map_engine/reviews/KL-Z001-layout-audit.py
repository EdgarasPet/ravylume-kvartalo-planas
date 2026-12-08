#!/usr/bin/env python3
"""Focused read-only acceptance of KL-Z001 4W + 6E + western A candidate.

Measures the actual SVG vertices and paint. This is a geometric drawing audit,
not a swept-path simulation or a certificate of regulatory compliance.
Only the requested JSON report is written; source, candidate and registry are
never changed. Python stdlib plus the existing local Map Engine.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from map_engine.geometry import transform_point  # noqa: E402
from map_engine.patches import _Document as ByteDocument, _is_definition  # noqa: E402
from map_engine.zones import (  # noqa: E402
    _Document, _boundary, _linear_paths, _numbers, _number,
    _shape, _shape_inside, _segment_inside, _area, validate_zone_change,
)

ORIGIN = (62.759, 271.847)
ANGLE = math.radians(4.3)
C, S = math.cos(ANGLE), math.sin(ANGLE)
TOL = 0.00005  # drawing-coordinate rounding, not a real-world construction tolerance
BASE = "f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0"
SERVICE = "court61-service-strip"
WALK = "court-redesign-walk-network"
WEST = "court-redesign-row-west"
EAST = "court-redesign-row-east"
ACCESSIBLE = "court-refined-accessible-a"
REMOVED = {"court-redesign-garden-west-north"}
SOUTH_GARDENS = {"court-redesign-garden-west-south", "court-redesign-garden-east-south"}
NORTHEAST = "court-redesign-garden-east-north"
ALLOWED_EXISTING = {BASE, SERVICE, WEST, EAST, NORTHEAST} | REMOVED | SOUTH_GARDENS


def sha(data):
    return hashlib.sha256(data).hexdigest()


def uv(point):
    x, y = point[0]-ORIGIN[0], point[1]-ORIGIN[1]
    return (C*x+S*y, -S*x+C*y)


def bbox(points):
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def points(document, node):
    tag = node.tag.rsplit("}", 1)[-1]
    if tag == "path":
        parts = _linear_paths(node.get("d", ""))
        if len(parts) != 1 or not parts[0][1]:
            raise ValueError("Measured surface must be one closed linear contour")
        raw = parts[0][0]
    elif tag == "polygon":
        values = _numbers(node.get("points", ""))
        if len(values) % 2:
            raise ValueError("Unpaired polygon coordinate")
        raw = list(zip(values[::2], values[1::2]))
    elif tag == "rect":
        x, y = _number(node.get("x", "0")), _number(node.get("y", "0"))
        w, h = _number(node.get("width", "0")), _number(node.get("height", "0"))
        if node.get("rx") or node.get("ry"):
            raise ValueError("A bay footprint must have rectangular corners")
        raw = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
    else:
        raise ValueError(f"Unsupported measured surface: {tag}")
    result = [transform_point(document.contexts[node][0], point) for point in raw]
    if len(result) > 1 and math.dist(result[0], result[-1]) < TOL:
        result.pop()
    return result


def rectangle(document, node, *, allow_unpainted=False):
    world = points(document, node)
    if len(world) != 4:
        raise ValueError(f"Expected four rectangular corners, found {len(world)}")
    local = [uv(point) for point in world]
    bounds = bbox(local)
    corners = [(bounds[0], bounds[1]), (bounds[2], bounds[1]),
               (bounds[2], bounds[3]), (bounds[0], bounds[3])]
    if any(min(math.dist(point, corner) for corner in corners) > TOL for point in local):
        raise ValueError("Surface is not rectangular in the actual 4.3° courtyard axes")
    if len({min(range(4), key=lambda i: math.dist(point, corners[i])) for point in local}) != 4:
        raise ValueError("Rectangle has repeated corners")
    style = document.contexts[node][1]
    if not allow_unpainted and (style.get("fill", "black") == "none" or not document.contexts[node][3] or document.contexts[node][4] <= 0):
        raise ValueError("A measured bay/transfer surface must actually be visible and filled")
    return {"uv_bbox": bounds, "u_size_m": bounds[2]-bounds[0], "v_size_m": bounds[3]-bounds[1],
            "world_points": world}


def near(actual, expected):
    return len(actual) == len(expected) and max(abs(a-b) for a, b in zip(actual, expected)) <= TOL


def rectangular_overlap(first, second):
    """Strict area overlap of already-proved rectangles in the same UV axes.

    The source is rounded to six decimal world coordinates. Shared edges can
    differ by sub-micrometre projection error; distinguish that from a real
    intrusion using the stated drawing-coordinate tolerance.
    """
    a, b = bbox([uv(point) for point in first]), bbox([uv(point) for point in second])
    overlap = [min(a[2], b[2])-max(a[0], b[0]), min(a[3], b[3])-max(a[1], b[1])]
    return min(overlap) > TOL


def boxes_overlap(a, b):
    return min(min(a[2], b[2])-max(a[0], b[0]), min(a[3], b[3])-max(a[1], b[1])) > TOL


def world_rectangle(bounds):
    return [(ORIGIN[0]+C*u-S*v, ORIGIN[1]+S*u+C*v) for u, v in
            [(bounds[0], bounds[1]), (bounds[2], bounds[1]), (bounds[2], bounds[3]), (bounds[0], bounds[3])]]


def polygon_contains(container, subject):
    return all(_segment_inside(a, b, container, TOL) for a, b in zip(subject, subject[1:]+subject[:1]))


def has_paint(shape):
    return shape is not None and (shape.radius > 0 or any(filled for _, _, filled in shape.parts))


def paint_uv_bounds(record, shape):
    """Use exact butt/square rectangles for the candidate's straight kerbs.

    A disk-expanded centerline would incorrectly extend a butt cap beyond its
    endpoint. Other supported paint keeps the engine's conservative envelope.
    """
    style = record.style
    if (record.element.tag.rsplit('}', 1)[-1] == 'path'
            and style.get('fill', 'black') == 'none' and style.get('stroke', 'none') != 'none'
            and style.get('stroke-linecap', 'butt') in {'butt', 'square'}):
        try:
            paths = _linear_paths(record.element.get('d', ''))
        except ValueError:
            paths = []
        if len(paths) == 1 and not paths[0][1] and len(paths[0][0]) == 2:
            a, b = paths[0][0]
            length = math.dist(a, b)
            if length:
                dx, dy = (b[0]-a[0])/length, (b[1]-a[1])/length
                half = _number(style.get('stroke-width', '1'))/2
                extension = half if style.get('stroke-linecap') == 'square' else 0.
                a = (a[0]-dx*extension, a[1]-dy*extension)
                b = (b[0]+dx*extension, b[1]+dy*extension)
                painted = [(p[0]-dy*half*sign, p[1]+dx*half*sign) for p in (a, b) for sign in (-1, 1)]
                return bbox([uv(transform_point(record.matrix, point)) for point in painted])
    bounds = bbox([uv(point) for polygon, _, _ in shape.parts for point in polygon])
    return [bounds[0]-shape.radius, bounds[1]-shape.radius, bounds[2]+shape.radius, bounds[3]+shape.radius]


def parts(document, identity, part):
    return [node for node in document.resolve(identity).iter() if node.get("data-part") == part]


def one_part(document, identity, part):
    found = parts(document, identity, part)
    if len(found) != 1:
        raise ValueError(f"{identity}/{part}: expected one actual SVG shape, found {len(found)}")
    return found[0]


def raw_definitions(document):
    return {node.attributes['id']: document.fragment(node) for node in document.nodes
            if node.attributes.get('id') and _is_definition(node)}


def signature_key(document, record):
    return repr(document.signature(record))


def audit(before_bytes, candidate_bytes, registry):
    result = {"schema": "ravylume.courtyard-v2.acceptance.v1", "ok": False,
              "baseline_hash": sha(before_bytes), "candidate_hash": sha(candidate_bytes),
              "frame": {"origin": ORIGIN, "angle_deg": 4.3, "units": "metres", "rounding_tolerance_m": TOL},
              "checks": [], "metrics": {}, "warnings": [],
              "limits": ["Actual drawn metric geometry; not surveyed site dimensions.",
                         "No vehicle swept-path, gradient, utility, accessibility or regulatory certification.",
                         "Intentional parking background/bay/marking overlays are excluded from functional overlap conflicts."]}

    def check(name, passed, **details):
        result['checks'].append({'name': name, 'ok': bool(passed), **details})

    old, new = _Document(before_bytes), _Document(candidate_bytes)
    old_raw, new_raw = ByteDocument(before_bytes), ByteDocument(candidate_bytes)
    zone = next(zone for zone in registry['zones'] if zone['id'] == 'small-courtyard')
    boundary = _boundary(old, zone)
    check('fixed_work_boundary', boundary == _boundary(new, zone))

    anchors = zone.get('protected_object_ids', [])
    changed_anchors = [identity for identity in anchors if old.anchor_signature(identity) != new.anchor_signature(identity)]
    check('all_22_protected_anchors', len(anchors) == 22 and not changed_anchors,
          checked_count=len(anchors), changed=changed_anchors)
    raw_anchors_changed = [identity for identity in anchors
                           if old_raw.fragment(old_raw.resolve(identity)) != new_raw.fragment(new_raw.resolve(identity))]
    check('protected_anchor_fragments_unchanged', not raw_anchors_changed, changed=raw_anchors_changed)
    connections = zone.get('connections', [])
    changed_connections = [port['id'] for port in connections if
                           old.reference_geometry_signature(port['geometry_ref']) !=
                           new.reference_geometry_signature(port['geometry_ref'])]
    check('all_5_connections_fixed', len(connections) == 5 and not changed_connections,
          checked_count=len(connections), changed=changed_connections)
    old_footprint = one_part(old, BASE, 'court-footprint')
    new_footprint = one_part(new, BASE, 'court-footprint')
    check('court_footprint_unchanged', points(old, old_footprint) == points(new, new_footprint)
          and old.contexts[old_footprint][0] == new.contexts[new_footprint][0])
    check('walk_network_byte_identical', old_raw.fragment(old_raw.resolve(WALK)) == new_raw.fragment(new_raw.resolve(WALK)))
    old_defs, new_defs = raw_definitions(old_raw), raw_definitions(new_raw)
    changed_defs = sorted(identity for identity in old_defs.keys() | new_defs.keys() if old_defs.get(identity) != new_defs.get(identity))
    check('all_definitions_byte_identical', not changed_defs, baseline_count=len(old_defs), candidate_count=len(new_defs), changed=changed_defs)

    bin_nodes = set(list(old.resolve(SERVICE))[7:31])
    if len(bin_nodes) != 24 or any(node.tag.rsplit('}', 1)[-1] != 'polygon' for node in bin_nodes):
        raise ValueError('Baseline six-bin inventory no longer matches the known 24 original polygons')
    old_bins = Counter(signature_key(old, record) for record in old.records if record.element in bin_nodes)
    new_service = Counter(signature_key(new, record) for record in new.records if record.owner == SERVICE)
    missing_bins = old_bins-new_service
    duplicate_bins = sum(max(0, new_service[key]-count) for key, count in old_bins.items())
    check('six_bins_24_primitives_preserved', not missing_bins and not duplicate_bins,
          expected_primitives=sum(old_bins.values()), missing=sum(missing_bins.values()), duplicates=duplicate_bins)

    old_ids, new_ids = set(old_raw.objects), set(new_raw.objects)
    removed, added = old_ids-new_ids, new_ids-old_ids
    modified = {identity for identity in old_ids & new_ids if
                old_raw.fragment(old_raw.objects[identity]) != new_raw.fragment(new_raw.objects[identity])}
    check('native_changes_scoped', removed == REMOVED and not (modified-ALLOWED_EXISTING),
          unexpected_modified=sorted(modified-ALLOWED_EXISTING), removed=sorted(removed), added=sorted(added))
    result['metrics']['native_objects'] = {'before': len(old_ids), 'after': len(new_ids),
                                         'unchanged': len((old_ids & new_ids)-modified),
                                         'modified': len(modified), 'removed': len(removed), 'added': len(added)}

    bay_geometry = []
    parking_surfaces = []
    row_rects = {}
    expected_rows = [(WEST, 4, 8., 13., 10.5, 2.5), (EAST, 6, 19.2, 24.2, 5.5, 2.5)]
    for identity, count, u0, u1, v0, width in expected_rows:
        actual = sorted([rectangle(new, node) for node in parts(new, identity, 'bay-surface')], key=lambda item: item['uv_bbox'][1])
        matches = len(actual) == count and all(near(item['uv_bbox'], [u0, v0+i*width, u1, v0+(i+1)*width]) for i, item in enumerate(actual))
        check(identity+'_actual_bays', matches, actual_count=len(actual), expected_count=count,
              dimensions_m=[[item['v_size_m'], item['u_size_m']] for item in actual])
        whole = rectangle(new, one_part(new, identity, 'parking-surface'))
        check(identity+'_row_surface', near(whole['uv_bbox'], [u0, v0, u1, v0+count*width]), actual_uv_bbox=whole['uv_bbox'])
        row_rects[identity] = whole
        parking_surfaces.append((identity, whole['world_points']))
        bay_geometry.extend((identity+':'+str(i+1), item['world_points']) for i, item in enumerate(actual))
        result['metrics'][identity] = actual

    accessible_specs = [('bay-surface', [8., 7., 13.2, 10.5]),
                        ('accessible-side-transfer', [8., 5.5, 13.2, 7.]),
                        ('accessible-rear-transfer', [5., 5.5, 8., 10.5]),
                        ('accessible-envelope', [5., 5.5, 13.2, 10.5])]
    access = {}
    for part, expected in accessible_specs:
        measured = rectangle(new, one_part(new, ACCESSIBLE, part),
                             allow_unpainted=part in {'accessible-rear-transfer', 'accessible-envelope'})
        check(part+'_actual_dimensions', near(measured['uv_bbox'], expected),
              actual_uv_bbox=measured['uv_bbox'], dimensions_uv_m=[measured['u_size_m'], measured['v_size_m']])
        access[part] = measured
    bay_geometry.append((ACCESSIBLE, access['bay-surface']['world_points']))
    # The rear is an unpainted functional reference over existing paving,
    # not a new parking surface that may cover the protected pedestrian route.
    parking_surfaces.extend((ACCESSIBLE+':'+part, access[part]['world_points'])
                            for part in ('bay-surface', 'accessible-side-transfer'))
    result['metrics']['accessible_a'] = access
    check('11_actual_bays', len(bay_geometry) == 11, actual_count=len(bay_geometry))

    bay_conflicts = [(a_id, b_id) for i, (a_id, a) in enumerate(bay_geometry)
                    for b_id, b in bay_geometry[i+1:] if rectangular_overlap(a, b)]
    transfers = [(part, access[part]['world_points']) for part in ('accessible-side-transfer', 'accessible-rear-transfer')]
    transfer_conflicts = [(bay_id, part) for bay_id, bay in bay_geometry for part, polygon in transfers
                         if rectangular_overlap(bay, polygon)]
    check('bays_and_transfer_spaces_do_not_overlap', not bay_conflicts and not transfer_conflicts,
          bay_conflicts=bay_conflicts, transfer_conflicts=transfer_conflicts)

    walks = []
    for record in new.records:
        if record.owner == WALK:
            shape = _shape(record)
            if shape and any(filled for _, _, filled in shape.parts):
                # Fail closed if a protected walk ceases to be an actual
                # rectangle; never compare a concave outline by bbox alone.
                measured = rectangle(new, record.element)
                walks.append((record.element.get('data-part') or str(record.key), measured['world_points']))
    walk_conflicts = [(identity, part) for identity, surface in parking_surfaces for part, path in walks
                      if rectangular_overlap(surface, path)]
    check('parking_envelopes_do_not_overlap_fixed_walks', not walk_conflicts, conflicts=walk_conflicts)

    rear = access['accessible-rear-transfer']['uv_bbox']
    rear_references_unpainted = all(not has_paint(_shape(record)) for record in new.records
                                   if record.owner == ACCESSIBLE and record.element.get('data-part') in
                                   {'accessible-rear-transfer', 'accessible-envelope'})
    service_surface = points(new, one_part(new, SERVICE, 'service-apron'))
    west_walk = points(new, one_part(new, WALK, 'west-walk'))
    service_slice = world_rectangle([5., 5.5, 6.2, 10.5])
    walk_slice = world_rectangle([6.2, 5.5, 8., 10.5])
    rear_supported = polygon_contains(service_surface, service_slice) and polygon_contains(west_walk, walk_slice)
    a_rear_paint = []
    for record in new.records:
        if record.owner == ACCESSIBLE:
            shape = _shape(record)
            if has_paint(shape) and boxes_overlap(paint_uv_bounds(record, shape), rear):
                a_rear_paint.append(record.element.get('data-part'))
    check('shared_rear_uses_existing_paving_without_new_paint',
          rear_references_unpainted and rear_supported and not a_rear_paint,
          existing_surface_support=rear_supported, functional_references_unpainted=rear_references_unpainted,
          new_paint_intrusions=a_rear_paint, rear_area_m2=abs(_area(access['accessible-rear-transfer']['world_points'])))
    result['metrics']['shared_rear'] = {
        'width_m': access['accessible-rear-transfer']['u_size_m'],
        'length_m': access['accessible-rear-transfer']['v_size_m'],
        'service_apron_area_m2': abs(_area(service_slice)), 'fixed_walk_area_m2': abs(_area(walk_slice)),
        'conditional': True,
        'note': 'Shares the unchanged existing pedestrian route and bin approach. Flush levels, gradients, shared use and real-world accessibility still require confirmation.'}
    result['warnings'].append({'code': 'shared_rear_conditional', 'message': result['metrics']['shared_rear']['note']})

    # The southern groups are now flush pavement, not inherited shrub caps.
    south = {}
    for identity, expected in [('court-redesign-garden-west-south', [8., 20.5, 13., 21.2]),
                               ('court-redesign-garden-east-south', [19.2, 20.5, 24.2, 21.2])]:
        node = one_part(new, identity, 'end-disembark-surface')
        measured = rectangle(new, node)
        own_records = [record for record in new.records if record.owner == identity and has_paint(_shape(record))]
        check(identity+'_flat_reserve', near(measured['uv_bbox'], expected)
              and measured['v_size_m'] >= .6-TOL and len(own_records) == 1
              and new.contexts[node][1].get('stroke', 'none') == 'none',
              actual_uv_bbox=measured['uv_bbox'], continuous_surface_width_m=measured['v_size_m'])
        south[identity] = measured

    # Inspect the actual fixed line paint as well as local physical objects.
    # In particular the protected transverse kerb starts at U13, V21.125.
    # A west reserve extended to U13.2 would collide even if later fill hid it.
    obstacles = []
    service_primitives = set(list(new.resolve(SERVICE))[1:31])
    for record in new.records:
        part = record.element.get('data-part', '')
        physical = (record.owner == WALK and record.style.get('stroke', 'none') != 'none'
                    or record.owner == SERVICE and record.element in service_primitives
                    or part in {'wheel-stop', 'garden-footprint', 'low-groundcover', 'low-shrub'})
        if physical:
            shape = _shape(record)
            if has_paint(shape):
                obstacles.append((record.owner, part or str(record.key), paint_uv_bounds(record, shape)))
    south_conflicts = [(identity, owner, part) for identity, measured in south.items()
                       for owner, part, bounds in obstacles if boxes_overlap(measured['uv_bbox'], bounds)]
    rear_conflicts = [(owner, part) for owner, part, bounds in obstacles if boxes_overlap(rear, bounds)]
    check('southern_reserves_clear_of_actual_fixed_kerbs_and_obstacles', not south_conflicts,
          conflicts=south_conflicts, minimum_continuous_width_m=min(value['v_size_m'] for value in south.values()))
    check('shared_rear_clear_of_drawn_obstacles', not rear_conflicts, conflicts=rear_conflicts)
    result['metrics']['southern_reserves'] = south

    relevant = {WEST, EAST, ACCESSIBLE, NORTHEAST} | SOUTH_GARDENS
    outside = []
    paint_outside_own_surface = []
    own_envelopes = {WEST: row_rects[WEST]['uv_bbox'], EAST: row_rects[EAST]['uv_bbox'],
                     ACCESSIBLE: [8., 5.5, 13.2, 10.5], NORTHEAST: [19.2, .7, 24.2, 4.9],
                     'court-redesign-garden-west-south': [8., 20.5, 13., 21.2],
                     'court-redesign-garden-east-south': [19.2, 20.5, 24.2, 21.2]}
    paint_boxes = {WEST: [], EAST: []}
    for record in new.records:
        if record.owner not in relevant:
            continue
        shape = _shape(record)
        if shape is None:
            continue
        if not _shape_inside(shape, boundary):
            outside.append({'object_id': record.owner, 'part': record.element.get('data-part'), 'record': record.key})
        if not has_paint(shape):
            continue
        painted = paint_uv_bounds(record, shape)
        envelope = own_envelopes[record.owner]
        if (painted[0] < envelope[0]-TOL or painted[1] < envelope[1]-TOL
                or painted[2] > envelope[2]+TOL or painted[3] > envelope[3]+TOL):
            paint_outside_own_surface.append({'object_id': record.owner, 'part': record.element.get('data-part'),
                                             'uv_paint_bounds': painted, 'surface_bounds': envelope})
        if record.owner in paint_boxes:
            paint_boxes[record.owner].append(painted)
    check('new_parking_garden_and_reserve_paint_inside_zone', not outside, outside=outside)
    check('markings_kerbs_and_plants_stay_in_own_envelopes', not paint_outside_own_surface,
          outside=paint_outside_own_surface,
          note='Includes stroke/cap/join envelopes; adjacent fixed walks and parking/transfer spaces stay clear.')
    nominal_aisle = row_rects[EAST]['uv_bbox'][0]-row_rects[WEST]['uv_bbox'][2]
    painted_aisle = min(box[0] for box in paint_boxes[EAST])-max(box[2] for box in paint_boxes[WEST])
    check('6_2m_row_aisle', abs(nominal_aisle-6.2) <= TOL and painted_aisle >= 6.2-TOL,
          surface_width_m=nominal_aisle, conservative_paint_clear_m=painted_aisle)
    a_clear = row_rects[EAST]['uv_bbox'][0]-access['bay-surface']['uv_bbox'][2]
    a_paint_front = max(paint_uv_bounds(record, _shape(record))[2] for record in new.records
                        if record.owner == ACCESSIBLE and has_paint(_shape(record)))
    a_paint_clear = min(box[0] for box in paint_boxes[EAST])-a_paint_front
    check('6_0m_minimum_aisle_at_accessible_bay', abs(a_clear-6.) <= TOL and a_paint_clear >= 6.-TOL,
          surface_width_m=a_clear, conservative_paint_clear_m=a_paint_clear)
    result['metrics']['aisle_m'] = {'surface': nominal_aisle, 'conservative_paint_clear': painted_aisle}
    result['metrics']['aisle_at_a_m'] = {'surface': a_clear, 'conservative_paint_clear': a_paint_clear}

    common_marks = []
    for owner, part in ((WEST, 'separator'), (ACCESSIBLE, 'accessible-marking')):
        for node in parts(new, owner, part):
            rect = rectangle(new, node)
            b = rect['uv_bbox']
            if b[2]-b[0] > 4 and b[3]-b[1] < .2 and b[1] <= 10.5+TOL and b[3] >= 10.5-TOL:
                common_marks.append(b)
    mark_width = max(b[3] for b in common_marks)-min(b[1] for b in common_marks) if common_marks else None
    check('shared_a_w_marking_is_0_12m', mark_width is not None and abs(mark_width-.12) <= TOL,
          actual_width_m=mark_width)

    expected_ne = [(19.2,.7), (24.2,.7), (24.2,4.9), (20.,4.9), (19.2,4.1)]
    ne_points = points(new, one_part(new, NORTHEAST, 'garden-footprint'))
    ne_uv = [uv(point) for point in ne_points]
    check('northeast_garden_actual_contour', len(ne_uv) == len(expected_ne)
          and all(near(point, expected) for point, expected in zip(ne_uv, expected_ne)),
          actual_area_m2=abs(_area(ne_points)))
    def green_areas(document):
        values = {}
        for identity in ALLOWED_EXISTING:
            if identity not in document.objects:
                continue
            for node in document.resolve(identity).iter():
                part = node.get('data-part', '')
                if part == 'garden-footprint' or part.startswith('service-garden-'):
                    values[identity+':'+part] = abs(_area(points(document, node)))
        return values
    old_green, new_green = green_areas(old), green_areas(new)
    old_caps = sum(value for key, value in old_green.items() if not key.startswith(SERVICE+':'))
    new_caps = sum(value for key, value in new_green.items() if not key.startswith(SERVICE+':'))
    result['metrics']['local_green_areas_m2'] = {
        'baseline_footprints': old_green, 'candidate_footprints': new_green,
        'baseline_four_caps': old_caps, 'candidate_northeast_garden': new_caps,
        'changed_field_delta': new_caps-old_caps,
        'baseline_local_total_including_service': sum(old_green.values()),
        'candidate_local_total_including_service': sum(new_green.values()),
        'scope': 'Only actual local garden footprints, counted once. Unchanged outer lawns and canopy/paint overlays are excluded.'}
    check('green_areas_measured_from_actual_footprints', abs(new_caps-20.68) <= .001
          and abs(old_caps-25.82) <= .001, baseline_caps_m2=old_caps, candidate_ne_m2=new_caps)

    engine = validate_zone_change(before_bytes, candidate_bytes, registry, {'zone_id': 'KL-Z001'})
    check('ordinary_engine_zone_guards', engine['ok'], errors=engine['errors'])
    result['warnings'].extend(engine['warnings'])
    stale_members = sorted(set(zone.get('object_ids', []))-new_ids)
    check('zone_member_list_matches_candidate', not stale_members and ACCESSIBLE in zone.get('object_ids', []),
          missing_ids=stale_members, accessible_id_registered=ACCESSIBLE in zone.get('object_ids', []),
          note='Engine treats object_ids as declarative membership; update it before the final policy-bound draft/approval.')
    result['ok'] = all(check['ok'] for check in result['checks'])
    result['passed_checks'] = sum(check['ok'] for check in result['checks'])
    result['total_checks'] = len(result['checks'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        registry_bytes = (REPO/'map_engine/registry.json').read_bytes()
        result = audit(args.baseline.read_bytes(), args.candidate.read_bytes(), json.loads(registry_bytes))
        result.update(baseline=str(args.baseline.resolve()), candidate=str(args.candidate.resolve()),
                      registry_hash=sha(registry_bytes))
    except Exception as error:
        result = {'ok': False, 'fatal_error': type(error).__name__+': '+str(error),
                  'candidate': str(args.candidate.resolve()), 'baseline': str(args.baseline.resolve())}
    output = args.output.resolve()
    protected = {args.candidate.resolve(), args.baseline.resolve(), (REPO/'planas/map.svg').resolve(),
                 (REPO/'map_engine/registry.json').resolve()}
    if output in protected or not output.is_relative_to((REPO/'.map-work').resolve()):
        parser.error('Report output must be a separate file inside the repository .map-work directory')
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({'ok': result['ok'], 'passed': result.get('passed_checks'), 'total': result.get('total_checks'),
                      'candidate_hash': result.get('candidate_hash'), 'report': str(output),
                      'failed': [check for check in result.get('checks', []) if not check['ok']],
                      'fatal_error': result.get('fatal_error')}, ensure_ascii=False, indent=2))
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
