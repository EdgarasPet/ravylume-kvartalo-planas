"""Regression tests for surveyed approaches, independent of global orientation."""

import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Polygon, box, get_parts, union_all
from shapely.affinity import rotate, translate

from map_engine.cycle_corridor import NAME, PAINT, RED, place_glyph
from map_engine.geometry import IDENTITY
from map_engine.marking_approach import approach, linked_paint, proposal, triangle_row
from map_engine.surface_quality import _shape


class MarkingTests(unittest.TestCase):
    def scene(self, angle=0):
        scene = [box(-1.5, -.06, 1.5, .06), box(2.4, -.1, 9.4, .1),
                 box(10.3, -.10, 30, .1), box(30.2, -.3, 30.8, .3),
                 box(-2, -2, 33, 2)]
        return [rotate(p, angle, origin=(0, 0)) for p in scene]

    def test_clipped_paint_inherits_pending_source_and_rejects_ambiguous_frames(self):
        src = ET.fromstring('<g><path data-paint-id="a" d="M1 1L4 2"/></g>')
        copy = ET.fromstring('<g><path data-paint-id="a" data-source-object-id="a" '
                             'clip-path="url(#mask)" d="M1 1L4 2"/></g>')
        groups = {"a":src, "b":copy}
        self.assertEqual(list(linked_paint(groups, [])), [])
        change = dict(op="set_attributes", object_id="a", target=[0], attributes={"d":"M1 1L5 2"})
        fix, = linked_paint(groups, [change])
        self.assertEqual(fix, {**change, "object_id":"b"})
        copy.set("transform","translate(3 5)")
        with self.assertRaises(ValueError):
            list(linked_paint(groups, []))

    def test_complete_run_to_original_terminal_station(self):
        for angle in (0, 44, -124):
            previous, *ahead = self.scene(angle)
            (a, b), terminal = approach(previous, *ahead, dash_count=2)
            for before, after in ((previous, a), (a, b), (b, terminal)):
                self.assertAlmostEqual(before.distance(after), 1)
                self.assertAlmostEqual(before.area, .36)
            self.assertAlmostEqual(terminal.area, .12 * 19.5)
            self.assertAlmostEqual(terminal.distance(ahead[2]), .2)

    def test_no_assumption_outside_confirmed_paint_or_road(self):
        with self.assertRaises(ValueError):
            approach(*self.scene(), dash_count=3)
        seq = self.scene()
        with self.assertRaises(ValueError):
            approach(*seq[:-1], box(-2, -2, 21, 2), dash_count=2)
        seq[1] = translate(seq[1], yoff=.35)
        with self.assertRaises(ValueError):
            approach(*seq, dash_count=2)

    def test_yield_teeth_keep_side_and_centre(self):
        crossing = LineString([(0, 0), (5, 0)])
        old = [Polygon([(x-.19, -1.16), (x, -.68), (x+.19, -1.16)])
               for x in (3, 1.03, 1.97)]
        a, b, c = triangle_row(old, crossing.reverse())
        self.assertAlmostEqual(b.centroid.distance(c.centroid), 1)
        self.assertAlmostEqual(a.centroid.distance(c.centroid), 1)
        self.assertAlmostEqual(union_all([a, b, c]).centroid.distance(union_all(old).centroid), 0)
        with self.assertRaises(ValueError):
            triangle_row(old, translate(crossing, yoff=-3))

    def test_bike_clears_dash_or_refuses_blocked_landing(self):
        axis = LineString([(0, 0), (10, 0)])
        path = box(0, -1.25, 10, 1.25)
        dash = box(4.5, -.06, 5.5, .06)
        bike = place_glyph(axis, 5.50, 1, path, dash)
        self.assertGreaterEqual(bike.distance(dash), .25)
        self.assertGreaterEqual(bike.distance(path.boundary), .1)
        with self.assertRaises(ValueError):
            place_glyph(axis, 5, 1, path, path)

    def test_current_plan_recovers_approach_and_printable_symbols(self):
        svg = (Path(__file__).resolve().parents[1] / "planas/map.svg").read_bytes()
        self.assertEqual(proposal(svg)["operations"], [])
        group = ET.fromstring(svg).find(f".//*[@data-object-id='{NAME}']")
        surface = union_all([_shape(node, IDENTITY) for node in group if node.get("fill") == RED])
        parts = [p for node in group if node.get("fill") == PAINT
                 for p in get_parts(_shape(node, IDENTITY))]
        bikes = [p for p in parts if p.interiors]
        dashes = union_all([p for p in parts if .11 < p.area < .13])
        self.assertEqual(len(bikes), 10)
        for bike in bikes:
            self.assertTrue(surface.contains(bike))
            self.assertGreaterEqual(bike.distance(surface.boundary), .096)
            self.assertGreaterEqual(bike.distance(dashes), .246)
