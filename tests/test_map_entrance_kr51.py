"""Release regressions on the two northern entrances, with in-memory mutations only."""

import json
import unittest
from copy import deepcopy
from xml.etree import ElementTree as ET

from map_engine import entrance_inventory, entrance_quality, walk_routes
from scripts.audit_district import ROOT, check_access, check_flights


class KretingosFlightTests(unittest.TestCase):
    source = ROOT / "planas/map.svg"

    @classmethod
    def setUpClass(cls):
        data = cls.source.read_bytes()
        cls.root = ET.fromstring(data)
        cls.registry = json.loads((ROOT / "map_engine/registry.json").read_bytes())["objects"]
        cls.inventory = entrance_inventory.inventory(data, cls.registry)
        doors = [a for a in entrance_quality.inspect_approaches(cls.root) if a.key.startswith("kr51-")]
        cls.rows = {a.key: {"id": a.key, "surfaces": list(a.surfaces)} for a in doors}
        walk_routes.scan(cls.root, doors, cls.rows, cls.registry, lambda *_: None)

    def test_both_entrances_use_their_own_stairs_and_reach_the_court(self):
        check_access(self.inventory)
        check_flights(self.root, self.registry, self.rows.values())

    def test_detached_hidden_or_substituted_parts_must_not_pass(self):
        for key, attribute, value in (
            ("kr51-west-door", "data-flight-ref", "kr51-east-stairs"),
            ("kr51-west-door", "data-door-projection", "0"),
            ("kr51-east-door", "data-door-projection", "3"),
            ("kr51-east-door", "data-landing-ref", "kr51-west-landing"),
            ("kr51-east-left", "display", "none"),
            ("kr51-west-right", "transform", "translate(1 0)"),
            ("kr51-west-aux-steps", "visibility", "hidden"),
            ("kr51-west-divider", "data-kind", "walk"),
            ("kr51-west-outer", "opacity", "0"),
        ):
            with self.subTest(key=key):
                root = deepcopy(self.root)
                root.find(f".//*[@data-object-id='{key}']").set(attribute, value)
                with self.assertRaisesRegex(ValueError, key):
                    check_flights(root, self.registry, self.rows.values())

    def test_an_extra_vertex_is_harmless_but_bypassing_the_stairs_is_not(self):
        rows = deepcopy(self.rows)
        route = rows["kr51-west-door"]["route"]
        a, b = route["points"][:2]
        route["points"].insert(1, [(x + y) / 2 for x, y in zip(a, b)])
        route["lead_points"] += 1
        check_flights(self.root, self.registry, rows.values())
        # Preserve the route labels, but turn into the court before the steps.
        route["lead_points"] = 2
        with self.assertRaisesRegex(ValueError, "kr51-west-door"):
            check_flights(self.root, self.registry, rows.values())

    def test_no_step_free_or_crossing_claim_from_these_local_stair_routes(self):
        for field, update in (
            ("route", {"status": "crossing"}),
            ("route_no_steps", {"status": "local"}),
            ("route_no_steps", {"reason": "threshold_unknown"}),
        ):
            with self.subTest(field=field, update=update):
                rows = deepcopy(self.rows)
                rows["kr51-east-door"][field].update(update)
                with self.assertRaisesRegex(ValueError, "kr51-east-door"):
                    check_flights(self.root, self.registry, rows.values())
