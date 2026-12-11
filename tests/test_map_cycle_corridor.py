"""The published cycle geometry must still be reproducible from the source survey."""

import itertools
import unittest
from math import cos, sin
from pathlib import Path

from shapely import LineString

from map_engine.cycle_corridor import (
    WIDTH,
    dashes,
    measurements,
    profile,
    proposal,
    rectangle,
    ribbon,
    same_finish,
)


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
        self.assertEqual(
            [(op["object_id"], op.get("target")) for op in req["operations"]], []
        )

    def test_finish_precision_does_not_hide_a_short_spike_or_lost_hole(self):
        def path(edge):
            return {"d": "M0 0 L100 0 L100 1 " + edge + " L0 1 Z", "fill": "red"}

        base = path("L50 1")
        self.assertTrue(same_finish(base, path("L50.1 1 L50 1.001 L49.9 1")))
        self.assertFalse(same_finish(base, path("L50.1 1 L50 1.01 L49.9 1")))
        self.assertFalse(same_finish(base, dict(base, fill="green")))
        self.assertFalse(
            same_finish(base, dict(base, d=base["d"] + " M1 .5 L1.1 .5 L1.1 .6 Z"))
        )
