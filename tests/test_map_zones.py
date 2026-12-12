"""Zone policy gates exercise the real draft/check/apply/rollback path.

All mutations use temporary fixtures. Production assertions are read-only.
"""
from __future__ import annotations

import copy
import hashlib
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


class SharedWalkReviewTests(unittest.TestCase):
    """Use a tiny synthetic drawing so tests survive future map revisions."""

    @staticmethod
    def drawing(x, lawn=6, apex=2):
        seam = f"M{x} 0H{x+1.453336:.6f}"
        upper = f"M{apex} 3L{x} 0H{x+1.453336:.6f}V3L3.3 3.2L3.2 3.4L3 4H2Z"
        lower = seam + "L3.453336 -4L2.7 -4L2 -4Z"
        return (f'<svg xmlns="{NS}"><defs><path id="boundary" d="M0 0H10V5H0Z"/></defs>'
                + group("walk", f'<path d="{lower}"/>')
                + group("seam", f'<path d="{seam}" fill="none" stroke="#333" stroke-width=".024"/>')
                + group("court-contour-south-lawn", '<path d="M5 2H6V3Z"/>' * 45 + f'<path d="{upper}"/>')
                + group("grass", f'<path d="M{x} 0H{lawn}V-4H3.453336Z"/>')
                + '</svg>').encode()

    def audit(self, candidate=None, *, source=None, undo=False, drift=False, missing=False):
        before = source or self.drawing(1)
        after = candidate or self.drawing(2)
        leaves = {"walk": [0], "seam": [0], "court-contour-south-lawn": [45], "grass": [0]}
        policy = dict(source_sha256=hashlib.sha256(before).hexdigest(),
                      candidate_sha256=hashlib.sha256(after).hexdigest(),
                      zone_code="T-Z001", connection_id="walk-cut", seam_id="seam", walk_id="walk", leaves=leaves)
        rules = registry()
        rules["zones"][0].update(boundary_ref="boundary", protected_object_ids=["seam", "walk"],
                                 protected_footprint_ids=[], connections=[
                                     dict(id="walk-cut", geometry_ref="seam", neighbor_object_id="walk",
                                          mode="pedestrian", status="proposal")])
        rules["reviewed_walk_realign"] = policy
        ops = [dict(object_id=k, op="set_attributes", target=v) for k, v in leaves.items()]
        if undo:
            before, after = after, before
            ops = [dict(object_id=k, op="rollback") for k in reversed(leaves)]
        if drift:
            after += b" "
        if missing:
            ops.pop()
        return validate_zone_change(before, after, rules, dict(zone_id="T-Z001", operations=ops))

    def test_exact_walk_transition_and_undo(self):
        for undo in (False, True):
            report = self.audit(undo=undo)
            self.assertTrue(report["ok"], report)
            self.assertIn("reviewed_walk_realign", {w["code"] for w in report["warnings"]})

    def test_changed_bytes_and_incomplete_operations_keep_original_locks(self):
        for args in (dict(drift=True), dict(missing=True), dict(missing=True, undo=True)):
            report = self.audit(**args)
            self.assertIn("zone_connection_locked", {e["code"] for e in report["errors"]})

    def test_matching_hashes_do_not_authorize_kinks_long_slide_or_remote_lawn_changes(self):
        self.assertFalse(self.audit(self.drawing(2, apex=2.2))["ok"])
        self.assertFalse(self.audit(source=self.drawing(.6))["ok"])
        report = self.audit(self.drawing(2, lawn=6.5))
        self.assertIn("zone_walk_review", {e["code"] for e in report["errors"]})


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


