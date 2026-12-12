"""Use actual viewer registration and routing semantics on a miniature survey."""
import unittest
from xml.etree import ElementTree as ET

from shapely import LineString, Point, box

from map_engine.tree_support import build


def sample(over="", extra="", ring=""):
    return ET.fromstring(f"""
    <svg xmlns="http://www.w3.org/2000/svg"><defs>
      <clipPath id="district"><circle cx="10" cy="10" r="10"/></clipPath>
      <pattern id="surveyed-turf-819a78" x="0" y="0" width="20" height="20"
               patternUnits="userSpaceOnUse" viewBox="0 0 20 20">
        <rect width="20" height="20" fill="url(#site-finish-lawn-_23819a78)"/>
        <path d="M3 3L17 3L17 17L3 17Z{ring}" fill-rule="evenodd"/>
        {extra}
      </pattern>
    </defs>
    <g clip-path="url(#district)" data-object-id="site" data-kind="lawn">
      <path d="M0 0L20 0L20 20L0 20Z" fill="url(#surveyed-turf-819a78)"/>
      {over}
    </g></svg>
    """)


class TreeSupport(unittest.TestCase):
    def test_smoothing_removes_the_corner_but_not_the_lawn_and_keeps_holes(self):
        svg = sample(ring="M8 8L12 8L12 12L8 12Z")
        source = ET.tostring(svg)
        s = build(svg)
        self.assertEqual(source, ET.tostring(svg))
        self.assertEqual(s.locate(0, 0).kind, "outside")
        self.assertEqual(s.locate(10, 10).kind, "lawn")
        self.assertGreater(s.locate(10, 10).gap, 1)
        self.assertTrue(s.raw[1].contains(Point(3.1, 3.1)))
        self.assertEqual(s.locate(3.1, 3.1).kind, "lawn")
        self.assertEqual(s.locate(5, 5).key, 1)
        # Rounding an inner corner cannot confer new survey coverage.
        self.assertTrue(s.visible[1].contains(Point(8.1, 8.1)))
        self.assertEqual(s.locate(8.1, 8.1).kind, "lawn")

    def test_numerical_lawn_seam_is_not_a_barrier_but_a_physical_gap_is(self):
        def adjacent(gap):
            root = sample()
            left = root.find('./{*}g/{*}path')
            left.set("d", "M0 0L10 0L10 20L0 20Z")
            start = 10 + gap
            ET.SubElement(root.find('./{*}g'), left.tag,
                          d=f"M{start} 0L20 0L20 20L{start} 20Z", fill=left.get("fill"))
            return build(root)

        for s in (adjacent(0), adjacent(6e-11)):
            self.assertGreater(s.locate(9.95, 10).clearance, 5)
            self.assertTrue(s.lawn.contains(Point(10, 10)))
        split = adjacent(.001)
        self.assertAlmostEqual(split.locate(9.95, 10).clearance, .05)
        self.assertEqual(split.locate(10.0005, 10).kind, "blocked")

    def test_barriers_split_the_crown_and_never_move_a_point_across_a_kerb(self):
        s = build(sample(), barriers=[box(9, 0, 11, 20)])
        self.assertEqual(s.locate(10, 10).kind, "blocked")
        a, b = s.locate(8, 10), s.locate(12, 10)
        self.assertEqual(a.key, b.key)
        self.assertEqual(a.key, 1)
        self.assertTrue(a.region.disjoint(b.region))
        self.assertAlmostEqual(a.clearance, 1.)
        self.assertAlmostEqual(s.locate(10, 10).gap, 1.)

    def test_topmost_plain_lawn_replaces_a_walk_and_hides_the_original_canopy(self):
        svg = sample(over="""
            <g data-object-id="walk" data-kind="walk" transform="translate(5 0)">
              <rect x="0" y="0" width="10" height="20" fill="url(#walkway-bond)"/>
            </g>
            <path d="M7 3L13 3L13 17L7 17Z" fill="url(#site-finish-lawn-_23859c76)"/>
        """)
        s = build(svg)
        self.assertEqual(s.locate(4, 10).kind, "canopy")
        self.assertEqual(s.locate(6, 10).kind, "blocked")
        self.assertEqual(s.locate(10, 10).kind, "lawn")
        self.assertFalse(s.surveyed.contains(Point(10, 10)))

    def test_registered_wall_and_kerb_exclude_ground_even_under_grass(self):
        svg = sample(over="""
            <g data-object-id="wall" data-kind="wall">
              <rect x="4" y="4" width="3" height="12" fill="#777777"/>
            </g>
            <g data-object-id="rim" data-kind="kerb">
              <path d="M12 3L12 17" stroke="#74736c" stroke-width=".15" fill="none"/>
            </g>
        """)
        s = build(svg)
        self.assertEqual(s.locate(5, 10).kind, "blocked")
        self.assertEqual(s.locate(12, 10).kind, "blocked")
        self.assertEqual(s.locate(11, 10).kind, "canopy")

    def test_multiple_groups_do_not_claim_one_point(self):
        s = build(sample(extra='<path d="M6 6L14 6L14 14L6 14Z"/>'))
        self.assertEqual(s.locate(5, 5).kind, "canopy")
        hit = s.locate(10, 10)
        self.assertEqual(hit.kind, "ambiguous")
        self.assertIsNone(hit.key)
        self.assertTrue(hit.region.is_empty)

    def test_unknown_registration_fails_closed(self):
        for attr, value in [("patternTransform", "translate(1 1)"), ("viewBox", "0 0 20 19")]:
            svg = sample()
            svg[0][1].set(attr, value)
            with self.assertRaises(ValueError):
                build(svg)
        svg = sample()
        svg[1].set("transform", "translate(1 0)")
        self.assertFalse(build(svg).canopies)
        with self.assertRaises(ValueError):
            build(sample(), barriers=[LineString([(0, 0), (1, 1)])])
        with self.assertRaises(ValueError):
            build(sample()).locate(float("nan"), 1)
