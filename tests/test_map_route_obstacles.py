import unittest
from xml.etree import ElementTree as ET

from shapely import Point

from map_engine.route_obstacles import obstacles


def extract(markup, registry=None):
    root = ET.fromstring(f"<svg>{markup}</svg>")
    return {(key, role): shape for key, role, shape in obstacles(root, registry)}


class RouteObstacleTests(unittest.TestCase):
    def test_closed_bodies_and_explicit_recess_only(self):
        got = extract("""
            <g data-object-id="auto-building-a">
              <path d="M0 0H5V4H0Z" fill="none"/>
              <rect x="7" width="1" height="1"/>
            </g>
            <g data-object-id="porch"><g data-hidden-part="recess">
              <path d="M1 .015H4V1H1Z"/>
            </g></g>
            <g data-object-id="house"><path d="M8 0H10V2H8Z"/></g>
            <g data-object-id="edge"><path d="M8 0H11"/></g>
            <g data-object-id="cover"><rect width="9" height="9"/></g>
            <g data-object-id="rim"><rect width="9" height="9"/></g>
            <g data-object-id="auto-building-decoration" data-physical-role="roof-edge">
              <rect width="9" height="9"/>
            </g>
        """, {"house": {"kind": "building"}, "edge": {"kind": "building"},
              "cover": {"kind": "building", "source": {"role": "entryCanopy"}},
              "rim": {"kind": "building", "source": {"role": "roofMargin"}}})
        self.assertEqual(set(got), {("auto-building-a", "building"), ("house", "building")})
        body = got["auto-building-a", "building"]
        self.assertFalse(body.contains(Point(2, .01)))
        self.assertTrue(body.contains(Point(2, 1.5)))
        self.assertFalse(body.contains(Point(7.5, .5)))

    def test_return_ramp_is_the_fitted_deck_and_not_the_apron_or_arrows(self):
        got = extract("""
            <g transform="translate(7 5) rotate(90)">
              <g data-object-id="footway"><rect data-maxima-deck="" width="15" height="10"/></g>
              <g data-object-id="slope"><rect data-maxima-deck="" width="8" height="3"/></g>
              <g data-object-id="flat"><rect data-maxima-deck="" y="4" width="5" height="4"/></g>
              <g data-object-id="arrow" data-kind="ramp">
                <g transform="translate(4 2) rotate(180)" data-maxima-ramp="">
                  <path d="M-1 0H1" fill="none" stroke="#111" stroke-width=".08"/>
                </g>
              </g>
              <g data-object-id="guard">
                <path d="M8 0H0V3H8" fill="none" stroke="#444" stroke-width="0.095px"/>
                <path d="M8 0H0V3H8" fill="none" stroke="#999" stroke-width=".6" stroke-dasharray=".1 1"/>
              </g>
            </g>""", {"guard": {"kind": "marking", "source": {"role": "maximaRail"}}})
        self.assertEqual(set(got), {("slope", "ramp"), ("guard", "rail")})
        self.assertAlmostEqual(got["slope", "ramp"].area, 24)
        rail = got["guard", "rail"]
        self.assertTrue(rail.contains(Point(5.5, 5)))
        self.assertTrue(rail.contains(Point(7.04, 8)))
        self.assertFalse(rail.contains(Point(7.08, 8)))
        self.assertFalse(rail.contains(Point(5.5, 8)))

    def test_stair_treads_are_not_obstacles_and_screen_strokes_are_not_metres(self):
        got = extract("""
            <g data-object-id="flight"><g data-court-stairs="" transform="translate(5 7) rotate(90)">
              <rect width="2.7" height="2"/>
              <rect x="5" width="3" height="1"/>
            </g></g>
            <g data-object-id="wall" data-kind="wall">
              <path d="M1 1H5" fill="none" stroke="#fff" stroke-width=".30"/>
              <path d="M1 1H5" fill="none" stroke="#fff" stroke-width="6px" vector-effect="non-scaling-stroke"/>
            </g>
            <g data-object-id="post"><rect data-yard-part="rail" width=".05" height="2"/></g>""")
        self.assertAlmostEqual(got["flight", "steps"].area, 5.4)
        self.assertTrue(got["flight", "steps"].contains(Point(4, 9)))
        self.assertAlmostEqual(got["wall", "wall"].area, 1.2)
        self.assertAlmostEqual(got["post", "rail"].area, .10)

    def test_rack_crossbar_and_lighting_preserve_transforms_and_visibility(self):
        got = extract("""
            <g transform="scale(2 3)">
              <g data-object-id="light" data-kind="lighting"><circle data-part="housing" r=".2"/></g>
              <g data-object-id="rack" data-kind="bicycle-rack">
                <circle data-part="base" cx="1" cy="1" r=".08"/>
                <circle data-part="base" cx="2" cy="1" r=".08"/>
                <path data-part="rail" d="M1 1H2" fill="none" stroke="#111" stroke-width=".1"/>
                <path data-part="highlight" d="M1 1V2" fill="none" stroke="#ccc" stroke-width=".1"/>
              </g>
              <g display="none"><g data-object-id="hidden" data-kind="bench">
                <rect width="5" height="2"/>
              </g></g>
            </g>""")
        self.assertEqual(set(got), {("light", "fixture"), ("rack", "fixture")})
        self.assertTrue(got["light", "fixture"].contains(Point(0, .59)))
        self.assertFalse(got["light", "fixture"].contains(Point(.39, .59)))
        self.assertTrue(got["rack", "fixture"].contains(Point(3, 3.14)))
        self.assertFalse(got["rack", "fixture"].contains(Point(2, 5)))

    def test_bins_do_not_turn_the_whole_paved_apron_into_an_obstacle(self):
        got = extract("""
            <g data-object-id="bins" data-kind="walk" data-bin-count="2">
              <polygon points="0,0 5,0 5,2 0,2" fill="#ddd"/>
              <circle cx="1" cy="1" r=".5"/><circle cx="1" cy="1" r=".2"/>
              <circle cx="4" cy="1" r=".5"/><circle cx="4" cy="1" r=".2"/>
            </g>
            <g data-object-id="inside" data-kind="container" data-physical-role="container-interior-decoration">
              <rect width="8" height="8"/>
            </g>""")
        self.assertEqual(set(got), {("bins", "fixture")})
        bins = got["bins", "fixture"]
        self.assertEqual(len(bins.geoms), 2)
        self.assertFalse(bins.contains(Point(2.5, 1)))