class ExactAppearancePolicyTests(unittest.TestCase):
    """Explicit appearance permission is separate from geometric containment.

    Each fixture policy binds two complete source states. Adversarial tests
    also refresh a candidate hash, so hashes alone cannot mask extra changes.
    No production map is written, approved or applied by these tests.
    """
    old_colour = "rgb(176, 136, 205)"
    new_colour = "rgb(150, 159, 158)"

    def setUp(self):
        def projection(identity, path):
            return group(identity, '<path d="'+path+'" fill="none" stroke="rgb(24, 38, 33)" '
                         'stroke-width="5.4px" stroke-opacity=".8" vector-effect="non-scaling-stroke"/>'
                         '<path d="'+path+'" fill="none" stroke="'+self.old_colour+'" '
                         'stroke-width="3.1px" vector-effect="non-scaling-stroke"/>')
        # One existing support is in the required zone and one is outside it.
        # Their exact unzoned colour permission is explicit, never inferred.
        shapes = projection('projection-a', 'M1 1H2V2Z') + projection('projection-b', 'M21 21L22 21')
        self.before = SVG.replace(b'</g></svg>', (shapes+'</g></svg>').encode())
        self.request = {'title': 'TEST ONLY exact projection colours',
                        'reason': 'Exercise separately reviewed appearance permission',
                        'operations': [{'op': 'set_attributes', 'object_id': identity, 'target': [1],
                                        'attributes': {'stroke': self.new_colour}}
                                       for identity in ('projection-a', 'projection-b')]}
        self.rules = registry()
        self.bind()

    @staticmethod
    def sha(data):
        return hashlib.sha256(data).hexdigest()

    def bind(self):
        """Prepare independently reviewable exact fixture states, never consent."""
        old = ET.fromstring(self.before)
        changes = []
        for operation in self.request['operations']:
            node = next(node for node in old.iter() if node.get('data-object-id') == operation['object_id'])
            for index in operation['target']:
                node = node[index]
            changes.append({'object_id': operation['object_id'], 'target': operation['target'],
                            'before': {name: node.get(name) for name in operation['attributes']},
                            'after': operation['attributes']})
        self.after, _ = patches._build(self.before, self.request)
        self.rules['exact_appearance_exceptions'] = [{
            'id': 'TEST-ONLY-two-projections', 'type': 'exact_unzoned_path_recolour',
            'reason': 'TEST ONLY explicit unzoned appearance permission; no containment claim',
            'source_sha256': self.sha(self.before), 'candidate_sha256': self.sha(self.after),
            'allow_reverse': True, 'changes': changes}]

    def report(self, after=None, *, before=None, rules=None, request=None):
        return validate_zone_change(self.before if before is None else before,
                                    self.after if after is None else after,
                                    self.rules if rules is None else rules,
                                    self.request if request is None else request)

    def assertRejected(self, report, code='zone_shape_unsupported'):
        self.assertFalse(report['ok'], report)
        self.assertIn(code, {error['code'] for error in report['errors']}, report)
        self.assertNotIn('exact_appearance_exception', report)

    def rehashed_report(self, after):
        rules = copy.deepcopy(self.rules)
        rules['exact_appearance_exceptions'][0]['candidate_sha256'] = self.sha(after)
        return self.report(after, rules=rules)

    def alter(self, data, identity, attributes, target=None):
        root = ET.fromstring(data)
        node = next(node for node in root.iter() if node.get('data-object-id') == identity or node.get('id') == identity)
        for index in target or []:
            node = node[index]
        node.attrib.update(attributes)
        return ET.tostring(root)

    def temporary_repo(self):
        temporary = tempfile.TemporaryDirectory(prefix='ravylume-exact-appearance-test-')
        self.addCleanup(temporary.cleanup)
        repo = Path(temporary.name)
        (repo/'planas').mkdir(); (repo/'map_engine').mkdir()
        (repo/'planas/map.svg').write_bytes(self.before)
        (repo/'map_engine/registry.json').write_text(json.dumps(self.rules))
        return repo

    def test_exact_rgb_change_reports_permission_without_claiming_containment(self):
        report = self.report()
        self.assertTrue(report['ok'], report)
        evidence = report['exact_appearance_exception']
        self.assertTrue(evidence['all_other_svg_bytes_preserved'])
        self.assertFalse(evidence['containment_proved'])
        self.assertFalse(report['affected_zones_evaluated'])
        self.assertEqual(evidence['direction'], 'forward')
        self.assertEqual(report['changed_shape_count'], 2)
        self.assertIn('zone_exact_appearance_exception', {warning['code'] for warning in report['warnings']})

    def test_without_explicit_policy_or_with_selected_zone_existing_guards_remain(self):
        self.assertRejected(self.report(rules=registry()))
        request = copy.deepcopy(self.request); request['zone_id'] = 'T-Z001'
        self.assertRejected(self.report(request=request))
        request['zone_id'] = 'invented'
        self.assertRejected(self.report(request=request), 'zone_selection')

    def test_exact_opaque_fill_and_stroke_hex_changes_are_eligible(self):
        self.before = self.alter(self.before, 'projection-a', {'fill': self.old_colour}, [1])
        self.request['operations'][0]['attributes'] = {'fill': '#989b96', 'stroke': '#989b96'}
        self.bind()
        self.assertTrue(self.report()['ok'], self.report())

    def test_width_alpha_visibility_dash_style_transform_and_path_cannot_piggyback(self):
        cases = [('stroke-width', '6.2px'), ('stroke-opacity', '.4'), ('fill-opacity', '.4'),
                 ('opacity', '.5'), ('display', 'none'), ('visibility', 'hidden'),
                 ('stroke-dasharray', '1 1'), ('stroke-dashoffset', '1'),
                 ('stroke-linecap', 'square'), ('stroke-linejoin', 'bevel'),
                 ('stroke-miterlimit', '8'), ('vector-effect', 'none'),
                 ('style', 'stroke-width:6.2px'), ('transform', 'translate(1 0)'),
                 ('d', 'M40 40L42 42'), ('fill', 'url(#pavers)')]
        for name, value in cases:
            with self.subTest(attribute=name):
                candidate = self.alter(self.after, 'projection-a', {name: value}, [1])
                self.assertRejected(self.rehashed_report(candidate))

    def test_ancestor_inheritance_definitions_and_source_metadata_cannot_piggyback(self):
        cases = [('map-drawing', {'transform': 'translate(1 0)'}),
                 ('map-drawing', {'opacity': '.5'}),
                 ('map-drawing', {'style': 'stroke-width:9px'}),
                 ('map-drawing', {'clip-path': 'url(#building-clip)'}),
                 ('pavers', {'width': '5'}), ('building-clip', {'transform': 'translate(1 0)'}),
                 ('projection-a', {'data-source': 'Altered source claim'})]
        for identity, attributes in cases:
            with self.subTest(identity=identity, attributes=attributes):
                report = self.rehashed_report(self.alter(self.after, identity, attributes))
                self.assertFalse(report['ok'], report)
                self.assertNotIn('exact_appearance_exception', report)

    def test_anchor_boundary_and_connection_protection_remain_global(self):
        cases = [('building', {'transform': 'translate(1 0)'}, 'zone_anchor_locked'),
                 ('zone-boundary', {'d': 'M0 0H14V12H0Z'}, 'zone_boundary_locked'),
                 ('entry', {'d': 'M1 1L1 3'}, 'zone_connection_locked')]
        for identity, attributes, code in cases:
            with self.subTest(code=code):
                self.assertRejected(self.rehashed_report(self.alter(self.after, identity, attributes)), code)

    def test_added_removed_reordered_and_new_outside_shapes_cannot_piggyback(self):
        for mode in ('add-leaf', 'remove-leaf', 'reorder-leaves', 'outside-object'):
            with self.subTest(mode=mode):
                root = ET.fromstring(self.after)
                node = next(node for node in root.iter() if node.get('data-object-id') == 'projection-a')
                if mode == 'add-leaf':
                    node.append(ET.fromstring(f'<path xmlns="{NS}" d="M40 40L41 40" stroke="#000000"/>'))
                elif mode == 'remove-leaf':
                    node.remove(node[0])
                elif mode == 'reorder-leaves':
                    first = node[0]; node.remove(first); node.append(first)
                else:
                    root[-1].append(ET.fromstring(f'<g xmlns="{NS}">'+group('outside', '<rect x="40" y="40" width="1" height="1"/>')+'</g>'))
                self.assertRejected(self.rehashed_report(ET.tostring(root)))

    def test_extra_noop_or_transient_operation_cannot_share_exact_candidate(self):
        for extras in ([{'op': 'set_attributes', 'object_id': 'projection-a', 'target': [1],
                         'attributes': {'stroke-width': '3.1px'}}],
                       [{'op': 'set_attributes', 'object_id': 'mutable', 'target': [0], 'attributes': {'fill': '#bbbbbb'}},
                        {'op': 'set_attributes', 'object_id': 'mutable', 'target': [0], 'attributes': {'fill': '#aaa'}}]):
            with self.subTest(extras=extras):
                request = copy.deepcopy(self.request); request['operations'].extend(extras)
                candidate, _ = patches._build(self.before, request)
                self.assertEqual(candidate, self.after)
                self.assertRejected(self.report(candidate, request=request))

    def test_complete_source_and_candidate_leases_expire_after_unrelated_changes(self):
        self.assertRejected(self.report(self.after+b' '))
        self.assertRejected(self.report(self.after+b' ', before=self.before+b' '))
        partial_request = copy.deepcopy(self.request); partial_request['operations'].pop()
        partial, _ = patches._build(self.before, partial_request)
        self.assertRejected(self.report(partial, request=partial_request))

    def test_exact_byte_claim_rejects_attribute_quote_normalization(self):
        self.before = self.before.replace(('stroke="'+self.old_colour+'"').encode(),
                                          ("stroke = '"+self.old_colour+"'").encode())
        self.bind()
        self.assertRejected(self.report())

    def test_reverse_transition_requires_its_explicit_policy_permission(self):
        request = copy.deepcopy(self.request)
        for operation in request['operations']:
            operation['attributes']['stroke'] = self.old_colour
        report = self.report(self.before, before=self.after, request=request)
        self.assertTrue(report['ok'], report)
        self.assertEqual(report['exact_appearance_exception']['direction'], 'reverse')
        rules = copy.deepcopy(self.rules); rules['exact_appearance_exceptions'][0]['allow_reverse'] = False
        self.assertRejected(self.report(self.before, before=self.after, rules=rules, request=request))

    def test_ordinary_new_shapes_still_require_scope_containment_and_anchor_checks(self):
        cases = [('<rect x="1" y="3" width="1" height=".5"/>', {}, 'zone_required'),
                 ('<rect x="21" y="21" width="1" height="1"/>', {'zone_id': 'T-Z001'}, 'zone_outside_boundary'),
                 ('<rect x="1.5" y="6.5" width="1" height="1"/>', {'zone_id': 'T-Z001'}, 'zone_protected_footprint'),
                 ('<path d="M1 3L2 3" fill="none" stroke="#000000" stroke-width="3.1px" '
                  'vector-effect="non-scaling-stroke"/>', {'zone_id': 'T-Z001'}, 'zone_shape_unsupported')]
        for shape, request, code in cases:
            with self.subTest(code=code):
                self.assertRejected(self.report(add(self.before, shape), request=request), code)

    def test_invalid_or_support_changing_paint_policy_fails_closed(self):
        for value in ('none', 'transparent', 'currentColor', 'rgba(0,0,0,0)', '#00000000', 'url(#pavers)', 'rgb(999,0,0)'):
            with self.subTest(value=value):
                rules = copy.deepcopy(self.rules)
                rules['exact_appearance_exceptions'][0]['changes'][0]['after']['stroke'] = value
                self.assertRejected(self.report(rules=rules), 'zone_appearance_policy')
                self.assertFalse(validate_zone_metadata(self.before, rules)['ok'])
        for field, value in [('type', 'any-colour'), ('allow_reverse', 'true'), ('source_sha256', 'not-a-hash')]:
            with self.subTest(field=field):
                rules = copy.deepcopy(self.rules); rules['exact_appearance_exceptions'][0][field] = value
                self.assertRejected(self.report(rules=rules), 'zone_appearance_policy')

    def test_unsupported_shapes_and_effects_remain_ineligible_even_with_exact_hashes(self):
        original = self.before
        for tag in ('text', 'use', 'image'):
            with self.subTest(tag=tag):
                root = ET.fromstring(original)
                owner = next(node for node in root.iter() if node.get('data-object-id') == 'projection-a')
                owner[1].tag = '{'+NS+'}'+tag
                self.before = ET.tostring(root); self.bind()
                self.assertRejected(self.report())
        for effect in ('filter', 'mask', 'marker-start'):
            with self.subTest(effect=effect):
                # _shape rejects filter/marker effects and non-scaling strokes.
                self.before = self.alter(original, 'projection-a', {effect: 'url(#building-clip)'})
                self.bind()
                self.assertRejected(self.report())
        self.before = self.alter(original, 'projection-a', {'mix-blend-mode': 'multiply'})
        self.bind(); self.assertRejected(self.report())

    def test_reused_colour_source_is_ineligible_even_with_exact_hashes(self):
        self.before = self.alter(self.before, 'projection-a', {'id': 'reused-colour'}, [1])
        root = ET.fromstring(self.before)
        definitions = root.find('{'+NS+'}defs')
        mask = ET.SubElement(definitions, '{'+NS+'}mask', {'id': 'luminance'})
        ET.SubElement(mask, '{'+NS+'}use', {'href': '#reused-colour'})
        self.before = ET.tostring(root)
        self.bind()
        self.assertRejected(self.report())

    def test_real_draft_check_and_fixture_rollback_keep_approval_gate(self):
        repo = self.temporary_repo()
        draft = patches.create_draft(repo, self.request)
        self.assertTrue(draft['validation']['ok'], draft)
        self.assertTrue(patches.validate_draft(repo, draft['draft_id'])['ok'])
        self.assertEqual((repo/'planas/map.svg').read_bytes(), self.before)
        with self.assertRaisesRegex(patches.PatchError, 'approval_required'):
            patches.apply_draft(repo, draft['draft_id'])
        patches.approve_draft(repo, draft['draft_id'], 'TEST ONLY explicit appearance fixture approval')
        event = patches.apply_draft(repo, draft['draft_id'])
        self.assertEqual((repo/'planas/map.svg').read_bytes(), self.after)
        patches.rollback(repo, event['event_id'], 'TEST ONLY exact appearance fixture rollback')
        self.assertEqual((repo/'planas/map.svg').read_bytes(), self.before)

    def test_registry_lock_and_shared_metadata_gates_are_not_exempted(self):
        self.rules['constraints'] = [{'id': 'locked-fixture', 'type': 'locked', 'enforcement': 'required',
                                     'object_ids': ['projection-a']}]
        repo = self.temporary_repo()
        draft = patches.create_draft(repo, self.request)
        self.assertFalse(draft['validation']['ok'], draft)
        self.assertIn('constraint', {error['code'] for error in draft['validation']['errors']})
        self.rules['constraints'] = []
        self.before = self.alter(self.before, 'projection-a', {'data-source-status': 'invented'})
        self.bind()
        repo = self.temporary_repo()
        draft = patches.create_draft(repo, self.request)
        self.assertFalse(draft['validation']['ok'], draft)
        self.assertIn('object_metadata', {error['code'] for error in draft['validation']['errors']})

    def test_policy_change_invalidates_fixture_approval(self):
        repo = self.temporary_repo()
        draft = patches.create_draft(repo, self.request)
        patches.approve_draft(repo, draft['draft_id'], 'TEST ONLY policy lease approval')
        rules = copy.deepcopy(self.rules); rules['exact_appearance_exceptions'][0]['reason'] += ' changed'
        (repo/'map_engine/registry.json').write_text(json.dumps(rules))
        report = patches.validate_draft(repo, draft['draft_id'])
        self.assertFalse(report['ok'], report)
        self.assertIn('policies_changed', {error['code'] for error in report['errors']})
        with self.assertRaises(patches.PatchError):
            patches.apply_draft(repo, draft['draft_id'])
        self.assertEqual((repo/'planas/map.svg').read_bytes(), self.before)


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
