"""Only narrow, explicit links may open a cycleway to pedestrians."""

import unittest
from xml.etree import ElementTree as ET

from shapely import LineString, Point, Polygon, box

from map_engine import cycle_passages, walk_routes
from map_engine.surface_quality import Sheet


def scene(path="M4.25 1 L5.75 1 L5.75 5 L4.25 5 Z", attrs=""):
    return ET.fromstring(
        f'<svg><g {attrs}><g data-object-id="test" data-cycle-passage="{path}"/></g></svg>'
    )


def layers():
    return [
        Sheet("paving", "walk", box(0, 0, 10, 6)),
        Sheet("bike", "cycleway", box(0, 1.75, 10, 4.25)),
    ], [box(0, 1.67, 10, 4.33)]


class CyclePassageTests(unittest.TestCase):
    def test_only_the_local_link_opens_and_never_becomes_a_goal(self):
        sheets, masks = layers()
        free, walk, features = walk_routes.ground(scene(), {}, layers=(sheets, masks))
        self.assertTrue(free.covers(LineString([(5, 0.5), (5, 5.5)]).buffer(0.30)))
        self.assertFalse(free.covers(Point(4, 3)))
        self.assertFalse(dict(features)["kerb"].intersects(Point(5, 3)))
        self.assertEqual(["paving"], [k for k, _ in walk])
        self.assertTrue(masks[0].covers(Point(5, 3)))
        original, _, _ = walk_routes.ground(ET.fromstring("<svg/>"), {}, layers=(sheets, masks))
        self.assertFalse(original.covers(Point(5, 3)))

    def test_rejects_non_walkable_landings_and_cuts_through_other_surfaces(self):
        for kind in ("road", "drive", "lawn", "parking", "cycleway"):
            for bounds in [(0, 1, 10, 1.3), (0, 4.6, 10, 5)]:
                with self.subTest(kind=kind, bounds=bounds):
                    sheets, masks = layers()
                    sheets.append(Sheet("changed", kind, box(*bounds)))
                    self.assertFalse(cycle_passages.connect(scene(), sheets, masks, Polygon())[0])

    def test_an_independent_kerb_or_a_fixture_remains_a_barrier(self):
        rib = box(0, 2.95, 10, 3.05)
        for fixed, extra in [(rib, []), (Polygon(), [rib])]:
            sheets, masks = layers()
            links, left = cycle_passages.connect(scene(), sheets, masks + extra, fixed)
            self.assertFalse(links)
            self.assertEqual(masks + extra, left)

    def test_untagged_malformed_hidden_or_unbounded_exceptions_stay_closed(self):
        for root in [
            scene("M0 0 L0 4 Z"),
            scene("M0 1 L5 1 L5 5 L0 5 Z"),
            scene("M1 1 L1 5 L2 5 L2 1 Z"),
            scene("invalid"),
            scene(""),
            scene(attrs='display="none"'),
            scene(attrs='transform="translate(2 3)"'),
        ]:
            self.assertFalse(cycle_passages.connect(root, *layers(), Polygon())[0])
