"""Drawing request generation against temporary sources; never edits the map."""

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from map_engine.drawing import DrawingError, make_request


ROOT = Path(__file__).resolve().parents[1]


class DrawingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        (self.repo / "map_engine").mkdir()
        (self.repo / "planas").mkdir()
        self.svg = self.repo / "planas/map.svg"
        self.svg.write_text('''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-20 -20 40 40">
          <defs><pattern id="walkway-bond" width=".2" height=".2"/>
          <pattern id="court-bond" width=".8" height=".8"/></defs>
          <g id="map-drawing"><g data-object-id="existing"><rect width="1" height="1"/></g></g>
        </svg>''', encoding="utf-8")
        self.registry = self.repo / "map_engine/registry.json"
        self.registry.write_text(json.dumps({"source": {"path": "planas/map.svg"}, "materials": [
            {"id": "walkway-pavers", "definition_ids": ["walkway-bond"]},
            {"id": "parking-pavers", "definition_ids": ["court-bond"]},
        ]}), encoding="utf-8")

    def spec(self, shape="polygon", **overrides):
        value = {"type": shape, "id": "new-drawing", "name": "New drawing",
                 "kind": "walk", "source": "explicit test coordinates"}
        if shape == "polygon":
            value.update(points=[[0, 0], [4, 0], [4, 2], [0, 2]], material_id="walkway-pavers")
        elif shape == "polyline":
            value.update(points=[[0, 0], [4, 0], [4, 2]])
        elif shape == "rectangle":
            value.update(center=[10, 20], width=4, depth=2, angle=90, material_id="walkway-pavers")
        else:
            value.update(kind="parking", center=[0, 0], count=3,
                         footprint=[[-3.75, -2.5], [3.75, -2.5], [3.75, 2.5], [-3.75, 2.5]])
        value.update(overrides)
        return value

    def result(self, spec):
        request = make_request(self.repo, spec)
        self.assertEqual(len(request["operations"]), 1)
        operation = request["operations"][0]
        self.assertEqual(operation["op"], "add_object")
        self.assertEqual(operation["object_id"], spec["id"])
        return request, ET.fromstring(operation["xml"])

    def test_polygon_has_explicit_metadata_and_existing_material(self):
        name = 'Takas "A" & B'
        request, group = self.result(self.spec(name=name, status="needs-verification"))
        self.assertEqual(group.get("data-name"), name)
        self.assertEqual(group.get("data-kind"), "walk")
        self.assertEqual(group.get("data-source-status"), "needs-verification")
        self.assertEqual(group.get("data-source"), "explicit test coordinates")
        self.assertEqual(group[0].get("fill"), "url(#walkway-bond)")
        self.assertEqual(group[0].get("stroke"), "none")
        self.assertEqual(group[0].get("points"), "0,0 4,0 4,2 0,2")
        self.assertEqual(request["title"], "Pridėti: " + name)

    def test_polyline_uses_metric_dna_stroke(self):
        _, group = self.result(self.spec("polyline", kind="kerb", stroke_width=.134))
        self.assertEqual(group[0].tag, "polyline")
        self.assertEqual(group[0].get("fill"), "none")
        self.assertEqual(group[0].get("stroke"), "#bcb9ae")
        self.assertEqual(group[0].get("stroke-width"), "0.134")
        self.assertNotIn("vector-effect", group[0].attrib)

    def test_wall_threshold_follows_a_selected_edge_in_either_direction(self):
        self.svg.write_text(self.svg.read_text().replace(
            '<g data-object-id="existing">', '<g data-object-id="host" data-kind="building">'
            '<path d="M1 1L4 5L0 8Z"/></g><g data-object-id="existing">'))
        spec = dict(type="wall-threshold", id="sill", name="Durys", kind="door", source="fixture",
                    building="host", wall_start=[1, 1], wall_end=[4, 5], offset=2, width=1.2)
        for start, end, offset in [([1, 1], [4, 5], 2), ([4, 5], [1, 1], 3)]:
            _, group = self.result(dict(spec, wall_start=start, wall_end=end, offset=offset))
            self.assertEqual(group.get("data-host-building"), "host")
            self.assertEqual(group.get("data-door-profile"), "plain")
            x, y, x2, y2 = map(float, group.get("data-door-axis").split())
            self.assertAlmostEqual((x + x2) / 2, 2.2)
            self.assertAlmostEqual((y + y2) / 2, 2.6)
            self.assertAlmostEqual(abs(x2 - x), .72)
            self.assertAlmostEqual(abs(y2 - y), .96)
            corners = [tuple(map(float, s.split(","))) for s in group[0].get("points").split()]
            self.assertAlmostEqual(sum(x for x, _ in corners) / 4, 2.284)
            self.assertAlmostEqual(sum(y for _, y in corners) / 4, 2.537)
            self.assertAlmostEqual(abs(corners[1][0] - corners[0][0]), .72)
            self.assertAlmostEqual(abs(corners[1][1] - corners[0][1]), .96)
        for changes in [dict(offset=.2), dict(offset=4.8), dict(wall_end=[2, 2]),
                        dict(building="existing"), dict(kind="parking"), dict(opening_type="guessed")]:
            with self.subTest(changes=changes), self.assertRaises(DrawingError):
                make_request(self.repo, dict(spec, **changes))

    def test_miter_clearance_is_local_to_corners(self):
        from map_engine.zones import _Shape, _shapes_overlap

        perimeter = _Shape([([(0, 0), (10, 0), (10, 10), (0, 10)], True, True)],
                           .4, [-.4, -.4, 10.4, 10.4], True, .1)
        def panel(x, y):
            return _Shape([([(x, y), (x+.1, y), (x+.1, y+.1), (x, y+.1)], True, True)],
                          0, [x, y, x+.1, y+.1])
        for x, y, overlap in [(5, -.2, False), (5, -.15, True),
                              (-.2, -.2, True), (5, 5, True), (-.5, -.5, False)]:
            door = panel(x, y)
            self.assertEqual(_shapes_overlap(perimeter, door), overlap)
            self.assertEqual(_shapes_overlap(door, perimeter), overlap)

    def test_rectangle_rotation_is_clockwise_in_svg_coordinates(self):
        _, group = self.result(self.spec("rectangle"))
        self.assertEqual(group[0].get("points"), "11,18 11,22 9,22 9,18")
        self.assertEqual(group.get("data-source-status"), "proposal")
        self.assertNotIn("transform", group.attrib, "Patterns retain their common world-space phase")

    def test_parking_row_defaults_and_paint_fit_inside_exact_footprint(self):
        spec = self.spec("parking-row")
        request, group = self.result(spec)
        self.assertEqual(make_request(self.repo, spec), request, "Generation is deterministic")
        self.assertEqual(group.get("data-proposal-count"), "3")
        self.assertEqual(group.get("data-proposal-bay-width"), "2.5")
        self.assertEqual(group.get("data-proposal-bay-depth"), "5.0")
        self.assertEqual(group.get("data-proposal-line-width"), "0.12")
        self.assertEqual(group.get("data-source-status"), "proposal")
        self.assertEqual(len(group), 6)  # surface, four shared dividers, rear line
        self.assertEqual(group[0].get("fill"), "url(#court-bond)")
        for polygon in group:
            self.assertEqual(polygon.get("stroke"), "none")
            points = [tuple(map(float, pair.split(","))) for pair in polygon.get("points").split()]
            for x, y in points:
                self.assertGreaterEqual(x, -3.75)
                self.assertLessEqual(x, 3.75)
                self.assertGreaterEqual(y, -2.5)
                self.assertLessEqual(y, 2.5)

    def test_parking_row_rejects_narrow_footprint_without_shrinking(self):
        spec = self.spec("parking-row", footprint=[[-3.74, -3], [3.74, -3], [3.74, 3], [-3.74, 3]])
        original = copy.deepcopy(spec)
        with self.assertRaisesRegex(DrawingError, "does not fit"):
            make_request(self.repo, spec)
        self.assertEqual(spec, original)

    def test_concave_notch_rejected_even_with_all_four_corners_inside(self):
        # A U-shaped footprint: all four row corners lie in its two arms, but
        # both horizontal row edges cross the missing central strip.
        footprint = [[-5, -5], [5, -5], [5, 5], [1, 5], [1, 0], [-1, 0], [-1, 5], [-5, 5]]
        with self.assertRaisesRegex(DrawingError, "does not fit"):
            make_request(self.repo, self.spec("parking-row", center=[0, 2], count=2,
                                              width=2, depth=2, footprint=footprint))

    def test_rotated_row_and_closed_polygon_are_supported(self):
        _, group = self.result(self.spec("parking-row", center=[3, 4], angle=31, count=2,
                                        footprint=[[-10, -10], [10, -10], [10, 10], [-10, 10]]))
        self.assertEqual(group.get("data-proposal-angle"), "31.0")
        closed = self.spec(points=[[0, 0], [4, 0], [4, 2], [0, 2], [0, 0]])
        _, group = self.result(closed)
        self.assertEqual(len(group[0].get("points").split()), 4)

    def test_rejects_invalid_coordinates_and_non_simple_polygons(self):
        invalid = [
            [[0, 0], [1, 1], [float("nan"), 0]],
            [[0, 0], [1, 1], [float("inf"), 0]],
            [[0, 0], [1, 1], [1e300, 0]],
            [[0, 0], [1, 0], [2, 0]],
            [[0, 0], [2, 2], [0, 2], [2, 0]],
            [[0, 0], [4, 0], [4, 2], [2, 0], [0, 2]],
            [[0, 0], [4, 0], [2, 0], [2, 2], [0, 2]],
            [[0, 0], [0, 0], [1, 1]],
            [[False, 0], [1, 0], [1, 1]],
        ]
        for points in invalid:
            with self.subTest(points=points), self.assertRaises(DrawingError):
                make_request(self.repo, self.spec(points=points))

    def test_rejects_bad_dimensions_ids_statuses_and_missing_footprint(self):
        cases = [
            self.spec("rectangle", width=0), self.spec("rectangle", depth=-1),
            self.spec("rectangle", angle=float("inf")), self.spec(id="bad/id"), self.spec(id="svg:layer"),
            self.spec(id="existing"), self.spec("parking-row", count=True), self.spec("parking-row", count=2.5),
            self.spec("parking-row", count=0), self.spec("parking-row", count=251),
            self.spec("parking-row", line_width=0), self.spec("parking-row", line_width=2.5),
            self.spec("parking-row", footprint=None), self.spec("parking-row", status="historical-source"),
            self.spec(status="verified"), self.spec(status=[]), self.spec(type=[]),
            self.spec("polyline", points=[[0, 0], [0, 0]]), self.spec("polyline", stroke="none"),
            self.spec("polyline", stroke="url(https://example.com/image)"), self.spec(units="mm"),
        ]
        for spec in cases:
            with self.subTest(spec=spec), self.assertRaises(DrawingError):
                make_request(self.repo, spec)

    def test_material_must_exist_in_both_registry_and_current_svg(self):
        with self.assertRaisesRegex(DrawingError, "material_id"):
            make_request(self.repo, self.spec(material_id="invented-material"))
        self.svg.write_text(self.svg.read_text().replace('id="walkway-bond"', 'id="renamed-pattern"'))
        with self.assertRaisesRegex(DrawingError, "missing or ambiguous"):
            make_request(self.repo, self.spec())

    def test_builder_never_writes_sources_or_mutates_the_spec(self):
        before_svg, before_registry = self.svg.read_bytes(), self.registry.read_bytes()
        spec = self.spec("parking-row")
        saved = copy.deepcopy(spec)
        make_request(self.repo, spec)
        self.assertEqual(spec, saved)
        self.assertEqual(self.svg.read_bytes(), before_svg)
        self.assertEqual(self.registry.read_bytes(), before_registry)

    def test_current_map_material_lookup_is_read_only(self):
        path = ROOT / "planas/map.svg"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        spec = self.spec("rectangle", id="request-only-drawing-test", center=[75, 283], width=2, depth=1, angle=0)
        request = make_request(ROOT, spec)
        self.assertIn("url(#walkway-bond)", request["operations"][0]["xml"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before)


if __name__ == "__main__":
    unittest.main()
