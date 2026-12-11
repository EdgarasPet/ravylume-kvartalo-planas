import unittest
from xml.etree import ElementTree as ET

from map_engine.entrance_quality import scan, scan_rails


WALL = '<g data-object-id="wall"><path d="M0 0H6V4H0Z"/></g>'


def slab(key="walk", kind="walk", start=0, end=2, x=0, width=6, role=""):
    return (f'<g data-object-id="{key}" data-kind="{kind}">'
            f'<rect x="{x}" y="{-end}" width="{width}" height="{end-start}" '
            f'fill="#888" data-yard-part="{role}"/></g>')


def door(profile="plain", axis="2 0 4 0", arrow="-1", content=""):
    return (f'<g data-object-id="entry" data-door-axis="{axis}" data-door-profile="{profile}" '
            f'data-door-arrow-side="{arrow}" data-host-building="wall">{content}</g>')


class ApproachTests(unittest.TestCase):
    def check(self, svg, expected, *codes):
        issues, items = [], []
        counts = scan(ET.fromstring(f"<svg>{svg}</svg>"), lambda *issue: issues.append(issue), items)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].status, expected, items)
        self.assertEqual([issue[0] for issue in issues], list(codes))
        self.assertEqual(counts["axes"], counts["checked"]+counts["ambiguous"]+counts["unsupported"])
        self.assertEqual(counts["connected"], int(expected == "ok"))
        self.assertEqual(counts["gaps"], int(expected == "gap"))
        if expected != "ok" or items[0].profile == "loading":
            self.assertEqual(items[0].lead, ())
            self.assertEqual(items[0].via, "unknown")
        return items[0]

    def test_lead_begins_at_frame_face_and_joins_inside_walk(self):
        for profile in ("plain", "sliding"):
            item = self.check(WALL + door(profile) + slab(), "ok")
            self.assertEqual(item.lead, ((3., -.1), (3., -.85)))
            self.assertEqual(item.via, "walk")
        # A harmless seam is not a suitable routing anchor.
        item = self.check(WALL + door() + slab("near", end=.847) + slab(start=.853), "ok")
        self.assertAlmostEqual(item.lead[-1][1], -.75)

    def test_lead_follows_actual_world_transform_and_clear_side(self):
        group = '<g transform="translate(9 5) rotate(90) scale(-1 2)">' + WALL + door("sliding") + slab()
        item = self.check(group + '</g>', "ok")
        self.assertEqual(len(item.lead), 2)
        for point, expected_x in zip(item.lead, (9.20, 9.95)):
            self.assertAlmostEqual(point[0], expected_x)
            self.assertAlmostEqual(point[1], 2.)

    def test_covered_walk_must_reach_exterior_face_of_sliding_frame(self):
        canopy = '<g data-object-id="canopy"><rect y="-2" width="6" height="2" fill="#999"/></g>'
        opening = WALL + door("sliding") + canopy
        self.check(opening + slab(start=.10), "ok")
        self.check(opening + slab(start=.15), "gap", "access.approach_gap")
        self.check(opening + slab(start=.301), "gap", "access.approach_gap")
        self.check(opening + slab(start=.015), "ok")
        self.check(WALL + door() + slab(start=.10), "gap", "access.approach_gap")

    def test_frame_setback_scales_normal_to_transformed_axis(self):
        opening = '<g transform="scale(3 -2)">' + WALL + door("sliding") + '</g>'
        # A local 10 cm frame projects 20 cm onto the world normal.
        self.check(opening + slab(start=-3, end=-.2, width=18), "ok")
        self.check(opening + slab(start=-3, end=-.25, width=18), "gap", "access.approach_gap")

    def test_continuity_across_multiple_surfaces_and_paint_order(self):
        opening = WALL + door() + slab("sill", end=.52)
        self.check(opening + slab(start=.53), "ok")
        self.check(opening + slab(start=.62), "gap", "access.approach_gap")
        # A centreline alone would not notice the grass on one side.
        grass = slab("grass", "lawn", .55, .81, 2.2, .4)
        self.check(opening + slab() + grass, "gap", "access.approach_gap")
        self.check(opening + grass + slab(), "ok")

    def test_reflection_and_reversed_jamb_order_preserve_exterior(self):
        for axis, side in (("2 0 4 0", "-1"), ("4 0 2 0", "1")):
            with self.subTest(axis=axis):
                group = '<g transform="translate(9 5) rotate(90) scale(-1 1)">' + WALL + slab()
                item = self.check(group + door("sliding", axis, side) + "</g>", "ok")
                self.assertAlmostEqual(item.x, 9)
                self.assertAlmostEqual(item.y, 2)
                self.check(group + door("sliding", axis, str(-int(side))) + "</g>", "ok", "access.arrow_side")

    def test_covered_door_needs_a_walk_beyond_recess(self):
        porch = ('<g data-object-id="porch"><g data-hidden-part="coveredStair">'
                 '<path d="M1 0H5V-1.42H1Z"/></g></g>')
        opening = porch + door("covered", content='<g data-opening="porch"/>')
        for role, via in (("coveredStair", "steps"), ("recess", "recess")):
            item = self.check(opening.replace("coveredStair", role) + slab(start=1.42, end=3), "ok")
            self.assertEqual(item.via, via)
            self.assertEqual(item.lead, ((3., -.1), (3., -1.42), (3., -2.17)))
        self.check(opening + slab(start=1.73, end=3), "gap", "access.approach_gap")

    def test_service_landing_and_stair_must_join_before_the_walk(self):
        entry = WALL + door(content='<path data-yard-part="threshold"/>') + slab(end=5)
        landing = slab("deck", "detail", 0, 1, role="staffLanding")
        stairs = slab("steps", "detail", 1, 1.9, role="staffStair")
        item = self.check(entry + landing + stairs, "ok")
        self.assertEqual(set(item.surfaces), {"deck", "steps", "walk"})
        self.assertEqual(item.via, "steps")
        self.assertEqual(len(item.lead), 4)
        for (x, y), depth in zip(item.lead, (.10, 1., 1.90, 2.22)):
            self.assertAlmostEqual(x, 3.)
            self.assertAlmostEqual(y, -depth)
        self.check(entry + landing, "gap", "access.approach_gap")
        hidden = '<g display="none">' + landing + '</g>'
        self.check(entry + hidden + stairs, "gap", "access.approach_gap")
        for x, width in ((2.2, .2), (2, 2)):
            shifted = slab("steps", "detail", 1.3, 1.9, x, width, "staffStair")
            self.check(entry + landing + shifted, "gap", "access.approach_gap")

    def test_loading_door_checks_vehicle_surface_past_apron(self):
        entry = WALL + door("loading") + slab("apron", "drive", end=2.46)
        self.check(entry + slab("road", "road", 2.46, 4), "ok")
        self.check(entry + slab("row", "parking", 2.46, 4), "gap", "access.approach_gap")
        self.check(entry, "gap", "access.approach_gap")

    def test_unknown_and_ambiguous_are_not_counted_as_connected(self):
        self.check(WALL + door(), "unsupported")
        self.check(door() + slab(), "unsupported")
        self.check(WALL + door(axis="nan 0 4 0") + slab(), "unsupported")
        self.check(WALL + door(axis="2 2 4 2") + slab(), "ambiguous", "access.approach_ambiguous")

    def test_no_invented_opening(self):
        report = scan(ET.fromstring("<svg>" + WALL + slab() + "</svg>"), self.fail)
        self.assertEqual(report["axes"], 0)


