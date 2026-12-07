"""Map patch lifecycle gates, using temporary SVGs only (stdlib unittest)."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
from xml.etree import ElementTree as ET

from map_engine import patches

SVG = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 100 100">
  <title>Fixture only · never a production map</title>
  <defs>
    <linearGradient id="shade"><stop offset="0" stop-color="#ddd"/><stop offset="1" stop-color="#aaa"/></linearGradient>
    <pattern id="pavers" width="1" height="1" patternUnits="userSpaceOnUse"><rect width="1" height="1" fill="url(#shade)"/></pattern>
    <clipPath id="district"><rect x="0" y="0" width="100" height="100"/></clipPath>
  </defs>
  <g id="map-drawing" clip-path="url(#district)">
    <g data-object-id="a" data-name="A" data-kind="walk" data-source-status="proposal" data-source="TEST ONLY fixture coordinates"><path id="shape-a" d="M1 1L11 1L11 11L1 11Z" fill="url(#pavers)"/></g>
    <!-- Preserve this whitespace, comment and unrelated object byte for byte. -->
    <g data-object-id='b' data-name='B' data-kind='lawn' data-source-status='proposal' data-source='TEST ONLY fixture coordinates'>
      <rect x='20' y='20' width='10' height='10' fill='#819a78' />
    </g>
    <g id="supplemental" data-name="Edge" data-kind="kerb" data-source-status="proposal" data-source="TEST ONLY fixture coordinates"><path d="M40 40L45 40" stroke="#aaa"/></g>
  </g>
</svg>
'''.encode("utf-8")


def request(*operations):
    return {"title": "Fixture surface correction", "reason": "Exercise the review and audit gates", "operations": list(operations)}


SET = {"op": "set_attributes", "object_id": "a", "target": "svg:shape-a", "attributes": {"fill": "#bcb9ae"}}
NEW = '<g data-object-id="c" data-name="New path" data-kind="walk" data-source-status="proposal" data-source="TEST ONLY fixture coordinates"><path d="M50 50L55 50L55 55Z" fill="#c8bfaa"/></g>'


class MapPatchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="ravylume-patch-test-")
        self.addCleanup(self.temporary.cleanup)
        self.repo = Path(self.temporary.name) / "repo"
        (self.repo / "planas").mkdir(parents=True)
        (self.repo / "map_engine").mkdir()
        self.source = self.repo / "planas/map.svg"
        self.source.write_bytes(SVG)
        self.registry = self.repo / "map_engine/registry.json"
        self.registry.write_text(json.dumps({"objects": {}, "materials": [], "constraints": []}), encoding="utf-8")

    def draft(self, *operations):
        result = patches.create_draft(self.repo, request(*(operations or (copy.deepcopy(SET),))))
        self.assertTrue(result["validation"]["ok"], result["validation"])
        self.assertEqual(self.source.read_bytes(), SVG)
        return result

    def approved(self, *operations):
        draft = self.draft(*operations)
        approval = patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: operator fixture approval")
        self.assertEqual(approval["kind"], "operator_attestation")
        self.assertEqual(self.source.read_bytes(), SVG)
        return draft

    def applied(self, *operations):
        draft = self.approved(*operations)
        return draft, patches.apply_draft(self.repo, draft["draft_id"])

    def test_create_inspect_validate_never_mutate_authoritative_map(self):
        draft = self.draft()
        inspected = patches.inspect_draft(self.repo, draft["draft_id"])
        self.assertIn('fill="url(#pavers)"', inspected["changes"][0]["before"])
        self.assertIn('fill="#bcb9ae"', inspected["changes"][0]["after"])
        for key in ("candidate", "diff", "before_preview", "after_preview", "validation"):
            self.assertTrue(Path(draft["paths"][key]).is_file())
        self.assertTrue(patches.validate_draft(self.repo, draft["draft_id"])["ok"])
        self.assertEqual(self.source.read_bytes(), SVG)
        self.assertFalse((self.repo / patches.LEDGER).exists())

    def test_explicit_approval_is_required(self):
        draft = self.draft()
        with self.assertRaisesRegex(patches.PatchError, "approval_required"):
            patches.apply_draft(self.repo, draft["draft_id"])
        with self.assertRaisesRegex(patches.PatchError, "approval_required"):
            patches.approve_draft(self.repo, draft["draft_id"], " ")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_apply_preserves_all_unrelated_xml_bytes(self):
        draft, event = self.applied()
        inspected = patches.inspect_draft(self.repo, draft["draft_id"])
        change = inspected["changes"][0]
        start, before, after = change["start"], change["before"].encode(), change["after"].encode()
        self.assertEqual(self.source.read_bytes(), SVG[:start] + after + SVG[start + len(before):])
        original_b = patches._Document(SVG).fragment(patches._Document(SVG).resolve("b"))
        current = patches._Document(self.source.read_bytes())
        self.assertEqual(current.fragment(current.resolve("b")), original_b)
        self.assertEqual(event["touched_object_ids"], ["a"])
        ledger = (self.repo / patches.LEDGER).read_bytes()
        again = patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(again["status"], "already_applied")
        self.assertEqual((self.repo / patches.LEDGER).read_bytes(), ledger)

    def test_rollback_works_in_another_clone_without_scratch(self):
        _, event = self.applied(SET, {"op": "set_attributes", "object_id": "svg:supplemental", "target": [0], "attributes": {"stroke-width": 0.12}})
        clone = Path(self.temporary.name) / "fresh-clone"
        shutil.copytree(self.repo, clone, ignore=shutil.ignore_patterns(".map-work"))
        result = patches.rollback(clone, event["event_id"], "TEST ONLY: explicit rollback")
        self.assertEqual((clone / patches.SOURCE).read_bytes(), SVG)
        self.assertEqual(result["reverts_event_id"], event["event_id"])
        self.assertNotEqual(self.source.read_bytes(), SVG)
        self.assertEqual(len(patches._events(clone)), 2)

    def test_rollback_itself_is_auditable_and_reversible(self):
        _, event = self.applied()
        changed = self.source.read_bytes()
        undo = patches.rollback(self.repo, event["event_id"], "TEST ONLY: rollback one")
        self.assertEqual(self.source.read_bytes(), SVG)
        patches.rollback(self.repo, undo["event_id"], "TEST ONLY: rollback inverse")
        self.assertEqual(self.source.read_bytes(), changed)

    def test_history_is_bounded_and_event_inspection_has_durable_fragments(self):
        self.assertEqual(patches.history(self.repo)["events"], [])
        _, event = self.applied()
        inspect = patches.inspect_event(self.repo, event["event_id"])
        self.assertIn('fill="url(#pavers)"', inspect["changes"][0]["before"])
        self.assertTrue(inspect["rollback_lease_matches"])
        undo = patches.rollback(self.repo, event["event_id"], "TEST ONLY: history rollback")
        result = patches.history(self.repo, limit=1)
        self.assertEqual(result["total_events"], 2)
        self.assertEqual(len(result["events"]), 1)
        self.assertEqual(result["events"][0]["event_id"], undo["event_id"])
        self.assertEqual(result["events"][0]["status"], "committed")
        self.assertEqual(result["events"][0]["approval_reference"], "TEST ONLY: history rollback")
        self.assertNotIn("changes", result["events"][0])
        self.assertFalse(patches.inspect_event(self.repo, event["event_id"])["rollback_lease_matches"])
        self.assertEqual(self.source.read_bytes(), SVG)
        for limit in (0, 201, True, 1.5):
            with self.subTest(limit=limit), self.assertRaises(patches.PatchError):
                patches.history(self.repo, limit)

    def test_stale_source_never_overwrites_later_edit(self):
        draft = self.approved()
        later = SVG.replace(b"Fixture only", b"Later user edit")
        self.source.write_bytes(later)
        with self.assertRaises(patches.PatchError):
            patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), later)

    def test_rollback_requires_exact_current_hash(self):
        _, event = self.applied()
        later = self.source.read_bytes() + b"\n"
        self.source.write_bytes(later)
        with self.assertRaisesRegex(patches.PatchError, "rollback_lease"):
            patches.rollback(self.repo, event["event_id"], "TEST ONLY: stale rollback")
        self.assertEqual(self.source.read_bytes(), later)

    def test_candidate_tampering_invalidates_apply(self):
        draft = self.approved()
        path = Path(draft["paths"]["candidate"])
        path.write_bytes(path.read_bytes().replace(b"#bcb9ae", b"#123456"))
        with self.assertRaises(patches.PatchError):
            patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_editing_draft_invalidates_approval(self):
        draft = self.approved()
        path = Path(draft["paths"]["draft"])
        value = json.loads(path.read_bytes()); value["request"]["reason"] = "Changed after approval"
        path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(patches.PatchError, "approval_invalidated"):
            patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_dependency_report_cannot_be_forged_before_approval(self):
        draft = self.draft({"op": "replace_definition", "object_id": "svg:shade",
                            "xml": '<linearGradient id="shade"><stop offset="0" stop-color="#000"/></linearGradient>'})
        path = Path(draft["paths"]["draft"])
        data = json.loads(path.read_bytes())
        data["impact"]["dependent_ids"] = []
        data["patch_digest"] = patches._patch_digest(data)
        path.write_bytes(patches._json(data))
        report = patches.validate_draft(self.repo, draft["draft_id"])
        self.assertTrue(any(error["code"] == "impact_modified" for error in report["errors"]))
        with self.assertRaises(patches.PatchError):
            patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: reject incorrect dependency report")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_edited_review_files_invalidate_approval_and_apply(self):
        for field in ("diff", "before_preview", "after_preview"):
            with self.subTest(field=field):
                draft = self.approved()
                path = Path(draft["paths"][field])
                path.write_bytes(path.read_bytes() + b"\n")
                with self.assertRaisesRegex(patches.PatchError, "validation_failed"):
                    patches.apply_draft(self.repo, draft["draft_id"])
                self.assertEqual(self.source.read_bytes(), SVG)

    def test_policy_change_requires_a_new_review(self):
        draft = self.approved()
        self.registry.write_text(self.registry.read_text() + "\n")
        with self.assertRaises(patches.PatchError):
            patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_add_and_remove_objects_then_exact_rollback(self):
        _, event = self.applied({"op": "add_object", "object_id": "c", "xml": NEW}, {"op": "remove_object", "object_id": "b"})
        current = patches._Document(self.source.read_bytes())
        self.assertIn("c", current.objects); self.assertNotIn("b", current.objects)
        patches.rollback(self.repo, event["event_id"], "TEST ONLY: inverse add and remove")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_insert_before_native_or_svg_sibling_preserves_bytes_and_roundtrips(self):
        original = patches._Document(SVG)
        for anchor in ("b", "svg:supplemental"):
            with self.subTest(anchor=anchor):
                offset = original.resolve(anchor).start
                expected = SVG[:offset] + NEW.encode("utf-8") + SVG[offset:]
                draft = self.draft({"op": "add_object", "object_id": "c", "xml": NEW, "before": anchor})
                self.assertEqual(Path(draft["paths"]["candidate"]).read_bytes(), expected)
                self.assertTrue(patches.validate_draft(self.repo, draft["draft_id"])["ok"])
                inspected = patches.inspect_draft(self.repo, draft["draft_id"])
                self.assertEqual(inspected["changes"][0]["before"], "")
                self.assertEqual(inspected["changes"][0]["insertion_before"], anchor)
                with self.assertRaisesRegex(patches.PatchError, "approval_required"):
                    patches.apply_draft(self.repo, draft["draft_id"])
                patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: explicit insertion approval")
                event = patches.apply_draft(self.repo, draft["draft_id"])
                self.assertEqual(self.source.read_bytes(), expected)
                applied = patches._Document(self.source.read_bytes())
                children = applied.resolve("svg:map-drawing").children
                position = next(i for i, child in enumerate(children) if child.attributes.get("data-object-id") == "c")
                self.assertIs(children[position + 1], applied.resolve(anchor))
                patches.rollback(self.repo, event["event_id"], "TEST ONLY: exact insertion rollback")
                self.assertEqual(self.source.read_bytes(), SVG)

    def test_add_without_before_still_appends_at_parent_closing_tag(self):
        offset = patches._Document(SVG).resolve("svg:map-drawing").close_start
        draft = self.draft({"op": "add_object", "object_id": "c", "xml": NEW})
        self.assertEqual(Path(draft["paths"]["candidate"]).read_bytes(), SVG[:offset] + NEW.encode("utf-8") + SVG[offset:])
        self.assertNotIn("insertion_before", patches.inspect_draft(self.repo, draft["draft_id"])["changes"][0])

    def test_insert_before_rejects_missing_invalid_self_and_non_sibling_anchors(self):
        invalid = ["missing-object", "svg:missing-element", "svg:shade", "svg:shape-a",
                   "c", "", None, ["b"]]
        for anchor in invalid:
            with self.subTest(anchor=anchor), self.assertRaises(patches.PatchError):
                self.draft({"op": "add_object", "object_id": "c", "xml": NEW, "before": anchor})
        with self.assertRaisesRegex(patches.PatchError, "add_anchor"):
            self.draft({"op": "add_object", "object_id": "c", "xml": NEW,
                        "target": "svg:supplemental", "before": "b"})
        self.assertEqual(self.source.read_bytes(), SVG)
        self.assertFalse((self.repo / patches.LEDGER).exists())

    def test_insert_before_infers_anonymous_presentation_parent_and_roundtrips(self):
        opening = b'<g id="map-drawing" clip-path="url(#district)">'
        original = SVG.replace(opening, opening + b'<g transform="translate(7 9)" fill-opacity="0.85">')
        original = original.replace(b'  </g>\n</svg>', b'  </g></g>\n</svg>')
        self.source.write_bytes(original)
        document = patches._Document(original)
        anchor = document.resolve("b")
        self.assertNotIn("id", anchor.parent.attributes)
        expected = original[:anchor.start] + NEW.encode("utf-8") + original[anchor.start:]
        operation = {"op": "add_object", "object_id": "c", "xml": NEW, "before": "b"}
        draft = patches.create_draft(self.repo, request(operation))
        self.assertTrue(draft["validation"]["ok"], draft["validation"])
        self.assertEqual(Path(draft["paths"]["candidate"]).read_bytes(), expected)
        candidate = patches._Document(expected)
        self.assertIs(candidate.resolve("c").parent, candidate.resolve("b").parent)
        self.assertEqual(candidate.resolve("c").parent.attributes["transform"], "translate(7 9)")
        preview = patches._Document(Path(draft["paths"]["after_preview"]).read_bytes())
        self.assertEqual(preview.resolve("c").parent.attributes["fill-opacity"], "0.85")
        with self.assertRaisesRegex(patches.PatchError, "add_anchor"):
            patches.create_draft(self.repo, request({**operation, "target": "svg:map-drawing"}))
        self.assertEqual(self.source.read_bytes(), original)
        patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: inherited layer insertion")
        event = patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), expected)
        patches.rollback(self.repo, event["event_id"], "TEST ONLY: inherited layer exact rollback")
        self.assertEqual(self.source.read_bytes(), original)

    def test_inferred_anonymous_parent_inside_a_native_object_is_rejected(self):
        document = patches._Document(SVG)
        child = document.resolve("svg:shape-a")
        original = SVG[:child.start] + b'<g>' + document.fragment(child) + b'</g>' + SVG[child.end:]
        self.source.write_bytes(original)
        with self.assertRaisesRegex(patches.PatchError, "add_parent"):
            patches.create_draft(self.repo, request({"op": "add_object", "object_id": "c", "xml": NEW,
                                                     "before": "svg:shape-a"}))
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse((self.repo / patches.LEDGER).exists())

    def test_drawing_builder_outputs_are_accepted_as_review_only_candidates(self):
        from map_engine.drawing import make_request
        self.registry.write_text(json.dumps({"source": {"path": "planas/map.svg"}, "objects": {},
            "materials": [{"id": "parking-pavers", "definition_ids": ["pavers"]}], "constraints": []}))
        base = {"name": "Fixture proposal", "kind": "walk", "source": "TEST ONLY coordinates"}
        specs = [
            {**base, "type": "polygon", "id": "draw-poly", "points": [[0, 0], [4, 0], [4, 2], [0, 2]], "material_id": "parking-pavers"},
            {**base, "type": "polyline", "id": "draw-line", "kind": "kerb", "points": [[0, 0], [4, 0], [4, 2]]},
            {**base, "type": "rectangle", "id": "draw-rect", "center": [10, 20], "width": 4, "depth": 2, "angle": 30, "material_id": "parking-pavers"},
            {**base, "type": "parking-row", "id": "draw-parking", "kind": "parking", "center": [0, 0], "count": 3,
             "footprint": [[-3.75, -2.5], [3.75, -2.5], [3.75, 2.5], [-3.75, 2.5]]},
        ]
        for spec in specs:
            with self.subTest(shape=spec["type"]):
                draft = patches.create_draft(self.repo, make_request(self.repo, spec))
                self.assertTrue(draft["validation"]["ok"], draft["validation"])
                candidate = patches._Document(Path(draft["paths"]["candidate"]).read_bytes())
                self.assertEqual(candidate.objects[spec["id"]].attributes["data-source-status"], "proposal")
                if spec["type"] == "parking-row":
                    self.assertEqual(candidate.objects[spec["id"]].attributes["data-proposal-count"], "3")
                    self.assertEqual(len(candidate.objects[spec["id"]].children), 6)
                self.assertEqual(self.source.read_bytes(), SVG)
        self.assertFalse((self.repo / patches.LEDGER).exists())

    def test_new_objects_require_metadata(self):
        with self.assertRaisesRegex(patches.PatchError, "object_metadata"):
            self.draft({"op": "add_object", "object_id": "c", "xml": '<g data-object-id="c"><rect width="1" height="1"/></g>'})

    def test_new_objects_require_nonblank_source_and_a_supported_status(self):
        invalid = [
            NEW.replace(' data-source="TEST ONLY fixture coordinates"', ''),
            NEW.replace('data-source="TEST ONLY fixture coordinates"', 'data-source=""'),
            NEW.replace('data-source="TEST ONLY fixture coordinates"', 'data-source="   "'),
            NEW.replace('data-source-status="proposal"', 'data-source-status="approximate"'),
            NEW.replace('data-source-status="proposal"', 'data-source-status="verified"'),
        ]
        for xml in invalid:
            with self.subTest(xml=xml), self.assertRaisesRegex(patches.PatchError, "object_metadata"):
                self.draft({"op": "add_object", "object_id": "c", "xml": xml})
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_each_supported_source_status_is_accepted(self):
        for status in ("historical-source", "user-drawing", "proposal", "needs-verification"):
            with self.subTest(status=status):
                self.draft({"op": "add_object", "object_id": "c",
                            "xml": NEW.replace('data-source-status="proposal"', f'data-source-status="{status}"')})

    def test_final_validator_prevents_removing_source_or_inventing_a_status(self):
        for attributes in ({"data-source": None}, {"data-source": "  "}, {"data-source-status": "verified"}):
            with self.subTest(attributes=attributes):
                draft = patches.create_draft(self.repo, request({"op": "set_attributes", "object_id": "a", "attributes": attributes}))
                self.assertFalse(draft["validation"]["ok"])
                self.assertTrue(any(error["code"] == "object_metadata" for error in draft["validation"]["errors"]))
                with self.assertRaisesRegex(patches.PatchError, "validation_failed"):
                    patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: reject invalid provenance")
                self.assertEqual(self.source.read_bytes(), SVG)

    def test_registry_provenance_is_a_fallback_but_cannot_hide_invalid_svg_overrides(self):
        from map_engine.validation import validate_map
        root = ET.fromstring(SVG)
        node = next(element for element in root.iter() if element.get("data-object-id") == "a")
        for attribute in ("data-name", "data-kind", "data-source-status", "data-source"):
            node.attrib.pop(attribute)
        self.registry.write_text(json.dumps({"objects": {"a": {"name": "Registered A", "kind": "walk",
            "status": "historical-source", "source": {"type": "test-fixture", "path": "original.svg"}}},
            "materials": [], "constraints": []}))
        self.source.write_bytes(ET.tostring(root))
        self.assertTrue(validate_map(self.repo)["ok"])
        for attribute, value in (("data-source-status", "verified"), ("data-source", "  ")):
            with self.subTest(attribute=attribute):
                node.set(attribute, value)
                self.source.write_bytes(ET.tostring(root))
                report = validate_map(self.repo)
                self.assertFalse(report["ok"])
                self.assertFalse(report["checks"]["semantic_coverage"])
                self.assertTrue(any(error["code"] == "object_metadata" for error in report["errors"]))
                node.attrib.pop(attribute)

    def test_definition_change_reports_transitive_consumers(self):
        draft = self.draft({"op": "replace_definition", "object_id": "svg:shade", "xml": '<linearGradient id="shade"><stop offset="0" stop-color="#000"/></linearGradient>'})
        self.assertIn("a", draft["impact"]["dependent_ids"])
        self.assertIn("svg:pavers", draft["impact"]["dependent_ids"])
        self.assertNotIn("b", draft["impact"]["dependent_ids"])

    def test_global_stylesheet_is_rejected_to_keep_geometry_and_rendering_consistent(self):
        with self.assertRaisesRegex(patches.PatchError, "active_svg"):
            self.draft({"op": "replace_definition", "object_id": "svg:fixture-style", "create": True,
                        "xml": '<style id="fixture-style">path { transform: translateX(100px); }</style>'})
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_reference_impact_includes_objects_clipped_by_an_ancestor(self):
        draft = self.draft({"op": "replace_definition", "object_id": "svg:district",
                            "xml": '<clipPath id="district"><rect width="90" height="90"/></clipPath>'})
        self.assertIn("a", draft["impact"]["dependent_ids"])
        self.assertIn("b", draft["impact"]["dependent_ids"])
        self.assertIn("svg:supplemental", draft["impact"]["dependent_ids"])

    def test_reference_impact_tracks_reused_geometry_even_when_its_bounds_are_unsupported(self):
        original = SVG.replace(b'<rect x=\'20\' y=\'20\' width=\'10\' height=\'10\' fill=\'#819a78\' />',
                               b'<use href="#shape-a" x="20" y="20"/>')
        self.source.write_bytes(original)
        draft = patches.create_draft(self.repo, request(SET))
        self.assertFalse(draft["validation"]["ok"])
        self.assertTrue(any(error["code"] == "geometry_parsing" for error in draft["validation"]["errors"]))
        self.assertIn("b", draft["impact"]["dependent_ids"])
        self.assertEqual(self.source.read_bytes(), original)

    def test_preview_has_one_final_object_and_preserves_ancestor_context(self):
        draft = self.draft(SET, {**SET, "attributes": {"stroke": "#aaa"}})
        before = patches._Document(Path(draft["paths"]["before_preview"]).read_bytes())
        after = patches._Document(Path(draft["paths"]["after_preview"]).read_bytes())
        self.assertEqual(len(before.objects), 1)
        self.assertEqual(len(after.objects), 1)
        self.assertEqual(after.ids["map-drawing"].attributes["clip-path"], "url(#district)")
        self.assertEqual(after.ids["shape-a"].attributes["stroke"], "#aaa")
        self.assertNotIn("stroke", before.ids["shape-a"].attributes)

    def test_dangling_reference_is_an_unapprovable_draft(self):
        draft = patches.create_draft(self.repo, request({"op": "replace_definition", "object_id": "svg:shade", "remove": True}))
        self.assertFalse(draft["validation"]["ok"])
        self.assertTrue(any(error["code"] == "missing_reference" for error in draft["validation"]["errors"]))
        with self.assertRaisesRegex(patches.PatchError, "validation_failed"):
            patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: must reject")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_duplicate_svg_id_is_rejected(self):
        duplicate = NEW.replace('<path d=', '<path id="shape-a" d=')
        with self.assertRaisesRegex(patches.PatchError, "duplicate_id"):
            self.draft({"op": "add_object", "object_id": "c", "xml": duplicate})

    def test_container_and_out_of_scope_target_are_rejected(self):
        for operation in ({"op": "remove_object", "object_id": "svg:map-drawing"},
                          {"op": "set_attributes", "object_id": "svg:map-drawing", "attributes": {"transform": "translate(1 1)"}},
                          {"op": "set_attributes", "object_id": "svg:shape-a", "attributes": {"fill": "#fff"}},
                          {**SET, "target": "svg:supplemental"}):
            with self.subTest(operation=operation), self.assertRaises(patches.PatchError):
                self.draft(operation)

    def test_remove_cannot_silently_ignore_a_child_selector(self):
        with self.assertRaisesRegex(patches.PatchError, "operation_field"):
            self.draft({"op": "remove_object", "object_id": "a", "target": [0]})
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_attribute_identity_cannot_be_renamed(self):
        for attributes in ({"data-object-id": "other"}, {"id": "new"}, {"xmlns": "http://example.test/"}, {"onload": "alert(1)"}):
            with self.subTest(attributes=attributes), self.assertRaises(patches.PatchError):
                self.draft({"op": "set_attributes", "object_id": "a", "attributes": attributes})

    def test_remove_attribute_and_replace_object(self):
        changed = '<g data-object-id="a" data-name="A" data-kind="walk" data-source-status="proposal" data-source="TEST ONLY fixture coordinates"><rect x="1" y="1" width="2" height="2"/></g>'
        draft, event = self.applied({"op": "set_attributes", "object_id": "a", "target": [0], "attributes": {"fill": None}}, {"op": "replace_object", "object_id": "a", "xml": changed})
        patches.rollback(self.repo, event["event_id"], "TEST ONLY: replace inverse")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_active_svg_external_resources_entities_and_nonfinite_geometry(self):
        fragments = [
            '<g data-object-id="a"><script>alert(1)</script></g>',
            '<g data-object-id="a"><foreignObject/></g>',
            '<g data-object-id="a" onload="alert(1)"><rect width="1" height="1"/></g>',
            '<g data-object-id="a"><image href="https://example.test/pixel" width="1" height="1"/></g>',
            '<g data-object-id="a" xml:base="https://example.test/"><path d="M0 0L1 1" fill="url(#pavers)"/></g>',
            '<!DOCTYPE g [<!ENTITY x SYSTEM "file:///etc/passwd">]><g data-object-id="a">&x;</g>',
            '<g data-object-id="a"><path d="M1e999 0L1 1"/></g>',
            '<g data-object-id="a"><rect width="NaN" height="1"/></g>',
            '<g data-object-id="a"><style>@import "https://example.test/a.css";</style></g>',
            '<g data-object-id="a"><style>path { fill: u\\72l(https://example.test/x); }</style></g>',
            '<g data-object-id="a"><set attributeName="onload" to="alert(1)"/></g>',
        ]
        for fragment in fragments:
            with self.subTest(fragment=fragment), self.assertRaises(patches.PatchError):
                self.draft({"op": "replace_object", "object_id": "a", "xml": fragment})
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_required_constraints_fail_closed(self):
        for constraint in ({"id": "locked-a", "type": "locked", "object_ids": ["a"], "enforcement": "required"},
                           {"id": "unknown", "type": "unimplemented-spatial-rule", "object_ids": ["a"], "enforcement": "required"}):
            with self.subTest(constraint=constraint):
                self.registry.write_text(json.dumps({"objects": {}, "materials": [], "constraints": [constraint]}))
                draft = patches.create_draft(self.repo, request(SET))
                self.assertFalse(draft["validation"]["ok"])
                with self.assertRaises(patches.PatchError):
                    patches.approve_draft(self.repo, draft["draft_id"], "TEST ONLY: reject constraint")

    def test_locked_objects_cannot_be_changed_via_shared_definitions(self):
        self.registry.write_text(json.dumps({"objects": {}, "materials": [], "constraints": [
            {"id": "locked-a", "type": "locked", "object_ids": ["a"], "enforcement": "required"}]}))
        draft = patches.create_draft(self.repo, request({"op": "replace_definition", "object_id": "svg:shade",
            "xml": '<linearGradient id="shade"><stop offset="0" stop-color="#000"/></linearGradient>'}))
        self.assertFalse(draft["validation"]["ok"])
        self.assertTrue(any(error["code"] == "constraint" for error in draft["validation"]["errors"]))
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_protected_child_id_cannot_be_removed_by_replacing_its_parent(self):
        self.registry.write_text(json.dumps({"objects": {}, "materials": [], "constraints": [
            {"id": "protected-shape", "type": "protected", "object_ids": ["svg:shape-a"], "enforcement": "required"}]}))
        draft = patches.create_draft(self.repo, request({"op": "replace_object", "object_id": "a",
            "xml": '<g data-object-id="a" data-name="A" data-kind="walk" data-source-status="proposal" data-source="TEST ONLY fixture coordinates"><rect width="1" height="1"/></g>'}))
        self.assertFalse(draft["validation"]["ok"])
        self.assertTrue(any(error["code"] == "constraint" for error in draft["validation"]["errors"]))
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_corrupted_ledger_refuses_writes(self):
        draft, event = self.applied()
        current = self.source.read_bytes()
        ledger = self.repo / patches.LEDGER
        ledger.write_bytes(ledger.read_bytes().replace(b"Fixture surface correction", b"Unaudited correction"))
        with self.assertRaisesRegex(patches.PatchError, "ledger_integrity"):
            patches.rollback(self.repo, event["event_id"], "TEST ONLY: corrupt ledger")
        self.assertEqual(self.source.read_bytes(), current)

    def test_write_ahead_fragments_survive_audit_finalize_failure(self):
        draft = self.approved()
        append = patches._append_ledger

        def fail_final(repo, record):
            if record["record_type"] == "change_committed":
                raise OSError("simulated full audit device")
            return append(repo, record)

        with mock.patch.object(patches, "_append_ledger", side_effect=fail_final):
            with self.assertRaisesRegex(patches.PatchError, "audit_finalize") as caught:
                patches.apply_draft(self.repo, draft["draft_id"])
        self.assertNotEqual(self.source.read_bytes(), SVG)
        event_id = caught.exception.details["event_id"]
        clone = Path(self.temporary.name) / "crash-recovery-clone"
        shutil.copytree(self.repo, clone, ignore=shutil.ignore_patterns(".map-work"))
        patches.rollback(clone, event_id, "TEST ONLY: recover prepared audit")
        self.assertEqual((clone / patches.SOURCE).read_bytes(), SVG)

    def test_partial_ledger_temp_write_cannot_corrupt_prepared_recovery(self):
        draft = self.approved()
        atomic = patches._atomic

        def fail_final(path, data, *args, **kwargs):
            if path.name == "ledger.jsonl" and b'"record_type":"change_committed"' in data:
                partial = path.parent / ".failed-ledger-temp"
                partial.write_bytes(data[:len(data) // 2])
                raise OSError("simulated interrupted temporary ledger write")
            return atomic(path, data, *args, **kwargs)

        with mock.patch.object(patches, "_atomic", side_effect=fail_final):
            with self.assertRaisesRegex(patches.PatchError, "audit_finalize") as caught:
                patches.apply_draft(self.repo, draft["draft_id"])
        event_id = caught.exception.details["event_id"]
        self.assertEqual(patches.inspect_event(self.repo, event_id)["status"], "prepared")
        patches.rollback(self.repo, event_id, "TEST ONLY: recover intact prepared event")
        self.assertEqual(self.source.read_bytes(), SVG)

    def test_source_lease_is_rechecked_after_preparing_the_ledger(self):
        draft = self.approved()
        append = patches._append_ledger
        concurrent = SVG + b"<!-- concurrent edit -->"

        def concurrent_edit(repo, record):
            result = append(repo, record)
            if record["record_type"] == "change_prepared":
                self.source.write_bytes(concurrent)
            return result

        with mock.patch.object(patches, "_append_ledger", side_effect=concurrent_edit):
            with self.assertRaisesRegex(patches.PatchError, "stale_base"):
                patches.apply_draft(self.repo, draft["draft_id"])
        self.assertEqual(self.source.read_bytes(), concurrent)

    def test_symlink_and_path_traversal_are_rejected(self):
        with self.assertRaises(patches.PatchError):
            patches.inspect_draft(self.repo, "../planas")
        self.source.unlink()
        outside = Path(self.temporary.name) / "outside.svg"; outside.write_bytes(SVG)
        self.source.symlink_to(outside)
        with self.assertRaisesRegex(patches.PatchError, "symlink"):
            patches.create_draft(self.repo, request(SET))
        self.assertEqual(outside.read_bytes(), SVG)


if __name__ == "__main__":
    unittest.main()
