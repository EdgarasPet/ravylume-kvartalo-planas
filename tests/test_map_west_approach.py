"""Regression probes for the western extension in the real SVG, in metres."""

import math
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from shapely import LineString, Point, box, union_all

from map_engine.geometry import IDENTITY
from map_engine.surface_quality import _shape
from map_engine.west_approach import _axes, _extent, _fillet, _strip, layout


class ApproachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ET.parse(
            Path(__file__).resolve().parents[1] / "planas/map.svg"
        ).getroot()
        cls.groups = {
            node.get("data-object-id"): node
            for node in cls.root.iter()
            if node.get("data-object-id")
        }
        cls.track = cls.geometry("cycle", "flush-gates")

    @classmethod
    def geometry(cls, *names):
        return union_all(
            [
                _shape(node, IDENTITY)
                for name in names
                for node in cls.groups["k62-west-" + name]
                if node.get("d") and node.get("fill") != "none"
            ]
        )

    def test_tangent_radii_and_short_edges(self):
        for sign in (-1, 1):
            axis = _fillet([(0, 0), (10, 0), (10, sign * 10)], 2)
            for x, y in list(axis.coords)[1:-1]:
                self.assertAlmostEqual(math.hypot(x - 8, y - sign * 2), 2)
            short = _fillet([(0, 0), (1, 0), (1, sign * 0.55), (2, sign * 0.55)], 22)
            self.assertTrue(short.is_simple)
        with self.assertRaises(ValueError):
            _fillet([(0, 0), (0, 0), (1, 2)], 5)

    def test_profile_is_carried_through_curve_and_former_clip(self):
        park, turn, south = _axes()
        extent = _extent()
        old = self.groups["liepojos-cycle-profile-v1"]
        continuation = self.track.union(
            union_all(
                [
                    _shape(node, IDENTITY)
                    for node in old
                    if node.get("fill") == "url(#site-finish-pavement-_23df846c)"
                ]
            )
        )
        for axis in (park, turn, south):
            with self.subTest(length=axis.length):
                checked = 0
                for d in np.arange(0.5, axis.length - 0.5, 0.25):
                    p = axis.interpolate(d)
                    if (
                        not self.track.contains(p)
                        or p.distance(self.track.boundary) < 0.38
                    ):
                        continue
                    tangent = (
                        np.array(axis.interpolate(d + 0.02).coords[0])
                        - axis.interpolate(d - 0.02).coords[0]
                    )
                    normal = np.array([-tangent[1], tangent[0]]) / np.linalg.norm(
                        tangent
                    )
                    cut = LineString(
                        [np.array(p.coords[0]) + s * 1.5 * normal for s in (-1, 1)]
                    )
                    # South starts at the old oblique cut. Include its other
                    # half in the check and disregard only the outer crop.
                    if not extent.covers(cut):
                        continue
                    surface = self.track if axis is not south else continuation
                    self.assertAlmostEqual(
                        cut.intersection(surface).length, 2.50, delta=0.025
                    )
                    checked += 1
                self.assertGreater(checked, 15)
        self.assertTrue(self.track.buffer(0.002).covers(Point(-41.026, 252.349)))

    def test_material_ownership_and_side_street(self):
        road = self.geometry("streets")
        lawn = self.geometry("lawn")
        walk = self.geometry("paving", "avenue", "entrance")
        for a, b in [
            (lawn, walk),
            (lawn, self.track),
            (lawn, road),
            (road, walk),
            (road, self.track),
            (walk, self.track),
        ]:
            self.assertLess(a.intersection(b).area, 0.002)
        for x, z, width in [
            (-60, 219.29, 4.967),
            (-75, 210.27, 5.099),
            (-90, 201.13, 5.351),
        ]:
            # Three GIS 248649 sections, normal to the branch, not the map grid.
            ray = LineString([(x - 0.5145 * d, z + 0.85749 * d) for d in (-4, 4)])
            self.assertAlmostEqual(ray.intersection(road).length, width, delta=0.20)
            self.assertTrue(road.contains(Point(x, z).buffer(2.1)))
        self.assertTrue(walk.contains(Point(-35.6, 189)))
        self.assertTrue(walk.contains(Point(-31, 137)))
        self.assertTrue(lawn.contains(Point(-15, 142)))
        self.assertTrue(_extent().contains(Point(-99, 185)))

    def test_crossing_grids_have_complete_squares_and_no_barriers(self):
        rows = self.geometry("markings", "crossing-in").intersection(
            box(-52, 224, -45.05, 229.9)
        )
        self.assertTrue(rows.disjoint(self.track))
        self.assertTrue(rows.disjoint(self.geometry("paving")))
        self.assertEqual(len(rows.geoms), 8)
        for block in rows.geoms:
            self.assertAlmostEqual(block.area, 0.45**2, places=4)
        section = LineString([(-45.93, 224.82), (-49.4, 228.73)])
        edges = [
            node
            for key in ("edges", "inner-edges")
            for node in self.groups["k62-west-" + key]
            if node.get("stroke") == "#74736c"
        ]
        from map_engine.zones import _linear_paths

        for edge in edges:
            for pts, _ in _linear_paths(edge.get("d")):
                self.assertFalse(_strip(section, 2.0).intersects(LineString(pts)))

    def test_original_disk_and_extension_cannot_be_applied_twice(self):
        disk = self.root.find('.//*[@id="district"]')
        self.assertEqual(float(disk[0].get("r")), 100)
        self.assertEqual(
            self.root.find('.//*[@id="map-drawing"]').get("clip-path"), "url(#district)"
        )
        with self.assertRaisesRegex(ValueError, "already extended"):
            layout(self.root)
