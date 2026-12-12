"""Synthetic pedestrian networks. Coordinates and clearances are in metres."""
import unittest
from xml.etree import ElementTree as ET

from shapely import LineString, Point, box, union_all

from map_engine.entrance_quality import Approach
from map_engine.route_obstacles import grade_limits
from map_engine.walk_routes import Mesh, ground, profiles, routes, scan


def slab(key, kind, x, y, w, h, extra=""):
    return (f'<g data-object-id="{key}" data-kind="{kind}" {extra}>'
            f'<rect fill="tan" x="{x}" y="{y}" width="{w}" height="{h}"/></g>')


def floor(*layers):
    return ground(ET.fromstring("<svg>" + "".join(layers) + "</svg>"))


def entry(key="door", profile="plain", status="ok", lead=((.5, 2.), (1., 2.)), via="walk"):
    return Approach(key, profile, status, .5, 2., ("path",), "", lead=lead, via=via)


class GroundTests(unittest.TestCase):
    def test_curved_garden_keeps_arc_and_quadratic_boundaries_in_plan_coordinates(self):
        land, _, _ = floor(
            slab("path", "walk", 0, 0, 12, 8),
            '<g data-object-id="island" data-kind="lawn" transform="translate(2 1)">'
            '<path fill="green" d="M1 1H4A2 2 0 0 1 6 3V5H1Q-1 3 1 1Z"/></g>',
        )
        self.assertFalse(land.covers(Point(7.3, 2.7)))  # Inside arc, outside chord.
        self.assertTrue(land.covers(Point(7.9, 2.1)))
        self.assertFalse(land.covers(Point(2.2, 4)))  # Inside the Q return.
        self.assertTrue(land.covers(Point(1.9, 4)))
        trace = routes(land, [], [], [entry()], {"end": (10, 4)})["door"]
        self.assertEqual(trace["status"], "crossing")
        self.assertTrue(land.covers(LineString(trace["points"]).buffer(.30)))

    def test_only_visible_walk_wins_and_hidden_layers_do_not_block(self):
        land, walk, _ = floor(
            slab("path", "walk", 0, 0, 12, 4),
            slab("green", "lawn", 2, 0, 4, 4),
            slab("cross-path", "walk", 2, 1, 4, 1),
            slab("cycle", "cycleway", 8, 0, 1, 4),
            slab("hidden", "road", 0, 0, 12, 4, 'visibility="hidden"'),
        )
        self.assertEqual({key for key, _ in walk}, {"path", "cross-path"})
        self.assertFalse(land.covers(Point(4, .5)))
        self.assertTrue(land.covers(Point(4, 1.5)))
        self.assertFalse(land.covers(Point(8.5, 1.5)))
        self.assertAlmostEqual(land.area, 32.)

    def test_structural_barriers_survive_paving_and_canopies_do_not_become_paths(self):
        land, _, _ = floor(
            slab("house", "building", 2, 0, 1, 4),
            slab("bench", "bench", 4, 1, 1, 1),
            slab("path", "walk", 0, 0, 10, 4),
            slab("canopy", "building", 8, 0, 5, 4, 'data-entry-canopy="yes"'),
            '<g data-object-id="edge" data-kind="kerb">'
            '<path d="M6 0V4" stroke="gray" stroke-width=".15" fill="none"/></g>',
        )
        for x in (2.5, 4.5, 6.05, 11.):
            self.assertFalse(land.covers(Point(x, 1.5)), x)
        for x in (6.1, 9.):
            self.assertTrue(land.covers(Point(x, 1.5)), x)
        result = routes(land, [], [], [entry()], {"behind-house": (9, 2)})
        self.assertEqual(result["door"]["status"], "unresolved")

    def test_grade_features_describe_the_trace_without_inventing_pavement(self):
        land, walk, features = floor(
            slab("walk", "walk", 0, 0, 10, 4),
            slab("slope", "ramp", 2, 0, 2, 4),
            slab("flight", "stairs", 5, 0, 2, 4),
            slab("detached", "stairs", 11, 0, 2, 4),
        )
        self.assertFalse(land.covers(Point(12, 2)))
        result = routes(land, walk, features, [entry()], {"end": (9, 2)})["door"]
        self.assertEqual(result["status"], "crossing")
        self.assertEqual(set(result["via"]), {"ramp", "steps"})


