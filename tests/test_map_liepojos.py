"""Regression checks for the stop, the two sides of the aisle and the inset."""
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Point, union_all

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

    def test_perpendicular_and_parallel_rows_leave_inlet_open(self):
        west, east, north = ("proposal-d-west-parking-surface", "k17-northeast-terminal-bay",
                             "proposal-d-north-parking-surface")
        approach = "k48-liepojos-approach"
        shapes = {s.key: s.shape for s in self.sheets if s.key in {west, east, north, approach}}
        for name, count, width, depth in (
            (west, 21, 2.5, 5.1), (east, 3, 2.99, 6.67), (north, 6, 2.5, 5.1)
        ):
            obj = self.root.find(f".//*[@data-object-id='{name}']")
            with self.subTest(row=name):
                self.assertEqual(int(obj.get("data-proposal-count")), count)
                self.assertEqual(float(obj.get("data-proposal-bay-width")), width)
                self.assertEqual(float(obj.get("data-proposal-bay-depth")), depth)
                self.assertLess(shapes[name].intersection(shapes[approach]).area, 1e-6)
        self.assertGreater(shapes[east].distance(shapes[north]), 6.5)
        throat = LineString([(66.30, 138.72), (69.64, 142.14)])
        self.assertTrue(self.floor.covers(throat.buffer(RADIUS)))

    def test_stop_parallel_bays_and_flush_pedestrian_edge(self):
        from map_engine.parking_quality import _groups, _parts, _rect

        row, apron = "k17-northeast-terminal-bay", "k48-liepojos-approach"
        parts = {s.key: s.shape for s in self.sheets if s.key in {row, apron}}
        a, b = (82.563, 125.212), (67.998, 140.285)
        # The raised tip used to project into the aisle. The complete front
        # must line up with the end of the neighbouring 21-place row.
        corner = (69.236328386630, 143.307072390951)
        # Extend the kerb axis to reach the neighbouring row.
        axis = LineString([a, (2 * b[0] - a[0], 2 * b[1] - a[1])])
        depth = axis.distance(Point(corner))
        self.assertAlmostEqual(parts[row].area, 20 * depth, places=6)
        face = axis.offset_curve(-depth)
        edge = LineString([face.coords[0], corner])
        self.assertAlmostEqual(parts[apron].boundary.intersection(edge.buffer(1e-6)).length,
                               edge.length - 20, places=4)
        marks = []
        for group in _groups(self.root):
            for node in group:
                if node.get("fill") != "#faf4df":
                    continue
                for mark in _parts(node):
                    if parts[row].intersection(mark).area < 0.02:
                        continue
                    self.assertTrue(parts[row].buffer(1e-7).covers(mark))
                    _, length, width = _rect(mark)
                    self.assertAlmostEqual(length, depth - .153, places=5)
                    self.assertAlmostEqual(width, .12, places=5)
                    marks.append(axis.project(mark.centroid))
        self.assertEqual(len(marks), 4)
        for actual, expected in zip(sorted(marks), (.06, 20 / 3, 40 / 3, 19.94)):
            self.assertAlmostEqual(actual, expected, places=5)
