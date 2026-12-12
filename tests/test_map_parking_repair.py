"""Reproduce parking paint defects through the actual proposal and patch engines."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

from map_engine.automation import _locked
from map_engine.drawing import make_request
from map_engine.parking_repair import propose
from map_engine.patches import _build

ROOT = Path(__file__).resolve().parents[1]


def svg(*groups):
    return (
        b'<svg xmlns="http://www.w3.org/2000/svg">'
        + b"".join(ET.tostring(group) for group in groups)
        + b"</svg>"
    )


def row(angle=0, count=5):
    spec = {
        "type": "parking-row",
        "id": "diagonal",
        "name": "Diagonal",
        "source": "fixture",
        "center": [1, 2],
        "angle": angle,
        "count": count,
        "depth": 5.1,
        "line_width": 0.105,
        "footprint": [[-20, -20], [20, -20], [20, 20], [-20, 20]],
    }
    return ET.fromstring(make_request(ROOT, spec)["operations"][0]["xml"])


def repair(data):
    return _build(
        data, {"title": "Row", "reason": "Test repair", "operations": propose(data)["operations"]}
    )[0]


class ParkingRepairTests(unittest.TestCase):
    def test_generated_paint_missing_and_skewed_at_different_rotations(self):
        for angle in (0, 90, -48.4, 163.2):
            with self.subTest(angle=angle):
                group = row(angle)
                clean = svg(group)
                self.assertEqual(propose(clean), {"checked": 1, "review": [], "operations": []})
                points = group[3].get("points").split()
                for i in [0, 1]:
                    x, y = points[i].split(",")
                    points[i] = f"{float(x) + 0.13},{y}"
                group[3].set("points", " ".join(points))
                group.remove(group[2])
                fixed = repair(svg(group))
                original, result = ET.fromstring(clean)[0], ET.fromstring(fixed)[0]
                self.assertEqual(len(result), len(original))
                for before, after in zip(original, result):
                    # The frame is recovered from a polygon centroid.
                    a = [float(v) for v in before.get("points").replace(",", " ").split()]
                    b = [float(v) for v in after.get("points").replace(",", " ").split()]
                    self.assertEqual(len(a), len(b))
                    self.assertLess(max(abs(x - y) for x, y in zip(a, b)), 1e-10)
                self.assertFalse(propose(fixed)["operations"])

    def test_terminal_marks_metadata_and_extras_do_not_trigger_rebuilding(self):
        group = row()
        for action in (
            lambda g: g.remove(g[1]),
            lambda g: g.remove(g[-1]),
            lambda g: g.set("data-source-status", "user-drawing"),
            lambda g: g.set("data-proposal-count", "6"),
            lambda g: g.set("data-proposal-angle", "nan"),
            lambda g: g.set("data-use", "accessible-reservation"),
            lambda g: g.append(deepcopy(g[2])),
            lambda g: g[3].set("class", "reserved"),
            lambda g: g[0].set("points", "0,0 1,0 1,1 0,1"),
        ):
            copy = deepcopy(group)
            copy.remove(copy[2])
            action(copy)
            result = propose(svg(copy))
            self.assertFalse(result["operations"])
            self.assertTrue(result["review"])

    def test_separately_owned_mark_or_protected_row(self):
        group = row()
        paint = ET.Element("g", {"data-object-id": "different-owner"})
        paint.append(group[2])
        group.remove(group[2])
        for result in (propose(svg(group, paint)), propose(svg(group), {"diagonal"})):
            self.assertEqual(result["operations"], [])
            self.assertEqual(result["review"][0]["id"], "diagonal")

    def test_foreign_geometry_in_world_coordinates(self):
        group = row()
        mark = group[2]
        group.remove(mark)
        # The missing stripe runs from y=-.55 to 4.55 around x=-2.75.
        for attrs, child, locked in (
            (
                {"data-use": "accessible-reservation"},
                '<rect x="-3" y="-1" width="1" height="7"/>',
                (),
            ),
            ({}, '<rect x="-3" y="-1" width="1" height="7"/>', {"other"}),
            ({"transform": "translate(.01 .01)"}, ET.tostring(mark, encoding="unicode"), ()),
            (
                {"transform": "translate(-10 0)"},
                '<g style="fill:#faf4df"><rect x="7" y="-1" width="1" height="7"/></g>',
                (),
            ),
            (
                {},
                '<g transform="translate(-10 0)"><path d="M7.25 -1V6" fill="none" stroke="#faf4df" stroke-width=".12"/></g>',
                (),
            ),
        ):
            with self.subTest(child=child):
                other = ET.Element("g", {"data-object-id": "other", **attrs})
                other.append(ET.fromstring(child))
                result = propose(svg(group, other), locked)
                self.assertFalse(result["operations"])
                self.assertEqual(result["review"][0]["id"], "diagonal")
                other.set("transform", "translate(50 0)")
                self.assertEqual(len(propose(svg(group, other), locked)["operations"]), 1)

    def test_manual_details_and_locked_ancestors_are_review_only(self):
        original = row()
        original.remove(original[2])
        for action in (
            lambda g: g.append(ET.Comment("manual detail")),
            lambda g: g[2].append(ET.Comment("custom paint")),
            lambda g: setattr(g[2], "tail", "manual text"),
            lambda g: setattr(g[2], "tag", "{urn:custom}polygon"),
        ):
            group = deepcopy(original)
            action(group)
            result = propose(svg(group))
            self.assertFalse(result["operations"])
            self.assertEqual(result["review"][0]["id"], "diagonal")
        for attrs in ({"id": "locked"}, {"data-object-id": "owner"}, {"data-use": "transfer"}):
            parent = ET.Element("g", attrs)
            ET.SubElement(parent, "g").append(original)
            result = propose(svg(parent), {"svg:locked"})
            self.assertFalse(result["operations"])
            self.assertEqual(result["review"][0]["id"], "diagonal")

    def test_untyped_paint_gap_is_review_only(self):
        data = (
            '<svg><g data-object-id="plain"><path fill="url(#court-bond)" d="M0 0H15V5H0Z"/>'
            + "".join(
                f'<path fill="none" stroke="#faf4df" stroke-width=".12" d="M{x} 0L{x} 5"/>'
                for x in (2.5, 5, 10, 12.5)
            )
            + "</g></svg>"
        )
        self.assertEqual(propose(data)["operations"], [])
        self.assertIn("parking.gap", propose(data)["review"][0]["reason"])

    def test_live_indexed_rows_restore_only_internal_stripes(self):
        data = (ROOT / "planas/map.svg").read_bytes()
        baseline = propose(data)
        self.assertGreaterEqual(baseline["checked"], 2)
        self.assertFalse(baseline["operations"])
        root = ET.fromstring(data)
        for name in ("court-redesign-row-east", "court-redesign-row-west"):
            group = root.find(f'.//*[@data-object-id="{name}"]')
            original = deepcopy(group)
            group.remove(group.find('./*[@data-boundary="1"]'))
            fixed = repair(svg(group))
            result = ET.fromstring(fixed)[0]
            self.assertEqual(
                [x.attrib for x in result if x.get("data-part") != "separator"],
                [x.attrib for x in original if x.get("data-part") != "separator"],
            )
            self.assertEqual(
                [x.get("data-boundary") for x in result], [x.get("data-boundary") for x in original]
            )
            self.assertFalse(propose(fixed)["operations"])
            group[1].set("data-use", "transfer")
            self.assertFalse(propose(svg(group))["operations"])
            self.assertTrue(propose(svg(group))["review"])
            group[1].set("data-use", "ordinary")
            group[1].set("data-lock", "manual")
            self.assertFalse(propose(svg(group))["operations"])

    def test_visible_base_opacity_is_preserved_and_not_a_geometry_change(self):
        tree = ET.parse(ROOT / "planas/map.svg")
        for group in (
            row(),
            tree.find('.//*[@data-object-id="court-redesign-row-west"]'),
        ):
            group[0].set("fill-opacity", "0.99")
            self.assertFalse(propose(svg(group))["review"])
            self.assertFalse(propose(svg(group))["operations"])
            index = (
                2 if group.get("data-proposal-profile") else int(group.get("data-bay-count")) + 1
            )
            del group[index]
            restored = ET.fromstring(repair(svg(group)))
            self.assertEqual(restored[0][0].get("fill-opacity"), "0.99")
            for value in ("0", "nan", "unset", "1.1"):
                group[0].set("fill-opacity", value)
                self.assertFalse(propose(svg(group))["operations"])
                self.assertTrue(propose(svg(group))["review"])

    def test_both_rows_with_live_protected_neighbours(self):
        registry = json.loads((ROOT / "map_engine/registry.json").read_bytes())
        protected = _locked(registry)
        root = ET.parse(ROOT / "planas/map.svg").getroot()
        names = {"court-redesign-row-east", "court-redesign-row-west"}
        for name in names:
            group = root.find(f'.//*[@data-object-id="{name}"]')
            group.remove(group.find('./*[@data-boundary="1"]'))
        data = ET.tostring(root)
        result = propose(data, protected)
        self.assertEqual({op["object_id"] for op in result["operations"]}, names)
        fixed, _ = _build(
            data, {"title": "Rows", "reason": "Test repair", "operations": result["operations"]}
        )
        second = propose(fixed, protected)
        self.assertFalse(second["operations"])
        self.assertFalse(second["review"])
        tree = ET.fromstring(fixed)
        for name in names:
            group = tree.find(f'.//*[@data-object-id="{name}"]')
            self.assertEqual(len(group.findall('./*[@data-boundary="1"]')), 1)
