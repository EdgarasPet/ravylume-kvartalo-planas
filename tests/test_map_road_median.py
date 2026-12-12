"""Median calibration against synthetic rotations and the northern district exit."""

import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Point, box
from shapely.affinity import rotate

from map_engine.geometry import IDENTITY
from map_engine.road_median import GUIDES, KEY, fit, proposal
from map_engine.surface_quality import _shape


class MedianTests(unittest.TestCase):
    def scene(self, angle=0, end=1.66, width=.12):
        def turn(obj):
            return rotate(obj, angle, origin=(0, 0))

        extent = box(-1, -10, 20, 10)
        pair = [turn(LineString([(0, .118*i), (21, end*i)]).buffer(
            width/2, cap_style="flat").intersection(extent)) for i in (-1, 1)]
        return pair, turn(extent)

    def test_round_tip_single_paint_station_and_open_rim_for_rotated_guides(self):
        for angle in (0, 44, -135, 90):
            with self.subTest(angle=angle):
                old, extent = self.scene(angle)
                lawn, kerb, paint = fit(old, extent)
                self.assertTrue(kerb.is_simple)
                self.assertFalse(kerb.is_ring)
                self.assertAlmostEqual(kerb.intersection(extent.boundary).length, 0)
                for end in (kerb.coords[0], kerb.coords[-1]):
                    self.assertLess(Point(end).distance(extent.boundary), 1e-6)
                self.assertAlmostEqual(paint[0].area, paint[1].area)
                for guide, stripe in zip(old, paint):
                    self.assertGreaterEqual(guide.distance(lawn) - .075, .10)
                    self.assertLess(stripe.difference(guide).area, 1e-7)
                self.assertAlmostEqual(lawn.area, 17.3242, places=4)

    def test_refuse_parallel_narrow_or_unexpected_markings(self):
        for params in (dict(end=.118), dict(end=.8), dict(width=.2)):
            with self.subTest(params=params), self.assertRaises(ValueError):
                fit(*self.scene(**params))

    def test_live_median_ties_to_asphalt_without_retrimming_original_paint(self):
        root = ET.parse(Path(__file__).resolve().parents[1] / "planas/map.svg").getroot()

        def get(key):
            return root.find(f".//*[@data-object-id='{key}']")

        self.assertIsNotNone(get(KEY))
        self.assertEqual(proposal(root), [])
        lawn = _shape(get(KEY)[0], IDENTITY)
        self.assertAlmostEqual(lawn.area, 10.83361, places=4)
        get(GUIDES[0])[0].set("d", "M57 123L58 123L58 124L57 124Z")
        with self.assertRaisesRegex(ValueError, "paint"):
            proposal(root)
