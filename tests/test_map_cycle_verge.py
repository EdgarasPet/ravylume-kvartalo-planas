import unittest

from shapely import LineString, Point, Polygon, box

from map_engine.cycle_verge import lawn_infill, verge_returns


class CycleVergeTests(unittest.TestCase):
    def test_only_the_superseded_terminal_edge_retires(self):
        lawn = box(0, -2, 8, 0)
        former = box(-2, 0, 10, 2.5)
        cycle = box(-2, 0.18, 10, 2.68)
        kerbs = [
            ("old", LineString([(0, 0), (2, 0)])),
            ("return", LineString([(0, 0), (0, -1)])),
            ("cross", LineString([(0, 0), (1, 1)])),
            ("other", LineString([(2, 0), (5, 0)])),
        ]
        keep, extension, retired = verge_returns(lawn, former, cycle, kerbs)
        self.assertEqual(retired, ["old"])
        self.assertTrue(keep.covers(Point(0, -1)))
        self.assertTrue(extension.covers(Point(0, 0.10)))
        self.assertTrue(extension.covers(Point(8, 0.10)))
        self.assertFalse(extension.covers(Point(8, 0.16)))
        self.assertEqual(extension.intersection(lawn).area, 0)

    def test_infill_uses_shared_bank_and_keeps_paths_clear(self):
        lawn = box(0, -2, 8, 0)
        former = box(-2, 0, 10, 2.5)
        cycle = Polygon([(-2, 0), (0, 0), (4, 0.22), (8, 0), (10, 0), (10, 3), (-2, 3)])
        footway = box(2, -2, 3, 0.06)
        road = box(6, -2, 7, 0.09)
        patch = lawn_infill(lawn, former, cycle, footway, road)
        self.assertTrue(patch.covers(Point(4, 0.15)))
        self.assertTrue(patch.covers(Point(4, -0.02)))
        self.assertFalse(patch.covers(Point(4, -0.12)))
        self.assertEqual(patch.intersection(footway.union(road).union(cycle)).area, 0)
        self.assertLessEqual(patch.bounds[2], 8)
        self.assertGreaterEqual(patch.bounds[0], 0)

    def test_source_geometry_must_identify_a_nearby_shared_bank(self):
        lawn = box(0, 0, 2, 2)
        former = box(2, 0, 4, 2)
        distant = box(3, 0, 5, 2)
        with self.assertRaisesRegex(ValueError, "survey"):
            lawn_infill(lawn, former, distant, Polygon(), Polygon())
        self.assertTrue(
            lawn_infill(lawn, distant, distant, Polygon(), Polygon()).is_empty
        )
