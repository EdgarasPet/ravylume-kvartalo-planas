import json
import unittest
from hashlib import sha256
from xml.etree import ElementTree as ET

from map_engine.entrance_inventory import inventory
from scripts.audit_district import MAXIMA, ROOT, check_access

WALL = '<g data-object-id="wall" data-kind="building"><path d="M0 0H12V6H0Z"/></g>'
DOOR = (
    '<g data-object-id="entry" data-door-axis="2 0 3 0" data-host-building="wall" data-door-profile="plain"/>'
)
GATE = '<g data-object-id="gate" data-door-axis="8 0 11 0" data-host-building="wall" data-door-profile="loading"/>'
PORCH = '<g data-object-id="porch"><g data-hidden-part="recess"><path d="M1 0H5V2H1Z"/></g></g>'
INNER_DOOR = (
    '<g data-object-id="inner" data-door-axis="2 2 3 2" data-door-profile="covered">'
    '<path data-opening="porch"/></g>'
)


def scan(content, registry=None):
    data = f'<svg xmlns="http://www.w3.org/2000/svg">{content}</svg>'.encode()
    return inventory(data, registry or {})


class EntranceInventoryTests(unittest.TestCase):
    def test_loading_gate_does_not_establish_a_pedestrian_door(self):
        result = scan(WALL + GATE)
        self.assertEqual(result["counts"]["without_doors"], 1)
        self.assertEqual(result["counts"]["loading_gates"], 1)
        self.assertEqual(result["footprints"][0]["loading_gates"], ["gate"])
        self.assertIsNone(result["footprints"][0]["expected_doors"])
        self.assertEqual(result["review"][0]["code"], "access.no_mapped_door")
        self.assertNotIn("operations", result)

    def test_district_clip_and_shared_wall_are_context_not_proof_of_missing_doors(self):
        district = '<defs><clipPath id="district"><circle r="14"/></clipPath></defs>'
        wing = WALL.replace("wall", "wing")
        svg = district + '<g clip-path="url(#district)">' + WALL + DOOR
        result = scan(svg + '<g transform="translate(12 0)">' + wing + "</g></g>")
        wall, wing = result["footprints"]
        self.assertFalse(wall["clipped"])
        self.assertTrue(wing["clipped"])
        self.assertEqual(wing["shared_walls"], ["wall"])
        self.assertEqual(wall["shared_walls"], ["wing"])
        self.assertEqual(wall["doors"], ["entry"])
        self.assertEqual(wing["doors"], [])
        self.assertEqual(wing["status"], "review_no_door")
        self.assertEqual(result["counts"]["pedestrian_doors"], 1)

    def test_covered_door_is_resolved_via_its_whole_recess(self):
        scene = '<g transform="translate(50 3) rotate(90)">' + WALL + PORCH + INNER_DOOR + "</g>"
        result = scan(scene)
        self.assertEqual(result["footprints"][0]["doors"], ["inner"])
        self.assertEqual(result["cues"][0]["doors"], ["inner"])
        self.assertEqual(result["review"], [])
        ambiguous = scan(scene.replace(WALL, WALL + WALL.replace("wall", "other")))
        self.assertEqual(ambiguous["counts"]["without_doors"], 2)
        self.assertEqual(ambiguous["unassigned_openings"], ["inner"])

    def test_another_door_and_a_nearby_gate_cannot_satisfy_an_unmatched_cue(self):
        for label in ('data-kind="steps"', 'data-kind="landing"', 'data-entry-canopy="1"'):
            with self.subTest(label=label):
                cue = f'<g data-object-id="cue" {label}><rect x="7" y="-1" width="5" height="1"/></g>'
                result = scan(WALL + DOOR + GATE + cue)
                self.assertEqual(result["counts"]["unmatched_cues"], 1)
                self.assertEqual(result["footprints"][0]["status"], "review_unmatched_cue")
                self.assertEqual(result["review"][0]["objects"], ["cue", "wall"])
                self.assertEqual(result["review"][0]["code"], "access.unmatched_cue")
                self.assertEqual(scan(WALL + DOOR + cue.replace('x="7"', 'x="1"'))["review"], [])
                self.assertEqual(
                    scan(WALL + DOOR + cue.replace('x="7"', 'x="2.5"'))["counts"]["unmatched_cues"], 1
                )

    def test_hidden_and_detached_shapes_cannot_supply_a_door_or_cue(self):
        stair = '<g data-object-id="steps" data-kind="steps"><rect x="1" y="-2" width="3" height="1"/></g>'
        for hidden in ("<defs>", '<g display="none">', '<g visibility="hidden">'):
            result = scan(WALL + stair + hidden + DOOR + ("</defs>" if hidden == "<defs>" else "</g>"))
            self.assertEqual(result["counts"]["without_doors"], 1)
            self.assertEqual(result["cues"], [])
        for axis in ("2 1 3 1", "broken", "0 0 0 0"):
            result = scan(WALL + DOOR.replace("2 0 3 0", axis))
            self.assertEqual(result["counts"]["without_doors"], 1)
            self.assertEqual(result["unassigned_openings"], ["entry"])

    def test_roof_margin_and_registry_only_objects_never_create_extra_footprints(self):
        data = ("<svg>" + WALL + WALL.replace("wall", "rim") + DOOR + "</svg>").encode()
        registry = {"rim": {"source": {"role": "roofMargin"}}, "removed": {"kind": "building"}}
        result = inventory(data, registry)
        self.assertEqual([row["id"] for row in result["footprints"]], ["wall"])
        self.assertEqual(result["map_hash"], sha256(data).hexdigest())
        self.assertEqual(result, inventory(data, {"objects": registry}))
        self.assertEqual(result, json.loads(json.dumps(result, allow_nan=False)))

    def test_missing_axis_and_editor_annotation_cannot_mask_an_undrawn_door(self):
        annotation = DOOR.replace('data-object-id="entry"', 'data-object-id="note" data-kind="annotation"')
        result = scan(WALL + annotation + '<g data-object-id="pending" data-kind="door"/>')
        self.assertEqual(result["counts"]["without_doors"], 1)
        self.assertEqual(result["unassigned_openings"], ["pending"])


