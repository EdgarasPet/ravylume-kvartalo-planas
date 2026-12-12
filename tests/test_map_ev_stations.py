"""Check the operating EV row in plan metres, including its walking strip."""
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, union_all

from map_engine.ev_stations import DEPTH, HEAD, PREFIX, WIDTH, cabinet_operations
from map_engine.geometry import IDENTITY
from map_engine.route_obstacles import obstacles
from map_engine.surface_quality import _shape
from map_engine.walk_routes import MARGIN, RADIUS, ground
from map_engine.zones import _linear_paths

REPO = Path(__file__).resolve().parents[1]


class EvStationTests(unittest.TestCase):
    def setUp(self):
        self.root = ET.parse(REPO / "planas/map.svg").getroot()

    def test_exactly_one_missing_charger_is_proposed_again(self):
        missing = PREFIX + "2"
        for parent in self.root.iter():
            station = parent.find(f"./*[@data-object-id='{missing}']")
            if station is not None:
                parent.remove(station)
                break
        else:
            self.fail(f"Missing live charger {missing}")
        [op] = cabinet_operations(self.root)
        self.assertEqual(op["object_id"], missing)
        self.root.append(ET.fromstring(op["xml"]))
        self.assertEqual(cabinet_operations(self.root), [])

    def test_paired_cabinets_keep_hatch_bays_and_route_clear(self):
        self.assertEqual(cabinet_operations(self.root), [])
        registry = json.loads((REPO / "map_engine/registry.json").read_bytes())["objects"]
        groups = {g.get("data-object-id"): g for g in self.root.iter() if g.get("data-object-id")}
        pads = {k: shape for k, role, shape in obstacles(self.root, registry)
                if role == "fixture" and k.startswith(PREFIX)}
        self.assertEqual(set(pads), {PREFIX + str(i) for i in (1, 2, 3)})
        row = union_all([_shape(groups[k][0], IDENTITY) for k in ("row33-1", "row33-2")]).convex_hull
        free, _, _ = ground(self.root, registry)
        for k, shape in pads.items():
            self.assertAlmostEqual(shape.area, WIDTH*DEPTH, places=5)
            self.assertGreater(shape.distance(row), .09)
            self.assertLess(shape.intersection(free).area, .0001)
            self.assertEqual(len(groups[k].findall('.//*[@data-part="connector"]')), 2)
        # Entire uninterrupted passage, not just three isolated samples.
        points, _ = _linear_paths(groups[HEAD][0].get("d"))[0]
        a, b = [complex(*p) for p in points[:2]]
        u = (b-a)/abs(b-a)
        start, end = [a + u*complex(x, -.913) for x in (2, 15)]
        line = LineString([(z.real, z.imag) for z in (start, end)])
        self.assertTrue(free.covers(line.buffer(RADIUS+MARGIN)))

    def test_divider_reassignment_needs_review(self):
        g = self.root.find('.//*[@data-object-id="paint-row33-2-2"]')
        g[0].set("transform", "translate(2 0)")
        with self.assertRaises(ValueError):
            cabinet_operations(self.root)
