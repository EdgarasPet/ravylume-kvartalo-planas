"""Corridor conventions can be audited without a registry or fixed plan IDs."""
import importlib.util
import unittest
from xml.etree import ElementTree as ET


def check(source):
    from map_engine.corridor_quality import scan
    issues = []
    counts = scan(ET.fromstring(f'<svg>{source}</svg>'), lambda code, *a: issues.append(code))
    return counts, issues


def bar(x, y, length, width, vertical=False):
    xx, yy = (0, length) if vertical else (length, 0)
    return (f'<g data-object-id="paint-{x}-{y}"><path stroke="#faf2dd" stroke-width="{width}" '
            f'd="M{x} {y}l{xx} {yy}"/></g>')


def track(outline, center=1.25):
    from map_engine.cycle_corridor import RED, PAINT
    return (f'<g data-object-id="unseen-tract"><path fill="{RED}" fill-rule="evenodd" d="{outline}"/>'
            f'<path fill="{PAINT}" d="M1 {center-.06}h1v.12h-1Z M5 {center-.06}h1v.12h-1Z"/></g>')


@unittest.skipUnless(importlib.util.find_spec("shapely"), "Install Shapely to run spatial QA")
class CorridorTests(unittest.TestCase):
    def test_compound_bay_keeps_its_own_pitch_and_checks_missing_strokes(self):
        def markings(stations, width=.2):
            rings = " ".join(f"M{x} 0h1v{width}h-1Z" for x in stations)
            return f'<g data-object-id="paint-bay"><path fill="white" d="{rings}"/></g>'

        counts, issues = check(markings([0, 2, 4, 6, 8]))
        self.assertEqual((counts["road_dashes"], counts["road_intervals"]), (5, 4))
        self.assertEqual(issues, [])
        self.assertIn("marking.lane_pitch", check(markings([0, 2, 6, 8]))[1])
        self.assertIn("marking.lane_size", check(markings([0, 2, 4], .24))[1])
        self.assertEqual(check(markings([0]))[0]["road_dashes"], 0)

    def test_short_parking_dividers_are_not_road_dashes(self):
        row = ('<g data-kind="parking" data-object-id="old-row">'
               '<path fill="tan" d="M0 0H20V3H0Z"/></g>')
        separators = ''.join(bar(x, .09, 2.85, .12, True) for x in (.06, 6.66, 13.33, 19.94))
        counts, issues = check(row + separators)
        self.assertEqual((counts["road_dashes"], issues), (0, []))
        for dash in (bar(21, 0, 2.85, .12, True), bar(3, 1, 2.85, .12),
                     bar(4, .1, 1.85, .12, True)):
            counts, issues = check(row + separators + dash)
            self.assertEqual(counts["road_dashes"], 1)
            self.assertIn("marking.lane_size", issues)

    def test_crossing_reach_and_missing_bar(self):
        walks = ('<g data-kind="walk" data-object-id="walk">'
                 '<path fill="tan" d="M0 -2H2V-.7H0Z M0 4.65H2V6H0Z"/></g>')
        bars = ''.join(bar(0, y, 2, .5) for y in range(5))
        counts, issues = check(walks + bars)
        self.assertEqual(issues, [])
        self.assertEqual(counts["zebra_approaches"], 2)
        self.assertIn("marking.zebra_pitch", check(walks + bars.replace(bar(0, 2, 2, .5), ''))[1])
        self.assertEqual(check(walks.replace('4.65', '5.1') + bars)[1], ["surface.zebra_approach"])

    def test_parallel_runs_and_missing_lane_dash(self):
        vertical = lambda ys: ''.join(bar(0, y, 2, .12, True) for y in ys)
        beside = ''.join(bar(3, y, 2, .12, True) for y in (0, 8, 16))
        counts, issues = check(vertical([0, 8, 16]) + beside)
        self.assertEqual(issues, [])
        self.assertEqual(counts["road_intervals"], 4)
        self.assertEqual(check(vertical([0, 16]) + beside)[1], ["marking.lane_pitch"])

    def test_short_pitch_and_support(self):
        road = '<g data-object-id="road" data-kind="road"><path fill="gray" d="M0 0H10V2H0Z"/></g>'
        three = ''.join(bar(x, 1, 3, .12) for x in (0, 4, 8))
        self.assertEqual(check(road + three)[1], ["marking.lane_outside"])
        self.assertIn("marking.lane_size", check(bar(0, 0, 1.8, .12))[1])

    def test_cycle_width_axis_and_hidden_underlay(self):
        full = "M0 0H8V2.5H0Z"
        counts, issues = check(track(full))
        self.assertEqual(counts["cycle_sections"], 6)
        self.assertEqual(issues, [])
        self.assertIn("marking.cycle_axis", check(track(full, 1))[1])
        self.assertIn("surface.cycle_pinch", check(track("M0 0H8V2H0Z"))[1])
        self.assertIn("marking.cycle_outside", check(track(full, 2.8))[1])
        hidden = f'<defs>{track(full)}</defs>'
        self.assertEqual(check(hidden)[0]["cycle_sections"], 0)

    def test_small_separation_between_dashes(self):
        gap = "M0 0H3V2.5H0Z M3.1 0H8V2.5H3.1Z"
        self.assertEqual(check(track(gap))[1], ["surface.cycle_gap"])

    def test_self_contact_not_lost_during_polygon_repair(self):
        broken = "M0 0H4V-1V0H8V2.5H0Z"
        self.assertIn("surface.cycle_ring", check(track(broken))[1])

    def test_skew_gate_and_evenodd_island(self):
        self.assertEqual(check(track("M0 0H8V2.5H1Z"))[1], [])
        self.assertIn("surface.cycle_pinch", check(track("M0 0H8V2.5H0Z M1 .1H2V.5H1Z"))[1])
