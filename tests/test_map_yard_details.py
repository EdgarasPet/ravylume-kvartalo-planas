import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely import box
from shapely.affinity import rotate

from map_engine.parking_quality import _parts
from map_engine.yard_details import covers, loading_detail, open_rim


class YardDetails(unittest.TestCase):
    def test_insets_keep_obstacle_outline_at_both_headings(self):
        for angle in (4, 101):
            opening = rotate(box(0,0,2,6), angle)
            graphic = ET.Element("g")
            open_rim(graphic, opening)
            pieces = [next(_parts(node)) for node in graphic]
            self.assertEqual(len(pieces), 5)
            self.assertAlmostEqual(sum(p.area for p in pieces), opening.area, places=4)
            self.assertTrue(all(opening.buffer(.00001).covers(p) for p in pieces))

    def test_reject_unsupported_or_overlapping_hardware(self):
        for centers in ([(.2, 1)], [(5, 5)], [(2, 1), (2.5, 1)]):
            with self.assertRaises(ValueError):
                covers(ET.Element("g"), centers, box(0,0,10,10), [box(4,4,6,6)])
        with self.assertRaises(ValueError):
            open_rim(ET.Element("g"), box(0,0,.2,6))

    def test_approved_details_have_no_duplicate_or_unbacked_placements(self):
        root = ET.parse(Path(__file__).resolve().parents[1] / "planas/map.svg").getroot()
        self.assertEqual(loading_detail(root), [])
        group, = root.findall('.//*[@data-object-id="loading-court-detail-k59"]')
        self.assertEqual(len({(p.get("cx"),p.get("cy")) for p in group if p.get("r")}), 3)