class MeshTests(unittest.TestCase):
    def test_direct_and_hole_paths_in_both_directions(self):
        area = box(0, 0, 10, 6).difference(box(4, 1, 6, 5))
        mesh = Mesh(area)
        self.assertEqual(mesh.path((1, .5), (9, .5)), [(1, .5), (9, .5)])
        for start, end in [((1, 3), (9, 3)), ((9, 3), (1, 3))]:
            path = mesh.path(start, end)
            self.assertEqual((path[0], path[-1]), (start, end))
            self.assertTrue(area.covers(LineString(path)))
        self.assertFalse(mesh.path((1, 3), (5, 3)))
        self.assertFalse(mesh.path((-1, 3), (1, 3)))

    def test_disconnected_mesh_has_no_shortcut(self):
        mesh = Mesh(box(0, 0, 4, 4).union(box(4.01, 0, 8, 4)))
        self.assertFalse(mesh.path((2, 2), (6, 2)))


class RouteTests(unittest.TestCase):
    def test_return_ramp_reverses_at_the_open_end_in_both_directions(self):
        deck = box(0, 0, 8, 4)
        rail = box(2, 1.95, 8, 2.05)
        wall = box(10, -1, 11, 5)
        anchors = [("a", "ramp", deck), ("b", "rail", rail), ("c", "building", wall)]
        rules = [("a", "b", "c")]
        seam, = grade_limits(anchors, rules)
        free = box(0, 0, 10, 4).difference(rail.union(seam))
        for y in (1, 3):
            door = entry(lead=((9.6, y), (9., y)))
            path = routes(free, [], [("ramp", deck)], [door], {"end": (9., 4-y)})["door"]
            self.assertEqual(path["via"], ["ramp"])
            line = LineString(path["points"])
            self.assertLess(line.bounds[0], 1.7)
            self.assertTrue(free.covers(line.buffer(.30)))
        with self.assertRaises(ValueError):
            list(grade_limits(anchors[:-1], rules))

    def test_ramp_and_stair_choices_keep_the_same_goal_and_respect_thresholds(self):
        area = box(0, 0, 10, 6)
        stairs, ramp = box(4, 0, 6, 4), box(4, 4, 6, 6)
        for via in ("walk", "steps"):
            ordinary, level, alternative = profiles(
                area, [], [("ramp", ramp), ("steps", stairs)], [entry(via=via)], {"end": (9., 2.)})
            self.assertIn("ramp", ordinary["door"]["via"])
            self.assertEqual(alternative["door"]["via"], ["steps"])
            self.assertEqual(ordinary["door"]["target"], alternative["door"]["target"])
            self.assertTrue(LineString(ordinary["door"]["points"]).buffer(.30).disjoint(stairs))
            if via == "steps":
                self.assertEqual(level["door"]["points"], [])
                self.assertEqual(level["door"]["reason"], "threshold_steps")
            else:
                self.assertEqual(level["door"], ordinary["door"])

    def test_no_steps_blocks_the_whole_flight_including_a_grazing_lead(self):
        for stairs in (box(4, 0, 6, 4), box(.52, 2.25, .6, 2.6)):
            ordinary, level, alternative = profiles(
                box(0, 0, 10, 4), [], [("steps", stairs)], [entry()], {"end": (9., 2.)})
            self.assertEqual(ordinary["door"]["status"], "crossing")
            self.assertEqual(level["door"]["status"], "unresolved")
            self.assertFalse(level["door"]["points"])
            self.assertFalse(alternative)

    def test_barrier_near_sill_cannot_be_skipped_by_first_segment(self):
        land, walk, features = floor(
            slab("path", "walk", 0, 0, 10, 4),
            slab("seat", "bench", .55, 2.1, .10, .45),
        )
        self.assertTrue(land.covers(Point((1., 2.)).buffer(.31)))
        result = routes(land, walk, features, [entry()], {"end": (9, 2)})["door"]
        self.assertEqual(result["status"], "unresolved")

    def test_direct_route_preserves_lead_and_prefers_crossing_over_local(self):
        land = box(0, 0, 12, 4)
        walk = [("nearby", box(4, 0, 6, 4))]
        goals = {"far": (11., 2.), "crossing": (9., 2.)}
        route = routes(land, walk, [], [entry(via="recess")], goals)["door"]
        self.assertEqual((route["status"], route["target"]), ("crossing", "crossing"))
        self.assertEqual(route["points"], [[.5, 2.], [1., 2.], [9., 2.]])
        self.assertEqual(route["length"], 8.5)
        self.assertEqual(route["via"], ["recess"])

    def test_loading_and_unverified_approaches_are_never_routed(self):
        doors = [entry("freight", "loading"), entry("missing", lead=()), entry("gap", status="gap")]
        results = routes(box(0, 0, 10, 4), [], [], doors, {"end": (9, 2)})
        self.assertEqual(set(results), {"missing", "gap"})
        for result in results.values():
            self.assertEqual(result["status"], "unresolved")
            self.assertFalse(result["points"])

    def test_unreachable_crossing_falls_back_only_to_a_joined_distinct_walk(self):
        land = box(0, 0, 8, 4).union(box(8.05, 0, 14, 4))
        walk = [("origin", box(0, 0, 3, 4)), ("remote", box(9, 0, 14, 4))]
        goals = {"across-gap": (9, 2)}
        blocked = routes(land, walk, [], [entry()], goals)["door"]
        self.assertEqual(blocked["status"], "unresolved")
        walk.append(("linked", box(4, 0, 8, 4)))
        local = routes(land, walk, [], [entry()], goals)["door"]
        self.assertEqual((local["status"], local["target"]), ("local", "linked"))
        self.assertTrue(walk[-1][1].covers(Point(local["points"][-1])))

    def test_explicit_court_target_is_local_and_never_moves_across_a_barrier(self):
        def check(extra="", reference="court"):
            court = slab("court", "paved-surface", 0, 0, 12, 4)
            door = ('<g data-object-id="door" data-door-axis="0 1 0 3" '
                    f'data-local-walk="{reference}"/>')
            root = ET.fromstring(f"<svg>{court}{extra}{door}</svg>")
            opening = {"door": {}}
            scan(root, [entry()], opening, {}, lambda *args: None)
            return opening["door"]

        row = check()
        route = row["route"]
        self.assertEqual((route["status"], route["target"]), ("local", "court"))
        self.assertEqual(route["points"][-1], [6., 2.])
        self.assertEqual(row["route_no_steps"], route)
        for extra in (
            slab("lawn", "lawn", 3, 0, .05, 4),
            slab("wall", "building", 3, 0, .05, 4),
            slab("cover", "road", 5, 0, 2, 4),
            slab("court", "walk", 9, 0, 3, 4),
        ):
            blocked = check(extra)
            self.assertEqual(blocked["route"]["status"], "unresolved")
            self.assertEqual(blocked["route_no_steps"]["points"], [])
        self.assertEqual(check(reference="missing")["route"]["status"], "unresolved")
        stairs = check(slab("flight", "stairs", 3, 0, 1, 4))
        self.assertEqual(stairs["route"]["via"], ["steps"])
        self.assertEqual(stairs["route_no_steps"]["status"], "unresolved")

    def test_narrow_choke_cannot_be_crossed_even_along_a_clear_centre_line(self):
        for width, expected in ((.59, "unresolved"), (.80, "crossing")):
            with self.subTest(width=width):
                land = union_all([box(0, 0, 3, 4), box(7, 0, 10, 4),
                                  box(3, 2 - width/2, 7, 2 + width/2)])
                self.assertTrue(land.covers(LineString([(1, 2), (9, 2)])))
                result = routes(land, [], [], [entry()], {"end": (9, 2)})["door"]
                self.assertEqual(result["status"], expected)

    def test_unknown_threshold_only_blocks_its_own_no_steps_trace(self):
        doors = [entry(key) for key in ("first", "second", "third")]
        groups = "".join(
            f'<g data-object-id="{door.key}" data-door-axis="0 1 0 3" data-local-walk="court"/>'
            for door in doors)
        root = ET.fromstring("<svg>" + slab("court", "walk", 0, 0, 12, 4) + groups + "</svg>")

        def run():
            openings = {door.key: {} for door in doors}
            direct, level, _ = scan(root, doors, openings, {}, self.fail)
            self.assertEqual(direct["pedestrian_starts"], 3)
            self.assertEqual(direct["linked"], 3)
            self.assertEqual(level["pedestrian_starts"], 3)
            return openings, level["linked"]

        before, linked = run()
        self.assertEqual(linked, 3)
        for node in root[-2:]:
            node.set("data-threshold-level", "unknown")
        after, linked = run()
        self.assertEqual(linked, 1)
        self.assertEqual(after["first"], before["first"])
        for key in ("second", "third"):
            self.assertEqual(after[key]["route"], before[key]["route"])
            self.assertEqual(after[key]["threshold_level"], "unknown")
            self.assertEqual(after[key]["route_no_steps"], {
                "status": "unresolved", "reason": "threshold_unknown", "points": [], "via": []})

    def test_detour_keeps_full_width_around_protected_lawn(self):
        land, walk, features = floor(
            slab("path", "walk", 0, 0, 10, 6),
            slab("protected", "lawn", 4, 0, 2, 4),
        )
        route = routes(land, walk, features, [entry()], {"crossing": (9, 2)})["door"]
        self.assertEqual(route["status"], "crossing")
        trace = LineString(route["points"])
        self.assertGreater(trace.length, 8.5)
        self.assertTrue(land.covers(trace.buffer(.30, quad_segs=16)))
