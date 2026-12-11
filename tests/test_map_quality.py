"""Cross-category QA, deterministic review and non-destructive proposal checks."""
import unittest
from xml.etree import ElementTree as ET

from map_engine.quality import audit, compare
from map_engine.kerb_repair import propose


def svg(content):
    return f'<svg xmlns="http://www.w3.org/2000/svg">{content}</svg>'.encode()


def kerb(key, d):
    return (f'<g data-object-id="{key}"><path fill="none" stroke="#74736c" stroke-width="0.15" d="{d}"/>'
            f'<path fill="none" stroke="#bcb9ae" stroke-width="0.134" d="{d}"/></g>')


class QualityTests(unittest.TestCase):
    def test_two_sides_move_together_and_stop_at_a_real_gap(self):
        data = svg(kerb("a", "M0 0 L2 0") + kerb("b", "M2.06 0 L4 0"))
        changes = propose(data)["operations"]
        self.assertEqual(len(changes), 4)
        groups = {g.get("data-object-id"): g for g in ET.fromstring(data)}
        for item in changes:
            groups[item["object_id"]][item["target"][0]].attrib.update(item["attributes"])
        self.assertTrue(all("2.030000 0.000000" in p.get("d") for g in groups.values() for p in g))
        before = audit(data)
        after = audit(svg(kerb("a", "M0 0 L2.03 0") + kerb("b", "M2.03 0 L4 0")))
        delta = compare(before, after)
        self.assertEqual(len(delta["resolved"]), 1)
        self.assertEqual(delta["added"], [])
        for start in ["2.16", "5.00"]:
            self.assertFalse(propose(svg(kerb("a", "M0 0 L2 0") +
                                         kerb("b", f"M{start} 0 L8 0")))["operations"])

    def test_hard_errors_are_not_downgraded(self):
        bay = '<path data-part="bay-surface" d="M0 0H5V2.5H0Z"/>'
        result = audit(svg(f'<g data-object-id="R" data-bay-count="3">{bay}{bay}</g>'))
        self.assertFalse(result["ok"])
        self.assertEqual(result["errors"], 2)

    def test_access_scan_respects_the_mapped_use_of_legacy_door_ids(self):
        symbols = [
            ("door-1", 'data-kind="annotation"'),
            ("door-2", 'data-render-role="editor-annotation"'),
            ("door-3", 'data-render-role="schematic-loading-opening"'),
            ("door-4", 'display="none"'),
            ("door-5", 'visibility="hidden"'),
            ("door-6", 'data-render-role="schematic-sliding-entrance"'),
        ]
        data = svg('<g data-object-id="wall" data-kind="building"><path d="M0 0L5 0L5 5L0 5Z"/></g>'
                   + ''.join(f'<g data-object-id="{key}" {attrs}><circle cx="9" cy="2" r=".1"/></g>'
                             for key, attrs in symbols))
        report = audit(data)
        self.assertEqual(report["coverage"]["door_symbols"], 1)
        self.assertEqual([issue["objects"] for issue in report["issues"]], [["door-6"]])

    def test_lone_door_and_duplicate_paint(self):
        data = svg('<g data-object-id="block" data-kind="building"><path fill="#555" d="M0 0L5 0L5 5L0 5Z"/></g>'
                   '<g data-object-id="door-1"><circle cx="9" cy="2" r=".1"/></g>' +
                   ''.join(f'<g data-object-id="paint-{i}"><path d="M2 7H4V7.2H2Z"/></g>' for i in range(2)))
        report = audit(data)
        self.assertEqual({r["code"] for r in report["issues"]}, {"marking.duplicate", "access.detached"})
        self.assertTrue(report["ok"])
        loss = compare(report, audit(svg("")))["coverage_reductions"]
        self.assertEqual(loss["paint_shapes"], 2)
        self.assertEqual(loss["door_symbols"], 1)
        self.assertEqual(compare(report, audit(data))["remaining"], 2)
