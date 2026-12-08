"""Integration acceptance: current SVG, bounded CLI, review exports and approvals."""
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from map_engine import cli, patches
from map_engine.catalog import load_catalog, context_for_bbox
from map_engine.render import export_view
from map_engine.validation import validate_map

REPO = Path(__file__).resolve().parents[1]
NS = "http://www.w3.org/2000/svg"


class EngineIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "planas").mkdir()
        (self.repo / "map_engine").mkdir()
        for name in ("planas/map.svg", "map_engine/registry.json", "map_engine/DESIGN-DNA.md"):
            shutil.copyfile(REPO / name, self.repo / name)

    def tearDown(self):
        self.tmp.cleanup()

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = cli.main(["--repo", str(self.repo), *args])
        return result, stdout.getvalue(), stderr.getvalue()

    def test_current_source_and_registry_validate(self):
        report = validate_map(self.repo)
        self.assertTrue(report["ok"], report["errors"])
        self.assertTrue(report["checks"]["semantic_coverage"])
        self.assertEqual(report["object_count"], len(ET.parse(self.repo / "planas/map.svg").findall(".//*[@data-object-id]")))

    def test_camera_link_selects_current_objects_with_bounded_output(self):
        code, result, error = self.invoke("context", "--url", "https://example.test/planas/#view=58,263,38,38", "--limit", "5")
        self.assertEqual(code, 0, error)
        value = json.loads(result)
        self.assertLessEqual(len(value["selected"]), 5)
        self.assertLess(len(result), 18000)
        self.assertNotIn("svg_fragment", result)

    def test_stale_work_checkpoint_is_visible_and_camera_hash_is_enforced(self):
        (self.repo / "map_engine/work.json").write_text(json.dumps({"checkpoint_map_hash": "0" * 64, "acceptance": {"example": "pending"}}))
        code, result, error = self.invoke("status")
        self.assertEqual(code, 0, error)
        self.assertFalse(json.loads(result)["checkpoint_matches_map"])
        code, _, error = self.invoke("context", "--zone", "small-courtyard", "--map-hash", "0" * 64)
        self.assertEqual(code, 2)
        self.assertIn("not the current source", error)

    def test_generated_json_cannot_overwrite_source_or_rules(self):
        for relative in ("planas/map.svg", "map_engine/registry.json", "map_engine/DESIGN-DNA.md"):
            path = self.repo / relative
            original = path.read_bytes()
            code, result, error = self.invoke("--output-json", str(path), "find", "kiemas", "--limit", "1")
            self.assertEqual(code, 2)
            self.assertEqual(path.read_bytes(), original)
        source = self.repo / "planas/map.svg"
        original = source.read_bytes()
        code, _, _ = self.invoke("index", "--output", str(source))
        self.assertEqual(code, 2)
        self.assertEqual(source.read_bytes(), original)

    def test_exports_preserve_source_and_references(self):
        source = self.repo / "planas/map.svg"
        original = source.read_bytes()
        target = self.repo / ".map-work/reviews/courtyard.svg"
        report = export_view(self.repo, target, bbox=[58, 263, 96, 301])
        self.assertTrue(target.is_file())
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(ET.parse(target).getroot().get("viewBox"), "58 263 38 38")
        self.assertTrue(report["source_unchanged"])
        with self.assertRaises(ValueError):
            export_view(self.repo, source, bbox=[58, 263, 96, 301])
        with self.assertRaises(ValueError):
            export_view(self.repo, target, bbox=[58, 263, 96, 301], map_path=target)

    def test_draft_review_approval_apply_and_cross_clone_rollback(self):
        source = self.repo / "planas/map.svg"
        original = source.read_bytes()
        # Exercise a permitted local edit with the real policies still enabled.
        # The former first-object fixture now selects a protected building.
        registry = json.loads((self.repo / "map_engine/registry.json").read_text())
        zone = next(zone for zone in registry["zones"] if zone.get("enforcement") == "required")
        local_ids = set(zone["object_ids"]) - set(zone.get("protected_object_ids", []))
        sample = next(node for node in ET.fromstring(original).iter()
                      if node.get("data-object-id") in local_ids and node.get("data-kind") == "parking"
                      and len(node) and node[0].tag == "{" + NS + "}path"
                      and node[0].get("data-part") == "parking-surface")
        object_id = sample.get("data-object-id")
        draft = patches.create_draft(self.repo, {"title": "Isolated acceptance example", "reason": "Exercise the complete workflow in a temporary copy only", "zone_id": zone["id"], "operations": [{"op": "set_attributes", "object_id": object_id, "target": [0], "attributes": {"fill-opacity": "0.99"}}]})
        self.assertTrue(draft["validation"]["ok"], draft["validation"])
        self.assertEqual(source.read_bytes(), original)
        with self.assertRaises(ValueError):
            patches.apply_draft(self.repo, draft["draft_id"])
        patches.approve_draft(self.repo, draft["draft_id"], "Isolated automated acceptance fixture; not a user approval for the real map")
        applied = patches.apply_draft(self.repo, draft["draft_id"])
        self.assertNotEqual(source.read_bytes(), original)
        self.assertTrue(validate_map(self.repo)["ok"])
        shutil.rmtree(self.repo / ".map-work")
        restored = patches.rollback(self.repo, applied["event_id"], "Isolated fixture rollback acceptance")
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(restored["after_hash"], hashlib.sha256(original).hexdigest())
        history = patches.history(self.repo)
        self.assertEqual(history["total_events"], 2)

    def test_live_map_is_not_mutated_by_acceptance(self):
        self.assertEqual((self.repo / "planas/map.svg").read_bytes(), (REPO / "planas/map.svg").read_bytes())


