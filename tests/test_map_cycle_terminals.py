import math
import unittest

from shapely import LineString, Polygon, box

from map_engine.cycle_terminals import full_width_mouth


class CycleTerminalTests(unittest.TestCase):
    def test_angled_road_cut_preserves_the_incoming_width_at_both_kerb_faces(self):
        road = Polygon([(0, 0), (12, 0), (12, 9), (0, 3)])
        port = ((4, 5), (5, 5.5))
        mid = (4.5, 5.25)
        approach = LineString([(4.5, 18), mid])
        strip = Polygon([*port, (5.75, 7.5), (5.75, 18), (3.25, 18), (3.25, 7.5)])
        for axis in (approach, approach.reverse()):
            finish, seam, metrics = full_width_mouth(strip, port, road, axis)
            self.assertAlmostEqual(metrics["previous_width_m"], 1.0, places=4)
            self.assertAlmostEqual(metrics["mouth_width_m"], 2.5, places=4)
            self.assertAlmostEqual(metrics["face_width_m"], 2.5, places=4)
            self.assertAlmostEqual(seam.length, 2.5 * math.hypot(1, 0.5), places=4)
            self.assertLess(finish.intersection(road.buffer(-0.075)).area, 1e-8)
            self.assertGreater(metrics["sections"][-1]["across_road_cut_m"], 0)

    def test_constrained_gate_shifts_onto_available_pavement(self):
        road = box(-8, -8, 8, 0)
        axis = LineString([(0, 8), (0, 0)])
        port = ((-1, 0), (1, 0))
        strip = Polygon([*port, (1.25, 2.4), (1.25, 8), (-1.25, 8), (-1.25, 2.4)])
        lawn = box(-3, 0, -1.12, 0.2)
        finish, _, metrics = full_width_mouth(strip, port, road, axis, lawn=lawn)
        self.assertGreater(metrics["side_shift_m"], 0)
        self.assertLess(finish.intersection(lawn).area, 1e-8)
        self.assertAlmostEqual(metrics["mouth_width_m"], 2.5, places=4)
        with self.assertRaises(ValueError):
            full_width_mouth(strip, port, road, axis, lawn=box(-8, -1, 8, 0.2))
