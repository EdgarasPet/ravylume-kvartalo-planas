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
    def test_junction_repairs_keep_both_faces_on_their_existing_axes(self):
        for end, through, code, target, total in [
                ("1.90 0", "M2 -0.12 L2 2", "edge_corner", "2.00000000 0.00000000", 4),
                ("2.03 0", "M2 -1 L2 2", "edge_overrun", "1.92900000 0.00000000", 2)]:
            data = svg(kerb("branch", f"M0 0 L{end}") + kerb("through", through))
            self.assertIn(code, {issue["code"] for issue in audit(data)["issues"]})
            change = propose(data)["operations"]
            self.assertEqual(len(change), total)
            self.assertFalse(propose(data, {"through"})["operations"])
            root = ET.fromstring(data)
            for op in change:
                self.assertIn(target, op["attributes"]["d"])
                root.find(f'./*[@data-object-id="{op["object_id"]}"]')[op["target"][0]].attrib.update(op["attributes"])
            fixed = ET.tostring(root)
            self.assertFalse(propose(fixed)["operations"])
            self.assertFalse(audit(fixed)["issues"])
        for x in ["1.93", "2", "1.5"]:
            data = svg(kerb("a", f"M0 0 L{x} 0") + kerb("b", "M2 -2 L2 2"))
            self.assertFalse(propose(data)["operations"])

    def test_spike_needs_two_ground_owners_and_works_in_reverse(self):
        one = '<g data-object-id="a" data-kind="road"><path fill="#123" d="M0 0 L2 0 L2.06 .09 L2.06 0 L2.06 -2 L0 -2Z"/></g>'
        two = '<g data-object-id="b" data-kind="walk"><path fill="#abc" d="M0 -2 L2.06 -2 L2.06 0 L2.06 .09 L2 0 L0 0Z"/></g>'
        self.assertNotIn("surface.shared_spike", {i["code"] for i in audit(svg(one))["issues"]})
        report = audit(svg(one + two))
        spikes = [i["objects"] for i in report["issues"] if i["code"] == "surface.shared_spike"]
        self.assertEqual(spikes, [["a", "b"]])

    def test_recess_uses_its_inner_edge_and_ignores_historic_artwork(self):
        wall = '<g data-object-id="wall" data-kind="building"><path d="M0 0L5 0L5 5L0 5Z"/></g>'
        plain = ('<g data-object-id="door-a" data-door-axis="0 1 0 2" data-door-profile="plain" '
                 'data-host-building="wall"><circle cx="30" cy="30" r=".2"/></g>')
        recess = ('<g data-object-id="porch" transform="translate(1 1)"><g data-hidden-part="recess">'
                  '<path d="M0 0H2V3H0Z"/></g></g><g data-object-id="door-b" data-door-profile="covered" '
                  'data-door-axis="3 2 3 3"><g data-opening="porch"/></g>')
        valid = audit(svg(wall + plain + recess))
        self.assertEqual(valid["coverage"]["mounted_openings"], 2)
        self.assertFalse(valid["issues"])
        for bad, code in [(recess.replace("3 2", "3.1 2"), "access.mount"),
                          (recess.replace('data-opening="porch"', ''), "access.host_missing")]:
            issues = audit(svg(wall + plain + bad))["issues"]
            self.assertEqual([i["code"] for i in issues], [code])

    def test_door_intervals_are_measured_on_common_host_after_transform(self):
        wall = '<g data-object-id="wall" data-kind="building"><path d="M0 0H5V5H0Z"/></g>'
        door = '<g data-object-id="{}" data-door-axis="{}" data-door-profile="plain" data-host-building="wall"/>'
        block = '<g transform="translate(30 12) rotate(90)">' + wall + door.format("a", "1 0 2 0")
        valid = audit(svg(block + door.format("b", "3 0 2 0") + '</g>'))
        self.assertEqual(valid["openings"][0]["axis"], [30, 13, 30, 14])
        self.assertTrue(valid["openings"][0]["mounted"])
        self.assertFalse(valid["issues"])
        overlap = audit(svg(block + door.format("b", "3 0 1.9 .006") + '</g>'))
        self.assertFalse(overlap["ok"])
        self.assertEqual([(i["code"], i["objects"]) for i in overlap["issues"]], [("access.overlap", ["a","b"])])

    def test_opening_provenance_and_improved_access_are_independent(self):
        symbol = '<g data-object-id="a" data-door-axis="0 0 1 0" data-door-profile="plain" {}/>'
        registry = {"objects":{"a":{"status":"needs-verification"}}}
        self.assertEqual(audit(svg(symbol.format("")), registry)["openings"][0]["source"], "needs-verification")
        known = audit(svg(symbol.format('data-source-status="historical-source"')), registry)
        self.assertEqual(known["openings"][0]["source"], "historical-source")
        before = {"issues": [], "coverage": {"entrances":{"gaps": 2, "checked": 3}}}
        after = {"issues": [], "coverage": {"entrances":{"gaps": 0, "checked": 2}}}
        self.assertEqual(compare(before, after)["coverage_reductions"], {"entrances.checked": 1})

    def test_same_object_duplicate_paint(self):
        stripe = '<path d="M2 7H4V7.2H2Z"/>'
        report = audit(svg('<g data-object-id="paint-road">' + stripe * 2 + '</g>'))
        self.assertEqual([i["code"] for i in report["issues"]], ["marking.duplicate"])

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

    def test_opening_axis_must_fit_the_same_wall_at_both_ends(self):
        plan = '<g data-object-id="wall" data-kind="building"><path d="M0 0H5V5H0Z"/></g>'
        opening = '<g data-object-id="opening" data-door-axis="{}" data-host-building="wall" data-door-profile="{}"><rect width="1" height=".2"/></g>'
        for axis, kind, expected in [('0 2 0 3', 'plain', []), ('1 0 0 1', 'plain', ['access.mount']),
                                     ('0 2 0 2', 'plain', ['access.axis']), ('0 2 0 3', '?', ['access.profile'])]:
            result = audit(svg(plan + opening.format(axis, kind)))
            self.assertEqual([x['code'] for x in result['issues']], expected)

        valid = opening.format('0 2 0 3', 'plain')
        self.assertEqual(audit(svg('<g transform="rotate(15)">' + plan + valid + '</g>'))['errors'], 0)
        shifted = '<g transform="translate(2 0)">' + plan + '</g>'
        self.assertEqual(audit(svg(shifted + valid))['issues'][0]['code'], 'access.mount')

    def test_an_unstyled_physical_door_is_flagged_but_an_editor_note_is_ignored(self):
        plan = svg('<g data-object-id="first" data-door-axis="0 0 1 0" data-door-profile="plain"/>'
                   '<g data-object-id="missing" data-kind="door"><rect width="1" height=".2"/></g>'
                   '<g data-object-id="note-door" data-kind="annotation"><circle r="1"/></g>')
        issues = audit(plan)["issues"]
        self.assertEqual([(i["code"], i["objects"]) for i in issues], [("access.axis_missing", ["missing"])])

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
