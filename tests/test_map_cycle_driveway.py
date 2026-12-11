"""Continuity at the two driveway landings and the edge of the survey."""

import unittest

from shapely import LineString, Point, Polygon, box, union_all

from map_engine.cycle_driveway import fit_boundary_end, fit_driveway


class CycleDrivewayTests(unittest.TestCase):
    def test_driveway_keeps_width_and_restores_the_original_surface_at_both_sides(self):
        middle = (
            LineString([(0, 0), (12, 0)]),
            box(0, -1.35, 12, 1.35),
            [[(0, -1.35), (0, 1.35)], [(12, -1.35), (12, 1.35)]],
        )
        north = (
            LineString([(18, 0), (30, 0)]),
            box(18, -1.35, 30, 1.35),
            [[(18, -1.35), (18, 1.35)], [(30, -1.35), (30, 1.35)]],
        )
        original = box(12, -1.35, 18, 1.35)
        left, right, stripe, masks, stats = fit_driveway(
            middle, north, original, Polygon(), Polygon()
        )
        result = union_all([left[1], stripe, right[1]])
        for x in [9.1, 11.9, 12, 12.1, 15, 17.9, 18, 18.1, 20.9]:
            line = LineString([(x, -2), (x, 2)])
            self.assertAlmostEqual(result.intersection(line).length, 2.5, places=5)
        self.assertAlmostEqual(sum(mask.area for mask, _ in masks), 1.2)
        self.assertEqual(stats["axis_shift_m"], 0)
        self.assertLess(
            union_all([mask for mask, _ in masks] + [stripe])
            .symmetric_difference(original)
            .area,
            1e-8,
        )
        with self.assertRaises(ValueError):
            fit_driveway(middle, north, original, Point(15, 0).buffer(0.5), Polygon())

    def test_oblique_boundary_stays_oblique_and_has_full_projected_width(self):
        port = [(-0.25, -1.4), (0.25, 1.4)]
        surface = Polygon([*port, (12, 1.25), (12, -1.25)])
        axis = LineString([(0, 0), (12, 0)])
        fitted, stats = fit_boundary_end(
            (axis, surface, [port, [(12, -1.25), (12, 1.25)]]), 0
        )
        gate = LineString(fitted[2][0])
        self.assertTrue(LineString(port).buffer(1e-9).covers(gate))
        self.assertEqual(stats["projected_after_m"], 2.5)
        self.assertGreater(gate.length, stats["projected_after_m"])
        for x in [0.3, 1, 1.9]:
            self.assertAlmostEqual(
                fitted[1].intersection(LineString([(x, -3), (x, 3)])).length,
                2.5,
                places=5,
            )
