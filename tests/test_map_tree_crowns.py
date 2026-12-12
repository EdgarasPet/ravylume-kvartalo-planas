"""Offline tests of the inventory, visible canopy and high vegetation gates."""
import unittest
from xml.etree import ElementTree as ET

import numpy as np
from shapely import Polygon, box, get_coordinates

from map_engine import tree_crowns as crowns
from map_engine.geometry import path_bounds
from map_engine.surface_quality import IDENTITY, _shape
from map_engine.tree_lidar import measure


def plan(over=""):
    return ET.fromstring(f"""
    <svg xmlns="http://www.w3.org/2000/svg"><defs>
      <clipPath id="district"><circle cx="15" cy="15" r="15"/></clipPath>
      <pattern id="surveyed-turf-819a78" x="0" y="0" width="30" height="30"
               patternUnits="userSpaceOnUse" viewBox="0 0 30 30">
        <rect width="30" height="30" fill="url(#site-finish-lawn-_23819a78)"/>
        <path d="M4 4L26 4L26 26L4 26Z"/>
      </pattern>
    </defs>
    <g clip-path="url(#district)" data-object-id="site" data-kind="lawn">
      <path d="M0 0L30 0L30 30L0 30Z" fill="url(#surveyed-turf-819a78)"/>
      {over}
    </g></svg>""")


def tree(**fields):
    row = dict(id=1, name="Liepa mažalapė", kind="same", x=15, z=15,
               gx=15.1, gz=15, height=10)
    return {**row, **fields}


def cloud(height=10):
    """Concentric returns over flat ground at a nonzero absolute elevation."""
    angle = np.arange(24) * (np.pi / 12)

    def ring(r, h, code):
        return np.column_stack((15 + r*np.cos(angle), 15 + r*np.sin(angle),
                                np.full(24, h), np.full(24, code)))

    return np.vstack([ring(2, 55, 2)] +
                     [ring(r, 55 + height, 5) for r in np.arange(.1, 7.5, .2)])


class CanopyScanTests(unittest.TestCase):
    def test_collective_relief_requires_both_classes_and_stays_in_its_region(self):
        x, z = np.mgrid[0:32:.2, 0:20:.2].reshape(2, -1)
        ground = np.column_stack((x, z, np.full_like(x, 55), np.full_like(x, 2)))
        # A taller neighbouring mound lies beyond this stand's eastern edge.
        height = np.maximum(15 - 2*np.hypot(x - 9, z - 10),
                            20 - 2*np.hypot(x - 23, z - 10))
        leaves = np.column_stack((x, z, 55 + height, np.full_like(x, 5)))[height >= 3]
        region = box(2, 3, 12, 17)
        paths = crowns.collective_relief(np.vstack((ground, leaves)), region)
        self.assertIn(len(paths), (1, 2, 3))
        for path in paths:
            self.assertTrue(path.rstrip().upper().endswith("Z"))
            rings = []
            path_bounds(path, IDENTITY, closed_rings=rings)
            self.assertTrue(rings)
            for ring in rings:
                # Check raw contours before the usual renderer repairs polygon defects.
                cluster = Polygon(ring)
                self.assertTrue(cluster.is_valid and cluster.area > 0)
                self.assertTrue(region.covers(cluster))
        for sample in (ground, leaves, np.vstack((ground, leaves[:2]))):
            self.assertEqual(crowns.collective_relief(sample, region), [])

    def test_radius_limits_and_neighbour_clip_in_plan_coordinates(self):
        scan, row = cloud(), tree()
        for spread, limit in ((.05, 1.35), (.36, 3.6), (1., 6.6)):
            result = measure(scan, row, [row], spread)
            self.assertEqual(result["height"], 10)
            self.assertEqual(result["radii"], [limit] * 24)
        east = tree(id=2, x=17)
        result = measure(scan, row, [row, east], .36)
        self.assertAlmostEqual(result["radii"][0], 1.32)
        self.assertAlmostEqual(result["radii"][12], 3.6)
        self.assertEqual(result, measure(scan[::-1], row, [east, row], .36))
        self.assertIsNone(measure(scan, row, [tree(id=2, x=15.49)], .36))

    def test_do_not_extend_across_a_gap_or_low_vegetation(self):
        scan = cloud()
        radius = np.hypot(scan[:, 0] - 15, scan[:, 1] - 15)
        gap = (radius > 1.6) & (radius < 2.8) & (scan[:, 3] == 5)
        clipped = measure(scan[~gap], tree(), [], .36)
        scan[gap, 2] = 55 + 4
        self.assertEqual(clipped, measure(scan, tree(), [], .36))
        self.assertEqual(clipped["radii"], [1.6] * 24)

    def test_sparse_or_implausible_returns_do_not_form_a_crown(self):
        scan = cloud()
        for label, sample in (
            ("empty", scan[:0]), ("few ground hits", scan[13:]),
            ("few core hits", scan[:31]), ("too short", cloud(2)),
            ("too tall", cloud(43)),
            ("only one side", scan[(scan[:, 3] == 2) | (scan[:, 0] > 15.1)]),
        ):
            with self.subTest(case=label):
                self.assertIsNone(measure(sample, tree(), [], .36))


