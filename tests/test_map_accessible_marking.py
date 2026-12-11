import math
import unittest
from xml.etree import ElementTree as ET

from shapely.ops import unary_union

from map_engine.accessible_marking import PARTS, paint_parts, scan, symbol
from map_engine.quality import check_paint
from map_engine.zones import _linear_paths


class AccessibleMarkingTests(unittest.TestCase):
    def group(self):
        group = ET.Element("g", {"data-object-id": "arbitrary-place", "data-use": "accessible-symbol"})
        group.extend(symbol((4, 8), (3, 4), .7))
        return group

    def test_alignment_scale_color_and_ink_bounds(self):
        for axis in [(1, 0), (0, -1), (-3, 4), (4, 3)]:
            parts = symbol((17, -8), axis, .7, "#fef0da")
            self.assertEqual(tuple(p.get("data-part") for p in parts), PARTS)
            self.assertEqual(parts[0].get("fill"), "#fef0da")
            self.assertTrue(all(p.get("stroke") == "#fef0da" for p in parts[1:]))
            shapes = [next(paint_parts(p)) for p in parts]
            self.assertEqual(len(shapes[1].interiors), 1)
            x, y, x1, y1 = unary_union(shapes).bounds
            self.assertAlmostEqual((x+x1)/2, 17, places=3)
            self.assertAlmostEqual((y+y1)/2, -8, places=3)
            start, end = _linear_paths(parts[3].get("d"))[0][0]
            actual = complex(*end) - complex(*start)
            self.assertAlmostEqual(abs(actual - .49 * complex(*axis)/math.hypot(*axis)), 0)

    def test_invalid_placement(self):
        for center, axis, scale in [((0, 0), (0, 0), 1), ((0, 0), (1, 0), -1),
                                    ((math.inf, 0), (1, 0), 1), ((1, 2), (math.nan, 0), 1)]:
            with self.assertRaises(ValueError):
                symbol(center, axis, scale)

    def test_quality_measures_each_symbol_part_and_finds_overlapping_duplicates(self):
        root = ET.Element("svg")
        root.append(self.group())
        self.assertEqual(check_paint(root, self.fail), 4)
        duplicate = self.group()
        duplicate.set("data-object-id", "second")
        root.append(duplicate)
        problems = []
        self.assertEqual(check_paint(root, lambda *args: problems.append(args)), 8)
        self.assertEqual([p[0] for p in problems], ["marking.duplicate"] * 4)

    def test_requires_four_distinct_visible_parts(self):
        self.assertEqual(scan(self.group(), self.fail), 1)
        for modify in [lambda g: g.remove(g[1]), lambda g: g.append(g[0]),
                       lambda g: g[-1].set("display", "none"), lambda g: g[1].set("fill", "red"),
                       lambda g: g[0].set("r", "0"), lambda g: g[2].set("d", "M0 0 L1 0")]:
            group = self.group()
            modify(group)
            problems = []
            self.assertEqual(scan(group, lambda *args: problems.append(args)), 0)
            self.assertEqual(problems[0][0], "marking.accessible_incomplete")
            self.assertEqual(problems[0][-1], "error")

    def test_raster_outline_detected_by_shape_without_object_id_matching(self):
        group = ET.Element("g", {"data-object-id": "arbitrary-mark"})
        outer = "M1 0 H3 V3 H4 V4 H5 V6 H6 V8 H4 V9 H1 V8 H0 V4 H1 Z"
        inner = "M3 7 V6 H2 V5 H1 V6 V7 H2 Z"
        node = ET.SubElement(group, "path", {"fill-rule": "evenodd", "data-paint-id": "abc",
                                             "d": outer + " " + inner})
        problems = []
        self.assertEqual(scan(group, lambda *args: problems.append(args)), 0)
        self.assertEqual([p[0] for p in problems], ["marking.accessible_legacy"])
        node.set("d", outer + " M1 5 H3 V7 H1Z")
        self.assertEqual(scan(group, self.fail), 0)
