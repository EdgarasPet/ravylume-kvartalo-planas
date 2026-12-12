"""Regression checks for the stop, the two sides of the aisle and the inset."""
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, union_all

from map_engine.route_obstacles import obstacles
from map_engine.surface_quality import _sheets
from map_engine.walk_routes import RADIUS, ground


class LiepojosTest(unittest.TestCase):
    svg = Path(__file__).resolve().parents[1] / "planas/map.svg"

    @classmethod
    def setUpClass(cls):
        cls.root = ET.parse(cls.svg).getroot()
        cls.masks = []
        cls.sheets = list(_sheets(cls.root, cls.masks, routing=True))
        repo = Path(__file__).resolve().parents[1]
        cls.registry = json.loads((repo / "map_engine/registry.json").read_bytes())["objects"]
        cls.floor, cls.walks, _ = ground(cls.root, cls.registry, layers=(cls.sheets, cls.masks))

    def test_platform_furniture_keeps_boarding_strip_open(self):
        furniture = {key: footprint for key, role, footprint in obstacles(self.root, self.registry)
                     if role == "fixture" and key.startswith("k48-liepojos-")}
        self.assertTrue({"k48-liepojos-shelter", "k48-liepojos-bench",
                         "k48-liepojos-stop"} <= set(furniture))
        cycle = union_all([s.shape for s in self.sheets if s.kind == "cycleway"])
        self.assertFalse(cycle.is_empty)
        paving = union_all([shape for _, shape in self.walks])
        for key, part in furniture.items():
            with self.subTest(key=key):
                self.assertTrue(paving.covers(part))
                # The shelter backs onto the cycle strip. This is a material
                # separation, not the walking route, which is on the other side.
                self.assertTrue(part.disjoint(cycle))
        # A continuous 60 cm probe between the kerb and the real feet of
        # every fixture. The canopy projection does not close the platform.
        edge = LineString([(52.211, 144.516), (75.381, 120.762)]).offset_curve(1.05)
        corridor = LineString([edge.interpolate(s) for s in (19.95, 31.45)])
        self.assertTrue(self.floor.covers(corridor.buffer(RADIUS, cap_style="flat")))

    def test_rows_share_module_and_leave_pedestrian_inlet_open(self):
        west, east, north = ("proposal-d-west-parking-surface", "k17-northeast-terminal-bay",
                             "proposal-d-north-parking-surface")
        approach = "k48-liepojos-approach"
        shapes = {s.key: s.shape for s in self.sheets if s.key in {west, east, north, approach}}
        for name, count in ((west, 21), (east, 8), (north, 6)):
            obj = self.root.find(f".//*[@data-object-id='{name}']")
            with self.subTest(row=name):
                self.assertEqual(int(obj.get("data-proposal-count")), count)
                self.assertEqual(float(obj.get("data-proposal-bay-width")), 2.5)
                self.assertEqual(float(obj.get("data-proposal-bay-depth")), 5.1)
                self.assertLess(shapes[name].intersection(shapes[approach]).area, 1e-6)
        self.assertGreater(shapes[east].distance(shapes[north]), 6.5)
        throat = LineString([(66.30, 138.72), (69.64, 142.14)])
        self.assertTrue(self.floor.covers(throat.buffer(RADIUS)))
