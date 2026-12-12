"""Recess, outer landing and flight are distinct measured surfaces."""
import unittest
from xml.etree import ElementTree as ET

from map_engine.entrance_quality import inspect_approaches
from map_engine.walk_routes import ground, profiles


def scene():
    return ET.fromstring("""
    <svg>
      <g data-object-id="path" data-kind="walk">
        <rect x="0" y="-8" width="12" height="8" fill="#aaa"/>
      </g>
      <g data-object-id="porch">
        <g data-hidden-part="recess">
          <path d="M1 0H5V-1.4L1 -1Z"/>
        </g>
      </g>
      <g data-object-id="pad" data-kind="landing">
        <path d="M1 -1L5 -1.4V-2.2L1 -2.6Z"/>
      </g>
      <g data-object-id="flight" data-kind="stairs">
        <polygon points="1,-2.6 5,-2.2 5,-4.5 1,-4.1"/>
      </g>
      <g data-object-id="door" data-door-axis="2 0 4 0" data-door-profile="covered"
         data-landing-ref="pad" data-flight-ref="flight">
        <g data-opening="porch"/>
      </g>
    </svg>
    """)


class RecessedFlightTests(unittest.TestCase):
    def test_lead_crosses_entire_oblique_flight_even_for_a_side_destination(self):
        root = scene()
        door, = inspect_approaches(root)
        self.assertEqual((door.status, door.via), ("ok", "steps"))
        self.assertEqual(door.surfaces, ("porch", "pad", "flight", "path"))
        self.assertEqual(len(door.lead), 5)
        for (x, y), depth in zip(door.lead, (.1, 1.2, 2.4, 4.3, 5.05)):
            self.assertAlmostEqual(x, 3.)
            self.assertAlmostEqual(y, -depth)
        ordinary, level, _ = profiles(*ground(root), [door], {"side": (10, -2)})
        self.assertEqual(ordinary["door"]["points"][:5], [
            [3, -.1], [3, -1.2], [3, -2.4], [3, -4.3], [3, -5.05]])
        self.assertEqual(ordinary["door"]["via"], ["steps"])
        self.assertEqual(level["door"]["reason"], "threshold_steps")
        self.assertFalse(level["door"]["points"])

    def test_reversed_jamb_order_and_world_transform_keep_surveyed_ends(self):
        root = scene()
        root.set("transform", "translate(10 5) rotate(90) scale(-1 1)")
        root[-1].set("data-door-axis", "4 0 2 0")
        door, = inspect_approaches(root)
        self.assertEqual(door.status, "ok")
        self.assertAlmostEqual(door.lead[-2][0], 14.3)
        self.assertAlmostEqual(door.lead[-2][1], 2.)

    def test_ground_below_cannot_hide_a_broken_or_narrow_flight(self):
        for points in (
            "1,-2.7 5,-2.3 5,-4.5 1,-4.1",  # missing seam
            "1,-2.5 5,-2.1 5,-4.5 1,-4.1",  # overlap
            "1,-2.6 5,-2.2 5,-4.5 1,-4.1 1,-3.6 2.6,-3.6 2.6,-3.4 1,-3.4",
        ):
            root = scene()
            root[3][0].set("points", points)
            door, = inspect_approaches(root)
            self.assertEqual(door.status, "gap")
            self.assertFalse(door.lead)

    def test_flight_requires_visible_references_and_walk_beyond_the_foot(self):
        for index, attribute, value in (
            (-1, "data-landing-ref", "elsewhere"),
            (-1, "data-flight-ref", "pad"),
            (2, "display", "none"),
            (3, "visibility", "hidden"),
            (3, "data-kind", "walk"),
            (0, "transform", "translate(0 3)"),
        ):
            root = scene()
            root[index].set(attribute, value)
            door, = inspect_approaches(root)
            self.assertNotEqual(door.status, "ok")
            self.assertFalse(door.lead)
