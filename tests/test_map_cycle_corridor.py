"""The published cycle geometry must still be reproducible from the source survey."""

import itertools
import unittest
from math import cos, sin
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import LineString, Point, Polygon

from map_engine.cycle_corridor import (
    NAME,
    PAVING,
    RED,
    WIDTH,
    area,
    coords,
    dashes,
    fork_axis,
    glyph,
    measurements,
    mouth,
    paint_surface,
    place_glyph,
    profile,
    proposal,
    rectangle,
    ribbon,
    same_finish,
    stable_paint,
    PAINT,
)
from map_engine.zones import _linear_paths


class CycleCorridorTests(unittest.TestCase):
    def test_offsets_and_cadence(self):
        axis = LineString([(0, 0), (20, 0)])
        shape = ribbon(axis, [(0, -1.25), (0, 1.25)], [(20, -1.25), (20, 1.25)])
        self.assertEqual(measurements(axis, shape), [WIDTH, WIDTH, 64])
        marks = list(dashes(axis))
        self.assertEqual(len(marks), 5)
        self.assertTrue(all(abs(x.length - 1) < 1e-6 for x in marks))
        self.assertTrue(
            all(abs(a.distance(b) - 3) < 1e-6 for a, b in itertools.pairwise(marks))
        )
        self.assertEqual(list(dashes(LineString([(0, 0), (0, 1)]))), [])

    def test_bend_profile_and_squares(self):
        axis = LineString([(15 * cos(i / 500), 15 * sin(i / 500)) for i in range(501)])
        _, radius, widths = profile(axis)
        self.assertAlmostEqual(radius[50], 15, delta=0.03)
        self.assertAlmostEqual(widths[50], 2.75, delta=0.051)
        self.assertAlmostEqual(rectangle((1, 3), (0.6, 0.8), 0.5, 0.5).area, 0.25)

    def test_crossing_reuses_the_street_arc_and_ends_at_its_outer_face(self):
        track = Polygon([(0, 0), (2, 0), (2, 3), (0, 3)])
        for dy in (-0.12, 0.12):
            street = Polygon(
                [(0, 0), (1, dy), (2, 0), (3, 0), (3, -3), (-1, -3), (-1, 0)]
            )
            for ends in [[(0, 0), (2, 0)], [(2, 0), (0, 0)]]:
                finish, seam, old_gap = mouth(track, ends, street)
                self.assertEqual(len(seam.coords), 3)
                self.assertAlmostEqual(old_gap, 0.12)
                self.assertTrue(finish.covers(seam))
                self.assertTrue(finish.covers(Point(1, dy - 0.06)))
                self.assertFalse(finish.covers(Point(1, dy - 0.09)))
                self.assertTrue(finish.covers(Point(1, 2.9)))
            with self.assertRaises(ValueError):
                mouth(track, [(0, 0.04), (2, 0)], street)

    def test_fork_joins_in_travel_direction_and_preserves_a_reversed_gate(self):
        from shapely.affinity import rotate

        main = LineString([(0, 0), (25, 0)])
        gate = LineString([(11.25, 5), (13.75, 5)])
        for angle in (0, 63):
            axis = rotate(main, angle, origin=(0, 0))
            ends = list(rotate(gate, angle, origin=(0, 0)).coords)
            for towards_start in (True, False):
                curve = fork_axis(axis, ends, WIDTH, towards_start=towards_start)
                other = fork_axis(axis, ends[::-1], WIDTH, towards_start=towards_start)
                self.assertLess(curve.hausdorff_distance(other), 1e-8)
                self.assertLess(curve.interpolate(0).distance(LineString(ends).centroid), 1e-8)
                endpoint = curve.interpolate(curve.length)
                self.assertLess(endpoint.distance(axis), 1e-8)
                # The last five centimetres already follow the through route.
                upstream = curve.interpolate(curve.length - 0.05)
                self.assertLess(upstream.distance(axis), 0.001)
                self.assertEqual(axis.project(upstream) > axis.project(endpoint), towards_start)
        with self.assertRaises(ValueError):
            fork_axis(main, [(0, 5), (2, 5)], WIDTH, towards_start=True)

    def test_published_corridor(self):
        svg = (Path(__file__).resolve().parents[1] / "planas/map.svg").read_bytes()
        req, metrics = proposal(svg)
        self.assertEqual(len(metrics["crossing_edges"]), 3)
        for opening in metrics["crossing_edges"]:
            self.assertGreaterEqual(opening["arc_points"], 2)
            self.assertAlmostEqual(
                opening["approach_width_m"], opening["mouth_width_m"], delta=0.01
            )
            self.assertGreaterEqual(opening["mouth_width_m"], WIDTH - 0.001)
        self.assertEqual(metrics["squares"], [11, 13])
        self.assertEqual(metrics["adjacent_zebra_bars"], 10)
        self.assertLess(metrics["photo_fit_max_m"], 0.10)
        self.assertLess(metrics["photo_axis_max_m"], 0.20)
        self.assertEqual(metrics["routes"][0]["dashes"], 4)
        self.assertEqual(metrics["cycle_dashes"], 42)
        self.assertEqual(sum(r["count"] for r in metrics["road_runs"]), 34)
        for route in metrics["routes"][1:]:
            self.assertEqual(route["lawn_after_m2"], 0)
            self.assertAlmostEqual(route["after"][0], WIDTH, delta=0.001)
            self.assertAlmostEqual(route["after"][1], WIDTH, delta=0.001)
        for route in metrics["routes"]:
            self.assertGreater(route["walk"]["samples"], 45)
            self.assertGreaterEqual(route["walk"]["min_m"], 1.50)
            self.assertGreaterEqual(route["after"][0], WIDTH - 0.001)
        # Report the location, not the entire SVG, if a platform diverges.
        for op in req["operations"]:
            target = op.get("target", [])
            if op["object_id"] != NAME or not target or "d" not in op.get("attributes", {}):
                self.fail(f"Unexpected {op['op']} on {op['object_id']} {target}")
            old = ET.fromstring(svg).find(f".//*[@data-object-id='{NAME}']")[target[0]]
            before = self.outline(old.get("d"))
            after = self.outline(op["attributes"]["d"])
            delta = before.symmetric_difference(after)
            self.fail(f"{NAME} {target} differs at {delta.bounds}, "
                      f"mean shift {delta.area / before.length:.7f} m, "
                      f"max {before.boundary.hausdorff_distance(after.boundary):.7f} m, "
                      f"parts {len(getattr(before, 'geoms', [before]))} -> "
                      f"{len(getattr(after, 'geoms', [after]))}")

    def outline(self, d):
        result = Polygon()
        for points, closed in _linear_paths(d):
            ring = Polygon(points)
            self.assertTrue(closed and ring.is_valid, f"Bad contour at {ring.bounds}")
            result = result.symmetric_difference(ring)
        return result

    def test_exported_cycle_finish_respects_each_lawn(self):
        svg = ET.parse(Path(__file__).resolve().parents[1] / "planas/map.svg")
        group = svg.find(f".//*[@data-object-id='{NAME}']")
        self.assertIsNotNone(group)
        driveway = Polygon(coords(next(node for node in group if node.get("fill") == RED)))
        protected = []
        for prefix in ("cdbdbc66-", "ee215abf-"):
            lawn = next(
                node
                for node in svg.iter()
                if node.get("data-object-id", "").startswith(prefix)
            )
            protected.append(Polygon(coords(lawn[0])))
        for node in group:
            if node.get("fill") == "url(#surveyed-turf-819a78)":
                continue
            shape = Polygon()
            for points, closed in _linear_paths(node.get("d")):
                self.assertTrue(closed)
                self.assertTrue(Polygon(points).is_valid)
                shape = shape.symmetric_difference(Polygon(points).buffer(0))
            if node.get("fill") in {PAVING, "#bcb9ae"}:
                # The flat trim must stop at the edge, never stripe the crossing.
                self.assertLess(shape.intersection(driveway).area, 0.00001)
            for lawn in protected:
                # The SVG simplifies curves to 2 mm. Paint has a tighter bound.
                limit = 1e-8 if node.get("fill") == RED else 0.0005
                self.assertLess(shape.intersection(lawn).area, limit)

    def test_bike_stencil_is_independent_of_geos_ring_starts(self):
        from shapely import MultiPolygon, get_parts
        from shapely.affinity import translate

        axis = LineString([(0, 0), (10, 4)])
        bike = glyph(axis, 3, 1)
        old = ET.fromstring(area(bike, PAINT))

        def shift(ring):
            pts = list(ring.coords)[:-1][::-1]
            return pts[3:] + pts[:3]

        rotated = MultiPolygon([
            Polygon(shift(p.exterior), [shift(r) for r in reversed(p.interiors)])
            for p in reversed(get_parts(bike))
        ])
        for previous in (None, old):
            first = area(stable_paint(bike, previous), PAINT, simplify=False)
            self.assertEqual(first, area(stable_paint(rotated, previous), PAINT, simplify=False))
        moved = ET.fromstring(area(stable_paint(translate(bike, xoff=.01), old), PAINT, simplify=False))
        self.assertFalse(same_finish(old.attrib, moved.attrib))

    def test_subgrid_join_is_not_a_kerb_but_an_actual_opening_is(self):
        axis = LineString([(0, 0), (12, 0)])
        def surface(gap):
            return paint_surface(Polygon([
                (0, -1.25), (12, -1.25), (12, 1.25),
                (6 + gap, 1.25), (6 + gap, 0), (6, 0), (6, 1.25), (0, 1.25),
            ]))

        expected = glyph(axis, 6, 1)
        self.assertTrue(place_glyph(axis, 6, 1, surface(1e-10), Polygon()).equals(expected))
        actual = surface(.05)
        displaced = place_glyph(axis, 6, 1, actual, Polygon())
        self.assertFalse(displaced.equals(expected))
        self.assertGreaterEqual(displaced.distance(actual.boundary), .10)

    def test_paint_reuses_only_surviving_vertices_and_preserves_new_bends(self):
        old = ET.fromstring(area(Polygon([(0, 0), (1, 0), (2, 0), (2, 1), (0, 1)]),
                                 PAINT, simplify=False))
        aligned = Polygon([(2, 1), (2, 0), (1.5, 0), (1, 0), (0, 0), (0, 1)])
        result = stable_paint(aligned, old)
        self.assertIn((1, 0), list(result.geoms[0].exterior.coords))
        self.assertNotIn((1.5, 0), list(result.geoms[0].exterior.coords))
        new = Polygon([(0, 0), (1, .01), (1.5, -.01), (2, 0), (2, 1), (0, 1)],
                      [[(.2, .2), (.4, .2), (.4, .4), (.2, .4)]])
        self.assertTrue(stable_paint(new, old).equals(new))

    def test_rounding_an_acute_tip_does_not_export_a_retraced_edge(self):
        source = Polygon([(0, 0), (3, 0), (3, 2), (1.000001, 2), (1, 4), (1, 2), (0, 2)])
        self.assertTrue(source.is_valid)
        finish = ET.fromstring(area(source, RED))
        shape = Polygon(coords(finish))
        self.assertTrue(shape.is_valid)
        self.assertEqual(shape.bounds, (0.0, 0.0, 3.0, 2.0))
        previous = dict(finish.attrib, d="M0 0 L3 0 L3 2 L1 2 L1 4 L1 2 L0 2 Z")
        self.assertFalse(same_finish(previous, finish.attrib))

    def test_finish_precision_does_not_hide_a_short_spike_or_lost_hole(self):
        def path(edge):
            return {"d": "M0 0 L100 0 L100 1 " + edge + " L0 1 Z", "fill": "red"}

        base = path("L50 1")
        self.assertTrue(same_finish(base, path("L50.1 1 L50 1.001 L49.9 1")))
        self.assertFalse(same_finish(base, path("L50.1 1 L50 1.01 L49.9 1")))
        self.assertFalse(same_finish(base, dict(base, fill="green")))
        self.assertFalse(
            same_finish(base, dict(base, d=base["d"] + " M1 .5 L1.1 .5 L1.1 .6 Z"))
        )
