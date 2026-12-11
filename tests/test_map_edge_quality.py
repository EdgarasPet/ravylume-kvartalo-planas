"""Guard against accidental drive closures and paired-stroke false alarms."""
import unittest
from xml.etree import ElementTree as ET

from map_engine.edge_quality import scan


def audit(*paths, extra=""):
    xml = ['<svg xmlns="http://www.w3.org/2000/svg">', extra]
    for index, path in enumerate(paths):
        xml.append(f'<g data-object-id="kerb{index}" data-kind="kerb">'
                   f'<path fill="none" stroke="#74736c" stroke-width=".15" d="{path}"/>'
                   f'<path fill="none" stroke="#bcb9ae" stroke-width=".134" d="{path}"/></g>')
    root = ET.fromstring("".join(xml) + "</svg>")
    found = []
    scan(root, lambda *args: found.append(args))
    return found


class EdgeQualityTest(unittest.TestCase):
    def test_pair_mismatch_is_caught_before_the_viewer_skips_it(self):
        pair = ('<g data-object-id="a"><path fill="none" stroke="#74736c" stroke-width=".15" d="M0 0 L1 0"/>'
                '<path fill="none" stroke="rgb(188, 185, 174)" stroke-width="0.134px" d="M0 0 L1 0" {}/></g>')
        self.assertFalse(audit(extra=pair.format("")))
        seam = pair.format('transform="translate(0 .08)"').replace('".15"', '".018"')
        self.assertFalse(audit(extra=seam))
        err, = audit(extra=pair.format('transform="translate(0 .08)"'))
        self.assertEqual((err[0],err[-1]), ("edge.pair_geometry","error"))

    def test_actual_access_and_intentional_joints_are_open(self):
        for distance in (0, .018, 1.8, 3.5):
            self.assertFalse(audit("M0 0 L1 0", f"M{1+distance} 0 H6"))

    def test_near_miss_between_straight_and_curve(self):
        item, = audit("M0 0 L1 0", "M1.1 0 Q2 0 2 1")
        self.assertEqual(item[:2], ("edge_gap", ["kerb0", "kerb1"]))
        self.assertAlmostEqual(item[2], 1.05)
        self.assertAlmostEqual(item[3], 0)

    def test_confirmed_connection_and_short_return(self):
        self.assertFalse(audit("M0 0 H5", "M2 2 V0"))
        self.assertFalse(audit("M0 0 H5", "M2 2 V.04"))
        item, = audit("M0 0 H5", "M2 2 V.12")
        self.assertEqual(item[0], "edge_short_return")

    def test_pair_not_reported_twice(self):
        item, = audit("M0 0 L1 0", "M2 0 H.5")
        self.assertEqual(item[0], "edge_overlap")

    def test_hidden_closed_reference_and_repair_geometry(self):
        extra = """
        <defs><g data-object-id="sample" data-kind="kerb"><path stroke="red" d="M0 0 H1"/></g></defs>
        <g display="none" data-object-id="hidden" data-kind="kerb"><path stroke="red" d="M0 0 H1"/></g>
        <g data-object-id="ref" data-kind="reference-line"><path stroke="#74736c" d="M0 0 H1"/></g>
        <g data-object-id="repair" data-kind="surface-restoration"><path stroke="#74736c" d="M0 0 H1"/></g>
        """
        self.assertFalse(audit("M0 0 L1 0", "M0 0 L1 0 L1 1 Z", extra=extra))

    def test_no_gap_for_parallel_ends_or_nearby_connected_pair(self):
        self.assertFalse(audit("M0 0 L1 0", "M0 .08 L1 .08"))
        self.assertFalse(audit("M0 0 L1 0", "M1 0 V2", "M1.04 0 H3"))

    def test_legacy_pair_and_transformed_segment(self):
        extra = """
        <g data-object-id="old" transform="translate(2 0)">
          <path fill="none" stroke="rgb(24, 38, 33)" stroke-width="5.4px" d="M0 0 L1 0"/>
          <path fill="none" stroke="rgb(225, 207, 173)" stroke-width="3.1px"
                vector-effect="non-scaling-stroke" d="M0 0 L1 0"/>
        </g>"""
        item, = audit("M0 0 L1.91 0", extra=extra)
        self.assertAlmostEqual(item[2], 1.955)


if __name__ == "__main__":
    unittest.main()
