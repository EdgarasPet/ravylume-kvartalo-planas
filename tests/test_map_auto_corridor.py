"""Regression probes for generated and repaired metric cycle corridors."""

import itertools
import math
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Point

from map_engine.auto_corridor import _axis, make_request, propose
from map_engine.drawing import DrawingError
from map_engine.geometry import IDENTITY
from map_engine.patches import _build
from map_engine.quality import audit
from map_engine.surface_quality import _shape
from map_engine.zones import _linear_paths

ROOT = Path(__file__).resolve().parents[1]
SPEC = {
    "type": "cycle-corridor",
    "id": "sample-corridor",
    "name": "Takas & trinkelės",
    "source": "Test fixture",
    "points": [[0, 0], [20, 0], [20, 20], [40, 20]],
}
EMPTY = b'<svg xmlns="http://www.w3.org/2000/svg"><g id="map-drawing"></g></svg>'


class CorridorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.request = make_request(ROOT, SPEC)
        cls.svg = _build(EMPTY, cls.request)[0]

    def test_radius_shared_edges_paint_and_open_ends(self):
        group = ET.fromstring(self.svg)[0][0]
        self.assertEqual(group[0].get("fill"), "url(#site-finish-pavement-_23df846c)")
        self.assertEqual(group[1].get("fill"), "url(#walkway-bond)")
        track, walk = [_shape(p, IDENTITY) for p in group[:2]]
        self.assertTrue(track.touches(walk))
        axis = _axis(SPEC["points"], 6, 1, 1.25, 2)
        for i in [2, 4, 6]:
            self.assertEqual(group[i].get("d"), group[i + 1].get("d"))
            self.assertEqual(group[i].get("stroke-linecap"), "butt")
            kerb = LineString(_linear_paths(group[i].get("d"))[0][0])
            self.assertFalse(kerb.is_closed)
            if i == 4:
                self.assertTrue(kerb.equals(track.boundary.intersection(walk.boundary)))
        # Concentric quarter-circle around (14,6) with constant true widths.
        center = Point(14, 6)
        for deg in range(0, 91, 5):
            phi = math.radians(deg)
            ray = LineString([center, (14 + 9 * math.sin(phi), 6 - 9 * math.cos(phi))])
            self.assertAlmostEqual(ray.intersection(track).length, 2.50, delta=0.003)
            self.assertAlmostEqual(ray.intersection(walk).length, 2, delta=0.003)
            self.assertAlmostEqual(
                center.distance(ray.intersection(axis)), 6, delta=0.003
            )
        stations = []
        for node in group[8:]:
            mark = _shape(node, IDENTITY)
            self.assertTrue(track.covers(mark))
            self.assertAlmostEqual(mark.area, 0.08, delta=0.00005)
            stations.append(axis.project(mark.centroid))
        self.assertGreater(len(stations), 10)
        for a, b in itertools.pairwise(stations):
            self.assertAlmostEqual(b - a, 4, delta=0.002)
        self.assertEqual(audit(self.svg)["issues"], [])

    def test_left_and_right_visual_sides_and_diagonal_caps(self):
        for side, sign in [("left", -1), ("right", 1)]:
            req = make_request(
                ROOT,
                dict(
                    SPEC,
                    points=[[0, 0], [4, 1], [20, 5]],
                    walk_side=side,
                    cycle_width=3,
                    walk_width=2.2,
                ),
            )
            group = ET.fromstring(req["operations"][0]["xml"])
            track, walk = [_shape(p, IDENTITY) for p in group[:2]]
            length = math.hypot(20, 5)
            self.assertAlmostEqual(track.area / length, 3, delta=0.00002)
            self.assertAlmostEqual(walk.area / length, 2.2, delta=0.00002)
            self.assertGreater((walk.centroid.y - 2.5) * sign, 0)

    def test_extension_lives_outside_the_clipped_original(self):
        source = (ROOT / "planas/map.svg").read_bytes()
        request = make_request(ROOT, dict(SPEC, placement="extension"))
        tree = ET.fromstring(_build(source, request)[0])
        before = next(
            i for i, node in enumerate(tree) if node.get("id") == "map-drawing"
        )
        self.assertEqual(tree[before - 1].get("data-object-id"), SPEC["id"])
        self.assertIsNone(tree[before - 1].get("clip-path"))
        self.assertNotIn("before", self.request["operations"][0])

    def test_reject_unsafe_driving_geometry(self):
        for fields in [
            {"points": [[0, 0], [2, 2], [0, 2], [2, 0]]},
            {"points": [[0, 0], [0, 0]]},
            {"points": [[0, 0], [1, 1]]},
            {"points": [[0, 0], [12, 0], [12, 9], [24, 9]]},
            {"points": [[0, 0], [20, 0], [20, 20], [0, 20], [0, 1.25]]},
            {"points": [[0, 0], [20, 0], [0, 0]]},
            {"walk_side": "near"},
            {"placement": "underlay"},
            {"radius": 0},
            {"radius": 3},
            {"radius": 30},
            {"cycle_width": True},
            {"walk_width": 0},
            {"radius": math.nan},
            {"units": "mm"},
            {"status": "user-drawing"},
            {"other": 10},
        ]:
            with self.subTest(fields=fields), self.assertRaises(DrawingError):
                make_request(ROOT, dict(SPEC, **fields))

    def test_detection_and_idempotent_rebuild_in_real_workflow(self):
        source = (ROOT / "planas/map.svg").read_bytes()
        baseline = propose(source)
        candidate, _ = _build(source, self.request)
        self.assertEqual(
            propose(candidate), {**baseline, "checked": baseline["checked"] + 1}
        )
        tree = ET.fromstring(self.svg)
        group = tree[0][0]
        del group[9]
        for index in (0, 1, 2, 7, 8):
            node = group[index]
            head, rest = node.get("d")[1:].split(" ", 1)
            node.set("d", "M" + str(float(head) + 0.04) + " " + rest)
        data = ET.tostring(tree)
        locked = propose(data, protected=[SPEC["id"]])
        self.assertFalse(locked["operations"])
        self.assertEqual(locked["review"][0]["id"], SPEC["id"])
        result = propose(data)
        self.assertEqual(len(result["operations"]), 1)
        repaired, _ = _build(data, dict(self.request, operations=result["operations"]))
        self.assertEqual(repaired, self.svg)
        self.assertEqual(
            propose(repaired), {"checked": 1, "operations": [], "review": []}
        )

    def test_do_not_bridge_access_or_relocate_derived_path(self):
        for path in ["M0 -1.25 L7 -1.25 M10 -1.25 L20 -1.25", "M0 0 L1 0", ""]:
            tree = ET.fromstring(self.svg)
            for i in [2, 3]:
                tree[0][0][i].set("d", path)
            result = propose(ET.tostring(tree))
            self.assertFalse(result["operations"])
            self.assertEqual(len(result["review"]), 1)
        tree = ET.fromstring(self.svg)
        del tree[0][0][9]
        self.assertFalse(propose(ET.tostring(tree), ["svg:map-drawing"])["operations"])

    def test_never_replace_modified_or_unowned_art(self):
        for change in (
            lambda g: g.set("transform", "translate(1 2)"),
            lambda g: g.set("data-source-status", "user-drawing"),
            lambda g: g.set("data-corridor", "{}"),
            lambda g: g.set("data-corridor-signature", "mismatch"),
            lambda g: g.remove(g[4]),
            lambda g: ET.SubElement(g, "path", {"d": "M0 0L1 1"}),
            lambda g: g[8].set("fill", "#bb22cc"),
            lambda g: g.append(ET.Comment("manual detail")),
        ):
            tree = ET.fromstring(self.svg)
            group = tree[0][0]
            del group[-1]
            change(group)
            result = propose(ET.tostring(tree))
            self.assertFalse(result["operations"])
            self.assertEqual(len(result["review"]), 1)
        self.assertEqual(propose(EMPTY)["checked"], 0)
