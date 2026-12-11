"""The published cycle geometry must still be reproducible from the source survey."""

import itertools
import unittest
from math import cos, sin
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Polygon

from map_engine.cycle_corridor import (
    NAME,
    WIDTH,
    dashes,
    measurements,
    profile,
    proposal,
    rectangle,
    ribbon,
)
from map_engine.zones import _linear_paths


class CycleCorridorTests(unittest.TestCase):
    def test_offsets_and_cadence(self):
        axis = LineString([(0, 0), (20, 0)])
        shape = ribbon(axis, [(0, -1.25), (0, 1.25)], [(20, -1.25), (20, 1.25)])
        self.assertEqual(measurements(axis, shape), [WIDTH, WIDTH, 64])
        marks = list(dashes(axis))
        self.assertEqual(len(marks), 5)
        self.assertTrue(all(abs(x.length - 1) < 1e-6 for x in marks))
        self.assertTrue(
            all(abs(a.distance(b) - 3) < 1e-6 for a, b in itertools.pairwise(marks))
        )
        self.assertEqual(list(dashes(LineString([(0, 0), (0, 1)]))), [])

    def test_bend_profile_and_squares(self):
        axis = LineString([(15 * cos(i / 500), 15 * sin(i / 500)) for i in range(501)])
        _, radius, widths = profile(axis)
        self.assertAlmostEqual(radius[50], 15, delta=0.03)
        self.assertAlmostEqual(widths[50], 2.75, delta=0.051)
        self.assertAlmostEqual(rectangle((1, 3), (0.6, 0.8), 0.5, 0.5).area, 0.25)

    def test_published_corridor(self):
        svg = (Path(__file__).resolve().parents[1] / "planas/map.svg").read_bytes()
        req, metrics = proposal(svg)
        self.assertEqual(metrics["squares"], [20, 13])
        self.assertEqual(metrics["cycle_dashes"], 42)
        self.assertEqual(sum(r["count"] for r in metrics["road_runs"]), 34)
        for route in metrics["routes"]:
            self.assertGreater(route["walk"]["samples"], 45)
            self.assertGreaterEqual(route["walk"]["min_m"], 1.50)
            self.assertGreaterEqual(route["after"][0], WIDTH - 0.001)
        # GEOS on Linux and Windows may order equivalent rings differently.
        # An actual change to paint or to any surface must still fail the build.
        layer = ET.fromstring(svg).find(f".//*[@data-object-id='{NAME}']")
        self.assertIsNotNone(layer)
        for op in req["operations"]:
            self.assertEqual(op["op"], "set_attributes")
            self.assertEqual(op["object_id"], NAME)
            current = layer[op["target"][0]].attrib
            new = op["attributes"]
            self.assertEqual(
                {k: v for k, v in current.items() if k != "d"},
                {k: v for k, v in new.items() if k != "d"},
            )

            def geometry(d):
                region = Polygon()
                for points, closed in _linear_paths(d):
                    self.assertTrue(closed)
                    region = region.symmetric_difference(Polygon(points).buffer(0))
                return region

            self.assertLess(
                geometry(current["d"]).symmetric_difference(geometry(new["d"])).area,
                0.0002,
            )
