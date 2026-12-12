"""Checks for draft preflight, publication gates and durable review signatures."""

import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from map_engine import architecture_finish, automation, drawing, patches

ROOT = Path(__file__).resolve().parents[1]
HEADER = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
EMPTY = (HEADER + '<g id="map-drawing"></g></svg>').encode()


def kerb(key, d):
    return (
        f'<g data-object-id="{key}" data-kind="kerb" data-name="{key}" '
        'data-source-status="proposal" data-source="TEST ONLY">'
        f'<path fill="none" stroke="#74736c" stroke-width=".15" d="{d}"/>'
        f'<path fill="none" stroke="#bcb9ae" stroke-width=".134" d="{d}"/></g>'
    )


def pair(distance):
    return (
        HEADER
        + '<g id="map-drawing">'
        + kerb("first", "M10 10 L12 10")
        + kerb("second", f"M{12 + distance} 10 L16 10")
        + "</g></svg>"
    ).encode()


class AutomationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.source = self.repo / "planas/map.svg"
        self.source.parent.mkdir()
        (self.repo / "map_engine").mkdir()
        (self.repo / "map_engine/registry.json").write_text(
            json.dumps({"objects": {}, "materials": [], "constraints": []}),
            encoding="utf-8",
        )
        self.source.write_bytes(EMPTY)

    def test_dry_run_and_recoverable_batch_never_apply(self):
        data = pair(0.05)
        self.source.write_bytes(data)
        self.assertFalse(automation.run(self.repo, check=True)["ok"])
        self.assertFalse((self.repo / ".map-work").exists())
        batch = automation.run(self.repo, draft=True)
        self.assertTrue(batch["ok"], batch)
        self.assertEqual(batch["operations"], 4)
        self.assertEqual(self.source.read_bytes(), data)
        fixed = Path(batch["draft"]["paths"]["candidate"]).read_bytes()
        self.assertFalse(automation.scan(fixed, {})["operations"])
        self.source.write_bytes(fixed)
        self.assertNotIn("draft", automation.run(self.repo, draft=True))
        self.assertTrue(automation.run(self.repo, check=True)["ok"])

    def test_locked_arm_requires_new_review_if_either_side_changes(self):
        self.source.write_bytes(pair(0.05))
        (self.repo / "map_engine/registry.json").write_text(
            json.dumps(
                {
                    "constraints": [
                        {
                            "enforcement": "required",
                            "type": "locked",
                            "object_id": "first",
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        report = automation.run(self.repo, check=True)
        self.assertFalse(report["ok"])
        self.assertFalse(report["repairs"])
        signature = report["review"][0]["signature"]
        (self.repo / "map_engine/automation_reviews.json").write_text(
            json.dumps({signature: "Checked fixture"}), encoding="utf-8"
        )
        self.assertTrue(automation.run(self.repo, check=True)["ok"])
        self.source.write_bytes(pair(0.05).replace(b"L16", b"L17"))
        self.assertEqual(automation.run(self.repo, check=True)["unreviewed"], 1)

    def test_no_half_corner_repair_or_undeclared_change(self):
        data = pair(0.05)
        checks = automation.scan(data, {}, full=False)
        self.assertFalse(automation._assemble(data, {}, checks, touched={"first"}))
        self.assertFalse(automation._assemble(data, {}, checks, touched={"other"}))
        self.assertEqual(
            len(automation._assemble(data, {}, checks, touched={"first", "second"})), 4
        )
        self.source.write_bytes(data)
        with self.assertRaisesRegex(patches.PatchError, "Map changed"):
            patches.create_draft(self.repo, {}, expected_hash=patches._sha(EMPTY))
        with self.assertRaisesRegex(patches.PatchError, "automatic_repairs"):
            patches.create_draft(self.repo, {"automatic_repairs": {}})

    def test_new_reviews_block_draft_and_existing_ones_still_block_publishing(self):
        registry = {"zones": [{"protected_object_ids": ["first"]}]}
        data = pair(0.05)
        new = automation.draft_findings(self.repo, data, registry)
        self.assertEqual(new[0]["code"], "automation_review")
        self.assertIn("#view=", new[0]["finding"]["view"])
        self.source.write_bytes(data)
        self.assertFalse(automation.draft_findings(self.repo, data, registry))
        self.assertEqual(
            automation.draft_findings(self.repo, data, {})[0]["code"],
            "automation_pending",
        )

    def test_unrelated_pair_does_not_prevent_local_repair(self):
        separate = kerb("third", "M20 20 L22 20") + kerb("fourth", "M22.05 20 L26 20")
        data = pair(0.05).replace(b"</svg>", separate.encode() + b"</svg>")
        checks = automation.scan(data, {}, full=False)
        self.assertEqual(len(checks["operations"]), 8)
        fixes = automation._assemble(
            data, {}, checks, touched={"first", "second", "third"}
        )
        self.assertEqual(len(fixes), 4)
        self.assertEqual({op["object_id"] for op in fixes}, {"first", "second"})

    def test_standard_draft_recovers_generated_dash_before_diff(self):
        request = drawing.make_request(
            ROOT,
            {
                "type": "cycle-corridor",
                "id": "auto-track",
                "name": "Test",
                "points": [[12, 12], [32, 12], [32, 32]],
                "source": "TEST ONLY",
            },
        )
        # The fixture has no materials registry. Use the original material
        # names and add only the two definitions needed for SVG resolution.
        operation = request["operations"][0]
        group = ET.fromstring(operation["xml"])
        defs = "".join(
            '<pattern id="' + p.get("fill")[5:-1] + '" width="1" height="1" />'
            for p in group[:2]
        )
        data = EMPTY.replace(b"<g id=", ("<defs>" + defs + "</defs><g id=").encode())
        self.source.write_bytes(data)
        ideal, _ = patches._build(data, request)
        del group[9]
        operation["xml"] = ET.tostring(group, encoding="unicode")
        draft = patches.create_draft(self.repo, request)
        self.assertEqual(draft["status"], "validated", draft["validation"])
        self.assertEqual(draft["automatic_repairs"], {"auto-track": "cycle_corridors"})
        self.assertEqual(Path(draft["paths"]["candidate"]).read_bytes(), ideal)
        self.assertEqual(self.source.read_bytes(), data)
        self.assertFalse(automation.scan(ideal, {})["operations"])

    def test_only_missing_folds_are_recoverable(self):
        base = ET.fromstring(
            (
                HEADER + '<defs><pattern id="roof" width="2" height="4" '
                'patternUnits="userSpaceOnUse"><rect width="2" height="4" fill="#ddd"/>'
                "</pattern></defs></svg>"
            ).encode()
        )
        base[0][0] = architecture_finish.roof_pattern(base[0][0])
        tile = base[0][0]
        del tile[2]
        data = ET.tostring(base)
        result = automation.scan(data, {}, full=False)
        self.assertEqual(result["owners"], {"svg:roof": "roof_patterns"})
        self.assertEqual(len(automation._assemble(data, {}, result)), 1)
        self.assertFalse(automation._finishes(data, {"svg:roof"})["operations"])
        tile[1].set("fill", "#555")
        self.assertFalse(automation._finishes(ET.tostring(base), set())["operations"])
        tile.append(ET.Comment("manual detail"))
        self.assertEqual(
            len(automation._finishes(ET.tostring(base), set())["review"]), 1
        )
