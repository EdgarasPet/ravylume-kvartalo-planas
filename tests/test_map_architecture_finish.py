"""Regression cases for value-only architecture paint and panel registration."""
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

from map_engine.architecture_finish import SVG, propose, roof_pattern
from map_engine.geometry import parse_transform, transform_point


def document(contents):
    return ET.fromstring(f'<svg xmlns="{SVG[1:-1]}">{contents}</svg>')


def canopy(axes):
    doors = "".join(f'<g data-object-id="door-{i}" data-door-axis="{axis}" '
                    f'data-door-profile="sliding"/>' for i, axis in enumerate(axes))
    return document(f'<g data-object-id="entry"><path data-entry-canopy="" '
                    f'd="M0 0 H4 V2 H0 Z" fill="#abc"/></g>{doors}')


class ArchitectureFinish(unittest.TestCase):
    def test_horizontal_and_vertical_folds_are_inside_tile_and_idempotent(self):
        for key, width, height in [("maxima-seams", "5.8", "2.9"),
                                   ("grain-roof-ce1-finish", "1.2", "6"),
                                   ("roof-surface-i-mid", "6", "1.2")]:
            original = document(f'<pattern id="{key}" width="{width}" height="{height}" '
                                'patternUnits="userSpaceOnUse" patternTransform="rotate(4)">'
                                '<rect fill="#eee"/><path d="M0 0H6"/><circle r=".03"/></pattern>')[0]
            painted = roof_pattern(original)
            self.assertEqual(len(original), 3)
            self.assertEqual(ET.tostring(painted), ET.tostring(roof_pattern(painted)))
            self.assertEqual(painted.get("patternTransform"), "rotate(4)")
            self.assertEqual(painted[0].get("fill"), "#eee")
            self.assertEqual(painted[1].tag, SVG+"circle")
            for part in painted[2:]:
                for origin, length in (("x", "width"), ("y", "height")):
                    start = float(part.get(origin))
                    self.assertGreaterEqual(start, 0)
                    self.assertLessEqual(start+float(part.get(length)), float(painted.get(length))+1e-8)

    def test_end_and_center_joints_hit_jambs_in_both_directions(self):
        for axis in ("1 0 3 0", "3 0 1 0", "0 0 0 2", "0 2 0 0"):
            root = canopy([axis])
            before = ET.tostring(root)
            change, paint = propose(root)["operations"]
            self.assertEqual(ET.tostring(root), before)
            self.assertEqual(set(paint["attributes"]), {"fill", "stroke"})
            tile = ET.fromstring(change["xml"])
            matrix = parse_transform(tile.get("patternTransform"))
            x, y, u, v = map(float, axis.split())
            for i, expected in enumerate([(x, y), ((x+u)/2, (y+v)/2), (u, v)]):
                point = transform_point(matrix, (float(tile.get("width"))*i+.0175, 0))
                for a, b in zip(expected, point):
                    self.assertAlmostEqual(a, b)

    def test_plain_opening_checks_the_full_edge_without_inventing_a_leaf_joint(self):
        for axes in [["1 0 3 0"], ["1 1 3 1"], ["1 0 5 0"], ["1 0 3 0", "2 0 4 0"]]:
            root = canopy(axes)
            root[1].set("data-door-profile", "plain")
            before = ET.tostring(root)
            if axes == ["1 0 3 0"]:
                self.assertEqual(propose(root)["operations"], [])
            else:
                with self.assertRaisesRegex(ValueError, "no unique"):
                    propose(root)
            self.assertEqual(ET.tostring(root), before)

    def test_refuse_detached_or_ambiguous_canopy(self):
        for axes in [[], ["1 1 3 1"], ["1 0 3 0", "2 0 4 0"]]:
            with self.assertRaisesRegex(ValueError, "no unique"):
                propose(canopy(axes))

    def test_live_roof_and_canopy_finishes_follow_the_drawing(self):
        root = ET.parse(Path(__file__).resolve().parents[1]/"planas/map.svg").getroot()
        self.assertEqual([], [op["object_id"] for op in propose(root)["operations"]])
