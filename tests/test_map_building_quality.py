from collections import Counter
from types import SimpleNamespace
import unittest
import xml.etree.ElementTree as ET

from shapely import box

from map_engine import building_quality as bq


class BuildingLayersTest(unittest.TestCase):
    building = '<g data-object-id="b" data-kind="building"><rect width="8" height="5"/></g>'
    roof = '<g data-object-id="r" data-roof-owner="b"><rect width="2" height="2"/></g>'

    def layers(self, groups, doors=()):
        root = ET.fromstring("<svg>" + groups + "</svg>")
        issues = []
        bq.check_layers(root, {}, doors, Counter(), issues)
        return issues

    def test_inherited_transform_and_owner_paint_order(self):
        self.assertFalse(self.layers(self.building + self.roof))
        self.assertTrue(self.layers(self.roof + self.building))
        self.assertTrue(self.layers(self.building + '<g transform="translate(7 0)">' + self.roof + '</g>'))

    def test_attached_canopy_must_cover_both_jambs(self):
        door = SimpleNamespace(key="d", x=1, y=5, lead=[(1, 5), (1, 6)], profile="sliding")
        groups = self.building + (
            '<g data-object-id="d" data-host-building="b" data-door-axis="0 5 2 5"/>'
            '<g data-object-id="c"><rect data-entry-canopy="1" y="5" width="2" height="1"/></g>')
        self.assertFalse(self.layers(groups, [door]))
        self.assertTrue(self.layers(groups.replace('width="2"', 'width="1.5"'), [door]))
        self.assertTrue(self.layers(groups.replace('y="5"', 'y="5.2"'), [door]))

    def test_plain_door_can_use_canopy_without_requiring_it_on_another_facade(self):
        door = SimpleNamespace(key="d", x=1, y=5, lead=[(1, 5), (1, 6)], profile="plain")
        other = SimpleNamespace(key="e", x=1, y=0, lead=[(1, 0), (1, -1)], profile="plain")
        groups = self.building + (
            '<g data-object-id="d" data-host-building="b" data-door-axis="0 5 2 5"/>'
            '<g data-object-id="e" data-host-building="b" data-door-axis="0 0 2 0"/>'
            '<g data-object-id="c"><rect data-entry-canopy="1" y="5" width="2" height="1"/></g>')
        self.assertFalse(self.layers(groups, [door, other]))
        self.assertIn("d: canopy misses opening", self.layers(groups.replace('width="2"', 'width="1.5"'), [door]))
        self.assertIn("c: no matching opening", self.layers(groups, [other]))


class ExportedRouteTest(unittest.TestCase):
    def setUp(self):
        self.door = SimpleNamespace(lead=[(0, 0), (1, 0)], via="walk")
        self.free = box(-1, -1, 5, 1)
        self.trace = dict(points=[[0, 0], [1, 0], [4, 0]], target="c", status="crossing",
                          lead_points=2, length=4, via=[])

    def replay(self, field="route", features=()):
        floor = self.free, [("path", self.free)], features
        return bq.replay(self.door, field, self.trace, floor, {"c": (4, 0)})

    def test_envelope_checks_between_points_not_only_vertices(self):
        self.assertIsNone(self.replay())
        self.free = self.free.difference(box(2, .22, 2.2, 1))
        self.assertIn("ground", self.replay())

    def test_moved_lead_or_crossing_is_rejected(self):
        self.trace["points"][0][1] = .01
        self.assertIn("lead", self.replay())
        self.trace["points"][0][1] = 0
        self.trace["target"] = "other"
        self.assertIn("landing", self.replay())

    def test_local_target_must_be_named_walk(self):
        self.trace["status"] = "local"
        self.assertIn("local", self.replay())
        self.trace["target"] = "path"
        self.assertIsNone(self.replay())

    def test_step_free_clearance_and_stair_variant(self):
        self.assertIn("step-free", self.replay("route_no_steps", [("steps", box(2, .23, 3, 1))]))
        self.assertIn("bypasses", self.replay("route_stairs"))
        self.trace["via"] = ["steps"]
        self.assertIsNone(self.replay("route_stairs", [("steps", box(2, -1, 3, 1))]))

    def test_stale_report_rejected(self):
        self.assertFalse(bq.audit(b"<svg/>", {}, {"map_hash": "stale"})["ok"])
