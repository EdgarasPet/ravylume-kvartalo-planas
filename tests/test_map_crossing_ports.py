"""Approach probes use the current surfaces, not historical paint underneath."""
import importlib.util
import unittest
from xml.etree import ElementTree as ET


def crossing(surfaces="", marks="M0 0h2 M2 1H0 M0 2h2"):
    from map_engine.crossing_ports import ports

    return ports(ET.fromstring(
        f'<svg>{surfaces}<g data-kind="marking" data-object-id="example">'
        f'<path stroke="white" stroke-width=".5" d="{marks}"/></g></svg>'
    ))


def ground(kind, shape):
    return (f'<g data-object-id="ground-{kind}" data-kind="{kind}">'
            f'<path fill="tan" d="{shape}"/></g>')


@unittest.skipUnless(importlib.util.find_spec("shapely"), "Install Shapely to run spatial QA")
class CrossingPortTests(unittest.TestCase):
    def test_project_to_visible_curb_and_inward_vector(self):
        landings = ground("walk", "M0 -1H2V-.7H0Z M0 2.8H2V4H0Z")
        a, b = crossing(landings)
        self.assertNotEqual(a.key, b.key)
        self.assertEqual((a.owner, b.owner), ("example", "example"))
        self.assertEqual((a.width, b.width), (2., 2.))
        self.assertEqual((a.point, b.point), ((1., -.7), (1., 2.8)))
        self.assertEqual((a.inward, b.inward), ((0., -1.), (0., 1.)))
        self.assertEqual((a.surface, b.surface), ("walk", "walk"))
        self.assertEqual([a, b], crossing(landings, "M2 2H0 M0 1H2 M2 0H0"))

    def test_partial_cycle_contact_and_overpaint(self):
        path = ground("walk", "M0 2.5H2V4H0Z")
        edge = ground("cycleway", "M1.5 2.5H2V4H1.5Z")
        _, b = crossing(path + edge)
        self.assertEqual(b.surface, "walk")
        self.assertAlmostEqual(b.cycle_overlap, .25)
        self.assertEqual(crossing(edge + path)[1].cycle_overlap, 0)
        cycle = ground("cycleway", "M0 2.5H2V4H0Z")
        self.assertEqual(crossing(path + cycle)[1].surface, "cycleway")

    def test_unsupported_approach_is_not_snapped(self):
        a, b = crossing(ground("walk", "M0 -3H2V-1.1H0Z M0 2.7H2V3H0Z")
                        + ground("lawn", "M0 2.5H2V2.7H0Z"))
        self.assertEqual((a.surface, a.point), ("unknown", (1., -.25)))
        self.assertEqual((b.surface, b.point), ("lawn", (1., 2.5)))

    def test_vertical_width_and_minimum_row(self):
        self.assertEqual(crossing(marks="M0 0V2 M1 0V2"), [])
        a, b = crossing(marks="M0 0V2 M1 .1V2.1 M2 0V2")
        self.assertEqual((a.inward, b.inward), ((-1., 0.), (1., 0.)))
        self.assertAlmostEqual(a.width, 1.9)
        self.assertEqual(b.surface, "unknown")

    def test_landing_needs_an_unbroken_approach(self):
        from shapely import box

        from map_engine.crossing_ports import landings

        a, b = crossing(ground("walk", "M0 2.5H2V4H0Z"))
        floor = box(0, 2.61, 2, 4)
        self.assertEqual(landings([a, b], floor), {b.key: (1., 3.1)})
        # A thin gap cuts the strip but misses the destination disc.
        self.assertEqual(landings([b], floor.difference(box(0, 2.63, 2, 2.64))), {})
        self.assertEqual(landings([b], box(0, 2.62, 2, 4)), {})

    def test_slide_for_cycle_edge_but_stay_within_paint(self):
        from shapely import box

        from map_engine.crossing_ports import landings

        _, b = crossing(ground("walk", "M0 2.5H2V4H0Z"))
        x, y = landings([b], box(1, 2.5, 2, 4))[b.key]
        self.assertTrue(1.31 <= x <= 1.69)
        self.assertAlmostEqual(y, 3.1)
        self.assertEqual(landings([b], box(1.5, 2.5, 3, 4)), {})

    def test_destination_disc_constrains_depth_and_width(self):
        from shapely import box

        from map_engine.crossing_ports import landings

        a, _ = crossing(ground("walk", "M0 -1H2V-.7H0Z"))
        self.assertAlmostEqual(landings([a], box(0, -1.49, 2, -.7))[a.key][1], -1.18)
        self.assertEqual(landings([a], box(0, -1.48, 2, -.7)), {})
        self.assertEqual(landings([a], box(.70, -2, 1.30, -.7)), {})

    def test_terminal_allowance_follows_skew_kerb_only(self):
        from shapely import Polygon, box

        from map_engine.crossing_ports import landings

        road = ground("road", "M0 -1H2V2.7L0 2.3Z")
        _, b = crossing(road + ground("walk", "M0 2.3L2 2.7V4H0Z"))
        floor = Polygon([(0, 2.38), (2, 2.78), (2, 4), (0, 4)])
        self.assertEqual(landings([b], floor), {b.key: (1., 3.1)})
        # A gap behind the measured curb may not be filled by its allowance.
        crack = Polygon([(0, 2.44), (2, 2.84), (2, 2.85), (0, 2.45)])
        self.assertEqual(landings([b], floor.difference(crack)), {})
        self.assertEqual(landings([b], floor.intersection(box(0, 2.5, 2, 2.7))), {})
