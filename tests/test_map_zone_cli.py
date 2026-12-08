"""Integration checks for bounded zone lookup against the published pilot data."""
import copy
import json
from pathlib import Path
import unittest

from map_engine.catalog import catalog_from_svg, find_objects, load_catalog
from map_engine.cli import box_arguments, parser, run, selected_zone

ROOT = Path(__file__).resolve().parents[1]


class ZoneCLIIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(ROOT)
        cls.svg = (ROOT / 'planas/map.svg').read_bytes()
        cls.registry = json.loads((ROOT / 'map_engine/registry.json').read_text())

    def args(self, *arguments):
        return parser().parse_args(['--repo', str(ROOT), *arguments])

    def test_code_id_and_lithuanian_alias_resolve_same_exact_boundary(self):
        native = selected_zone(self.catalog, 'small-courtyard')
        for alias in ('KL-Z001', 'kl z001', 'Mažasis kiemas', 'mazojo kiemo aikstele'):
            with self.subTest(alias=alias):
                zone = selected_zone(self.catalog, alias)
                self.assertEqual(zone['id'], native['id'])
                self.assertEqual(zone['bbox'], native['bbox'])
                self.assertTrue(zone['boundary_ref'])
        self.assertEqual(find_objects(self.catalog, zone='KL-Z001', limit=5),
                         find_objects(self.catalog, zone='small-courtyard', limit=5))

    def test_exact_bounds_are_derived_even_if_legacy_search_window_is_changed(self):
        registry = copy.deepcopy(self.registry)
        zone = next(z for z in registry['zones'] if z['id'] == 'small-courtyard')
        zone['bbox'] = [-5000, -5000, 5000, 5000]
        changed = catalog_from_svg(self.svg, registry)
        actual = selected_zone(changed, 'KL-Z001')
        expected = selected_zone(self.catalog, 'KL-Z001')
        self.assertEqual(actual['bbox'], expected['bbox'])
        self.assertEqual(actual['boundary'], expected['boundary'])

    def test_zone_link_and_explicit_camera_have_defined_priority(self):
        zone_args = self.args('context', '--url', 'https://example.test/planas/#zone=KL-Z001')
        self.assertEqual(box_arguments(zone_args, self.catalog),
                         selected_zone(self.catalog, 'KL-Z001')['bbox'])
        both = self.args('context', '--url', 'https://example.test/planas/#zone=KL-Z001&view=1,2,30,40')
        self.assertEqual(box_arguments(both, self.catalog), [1, 2, 31, 42])

    def test_default_card_has_profile_and_evidence_without_full_boundary_path(self):
        value = run(self.args('zones', 'KL-Z001', '--check'))
        self.assertTrue(value['ok'], value.get('validation'))
        self.assertNotIn('d', value['zone'].get('boundary', {}))
        self.assertEqual(value['dna_profiles'][0]['id'], value['zone']['dna_profile_id'])
        self.assertEqual(value['layout_templates'][0]['id'], value['zone']['template_family'])
        self.assertEqual(value['rule_profiles'][0]['id'], value['zone']['rule_profile_id'])
        self.assertTrue(value['zone']['connections'])
        explicit = run(self.args('zones', 'KL-Z001', '--geometry'))
        self.assertTrue(explicit['zone']['boundary']['d'].endswith('Z'))

    def test_unknown_or_ambiguous_names_fail_without_choosing_nearest_address(self):
        with self.assertRaisesRegex(ValueError, 'Unknown or ambiguous'):
            selected_zone(self.catalog, 'Nežinomo namo aikštelė')
        ambiguous = copy.deepcopy(self.catalog)
        for zone in ambiguous['zones'][:2]:
            zone.setdefault('aliases', []).append('shared example')
        with self.assertRaisesRegex(ValueError, 'Unknown or ambiguous'):
            selected_zone(ambiguous, 'shared example')


if __name__ == '__main__':
    unittest.main()