class RailTests(unittest.TestCase):
    def test_detect_point_contact_and_gap_on_both_sides_of_rotated_stairs(self):
        deck = slab("pad", "detail", 0, 1, 0, 4, "staffLanding")
        stairs = slab("flight", "detail", 1, 2, 1, 2, "staffStair")
        rails = slab("a", "detail", 1, 1.9, 1, .04, "rail") + slab("b", "detail", 1, 1.9, 2.96, .04, "rail")
        for fixed in (False, True):
            left = slab("c", "detail", .965, 1, 0, 1.04 if fixed else 1, "rail")
            right = slab("d", "detail", .965, 1, 2.96 if fixed else 3.034, 1, "rail")
            root = ET.fromstring('<svg><g transform="rotate(32) scale(-1 1)">' +
                                 deck + stairs + rails + left + right + '</g></svg>')
            issues = []
            counts = scan_rails(root, lambda code, keys, *args: issues.append((code, keys)))
            self.assertEqual(counts, {"rails": 4, "joints": 2, "joined": 2 if fixed else 0})
            self.assertEqual(issues, [] if fixed else [
                ("access.rail_joint", ["a", "c"]), ("access.rail_joint", ["b", "d"])])

    def test_no_assumption_about_unpaired_rails(self):
        svg = slab("step", "detail", 1, 2, 1, 2, "staffStair") + slab("r", "detail", 1, 2, 1, .04, "rail")
        counts = scan_rails(ET.fromstring("<svg>" + svg + "</svg>"), self.fail)
        self.assertEqual(counts, {"rails": 1, "joints": 0, "joined": 0})