class CrownTests(unittest.TestCase):
    def test_reject_foreign_high_returns_and_conflicting_shared_height(self):
        other = tree(id=2, x=16.5, kind="amb")
        scan = cloud()
        scan[(scan[:, 0] > 15.8) & (scan[:, 3] == 5), 2] += 9
        self.assertGreater(measure(scan, tree(), [], .36)["height"], 15)
        result = measure(scan, tree(), [other], .36)
        self.assertTrue(result["shared"])
        self.assertEqual(result["height"], 10)
        self.assertEqual(crowns.fit(plan(), [tree(), other], cloud(14.5)),
                         ([], {1: "height", 2: "amb"}))

    def test_taper_before_walkway_without_moving_anchor_or_losing_distant_side(self):
        root = plan("""<g data-object-id="walk" data-kind="walk">
            <rect x="16" y="0" width=".1" height="30" fill="url(#walkway-bond)"/>
        </g>""")
        (row,), review = crowns.fit(root, [tree()], cloud())
        self.assertFalse(review)
        self.assertEqual((row["x"], row["z"]), (15, 15))
        self.assertLess(row["profile"][0], 1)
        self.assertEqual(row["scan"]["radii"][0], 3.6)
        self.assertEqual(row["profile"][12], 3.6)

    def test_identity_gates_and_lidar_support(self):
        root, scan = plan(), cloud()
        accepted, review = crowns.fit(root, [tree()], scan)
        self.assertEqual(review, {})
        self.assertEqual((accepted[0]["id"], accepted[0]["canopy"]), (1, 1))
        for row, reason in (
            (tree(kind="amb"), "amb"), (tree(kind="rev"), "rev"),
            (tree(name="unknown"), "unknown-profile"), (tree(x=-1), "outside"),
            (tree(x=2), "lawn"), (tree(height=None), "height"),
            (tree(height=5), "height"), (tree(gx=2), "edge"),
        ):
            with self.subTest(case=reason):
                self.assertEqual(crowns.fit(root, [row], scan), ([], {1: reason}))
        self.assertEqual(crowns.fit(root, [tree()], scan[:0]), ([], {1: "sparse"}))

    def test_two_sides_of_one_canopy_are_not_a_match(self):
        root = plan("""<g data-object-id="walk" data-kind="walk">
            <rect x="15.5" y="0" width=".1" height="30" fill="url(#walkway-bond)"/>
        </g>""")
        for row, reason in ((tree(gx=15.8), "edge"), (tree(x=15.4), "edge"),
                            (tree(x=15.55), "blocked")):
            with self.subTest(row=row):
                self.assertEqual(crowns.fit(root, [row], cloud()), ([], {1: reason}))

    def test_only_restore_an_explicit_lawn_with_a_supported_point(self):
        root = plan("""<g data-object-id="patch" data-kind="lawn">
            <path d="M12 12L19 12L19 19L12 19Z" fill="url(#site-finish-lawn-_23859c76)"/>
        </g>""")
        original = ET.tostring(root)
        self.assertEqual(crowns.fit(root, [tree()], cloud()), ([], {1: "lawn"}))
        with self.assertRaises(ValueError):
            crowns.restore_lawns(root, [tree(x=10)], ["patch"])
        restored, actions = crowns.restore_lawns(root, [tree()], ["patch", "patch"])
        self.assertEqual(ET.tostring(root), original)
        self.assertEqual([action["object_id"] for action in actions], ["patch"])
        self.assertEqual(crowns.fit(restored, [tree()], cloud())[1], {})
        self.assertEqual(crowns.restore_lawns(restored, [tree()], ["patch"])[1], [])

    def test_reproducible_artwork_and_safe_reapplication(self):
        root, scan = plan(), cloud()
        rows = [tree(), tree(id=2, name="Pušis paprastoji", x=18, gx=18)]
        accepted, review = crowns.fit(root, rows, scan)
        self.assertEqual(review, {})
        digest = "a" * 64
        bank = crowns.artwork(accepted, digest)
        self.assertEqual(ET.tostring(bank), ET.tostring(crowns.artwork(accepted[::-1], digest)))
        plants = bank.findall(".//*[@data-tree-key]")
        self.assertEqual(len({p.get("data-tree-key") for p in plants}), 2)
        self.assertEqual({p.get("data-tree-profile") for p in plants}, {"lime", "pine"})
        for plant in plants:
            profile = plant.get("data-tree-profile")
            fill = f"url(#rv-species-{profile})"
            self.assertIsNotNone(bank.find(f".//*[@id='rv-species-{profile}']"))
            body = next(p for p in plant if p.get("fill") == fill)
            outline = _shape(body, IDENTITY, sample_curves=True)
            self.assertTrue(outline.is_valid and outline.area > 0)
            xy = get_coordinates(outline)
            limit = max(max(row["scan"]["radii"]) for row in accepted
                        if crowns.PROFILES[row["name"]][0] == profile)
            self.assertLessEqual(np.hypot(*xy.T).max(), limit + .01)
        self.assertTrue(crowns.proposal(root, bank)["operations"][0]["create"])
        root[0].append(ET.fromstring(ET.tostring(bank)))
        self.assertEqual(crowns.proposal(root, bank)["operations"], [])
        root[0][-1].attrib.pop("data-vegetation-material")
        with self.assertRaises(ValueError):
            crowns.proposal(root, bank)
        with self.assertRaises(ValueError):
            crowns.artwork([], digest)
