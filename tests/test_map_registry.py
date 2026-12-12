"""Semantic metadata checks; all live geometry is read from planas/map.svg.

The 881-object inventory is a historical import fixture, not a limit on the
current drawing. New SVG objects can carry metadata and removed objects may
leave inactive historical registry records.
"""

import copy
import hashlib
import json
import math
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "map_engine" / "registry.json"
STATUSES = {"historical-source", "user-drawing", "proposal", "needs-verification"}
DEFINITION_TAGS = {
    "pattern", "clipPath", "marker", "filter", "linearGradient",
    "radialGradient", "mask", "symbol",
}
URL_REFERENCE = re.compile(r"url\(#([^\)]+)\)")


def unique_json_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def tag_name(element):
    return element.tag.rsplit("}", 1)[-1]


def live_objects(svg):
    objects = {}
    for element in svg.iter():
        object_id = element.get("data-object-id")
        if object_id is None:
            continue
        if not object_id or object_id in objects or tag_name(element) != "g":
            raise ValueError(f"Invalid or duplicate SVG object: {object_id}")
        objects[object_id] = element
    return objects


def validate_live_metadata(svg, registry):
    """Independent validation of the SVG-first metadata contract."""
    objects = live_objects(svg)
    for object_id, element in objects.items():
        fallback = registry["objects"].get(object_id, {})
        for attribute, field in (
            ("data-name", "name"), ("data-kind", "kind"),
            ("data-source-status", "status"), ("data-source", "source"),
        ):
            value = element.attrib.get(attribute, fallback.get(field))
            if not value:
                raise ValueError(f"Missing {field} for SVG object {object_id}")
            if field == "status" and value not in STATUSES:
                raise ValueError(f"Unsupported status for SVG object {object_id}")
            if field in {"name", "kind"} and not isinstance(value, str):
                raise ValueError(f"Invalid {field} for SVG object {object_id}")
    return objects


def referenced_ids(element, descendants=True):
    nodes = element.iter() if descendants else [element]
    return {
        ref
        for node in nodes
        for value in node.attrib.values()
        for ref in URL_REFERENCE.findall(value)
    }


class MapRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = json.loads(
            REGISTRY.read_text(encoding="utf-8"), object_pairs_hook=unique_json_pairs
        )
        cls.svg_bytes = (ROOT / cls.registry["source"]["path"]).read_bytes()
        cls.svg = ET.fromstring(cls.svg_bytes)
        cls.live = live_objects(cls.svg)
        cls.by_id = {e.get("id"): e for e in cls.svg.iter() if e.get("id")}
        cls.definitions = {
            key: element for key, element in cls.by_id.items()
            if tag_name(element) in DEFINITION_TAGS
        }
        cls.at_initial_snapshot = (
            hashlib.sha256(cls.svg_bytes).hexdigest()
            == cls.registry["source"]["baseline"]["svg_sha256"]
        )

    def test_source_has_one_geometry_authority(self):
        source = self.registry["source"]
        self.assertEqual(self.registry["schema_version"], 1)
        self.assertEqual(source["path"], "planas/map.svg")
        self.assertEqual(source["units"], "meters")
        self.assertEqual(source["coordinate_system"], "EPSG:3346")
        self.assertEqual(len(source["origin"]), 2)
        self.assertTrue(all(isinstance(n, (int, float)) and math.isfinite(n)
                            for n in source["origin"]))
        for field in ("svg_sha256", "legacy_object_ids_sha256"):
            self.assertRegex(source["baseline"][field], r"^[0-9a-f]{64}$")

    def test_initial_metadata_snapshot_covers_881_ids(self):
        imported = sorted(
            key for key, value in self.registry["objects"].items()
            if value["source"].get("type") == "legacy-personal-seed"
        )
        baseline = self.registry["source"]["baseline"]
        self.assertEqual(baseline["legacy_object_count"], 881)
        self.assertEqual(len(imported), baseline["legacy_object_count"])
        digest = hashlib.sha256("\n".join(imported).encode()).hexdigest()
        self.assertEqual(digest, baseline["legacy_object_ids_sha256"])
        if self.at_initial_snapshot:
            self.assertEqual(set(imported), set(self.live))

    def test_all_current_objects_have_semantics(self):
        current = validate_live_metadata(self.svg, self.registry)
        self.assertEqual(set(current), set(self.live))
        svg_ids = [e.get("id") for e in self.svg.iter() if e.get("id")]
        self.assertEqual(len(svg_ids), len(set(svg_ids)), "Duplicate SVG definition/element ID")

    def test_metadata_fields_and_statuses(self):
        names = []
        for object_id, record in self.registry["objects"].items():
            with self.subTest(object_id=object_id):
                self.assertIsInstance(record["name"], str)
                self.assertTrue(record["name"].strip())
                names.append(record["name"].casefold())
                self.assertIsInstance(record["kind"], str)
                self.assertTrue(record["kind"])
                self.assertIsInstance(record["notes"], str)
                self.assertIn(record["status"], STATUSES)
                self.assertIsInstance(record["source"], dict)
                self.assertTrue(record["source"].get("type"))
                aliases = record["aliases"]
                self.assertIsInstance(aliases, list)
                self.assertTrue(all(isinstance(a, str) and a.strip() for a in aliases))
                self.assertEqual(len(aliases), len({a.casefold() for a in aliases}))
                if record["source"]["type"] == "legacy-personal-seed":
                    self.assertLessEqual(set(record["source"]), {"type", "record_source", "role"})
        self.assertEqual(len(names), len(set(names)), "Ambiguous display names need a stable suffix")

    def test_supplementary_ids_have_explicit_svg_provenance(self):
        parents = {child: parent for parent in self.svg.iter() for child in parent}
        for object_id, record in self.registry["objects"].items():
            if not object_id.startswith("svg:"):
                continue
            with self.subTest(object_id=object_id):
                element_id = object_id.removeprefix("svg:")
                self.assertEqual(record["source"]["element_id"], element_id)
                element = self.by_id.get(element_id)
                if element is None:
                    # The registry is a lookup snapshot; later deliberate
                    # deletions leave inactive metadata, not ghost objects.
                    self.assertFalse(self.at_initial_snapshot)
                    continue
                self.assertIn(tag_name(element), {"g", "path", "polygon"})
                cursor = element
                while cursor in parents:
                    cursor = parents[cursor]
                    self.assertIsNone(cursor.get("data-object-id"))
                    self.assertNotIn(tag_name(cursor), DEFINITION_TAGS | {"defs"})
        if self.at_initial_snapshot:
            active_ids = set(self.live) | {
                f"svg:{element_id}" for element_id in self.by_id
            }
            self.assertFalse(set(self.registry["objects"]) - active_ids, "Initial metadata has an orphan")
        self.assertEqual(self.registry["objects"]["svg:map-drawing"]["kind"], "layer")

    def test_registry_does_not_duplicate_authoritative_geometry(self):
        forbidden = {"geometry", "coordinates", "points", "vertices", "rings",
                     "path_data", "pathData", "d", "controls", "quadratic", "outline"}

        def inspect(value, trail=()):
            if isinstance(value, dict):
                for key, child in value.items():
                    self.assertNotIn(key, forbidden, "/".join(trail + (key,)))
                    if key == "bbox":
                        self.assertEqual(trail[:1], ("zones",), "Only search zones may carry a bbox")
                    inspect(child, trail + (key,))
            elif isinstance(value, list):
                for child in value:
                    inspect(child, trail)

        inspect(self.registry)

    def test_search_zones_are_unique_finite_windows(self):
        zones = self.registry["zones"]
        zone_ids = [zone["id"] for zone in zones]
        self.assertEqual(len(zone_ids), len(set(zone_ids)))
        self.assertTrue({"whole-district", "small-courtyard", "maxima-building"} <= set(zone_ids))
        for zone in zones:
            with self.subTest(zone=zone["id"]):
                self.assertTrue(zone["name"])
                self.assertTrue(all(isinstance(alias, str) and alias for alias in zone["aliases"]))
                bounds = zone["bbox"]
                self.assertEqual(len(bounds), 4)
                self.assertTrue(all(type(n) in {int, float} and math.isfinite(n) for n in bounds))
                self.assertLess(bounds[0], bounds[2])
                self.assertLess(bounds[1], bounds[3])
        if self.at_initial_snapshot:
            x, y, width, height = map(float, self.svg.get("viewBox").split())
            whole = next(z["bbox"] for z in zones if z["id"] == "whole-district")
            for actual, expected in zip(whole, [x, y, x + width, y + height]):
                self.assertAlmostEqual(actual, expected, places=8)

    def test_materials_reference_existing_pattern_definitions(self):
        materials = self.registry["materials"]
        ids = [m["id"] for m in materials]
        self.assertEqual(len(ids), len(set(ids)))
        used = []
        for material in materials:
            with self.subTest(material=material["id"]):
                self.assertTrue(material["name"])
                self.assertIn(material["status"], STATUSES)
                self.assertEqual(material["source"]["path"], "planas/map.svg")
                self.assertTrue(material["definition_ids"])
                for definition_id in material["definition_ids"]:
                    self.assertIn(definition_id, self.definitions)
                    self.assertEqual(tag_name(self.definitions[definition_id]), "pattern")
                    used.append(definition_id)
        self.assertEqual(len(used), len(set(used)), "One pattern should have one material registry owner")
        if self.at_initial_snapshot:
            pattern_ids = {key for key, value in self.definitions.items() if tag_name(value) == "pattern"}
            self.assertEqual(set(used), pattern_ids)
            self.assertEqual(len(pattern_ids), self.registry["source"]["baseline"]["pattern_count"])

    def test_constraints_reference_known_objects_and_definitions(self):
        constraints = self.registry["constraints"]
        ids = [constraint["id"] for constraint in constraints]
        self.assertEqual(len(ids), len(set(ids)))
        known_objects = set(self.registry["objects"]) | set(self.live)
        for constraint in constraints:
            with self.subTest(constraint=constraint["id"]):
                self.assertIn(constraint["enforcement"], {"report-only", "required"})
                self.assertTrue(constraint["type"])
                self.assertLessEqual(set(constraint.get("object_ids", [])), known_objects)
                self.assertLessEqual(set(constraint.get("definition_ids", [])), set(self.definitions))
                if constraint["type"] != "dependency":
                    continue
                self.assertEqual(constraint["enforcement"], "report-only")
                self.assertIn(constraint["relation"], {"uses-svg-definition", "svg-definition-depends-on"})
                self.assertEqual(constraint["source"]["basis"], "url-reference-at-import")
                if not self.at_initial_snapshot:
                    continue
                definition_ids = constraint["definition_ids"]
                if constraint["relation"] == "svg-definition-depends-on":
                    self.assertEqual(len(definition_ids), 2)
                    self.assertIn(definition_ids[1], referenced_ids(self.definitions[definition_ids[0]]))
                else:
                    self.assertEqual(len(definition_ids), 1)
                    for object_id in constraint["object_ids"]:
                        element = self.by_id[object_id[4:]] if object_id.startswith("svg:") else self.live[object_id]
                        self.assertIn(definition_ids[0], referenced_ids(element, descendants=object_id != "svg:map-drawing"))

    def test_new_and_removed_objects_do_not_require_a_frozen_count(self):
        svg = copy.deepcopy(self.svg)
        namespace = self.svg.tag.split("}", 1)[0] + "}"
        new = ET.Element(namespace + "g", {
            "data-object-id": "registry-test-new-object", "data-name": "New test path",
            "data-kind": "walk", "data-source-status": "proposal", "data-source": "user request",
        })
        # A new underlay may precede the entire historical drawing.
        svg.insert(0, new)
        self.assertIn("registry-test-new-object", validate_live_metadata(svg, self.registry))
        new.attrib.pop("data-name")
        with self.assertRaisesRegex(ValueError, "Missing name"):
            validate_live_metadata(svg, self.registry)
        svg.remove(new)
        active = validate_live_metadata(svg, self.registry)
        self.assertNotIn("registry-test-new-object", active)
        parents = {child: parent for parent in svg.iter() for child in parent}
        historical = active.keys() & self.registry["objects"].keys()
        self.assertTrue(historical, "The fixture needs an active historical object")
        removed_id = min(historical)
        removed = active[removed_id]
        parents[removed].remove(removed)
        current = validate_live_metadata(svg, self.registry)
        self.assertNotIn(removed_id, current)
        self.assertIn(removed_id, self.registry["objects"], "Historical metadata may remain inactive")


if __name__ == "__main__":
    unittest.main()