class DistrictAccessTests(unittest.TestCase):
    def test_loss_of_one_real_service_door_is_detected_even_without_an_orphaned_cue(self):
        source = (ROOT / "planas/map.svg").read_bytes()
        registry = json.loads((ROOT / "map_engine/registry.json").read_bytes())
        root = ET.fromstring(source)
        door = root.find(".//*[@data-object-id='door-21']")
        parent = next(node for node in root.iter() if door in node)
        parent.remove(door)
        current = inventory(ET.tostring(root, encoding="utf-8"), registry)
        shop = next(row for row in current["footprints"] if row["id"] == MAXIMA)
        self.assertIn("door-19", shop["doors"])
        self.assertEqual(shop["status"], "mapped")
        with self.assertRaisesRegex(ValueError, "door-21"):
            check_access(current)

    def test_identity_host_profile_and_cue_cannot_be_replaced_by_a_matching_total(self):
        canopy = (
            '<g data-object-id="cover"><rect x="1" y="-2" width="4" height="2" data-entry-canopy="1"/></g>'
        )
        protected = {"entry": ("wall", "plain", "cover")}
        check_access(scan(WALL + DOOR + canopy), protected)
        for scene in (
            WALL + DOOR.replace("entry", "another") + canopy,
            (WALL + DOOR).replace("wall", "another-wall") + canopy,
            WALL + DOOR.replace("plain", "sliding") + canopy,
            WALL + DOOR + canopy.replace("cover", "other"),
        ):
            current = scan(scene)
            self.assertEqual(current["counts"]["pedestrian_doors"], 1)
            self.assertEqual(current["review"], [])
            with self.assertRaisesRegex(ValueError, "entry"):
                check_access(current, protected)

    def test_no_quota_for_unverified_footprints_and_no_unlinked_features(self):
        extra = DOOR.replace("entry", "second").replace("2 0 3 0", "7 0 8 0")
        check_access(scan(WALL), {})
        check_access(scan(WALL + DOOR + extra), {"entry": ("wall", "plain", None)})
        with self.assertRaisesRegex(ValueError, "second"):
            check_access(scan(WALL + DOOR + extra.replace("wall", "absent")), {})
        landing = '<g data-object-id="deck" data-kind="landing"><rect x="6" y="-1" width="3" height="1"/></g>'
        with self.assertRaisesRegex(ValueError, "deck"):
            check_access(scan(WALL + DOOR + landing), {})
