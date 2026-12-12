"""Repeatable, spatially scoped kerb repairs through the real patch builder."""

import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from map_engine.auto_edges import propose
from map_engine.patches import _build


def kerb(key, d, attr=""):
    return (
        f'<g data-object-id="{key}" data-kind="kerb" {attr}>'
        f'<path fill="none" stroke="#74736c" stroke-width=".15" d="{d}"/>'
        f'<path fill="none" stroke="#bcb9ae" stroke-width="0.134px" d="{d}"/></g>'
    )


def fixture(*items):
    return ('<svg xmlns="http://www.w3.org/2000/svg">' + "".join(items) + "</svg>").encode()


LEFT = kerb("left", "M0 0 L1 0")
RIGHT = kerb("right", "M1.05 0 L2 0")


class AutoEdgesTests(unittest.TestCase):
    def repair(self, data, count):
        report = propose(data)
        self.assertEqual(len(report["operations"]), count, report)
        self.assertEqual(report, propose(data))
        actual, _ = _build(
            data,
            {
                "title": "K63",
                "reason": "Independent kerb check",
                "operations": report["operations"],
            },
        )
        self.assertEqual(propose(actual)["operations"], [])
        return ET.fromstring(actual)

    def test_multiple_pairs_and_reversed_arm(self):
        data = fixture(LEFT, RIGHT, kerb("end", "M4 0 L2.06 0"))
        fixed = self.repair(data, 6)
        self.assertEqual(fixed[1][0].get("d"), "M1.02500000 0.00000000 L2.03000000 0.00000000")
        for group in fixed:
            self.assertEqual(group[0].get("d"), group[1].get("d"))

    def test_unique_corner_uses_axis_intersection(self):
        data = fixture(LEFT, kerb("arm", "M1.04 0.04 L1.04 2"))
        fixed = self.repair(data, 4)
        self.assertEqual(fixed[0][0].get("d"), "M0 0 L1.04000000 0.00000000")
        self.assertEqual(fixed[1][0].get("d"), "M1.04000000 0.00000000 L1.04 2")

    def test_isolated_fault_does_not_change_or_suppress_unrelated_opening(self):
        data = fixture(
            LEFT,
            RIGHT,
            kerb("garden", "M11 0 L12 0"),
            kerb("return", "M11.5 2 L11.5 0.12"),
        )
        result = propose(data)
        self.assertEqual({op["object_id"] for op in result["operations"]}, {"left", "right"})
        self.assertEqual([item["code"] for item in result["review"]], ["edge_short_return"])
        self.repair(data, 4)

    def test_overrun_trims_only_the_branch(self):
        data = fixture(LEFT, kerb("arm", "M0.5 2 L0.5 -0.06"))
        fixed = self.repair(data, 2)
        self.assertEqual(fixed[0][0].get("d"), "M0 0 L1 0")
        self.assertEqual(fixed[1][0].get("d"), "M0.5 2 L0.50000000 0.07100000")

    def test_protected_opening_and_ambiguous_neighbour(self):
        self.assertFalse(propose(fixture(LEFT, RIGHT), {"right"})["operations"])
        for third in (
            kerb("branch", "M1.02 0.14 L1.02 1"),
            '<rect x="1" y="-1" width=".05" height="2" data-cycle-passage="true"/>',
            '<g transform="translate(1 0)"><path data-object-id="entry" data-kind="door" d="M0 -1V1"/></g>',
            '<rect data-object-id="protected" x="1" y="0" width=".2" height="1"/>',
        ):
            self.assertFalse(propose(fixture(LEFT, RIGHT, third), {"protected"})["operations"])

    def test_do_not_extend_short_return_or_bridge_real_access(self):
        for other in (
            "M0.5 2 L0.5 0.12",
            "M1.17 0 L2 0",
            "M3 0 L5 0",
            "M1.017 0 L2 0",
            "M1.04 0.01 L2 0.01",
            "M1.04 0 Q1.7 0 2 1",
        ):
            self.assertFalse(propose(fixture(LEFT, kerb("right", other)))["operations"])

    def test_derived_and_hidden_geometry_is_read_only(self):
        for other in (
            RIGHT.replace(".134px", ".125px"),
            RIGHT.replace("M1.05", "M1.06", 1),
            RIGHT.replace('data-kind="kerb"', 'data-kind="wall"'),
            '<g transform="translate(0 0)">' + RIGHT + "</g>",
            RIGHT.replace('data-kind="kerb"', 'data-kind="kerb" data-protected="true"'),
            '<g data-proposal-profile="corridor">' + RIGHT + "</g>",
            kerb("right", "M1.04 .01 L2 0"),
        ):
            self.assertFalse(propose(fixture(LEFT, other))["operations"])

    def test_scan_respects_original_disk_only_for_clipped_descendants(self):
        clip = '<defs><clipPath id="district"><circle cx="7" cy="8" r="2"/></clipPath></defs>'
        inside = '<g clip-path="url(#district)">' + LEFT + RIGHT + "</g>"
        self.assertFalse(propose(fixture(clip, inside))["operations"])
        self.repair(fixture(clip, LEFT, RIGHT), 4)

    def test_full_drawing_has_no_unreviewed_automatic_changes(self):
        data = (Path(__file__).resolve().parents[1] / "planas/map.svg").read_bytes()
        result = propose(data)
        self.assertGreater(result["checked"], 200)
        self.assertFalse(result["operations"])
        for item in result["review"]:
            self.assertTrue({"id", "objects", "x", "y", "reason", "code"} <= item.keys())
