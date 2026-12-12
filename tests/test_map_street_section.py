from collections import defaultdict
from math import dist
import unittest
import xml.etree.ElementTree as ET

from shapely import union_all

from map_engine import building_quality, quality
from map_engine.street_section import generate
from map_engine.topology import GROUND, Topology


class StreetSectionTest(unittest.TestCase):
    def check_section(self, start=(0, 0), end=(40, 0), bays=6, road_width=6.5,
                      walk_width=2., bay_width=2.5, bay_depth=5., driveway_width=5.):
        svg = generate(start, end, bays=bays, road_width=road_width, walk_width=walk_width,
                       bay_width=bay_width, bay_depth=bay_depth, driveway_width=driveway_width)
        topo = Topology(svg, {})
        self.assertFalse(topo.skipped)
        self.assertEqual(len(topo.shared), 10)
        areas, geometry = defaultdict(float), defaultdict(list)
        for part, shape in zip(topo.parts, topo.shapes):
            self.assertTrue(shape.is_valid)
            areas[part.role] += shape.area
            geometry[part.role].append(shape)
        length = dist(start, end)
        self.assertAlmostEqual(areas["road"], length * road_width)
        self.assertAlmostEqual(areas["parking"], bays * bay_width * bay_depth)
        self.assertAlmostEqual(areas["drive"], driveway_width * bay_depth)
        self.assertAlmostEqual(areas["walk"], (length + 4) * walk_width)
        self.assertAlmostEqual(areas["lawn"], (length - bays*bay_width - driveway_width) * bay_depth)
        ground = [g for role in GROUND for g in geometry[role]]
        self.assertAlmostEqual(union_all(ground).area, sum(g.area for g in ground))
        self.assertEqual(len(geometry["paint"]), bays + 1)
        for stripe in geometry["paint"]:
            self.assertLess(stripe.difference(geometry["parking"][0]).area, 1e-8)
        driveway = geometry["drive"][0].intersection(geometry["road"][0])
        self.assertAlmostEqual(driveway.length, driveway_width)
        for edge in geometry["kerb"]:
            self.assertAlmostEqual(edge.intersection(driveway).length, 0.)
        report = quality.audit(svg, {})
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["openings"][0]["route"]["target"], "pilot-side-walk")
        self.assertTrue(building_quality.audit(svg, {}, report)["ok"])
        return svg

    def test_default_deterministic_self_contained_tiles(self):
        svg = self.check_section()
        self.assertEqual(svg, generate())
        root = ET.fromstring(svg)
        patterns = {e.get("id") for e in root.findall(".//{*}pattern")}
        self.assertEqual(len(patterns), 5)
        for node in root.iter():
            if node.get("fill", "").startswith("url("):
                self.assertIn(node.get("fill")[5:-1], patterns)

    def test_rotated_relocated_and_resized(self):
        self.check_section((10, -4), (40, 36), bays=8, road_width=7., walk_width=2.4,
                           bay_width=2.6, bay_depth=5.1, driveway_width=6.)
        self.check_section((40, 10), (40, -30), bays=1)

    def test_shared_move_changes_only_two_surfaces_and_both_kerb_strokes(self):
        topo = Topology(generate(), {})
        ops, result = topo.expand([{"object_id": "pilot-road", "from": [0, 3.25], "to": [0, 3.55]}])
        self.assertEqual(result["objects"], ["pilot-kerb", "pilot-road", "pilot-walk"])
        self.assertEqual(len(ops), 4)

    def test_does_not_silently_truncate_or_squeeze_to_fit(self):
        for spec in (dict(end=(0, 0)), dict(bays=14), dict(bays=True), dict(walk_width=1),
                     dict(bay_width=.1), dict(driveway_width=-2), dict(road_width=float("nan"))):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                generate(**spec)