class ValidatorBoundaries(unittest.TestCase):
    def fixture(self, extra="", attrs="", rect="<rect width='10' height='10'/>"):
        temp = tempfile.TemporaryDirectory()
        repo = Path(temp.name)
        (repo / "planas").mkdir()
        (repo / "map_engine").mkdir()
        (repo / "map_engine/registry.json").write_text(json.dumps({"objects": {}, "materials": [], "constraints": []}))
        (repo / "planas/map.svg").write_text(f"<svg xmlns='{NS}' viewBox='0 0 20 20'>{extra}<g data-object-id='x' data-name='Example' data-kind='pavement' data-source-status='proposal' data-source='Isolated test fixture' {attrs}>{rect}</g></svg>")
        return temp, repo

    def test_active_css_animation_and_foreign_namespace_are_rejected(self):
        variants = [
            {"extra": "<defs><style>@import url(https://example.test/style.css)</style></defs>"},
            {"rect": "<rect width='10' height='10'><animate attributeName='x' values='0;10'/></rect>"},
            {"rect": "<rect xmlns='urn:not-svg' width='10' height='10'/>"},
            {"attrs": "style='translate:100px 0'"},
            {"attrs": "style='rotate:45deg'"},
            {"attrs": "style='offset-path:path(\"M0 0 L10 10\");offset-distance:100%'"},
            {"attrs": "onclick='alert(1)'"},
        ]
        for values in variants:
            with self.subTest(values=values):
                temp, repo = self.fixture(**values)
                try:
                    self.assertFalse(validate_map(repo)["ok"])
                finally:
                    temp.cleanup()

    def test_paint_only_inline_style_is_supported(self):
        temp, repo = self.fixture(attrs="style='fill:#859c76;opacity:0.9'")
        try:
            self.assertTrue(validate_map(repo)["ok"])
        finally:
            temp.cleanup()

    def test_bbox_review_does_not_drop_visible_wide_strokes(self):
        temp, repo = self.fixture(rect="<path d='M-1 0 L-1 10' fill='none' stroke='black' stroke-width='4'/>")
        try:
            output = repo / ".map-work/view.svg"
            export_view(repo, output, bbox=[0, 0, 10, 10])
            self.assertIsNotNone(ET.parse(output).find(".//*[@data-object-id='x']"))
        finally:
            temp.cleanup()


if __name__ == "__main__":
    unittest.main()
