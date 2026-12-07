"""Meaningful geometry, catalog and current-map regression checks (stdlib only)."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from map_engine.catalog import (CatalogError, catalog_from_svg, context_for_bbox,
                                find_objects, inspect_object, load_catalog)
from map_engine.geometry import (GeometryError, UnsupportedGeometryError,
                                 bbox_intersects, element_bounds, element_geometry,
                                 parse_transform, path_bounds, transform_point)


REPO = Path(__file__).resolve().parents[1]
FIXTURE = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <metadata>{"origin":[1000,2000],"units":"meters","coordinateSystem":"EPSG:3346"}</metadata>
  <defs>
    <clipPath id="district"><rect width="90" height="90"/></clipPath>
    <pattern id="base" width="1" height="1"><rect width="1" height="1"/></pattern>
    <pattern id="finish" href="#base"/>
  </defs>
  <g id="map-drawing" transform="translate(10 20)" clip-path="url(#district)">
    <g data-object-id="a" transform="rotate(90)">
      <title>Original title A</title><rect width="4" height="2" fill="url(#finish)"/>
    </g>
    <g data-object-id="b" transform="translate(6)"><rect width="3" height="2"/></g>
    <polygon id="seam" aria-label="Siūlė" points="2,8 3,8 3,9"/>
  </g>
</svg>'''
REGISTRY = {
    "schema_version": 1,
    "source": {"path": "planas/map.svg"},
    "objects": {
        "a": {"name": "Šiaurinė įėjimo aikštelė", "kind": "landing", "aliases": ["Laiptai A"],
              "source": {"type": "historical-plan"}, "status": "historical-source"},
        "b": {"name": "Stogas", "kind": "building", "aliases": [], "status": "proposal"},
        "retired": {"name": "Removed object", "aliases": [], "status": "user-drawing"},
    },
    "zones": [{"id": "north", "name": "Šiaurė", "aliases": ["įėjimas"], "bbox": [7,19,11,25]}],
}


class GeometryTests(unittest.TestCase):
    def assertBox(self, actual, expected, places=9):
        self.assertIsNotNone(actual)
        self.assertEqual(len(actual), 4)
        for value, reference in zip(actual, expected):
            self.assertAlmostEqual(value, reference, places=places)

    def bounds(self, fragment):
        return element_bounds(ET.fromstring(fragment))

    def test_transform_list_order_and_nested_transforms(self):
        self.assertEqual(transform_point(parse_transform("translate(10 20) scale(2 3)"), (1,2)), (12,26))
        self.assertBox(self.bounds('<g transform="translate(10 20)"><g transform="rotate(90)">'
                                   '<rect width="4" height="2"/></g></g>'), [8,20,10,24])

    def test_matrix_negative_scale_and_rotation_center(self):
        self.assertBox(self.bounds('<rect x="1" y="2" width="2" height="1" transform="matrix(1 2 3 4 5 6)"/>'),
                       [12,16,17,24])
        self.assertBox(self.bounds('<rect x="1" y="2" width="4" height="2" transform="rotate(90 1 2)"/>'),
                       [-1,2,1,6])
        self.assertBox(self.bounds('<rect x="1" y="2" width="2" height="1" transform="scale(-2 3)"/>'),
                       [-6,6,-2,9])

    def test_quadratic_uses_curve_extrema_not_control_points(self):
        self.assertBox(path_bounds("M0 0 Q10 20 20 0"), [0,0,20,10])

    def test_rotated_quadratic_extrema_are_solved_after_transform(self):
        self.assertBox(path_bounds("M0 0 Q10 20 20 0", parse_transform("rotate(45)")),
                       [-2.5/math.sqrt(2),0,20/math.sqrt(2),22.5/math.sqrt(2)])

    def test_cubic_extrema_with_two_roots(self):
        self.assertBox(path_bounds("M0 0 C0 30 30 30 30 0"), [0,0,30,22.5])
        amplitude = 50*math.sqrt(3)/6
        self.assertBox(path_bounds("M0 0 C10 50 20 -50 30 0"), [0,-amplitude,30,amplitude])

    def test_smooth_quadratic_and_cubic_reflect_previous_controls(self):
        self.assertBox(path_bounds("M0 0 Q10 20 20 0 T40 0"), [0,-10,40,10])
        self.assertBox(path_bounds("M0 0 C0 30 30 30 30 0 S60 -30 60 0"), [0,-22.5,60,22.5])

    def test_smooth_control_is_reset_after_a_line(self):
        self.assertBox(path_bounds("M0 0 Q10 20 20 0 L30 0 T40 0"), [0,0,40,10])

    def test_relative_moveto_repetition_horizontal_vertical_and_close(self):
        self.assertBox(path_bounds("m1 2 3 4 h5 v-8 z"), [1,-2,9,6])
        self.assertBox(path_bounds("M0 0h5v5z m10 0q5 10 10 0"), [0,0,20,5])

    def test_arc_extrema_under_general_affine_matrix(self):
        self.assertBox(path_bounds("M10 0 A10 10 0 0 1 -10 0"), [-10,0,10,10])
        matrix = parse_transform("matrix(2 1 1 3 5 -2)")
        self.assertBox(path_bounds("M10 0 A10 10 0 0 1 -10 0", matrix),
                       [-15,-12,5+math.sqrt(500),-2+math.sqrt(1000)])

    def test_arc_radius_correction_compact_flags_and_degenerate_cases(self):
        self.assertBox(path_bounds("M0 0 A1 1 0 0 1 10 0"), [0,-5,10,0])
        self.assertBox(path_bounds("M10 0A10 10 0 0110 20"), [10,0,20,20])
        self.assertBox(path_bounds("M0 0 A0 10 0 0 1 10 20"), [0,0,10,20])
        self.assertIsNone(path_bounds("M2 3A10 20 30 1 1 2 3"))

    def test_large_arc_and_reverse_sweep(self):
        self.assertBox(path_bounds("M10 0 A10 10 0 1 1 0 -10"), [-10,-10,10,10])
        self.assertBox(path_bounds("M10 0 A10 10 0 0 0 -10 0"), [-10,-10,10,0])

    def test_transformed_ellipse_is_not_its_transformed_bounding_rectangle(self):
        self.assertBox(self.bounds('<ellipse rx="3" ry="2" transform="matrix(2 1 1 3 5 -2)"/>'),
                       [5-math.sqrt(40),-2-math.sqrt(45),5+math.sqrt(40),-2+math.sqrt(45)])

    def test_rounded_rectangle_extrema_are_exact_after_rotation(self):
        self.assertBox(self.bounds('<rect width="2" height="2" rx="1" transform="rotate(45)"/>'),
                       [-1,math.sqrt(2)-1,1,math.sqrt(2)+1])

    def test_definitions_and_hidden_subtrees_are_not_visible_geometry(self):
        self.assertBox(self.bounds('<svg><defs><rect width="9999" height="9999"/></defs>'
                                   '<clipPath><rect width="8888" height="8888"/></clipPath>'
                                   '<g display="none"><rect width="7777" height="7777"/></g>'
                                   '<rect x="1" y="2" width="3" height="4"/></svg>'), [1,2,4,6])

    def test_clip_and_stroke_are_explicit_qualifications(self):
        result = element_geometry(ET.fromstring('<g clip-path="url(#district)" stroke="black">'
                                                '<path d="M0 0L10 20" vector-effect="non-scaling-stroke"/></g>'))
        self.assertBox(result["bbox"], [0,0,10,20])
        self.assertTrue(result["conservative"])
        self.assertTrue(any("clip-path" in warning for warning in result["warnings"]))
        self.assertTrue(any("viewport" in warning for warning in result["warnings"]))
        self.assertTrue(any("excludes painted stroke" in warning for warning in result["warnings"]))

    def test_unsupported_geometry_has_an_explicit_error(self):
        for fragment in ('<text x="0" y="0">Hello</text>', '<use href="#shape"/>',
                         '<rect width="100%" height="2"/>', '<path d="M0 0 R1 2"/>',
                         '<rect width="2" height="2" style="transform:rotate(20deg)"/>',
                         '<svg><svg viewBox="0 0 2 2"><rect width="2" height="2"/></svg></svg>'):
            with self.subTest(fragment=fragment), self.assertRaises(UnsupportedGeometryError):
                self.bounds(fragment)

    def test_css_can_change_paint_but_cannot_supply_a_second_coordinate_system(self):
        allowed = ET.fromstring('<rect width="10" height="5" '
                                'style="fill:#fff;stroke:#000;stroke-width:2;filter:grayscale(.85) brightness(.68)"/>')
        self.assertBox(element_bounds(allowed), [0,0,10,5])
        declarations = (
            'translate:100px 0', 'rotate:45deg', 'scale:2', 'zoom:2', 'x:20px',
            'offset-path:path("M0 0 L50 50");offset-distance:100%',
            'offset-position:10px 20px', 'position:absolute', 'display:flex',
            'animation:move 1s infinite', 'transition:all 1s', '--x:100px',
            'fill:var(--paint)', 'stroke-width:attr(data-width)', 'fill:u\\72l(https://example.test/x)',
            'fill:/* indirect */red',
        )
        for declaration in declarations:
            node = ET.Element('rect', {'width': '10', 'height': '5', 'style': declaration})
            with self.subTest(declaration=declaration), self.assertRaises(UnsupportedGeometryError):
                element_bounds(node)

    def test_css_visibility_inheritance_does_not_make_hidden_shapes_visible(self):
        self.assertIsNone(self.bounds('<g visibility="hidden"><rect width="2" height="3" '
                                      'style="visibility:inherit"/></g>'))
        self.assertBox(self.bounds('<g visibility="hidden"><rect width="2" height="3" '
                                   'style="visibility:initial"/></g>'), [0,0,2,3])

    def test_malformed_and_non_finite_geometry_is_rejected(self):
        for path in ("M0 0L1", "M0 0A10 10 0 2 1 20 0", "M0 0L1e999 0", "L0 0", "M0 0Z1 2"):
            with self.subTest(path=path), self.assertRaises(GeometryError):
                path_bounds(path)
        with self.assertRaises(GeometryError):
            parse_transform("translate(1 2) junk")
        with self.assertRaises(GeometryError):
            parse_transform("skewX(90)")

    def test_bbox_intersection_includes_touching_edges(self):
        self.assertTrue(bbox_intersects([0,0,1,1], [1,1,2,2]))
        self.assertFalse(bbox_intersects([0,0,1,1], [1.01,1.01,2,2]))
        self.assertFalse(bbox_intersects(None, [0,0,1,1]))


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = catalog_from_svg(FIXTURE, REGISTRY)

    def test_catalog_keeps_metadata_and_world_coordinate_bounds(self):
        objects = {obj["id"]: obj for obj in self.catalog["objects"]}
        self.assertEqual(self.catalog["counts"]["data_objects"], 2)
        self.assertEqual(self.catalog["counts"]["supplementary"], 2)
        self.assertEqual(self.catalog["origin"], [1000,2000])
        self.assertEqual(self.catalog["units"], "meters")
        self.assertEqual(self.catalog["map_hash"], hashlib.sha256(FIXTURE.encode()).hexdigest())
        for actual, expected in zip(objects["a"]["bbox"], [8,20,10,24]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(objects["a"]["zone_ids"], ["north"])
        self.assertEqual(objects["a"]["source_status"], "historical-source")
        self.assertTrue(objects["svg:map-drawing"]["is_container"])

    def test_supplementary_geometry_is_addressable_and_defs_are_separate(self):
        ids = {obj["id"] for obj in self.catalog["objects"]}
        self.assertIn("svg:seam", ids)
        self.assertNotIn("svg:finish", ids)
        self.assertEqual({definition["id"] for definition in self.catalog["definitions"]},
                         {"base", "finish", "district"})

    def test_reference_graph_includes_inherited_clip_and_definition_dependencies(self):
        obj = next(obj for obj in self.catalog["objects"] if obj["id"] == "a")
        definitions = {item["id"]: item for item in self.catalog["definitions"]}
        self.assertEqual(obj["references"], ["district", "finish"])
        self.assertEqual(definitions["finish"]["references"], ["base"])
        self.assertIn("def:finish", definitions["base"]["dependents"])
        self.assertIn("a", definitions["finish"]["dependents"])

    def test_retired_registry_metadata_does_not_restore_removed_geometry(self):
        self.assertEqual(self.catalog["retired_registry_ids"], ["retired"])
        self.assertTrue(self.catalog["warnings"])
        self.assertEqual(find_objects(self.catalog, "retired"), [])

    def test_new_svg_metadata_overrides_registry_without_coordinate_duplication(self):
        root = ET.fromstring(FIXTURE)
        obj = next(element for element in root.iter() if element.get("data-object-id") == "a")
        obj.set("data-name", "Nauji laiptai")
        obj.set("data-kind", "stairs")
        obj.set("data-source-status", "proposal")
        obj.set("data-source", '{"type":"user-instruction","note":"new source"}')
        catalog = catalog_from_svg(ET.tostring(root), REGISTRY)
        current = next(element for element in catalog["objects"] if element["id"] == "a")
        self.assertEqual((current["name"], current["kind"], current["source_status"]),
                         ("Nauji laiptai", "stairs", "proposal"))
        self.assertEqual(current["source"]["note"], "new source")

    def test_find_normalizes_lithuanian_names_aliases_and_zone_names(self):
        self.assertEqual(find_objects(self.catalog, "siaurine iejimo")[0]["id"], "a")
        self.assertEqual(find_objects(self.catalog, "LAIPTAI a")[0]["id"], "a")
        self.assertEqual([obj["id"] for obj in find_objects(self.catalog, zone="siaure")], ["a"])
        self.assertEqual([obj["id"] for obj in find_objects(self.catalog, zone="iejimas")], ["a"])
        self.assertNotIn("svg_fragment", find_objects(self.catalog, "a")[0])
        with self.assertRaises(CatalogError):
            find_objects(self.catalog, zone="missing-zone")

    def test_containers_are_excluded_unless_requested_by_exact_id(self):
        self.assertNotIn("svg:map-drawing", {obj["id"] for obj in find_objects(self.catalog)})
        self.assertEqual(find_objects(self.catalog, "svg:map-drawing")[0]["id"], "svg:map-drawing")

    def test_context_has_neighbors_and_one_combined_output_budget(self):
        result = context_for_bbox(self.catalog, [8,19,15,25], limit=2)
        self.assertEqual([obj["id"] for obj in result["selected"]], ["a"])
        self.assertEqual([obj["id"] for obj in result["neighbors"]], ["b"])
        self.assertFalse(result["truncated"])
        limited = context_for_bbox(self.catalog, [8,19,15,25], limit=1)
        self.assertEqual(limited["counts"], {"selected": 1, "neighbors": 1, "returned": 1})
        self.assertTrue(limited["truncation"]["neighbors"])
        self.assertEqual(context_for_bbox(self.catalog, [0,0,100,100], limit=0)["counts"]["returned"], 0)

    def test_invalid_queries_fail_without_silent_coordinate_coercion(self):
        for bounds in ([10,0,0,10], [0,0,float("nan"),10], [1,2,3]):
            with self.subTest(bounds=bounds), self.assertRaises(CatalogError):
                context_for_bbox(self.catalog, bounds)
        with self.assertRaises(CatalogError):
            find_objects(self.catalog, limit=-1)

    def test_missing_references_duplicate_and_empty_ids_are_rejected(self):
        invalid = [FIXTURE.replace('url(#finish)', 'url(#missing)'),
                   FIXTURE.replace('data-object-id="b"', 'data-object-id="a"'),
                   FIXTURE.replace('id="seam"', 'id="district"'),
                   FIXTURE.replace('data-object-id="b"', 'data-object-id=""'),
                   FIXTURE.replace('data-object-id="a"', 'data-former-id="a"')
                          .replace('data-object-id="b"', 'data-former-id="b"')]
        for document in invalid:
            with self.subTest(document=document[:80]), self.assertRaises(CatalogError):
                catalog_from_svg(document)

    def test_unsafe_or_unresolved_geometry_is_rejected(self):
        for addition in ('<script>alert(1)</script>', '<foreignObject/>', '<text>Unknown font bounds</text>',
                         '<style>rect{transform:scale(2)}</style>', '<g onclick="alert(1)"/>',
                         '<use href="https://example.test/a.svg#x"/>',
                         '<path d="M0 0L2 2" fill="url(https://example.test/a.svg#x)"/>'):
            with self.subTest(addition=addition), self.assertRaises(CatalogError):
                catalog_from_svg(FIXTURE.replace('</svg>', addition+'</svg>'))
        with self.assertRaises(CatalogError):
            catalog_from_svg('<!DOCTYPE svg [<!ENTITY x "boom">]>'+FIXTURE)
        with self.assertRaises(CatalogError):
            catalog_from_svg(('<!DOCTYPE svg [<!ENTITY x "boom">]>'+FIXTURE).encode('utf-16'))

    def test_hidden_supplementary_nodes_are_not_advertised_as_visible(self):
        addition = '<g display="none"><g id="hidden"><rect width="1000" height="1000"/></g></g>'
        catalog = catalog_from_svg(FIXTURE.replace('</svg>', addition+'</svg>'))
        self.assertNotIn('svg:hidden', {obj['id'] for obj in catalog['objects']})

    def test_paint_only_css_also_applies_inside_definitions(self):
        document = FIXTURE.replace('<pattern id="base"', '<pattern style="translate:10px 0" id="base"')
        with self.assertRaises(CatalogError):
            catalog_from_svg(document)

    def test_inspect_summarizes_shared_definition_dependents(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo/'planas').mkdir()
            definitions = '<defs><clipPath id="shared"><rect width="500" height="500"/></clipPath></defs>'
            objects = ''.join(f'<g data-object-id="object-{i}" clip-path="url(#shared)">'
                              '<rect width="2" height="3"/></g>' for i in range(250))
            document = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 500">{definitions}{objects}</svg>'
            (repo/'planas/map.svg').write_text(document, encoding='utf-8')
            result = inspect_object(repo, 'object-0')
            definition = result['reference_definitions'][0]
            self.assertEqual(definition['dependent_count'], 250)
            self.assertNotIn('dependents', definition)
            self.assertLess(len(json.dumps(result)), 3000)
            result = inspect_object(repo, 'def:shared')
            self.assertEqual(result['dependent_count'], 250)
            self.assertEqual(len(result['dependents']), 20)
            self.assertTrue(result['dependents_truncated'])

    def test_inspect_returns_only_target_fragment_and_ancestor_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo/'planas').mkdir()
            (repo/'map_engine').mkdir()
            (repo/'planas/map.svg').write_text(FIXTURE, encoding='utf-8')
            (repo/'map_engine/registry.json').write_text(json.dumps(REGISTRY), encoding='utf-8')
            result = inspect_object(repo, 'a')
            self.assertIn('data-object-id="a"', result['svg_fragment'])
            self.assertNotIn('data-object-id="b"', result['svg_fragment'])
            self.assertEqual(result['ancestor_transform'], [1,0,0,1,10,20])
            self.assertEqual(inspect_object(repo, 'svg:seam')['id'], 'svg:seam')
            self.assertEqual(inspect_object(repo, 'def:finish')['id'], 'finish')
            with self.assertRaises(CatalogError):
                inspect_object(repo, 'retired')
            escaped = {**REGISTRY, 'source': {'path': '../outside.svg'}}
            (repo/'map_engine/registry.json').write_text(json.dumps(escaped), encoding='utf-8')
            with self.assertRaises(CatalogError):
                load_catalog(repo)


class CurrentMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = (REPO/'planas/map.svg').read_bytes()
        cls.root = ET.fromstring(cls.before)
        cls.catalog = load_catalog(REPO)

    def test_every_current_data_object_has_exactly_one_catalog_entry(self):
        expected = [element.get('data-object-id') for element in self.root.iter()
                    if element.get('data-object-id')]
        actual = [obj['id'] for obj in self.catalog['objects'] if not obj['is_supplementary']]
        self.assertTrue(expected)
        self.assertEqual(len(expected), len(set(expected)))
        self.assertEqual(set(actual), set(expected))
        self.assertEqual(len(actual), len(expected))
        # This follows the SVG when future approved edits intentionally add/remove objects.
        # At engine v1's baseline it exercises all 881 data objects, not a sampled subset.
        self.assertEqual(self.catalog['map_hash'], hashlib.sha256(self.before).hexdigest())

    def test_named_survey_geometry_and_all_definitions_are_addressable(self):
        objects = {obj['id']: obj for obj in self.catalog['objects']}
        for name in ('liepojos6-survey-seam', 'kretingos51-survey-stairs', 'liepojos2-survey-landing',
                     'liepojos2-south-approach', 'liepojos4-survey-landing', 'liepojos6-survey-landing'):
            if any(element.get('id') == name for element in self.root.iter()):
                self.assertIn('svg:'+name, objects)
                self.assertIsNotNone(objects['svg:'+name]['bbox'])
        xml_ids = {element.get('id') for element in self.root.iter() if element.get('id')}
        for item in [*self.catalog['objects'], *self.catalog['definitions']]:
            self.assertTrue(set(item['references']).issubset(xml_ids))
        self.assertTrue(any(item['dependents'] for item in self.catalog['definitions']))

    def test_catalog_operations_never_mutate_the_geometry_source(self):
        find_objects(self.catalog, 'laiptai', limit=3)
        context_for_bbox(self.catalog, [30,308,33,312], limit=3)
        self.assertEqual((REPO/'planas/map.svg').read_bytes(), self.before)

    def test_default_current_map_inspection_and_context_are_bounded(self):
        identifiers = {obj['id'] for obj in self.catalog['objects']}
        identifier = ('svg:liepojos6-survey-seam' if 'svg:liepojos6-survey-seam' in identifiers
                      else next(obj['id'] for obj in self.catalog['objects'] if not obj['is_container']))
        inspected = inspect_object(REPO, identifier)
        summary = {key: value for key, value in inspected.items() if key != 'svg_fragment'}
        self.assertLess(len(json.dumps(summary, ensure_ascii=False)), 6000)
        for definition in summary['reference_definitions']:
            self.assertNotIn('dependents', definition)
            self.assertIsInstance(definition['dependent_count'], int)
        context = context_for_bbox(self.catalog, [30,308,33,312], limit=4)
        self.assertLessEqual(len(context['selected'])+len(context['neighbors']), 4)
        self.assertLess(len(json.dumps(context, ensure_ascii=False)), 6000)


if __name__ == '__main__':
    unittest.main()
