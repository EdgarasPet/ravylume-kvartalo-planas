"""Zone policy gates exercise the real draft/check/apply/rollback path.

All mutations use temporary fixtures. Production assertions are read-only.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from map_engine import patches
from map_engine.validation import validate_map
from map_engine.zones import (load_zones, public_zones_payload, resolve_zones,
                              validate_zone_change, validate_zone_metadata)

NS = "http://www.w3.org/2000/svg"
REPO = Path(__file__).resolve().parents[1]


def group(identity, shape):
    return (f'<g data-object-id="{identity}" data-name="Fixture {identity}" data-kind="surface" '
            f'data-source-status="proposal" data-source="TEST ONLY geometric fixture">{shape}</g>')


SVG = ('<svg xmlns="'+NS+'" viewBox="-10 -10 50 50"><defs>'
       '<path id="zone-boundary" d="M0 0H12V12H8V4H4V12H0Z"/>'
       '<path id="entry" d="M0 1L0 3"/>'
       '<clipPath id="building-clip"><rect x="1" y="6" width="2" height="2"/></clipPath>'
       '<pattern id="pavers" patternUnits="userSpaceOnUse" width="1" height="1"><rect width="1" height="1" fill="#ddd"/></pattern>'
       '</defs><g id="map-drawing">'
       + group('road', '<rect x="-10" y="-10" width="40" height="40" fill="url(#pavers)"/>')
       + group('mutable', '<path id="mutable-path" d="M1 1H2V2H1Z" fill="#aaa"/>')
       + '<g id="building-parent">'
       + group('building', '<path d="M1 6H3V8H1Z" fill="#555" clip-path="url(#building-clip)"/>')
       + '</g></g></svg>').encode()


def registry():
    return {"source": {"path": "planas/map.svg"}, "objects": {}, "materials": [], "constraints": [],
            "zones": [{"id": "test-zone", "code": "T-Z001", "name": "Bandymo kiemas", "bbox": [-1, -1, 13, 13],
                       "boundary_ref": "zone-boundary", "enforcement": "required",
                       "protected_object_ids": ["road", "building"], "protected_footprint_ids": ["building"],
                       "connections": [{"id": "west", "geometry_ref": "entry", "mode": "vehicle", "status": "proposal"}],
                       "address_anchor": {"label": "", "status": "needs-verification"}}]}


def replace_attribute(data, identity, attribute, value, *, object_id=False):
    root = ET.fromstring(data)
    node = next(node for node in root.iter() if node.get("data-object-id" if object_id else "id") == identity)
    node.set(attribute, value)
    return ET.tostring(root)


def add(data, shape, *, before_building=False):
    root = ET.fromstring(data)
    layer = next(node for node in root.iter() if node.get("id") == "map-drawing")
    node = ET.fromstring(f'<svg xmlns="{NS}">{group("new", shape)}</svg>')[0]
    if before_building:
        layer.insert(2, node)
    else:
        layer.append(node)
    return ET.tostring(root)


class ZoneGeometryTests(unittest.TestCase):
    def report(self, after, *, request=None, rules=None, before=SVG):
        return validate_zone_change(before, after, rules or registry(), {"zone_id": "T-Z001"} if request is None else request)

    def assertCode(self, report, code):
        self.assertFalse(report["ok"], report)
        self.assertIn(code, {error["code"] for error in report["errors"]}, report)

    def test_resolved_boundary_uses_svg_and_world_transform_not_registry_bbox(self):
        data = replace_attribute(SVG, 'zone-boundary', 'transform', 'translate(2 3) rotate(90)')
        card = resolve_zones(data, registry())[0]
        self.assertEqual(card['search_bbox'], [-1, -1, 13, 13])
        for actual, expected in zip(card['bbox'], [-10, 3, 2, 15]):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(card['area_m2'], 112.)
        self.assertEqual(card['boundary_kind'], 'work-area')
        self.assertIn('M2 3', card['boundary']['d'])
        self.assertEqual(card['address_status_label'], 'Adresas tikslinamas')

    def test_bbox_search_windows_do_not_become_editing_polygons(self):
        rules = {'zones': [{'id': 'view', 'name': 'Peržiūra', 'bbox': [0, 0, 12, 12]}]}
        self.assertIsNone(resolve_zones(SVG, rules)[0]['boundary'])
        rules['zones'][0]['enforcement'] = 'required'
        self.assertCode(validate_zone_metadata(SVG, rules), 'zone_boundary')

    def test_valid_edit_and_code_resolution_do_not_confuse_base_road_with_exclusion(self):
        report = self.report(add(SVG, '<path d="M1 3H2V3.5H1Z" fill="#bbb"/>'))
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['selected_zone_id'], 'test-zone')
        self.assertEqual(report['affected_zone_ids'], ['test-zone'])

    def test_bbox_inside_but_in_concave_notch_fails(self):
        self.assertCode(self.report(add(SVG, '<rect x="5" y="5" width="1" height="1"/>')), 'zone_outside_boundary')

    def test_vertices_inside_but_segment_bridges_concavity_fails(self):
        self.assertCode(self.report(add(SVG, '<polygon points="2,8 10,8 6,2"/>')), 'zone_outside_boundary')

    def test_required_zone_cannot_be_bypassed_by_omitting_zone_id(self):
        after = add(SVG, '<rect x="1" y="3" width="1" height=".5"/>')
        self.assertCode(self.report(after, request={}), 'zone_required')

    def test_removal_or_movement_out_of_zone_still_requires_declared_scope(self):
        after = replace_attribute(SVG, 'mutable-path', 'd', 'M21 21H22V22H21Z')
        self.assertCode(self.report(after, request={}), 'zone_required')
        self.assertCode(self.report(after), 'zone_outside_boundary')

    def test_unrelated_edit_outside_pilot_keeps_ordinary_workflow(self):
        report = self.report(add(SVG, '<rect x="21" y="21" width="1" height="1"/>'), request={})
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['affected_zone_ids'], [])

    def test_unknown_zone_is_rejected(self):
        self.assertCode(self.report(SVG, request={'zone_id': 'invented'}), 'zone_selection')

    def test_boundary_deletion_curve_crossing_and_required_unknown_policy_fail_closed(self):
        self.assertCode(self.report(replace_attribute(SVG, 'zone-boundary', 'd', 'M0 0H13V12H0Z')), 'zone_boundary_locked')
        for d in ('M0 0Q6 10 12 0L12 12L0 12Z', 'M0 0L12 12L0 12L12 0Z', 'M0 0L12 0L12 12'):
            with self.subTest(d=d):
                self.assertFalse(validate_zone_metadata(replace_attribute(SVG, 'zone-boundary', 'd', d), registry())['ok'])
        rules = registry()
        rules['zones'][0]['policy_ids'] = ['unknown']
        rules['zone_policies'] = [{'id': 'unknown', 'type': 'unimplemented', 'enforcement': 'required'}]
        self.assertCode(validate_zone_metadata(SVG, rules), 'unsupported_required_zone_policy')

    def test_anchor_geometry_is_global_and_inherited_transform_is_locked(self):
        after = replace_attribute(SVG, 'building-parent', 'transform', 'translate(1 0)')
        self.assertCode(self.report(after, request={}), 'zone_anchor_locked')
        after = replace_attribute(SVG, 'road', 'transform', 'translate(0 1)', object_id=True)
        self.assertCode(self.report(after, request={}), 'zone_anchor_locked')

    def test_anchor_colour_can_change_without_moving_geometry(self):
        root = ET.fromstring(SVG)
        building = next(node for node in root.iter() if node.get('data-object-id') == 'building')
        building[0].set('fill', '#666')
        report = self.report(ET.tostring(root))
        self.assertTrue(report['ok'], report)

    def test_changed_clip_definition_cannot_resize_protected_anchor(self):
        root = ET.fromstring(SVG)
        clip = next(node for node in root.iter() if node.get('id') == 'building-clip')
        clip[0].set('width', '1')
        self.assertCode(self.report(ET.tostring(root)), 'zone_anchor_locked')

    def test_hidden_connection_cannot_be_moved_by_definition_only_edit(self):
        self.assertCode(self.report(replace_attribute(SVG, 'entry', 'd', 'M1 1L1 3'), request={}), 'zone_connection_locked')
        self.assertCode(self.report(replace_attribute(SVG, 'entry', 'transform', 'translate(1 0)'), request={}), 'zone_connection_locked')

    def test_connection_part_reference_is_unique_and_preserved(self):
        root = ET.fromstring(SVG)
        path = next(node for node in root.iter() if node.get('id') == 'mutable-path')
        path.set('data-part', 'entry')
        rules = registry()
        rules['zones'][0]['connections'] = [{'id': 'port', 'geometry_ref': {'object_id': 'mutable', 'data_part': 'entry'}, 'status': 'proposal'}]
        before = ET.tostring(root)
        self.assertTrue(validate_zone_metadata(before, rules)['ok'])
        path.set('d', 'M1 1H3V2H1Z')
        self.assertCode(self.report(ET.tostring(root), before=before, rules=rules), 'zone_connection_locked')
        root = ET.fromstring(before)
        owner = next(node for node in root.iter() if node.get('data-object-id') == 'mutable')
        owner.append(copy.deepcopy(owner[0])); owner[-1].attrib.pop('id')
        self.assertCode(validate_zone_metadata(ET.tostring(root), rules), 'zone_reference')

    def test_new_overpaint_is_blocked_but_underpainting_is_not_covering(self):
        shape = '<rect x="1.5" y="6.5" width="1" height="1" fill="#eee"/>'
        self.assertCode(self.report(add(SVG, shape)), 'zone_protected_footprint')
        report = self.report(add(SVG, shape, before_building=True))
        self.assertTrue(report['ok'], report)

    def test_remove_readd_z_order_cannot_hide_anchor_with_unchanged_overlay(self):
        before = add(SVG, '<rect x="1.5" y="6.5" width="1" height="1"/>', before_building=True)
        root = ET.fromstring(before)
        layer = next(node for node in root.iter() if node.get('id') == 'map-drawing')
        overlay = next(node for node in layer if node.get('data-object-id') == 'new')
        layer.remove(overlay); layer.append(overlay)
        self.assertCode(self.report(ET.tostring(root), before=before), 'zone_protected_footprint')

    def test_touching_footprints_are_allowed_but_identical_cover_is_not(self):
        report = self.report(add(SVG, '<rect x="3" y="6" width=".5" height="2"/>'))
        self.assertTrue(report['ok'], report)
        self.assertCode(self.report(add(SVG, '<rect x="1" y="6" width="2" height="2"/>')), 'zone_protected_footprint')

    def test_curves_use_proved_enclosure_and_hollow_curves_cannot_slip_over_anchor(self):
        report = self.report(add(SVG, '<path d="M1 1C1 2 2 2 2 1Z" fill="#bbb"/>'))
        self.assertTrue(report['ok'], report)
        self.assertTrue(report['warnings'])
        self.assertCode(self.report(add(SVG, '<circle cx="2" cy="7" r=".5" fill="none" stroke="#fff" stroke-width=".1"/>')), 'zone_protected_footprint')

    def test_stroke_paint_cannot_escape_and_screen_space_paint_fails_closed(self):
        self.assertCode(self.report(add(SVG, '<path d="M.05 2L.05 3" fill="none" stroke="#fff" stroke-width=".2"/>')), 'zone_outside_boundary')
        self.assertCode(self.report(add(SVG, '<path d="M1 2L2 2" fill="none" stroke="#fff" stroke-width=".1" vector-effect="non-scaling-stroke"/>')), 'zone_shape_unsupported')

    def test_invalid_profiles_duplicates_and_missing_material_roles_are_rejected(self):
        cases = []
        for field in ('dna_profile_id', 'template_family', 'rule_profile_id'):
            rules = registry(); rules['zones'][0][field] = 'missing'; cases.append(rules)
        rules = registry(); rules['dna_profiles'] = [{'id': 'a'}, {'id': 'a'}]; cases.append(rules)
        rules = registry(); rules['dna_profiles'] = [{'id': 'a', 'material_roles': {'walks': 'missing'}}]; cases.append(rules)
        for index, rules in enumerate(cases):
            with self.subTest(index=index):
                self.assertCode(validate_zone_metadata(SVG, rules), 'zone_metadata')


class ZonePatchIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='ravylume-zone-test-')
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        (self.repo/'planas').mkdir(); (self.repo/'map_engine').mkdir()
        self.source = self.repo/'planas/map.svg'
        self.source.write_bytes(SVG)
        (self.repo/'map_engine/registry.json').write_text(json.dumps(registry()), encoding='utf-8')

    def request(self, shape='<rect x="1" y="3" width="1" height=".5"/>', zone=True):
        request = {'title': 'TEST ONLY zone edit', 'reason': 'Exercise required scope and rollback',
                   'operations': [{'op': 'add_object', 'object_id': 'new', 'xml': group('new', shape)}]}
        if zone:
            request['zone_id'] = 'T-Z001'
        return request

    def test_real_draft_check_approval_apply_and_rollback_preserve_zone_scope(self):
        draft = patches.create_draft(self.repo, self.request())
        self.assertTrue(draft['validation']['ok'], draft['validation'])
        self.assertEqual(self.source.read_bytes(), SVG)
        self.assertTrue(patches.validate_draft(self.repo, draft['draft_id'])['ok'])
        patches.approve_draft(self.repo, draft['draft_id'], 'TEST ONLY fixture approval')
        event = patches.apply_draft(self.repo, draft['draft_id'])
        self.assertNotEqual(self.source.read_bytes(), SVG)
        patches.rollback(self.repo, event['event_id'], 'TEST ONLY fixture rollback')
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_real_draft_and_approval_reject_missing_scope_and_outside_geometry(self):
        for request, code in ((self.request(zone=False), 'zone_required'),
                              (self.request('<rect x="5" y="5" width="1" height="1"/>'), 'zone_outside_boundary')):
            with self.subTest(code=code):
                draft = patches.create_draft(self.repo, request)
                self.assertFalse(draft['validation']['ok'])
                self.assertIn(code, {e['code'] for e in draft['validation']['errors']})
                with self.assertRaises(patches.PatchError):
                    patches.approve_draft(self.repo, draft['draft_id'], 'TEST ONLY rejected fixture')
                self.assertEqual(self.source.read_bytes(), SVG)

    def test_real_definition_patch_cannot_move_declared_junction(self):
        request = {'title': 'TEST ONLY junction move', 'reason': 'Required geometry guard', 'operations': [
            {'op': 'replace_definition', 'object_id': 'svg:entry', 'xml': '<path id="entry" d="M1 1L1 3"/>'}]}
        draft = patches.create_draft(self.repo, request)
        self.assertFalse(draft['validation']['ok'], draft)
        self.assertIn('zone_connection_locked', {e['code'] for e in draft['validation']['errors']})
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_self_crossing_zero_signed_area_fill_cannot_cover_anchor(self):
        # The bow-tie's signed shoelace area is zero, but both lobes paint.
        request = self.request('<path d="M.5 5.5L3.5 8.5L.5 8.5L3.5 5.5Z" fill="#f00"/>')
        draft = patches.create_draft(self.repo, request)
        for report in (draft['validation'], patches.validate_draft(self.repo, draft['draft_id'])):
            self.assertFalse(report['ok'], report)
            self.assertIn('zone_protected_footprint', {e['code'] for e in report['errors']})
        with self.assertRaises(patches.PatchError):
            patches.approve_draft(self.repo, draft['draft_id'], 'TEST ONLY rejected bow-tie')
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_inherited_square_cap_cannot_underestimate_painted_bounds(self):
        # A 45-degree square cap extends sqrt(2)*3 from the endpoint, to
        # 21.1426..., while a round/butt envelope would appear to fit at 19.9.
        data = replace_attribute(SVG, 'zone-boundary', 'd', 'M0 0H20V20H0Z')
        data = replace_attribute(data, 'building', 'transform', 'translate(0 9)', object_id=True)
        self.source.write_bytes(data)
        for cap, code in [('inherit', 'zone_shape_unsupported'),
                          ('square', 'zone_outside_boundary'),
                          (None, 'zone_outside_boundary')]:
            with self.subTest(cap=cap):
                attribute = f' stroke-linecap="{cap}"' if cap else ''
                request = self.request('<g stroke-linecap="square"><path d="M5 5L16.9 16.9" '
                                       f'fill="none" stroke="#f00" stroke-width="6"{attribute}/></g>')
                # The locally transformed fixture was ET-serialized with a
                # namespace prefix; the inserted fragment declares its own.
                request['operations'][0]['xml'] = request['operations'][0]['xml'].replace(
                    '<g ', f'<g xmlns="{NS}" ', 1)
                draft = patches.create_draft(self.repo, request)
                for report in (draft['validation'], patches.validate_draft(self.repo, draft['draft_id'])):
                    self.assertFalse(report['ok'], report)
                    self.assertIn(code, {e['code'] for e in report['errors']})
                with self.assertRaises(patches.PatchError):
                    patches.approve_draft(self.repo, draft['draft_id'], 'TEST ONLY rejected stroke envelope')
                self.assertEqual(self.source.read_bytes(), data)

    def test_unknown_join_cap_effect_and_invalid_miter_limit_fail_closed(self):
        for attribute, value in [('stroke-linecap', 'unset'), ('stroke-linecap', 'initial'),
                                 ('stroke-linecap', 'revert'), ('stroke-linejoin', 'inherit'),
                                 ('stroke-linejoin', 'not-a-join'), ('stroke-linecap', 'not-a-cap'),
                                 ('vector-effect', 'inherit'), ('stroke-miterlimit', '.5'),
                                 ('stroke-miterlimit', '1px')]:
            with self.subTest(attribute=attribute, value=value):
                request = self.request(f'<path d="M1 3L2 3L2 3.5" fill="none" stroke="#f00" '
                                       f'stroke-width=".1" {attribute}="{value}"/>')
                draft = patches.create_draft(self.repo, request)
                self.assertFalse(draft['validation']['ok'], draft['validation'])
                self.assertIn('zone_shape_unsupported', {e['code'] for e in draft['validation']['errors']})
                self.assertEqual(self.source.read_bytes(), SVG)

    def test_explicit_visibility_inherit_cannot_hide_new_overpaint_from_guard(self):
        request = self.request('<g visibility="visible"><rect x="1.5" y="6.5" width="1" height="1" '
                               'fill="#f00" visibility="inherit"/></g>')
        draft = patches.create_draft(self.repo, request)
        for report in (draft['validation'], patches.validate_draft(self.repo, draft['draft_id'])):
            self.assertFalse(report['ok'], report)
            self.assertIn('zone_protected_footprint', {e['code'] for e in report['errors']})
        with self.assertRaises(patches.PatchError):
            patches.approve_draft(self.repo, draft['draft_id'], 'TEST ONLY rejected inherited visibility')
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_standalone_validation_fails_bad_zone_reference(self):
        rules = registry(); rules['zones'][0]['boundary_ref'] = 'missing'
        (self.repo/'map_engine/registry.json').write_text(json.dumps(rules))
        report = validate_map(self.repo)
        self.assertFalse(report['ok'])
        self.assertIn('zone_boundary', {e['code'] for e in report['errors']})

    def test_public_payload_has_no_anchor_or_policy_internals(self):
        payload = public_zones_payload(self.repo)
        zone = payload['zones'][0]
        self.assertEqual(zone['code'], 'T-Z001')
        self.assertEqual(zone['status_label'], 'Projektinis pasiūlymas')
        self.assertEqual(zone['boundary_kind'], 'work-area')
        self.assertNotIn('protected_object_ids', zone)
        self.assertNotIn('policy_ids', zone)


class CurrentPilotReadOnlyTests(unittest.TestCase):
    def test_actual_edit_envelope_preserves_historical_and_parking_boundaries(self):
        data = (REPO/'planas/map.svg').read_bytes()
        rules = json.loads((REPO/'map_engine/registry.json').read_text())
        card = next(zone for zone in load_zones(REPO) if zone['id'] == 'small-courtyard')
        self.assertEqual(card['code'], 'KL-Z001')
        self.assertEqual(card['boundary_ref'], 'zone-kl-z001-stage-a-edit-envelope-20261208')
        # Every authorized editing-envelope stage retains its old definition.
        # The landscape editing scope does not enlarge the parking area.
        historical_rules = copy.deepcopy(rules)
        pilot = next(zone for zone in historical_rules['zones'] if zone['id'] == 'small-courtyard')
        pilot['boundary_ref'] = 'zone-kl-z001-boundary'
        historical = next(zone for zone in resolve_zones(data, historical_rules)
                          if zone['id'] == 'small-courtyard')
        self.assertAlmostEqual(historical['area_m2'], 584.5865051788314, places=6)
        pilot['boundary_ref'] = 'zone-kl-z001-kerb-edit-envelope-20261208'
        kerb_envelope = next(zone for zone in resolve_zones(data, historical_rules)
                             if zone['id'] == 'small-courtyard')
        self.assertAlmostEqual(kerb_envelope['area_m2'] - historical['area_m2'], 3.2445776485, places=6)
        pilot['boundary_ref'] = 'zone-kl-z001-13-space-walk-envelope-20261208'
        walk_envelope = next(zone for zone in resolve_zones(data, historical_rules)
                             if zone['id'] == 'small-courtyard')
        self.assertAlmostEqual(walk_envelope['area_m2'] - kerb_envelope['area_m2'], 9.1911015999, places=6)
        self.assertAlmostEqual(card['area_m2'] - walk_envelope['area_m2'], 168.1291625472, places=6)
        pilot['boundary_ref'] = 'court-contour-drive-boundary'
        parking = next(zone for zone in resolve_zones(data, historical_rules)
                       if zone['id'] == 'small-courtyard')
        self.assertAlmostEqual(parking['area_m2'], 528.8968188496, places=6)
        self.assertLess(parking['area_m2'], historical['area_m2'])
        self.assertEqual(len(card['connections']), 5)
        self.assertEqual(len(card['protected_object_ids']), 26)
        self.assertIn('d1404555-9f35-4da3-9b2f-e4de92ead552', card['protected_object_ids'])
        self.assertIn('svg:stage-a-fixed-northwest-garden-south-curb-base', card['protected_object_ids'])
        self.assertIn('svg:stage-a-fixed-northwest-garden-south-curb-finish', card['protected_object_ids'])
        self.assertIn('74f21f99-48dd-4845-bbd0-9ed76a4af49f', card['protected_footprint_ids'])
        self.assertTrue(validate_zone_change(data, data, rules, {})['ok'])
        self.assertEqual((REPO/'planas/map.svg').read_bytes(), data)

    def test_actual_pilot_valid_interior_notch_and_missing_zone(self):
        data = (REPO/'planas/map.svg').read_bytes()
        rules = json.loads((REPO/'map_engine/registry.json').read_text())
        def candidate(shape):
            root = ET.fromstring(data)
            layer = next(node for node in root.iter() if node.get('id') == 'map-drawing')
            layer.append(ET.fromstring(f'<svg xmlns="{NS}">{group("test-only-zone", shape)}</svg>')[0])
            return ET.tostring(root)
        inside = candidate('<path d="M76 282L77 282L76 283Z" fill="#aaa"/>')
        report = validate_zone_change(data, inside, rules, {'zone_id': 'KL-Z001'})
        self.assertTrue(report['ok'], report)
        self.assertIn('zone_required', {e['code'] for e in validate_zone_change(data, inside, rules, {})['errors']})
        # This is inside the pilot bbox but east of its indented true edge.
        outside = candidate('<path d="M89 280L89.1 280L89 280.1Z" fill="#aaa"/>')
        report = validate_zone_change(data, outside, rules, {'zone_id': 'small-courtyard'})
        self.assertIn('zone_outside_boundary', {e['code'] for e in report['errors']})
        self.assertEqual((REPO/'planas/map.svg').read_bytes(), data)


if __name__ == '__main__':
    unittest.main()
