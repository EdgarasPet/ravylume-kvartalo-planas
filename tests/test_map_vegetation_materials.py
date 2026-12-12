"""Acceptance checks for the shared vegetation artwork, independent of site geometry."""
import unittest
from xml.etree import ElementTree as ET

from map_engine.vegetation_materials import _wrap, proposal


class Vegetation(unittest.TestCase):
    def test_patch_is_stable_and_does_not_modify_objects(self):
        svg = ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg"><defs/>'
                            '<path id="site" d="M0 0L1 0L1 1Z"/></svg>')
        source = ET.tostring(svg)
        operations = proposal(svg)["operations"]
        self.assertEqual(ET.tostring(svg), source)
        self.assertEqual(operations, proposal(svg)["operations"])
        self.assertEqual(len(operations), 4)
        for op in operations:
            self.assertTrue(op["create"])
            self.assertEqual(op["op"], "replace_definition")
            svg[0].append(ET.fromstring(op["xml"]))
        self.assertEqual(proposal(svg)["operations"], [])
        svg[0][0][0].set("d", "M0 0")
        repair, = proposal(svg)["operations"]
        self.assertFalse(repair["create"])
        self.assertEqual(repair["object_id"], "svg:rv-tufts")

    def test_name_collision_cannot_replace_unrelated_planting(self):
        with self.assertRaises(ValueError):
            proposal(ET.fromstring('<svg><path id="rv-tufts"/></svg>'))

    def test_repeated_tuft_and_leaf_are_batched_in_world_space(self):
        ops = proposal(ET.Element("svg"))["operations"]
        textures = [ET.fromstring(op["xml"]) for op in ops]
        tufts, leaves = [node for node in textures if node.tag == "pattern"]
        for tile, pitch, paths in [(tufts, "3.7", 2), (leaves, "4.3", 3)]:
            self.assertEqual(tile.get("width"), pitch)
            self.assertEqual(tile.get("height"), pitch)
            self.assertEqual(tile.get("patternUnits"), "userSpaceOnUse")
            self.assertEqual(len(tile), paths)
            for path in tile:
                d = path.get("d")
                self.assertEqual(d.count("M"), d.count("Z"))
                self.assertEqual(d.count("q"), 2*d.count("M"))
                self.assertGreater(d.count("M"), 40)

    def test_wrap_both_directions_at_a_corner_without_centre_duplicates(self):
        self.assertEqual(_wrap(1, 2, .2, 4), [(1, 2)])
        copies = _wrap(-.125, .125, .25, 4)
        self.assertCountEqual(copies, [(x, y) for x in (-.125, 3.875) for y in (.125, 4.125)])
