import unittest
from xml.etree import ElementTree as ET

from map_engine.curve_quality import scan, propose


def pair(key, d):
    return (f'<g data-object-id="{key}">'
            f'<path fill="none" stroke="#74736c" stroke-width="0.15" d="{d}"/>'
            f'<path fill="none" stroke="#bcb9ae" stroke-width="0.134" d="{d}"/></g>')


def fixture(arc="M0 0 Q0.5 0.1 0.7 0.5", extra="", right="M0.7 3 L0.7 0.5"):
    return ("<svg>" + pair("left", "M0 0 L-2 0") + pair("arc", arc)
            + pair("right", right) + extra + "</svg>").encode()


class CurveQualityTest(unittest.TestCase):
    def test_combined_kerb_request_respects_protected_supports(self):
        from map_engine.kerb_repair import propose as request
        self.assertEqual(request(fixture())["operations"], propose(fixture()))
        self.assertFalse(request(fixture(), {"left"})["operations"])

    def test_return_is_tangent_and_repeatable(self):
        data = fixture()
        root = ET.fromstring(data)
        notes = []
        coverage = scan(root, lambda *args: notes.append(args))
        self.assertEqual(coverage, dict(junctions=2, straight_returns=1, compact_returns=1))
        self.assertEqual([x[0] for x in notes], ["edge.return_tangent"])
        ops = propose(data)
        self.assertEqual([op["target"] for op in ops], [[0], [1]])
        for op in ops:
            self.assertEqual(op["object_id"], "arc")
            root[1][op["target"][0]].attrib.update(op["attributes"])
        self.assertEqual(root[1][0].get("d"), root[1][1].get("d"))
        self.assertEqual(scan(root, lambda *args: self.fail(args)), coverage)
        self.assertEqual(propose(ET.tostring(root)), [])

    def test_protected_branch_gap_and_hidden(self):
        for key in ("arc", "left", "right"):
            self.assertEqual(propose(fixture(), {key}), [])
        for data in (fixture(extra=pair("branch", "M0 0 L0 -1")),
                     fixture(right="M0.7 3 L0.7 0.51"),
                     fixture().replace(b"<svg>", b'<svg display="none">'),
                     fixture().replace(b"<svg>", b'<svg transform="scale(2)">')):
            self.assertEqual(propose(data), [])

    def test_reverse_orientation(self):
        self.assertEqual(len(propose(fixture("M0.7 0.5 Q0.5 0.1 0 0"))), 2)

    def test_no_forced_fit_or_refit(self):
        self.assertEqual(propose(fixture("M0 0 Q0.7 0 0.7 0.5")), [])
        self.assertEqual(propose(fixture("M0 0 Q0.42 0.25 0.7 0.5")), [])
        self.assertEqual(propose(fixture("M0 0 Q1.6 0.1 0.7 0.5")), [])
