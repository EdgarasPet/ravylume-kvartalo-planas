"""Small drawings make it possible to audit the location as well as the count."""
import unittest
from xml.etree import ElementTree as ET

from map_engine.surface_quality import scan


def rect(key, x, width=2, kind="walk", fill="#bbb", height=3):
    return (f'<g data-object-id="{key}" data-kind="{kind}">'
            f'<rect x="{x}" width="{width}" height="{height}" fill="{fill}"/></g>')


def findings(*parts):
    root = ET.fromstring('<svg>' + ''.join(parts) + '</svg>')
    pins = []
    scan(root, lambda *args: pins.append(args))
    return pins


class TestSurfaceQuality(unittest.TestCase):
    def test_alternating_walk_return(self):
        from math import cos, sin, radians
        from shapely.geometry import LinearRing
        from map_engine.surface_quality import _reverse_turns

        def bend(directions):
            pts = [(-2, 0), (0, 0)]
            angle = 0
            for direction in directions:
                for _ in range(30):
                    angle += 3 * direction
                    x, y = pts[-1]
                    pts.append((x + .05*cos(radians(angle)), y + .05*sin(radians(angle))))
            return pts + [(pts[-1][0], 6), (-2, 6)]

        pts = bend([1, -1, 1])
        for ring in (pts, pts[::-1], pts[20:] + pts[:20]):
            self.assertEqual(len(list(_reverse_turns(LinearRing(ring)))), 1)
        for turns in ([1], [1, -1]):
            self.assertFalse(list(_reverse_turns(LinearRing(bend(turns)))))

    def test_buffer_repair_rotates_and_does_not_repeat(self):
        from shapely.affinity import rotate
        from shapely.geometry import Polygon
        from map_engine.planted_buffer import straighten

        strip = Polygon([(0,0),(1.5,0),(1.555,10),(0,10.1)])
        path = Polygon([(1.35,-2),(3.3,-2),(3.3,10),(1.5,10),(1.5,.8),(1.35,0)])
        for angle in (0, 4.3, 90, 161):
            grass = rotate(strip.reverse(), angle, origin=(0,0))
            walk = rotate(path, angle, origin=(0,0))
            lawn, fixed = straighten(grass, walk)
            self.assertAlmostEqual(lawn.intersection(fixed).area, 0)
            self.assertAlmostEqual(fixed.difference(walk).area, 0)
            self.assertAlmostEqual(walk.difference(lawn).area, fixed.area)
            self.assertIsNone(straighten(lawn, fixed))
        self.assertIsNone(straighten(strip, Polygon([(0,4),(4,4),(4,5),(0,5)])))
        self.assertIsNone(straighten(Polygon([(0,0),(1.5,0),(2,10),(0,10)]), path))

    def test_shared_buffer_report(self):
        grass = '<g data-object-id="a"><path fill="url(#surveyed-turf-819a78)" d="M0 0L1.5 0L1.555 10L0 10.1Z"/></g>'
        walk = '<g data-object-id="b"><path fill="url(#walkway-bond)" d="M1.35 -2L3.3 -2L3.3 10L1.5 10L1.5 .8L1.35 0Z"/></g>'
        self.assertIn("surface_buffer_intrusion", [f[0] for f in findings(grass, walk)])



    def test_exposed_drive_wedge_along_kerb(self):
        drive = rect('drive', 0, 4, 'drive')
        lawn = rect('grass', 0, 2, 'lawn')
        curb = '<g data-object-id="edge"><path fill="#74736c" d="M2.14 0L2.29 0L2.15 3L2 3Z"/></g>'
        def wedges(*items):
            return [pin for pin in findings(*items) if pin[0] == 'surface_lawn_strip']
        self.assertEqual(len(wedges(drive, lawn, curb)), 1)
        self.assertFalse(wedges(lawn, curb))
        self.assertFalse(wedges(drive, rect('grass', 0, 2.15, 'lawn'), curb))
        self.assertFalse(wedges(drive, lawn, rect('walk', 2, .15), curb))

    def test_gap_position_after_transform(self):
        out = findings('<g transform="translate(3 5)">', rect('walk', 0),
                       rect('road', 2.08, kind='road'), '</g>')
        self.assertEqual(len(out), 1)
        code, ids, x, y, _ = out[0]
        self.assertEqual((code, ids), ('surface_gap', ['road', 'walk']))
        self.assertAlmostEqual(x, 5.04)
        self.assertAlmostEqual(y, 6.5)

    def test_sliver_and_duplicate_paving(self):
        self.assertEqual(findings(rect('a', 0), rect('b', 1.91, kind='lawn'))[0][0],
                         'surface_overlap')
        self.assertFalse(findings(rect('a', 0), rect('b', 1.91)))
        self.assertFalse(findings(rect('a', 0), rect('b', .3, width=.65, kind='road')))

    def test_gap_occupied_by_kerb_or_fill(self):
        a, b = rect('a', 0), rect('b', 2.08, kind='cycleway')
        self.assertFalse(findings(a, b, rect('verge', 2, width=.08, kind='lawn')))
        self.assertFalse(findings(a, b, rect('rim', 2, .08, 'kerb', '#bcb9ae')))
        self.assertFalse(findings(a, b, '<g data-object-id="c"><path fill="none" '
                                  'd="M2.04 0 V3" stroke="#74736c" stroke-width=".15"/></g>'))

    def test_detached_walk_and_deliberate_separation(self):
        a, b = rect('a', 0), rect('b', 2.35)
        self.assertEqual([p[0] for p in findings(a, b)], ['surface_walk_break'])
        self.assertFalse(findings(a, b, rect('street', 2, .35, 'road')))
        self.assertFalse(findings(a, rect('b', 4)))
        # The disconnected sheet may come after the two connected ones.
        self.assertEqual(len(findings(rect('extension', -2), a, b)), 1)

    def test_unfinished_taper(self):
        cycle = ('<g data-object-id="c"><path fill="url(#site-finish-pavement-_23df846c)" '
                 'd="M2 0 L2.15 3 H4 V0 Z"/></g>')
        self.assertEqual(findings(rect('a', 0), cycle)[0][0], 'surface_gap')

    def test_ignore_hidden_and_unsupported_geometry(self):
        self.assertFalse(findings())
        for attr in ('display="none"', 'visibility="hidden"', 'clip-path="url(#local)"'):
            self.assertFalse(findings(rect('a', 0), f'<g {attr}>', rect('b', 2.05), '</g>'))
        self.assertFalse(findings(rect('a', 0), '<g data-object-id="b" data-kind="lawn">'
                                  '<path d="M2.05 0 Q3 2 2.05 3 H5 V0 Z" fill="green"/></g>'))

    def test_district_clip_and_evenodd_hole(self):
        self.assertFalse(findings('<defs><clipPath id="district"><circle cx="10" cy="10" r="2"/>'
                                  '</clipPath></defs><g clip-path="url(#district)">',
                                  rect('a', 0), rect('b', 2.05), '</g>'))
        ring = ('<g data-object-id="a"><path fill-rule="evenodd" fill="url(#walkway-bond)" '
                'd="M-2 -2 H8 V6 H-2Z M0 0 V3 H4 V0 Z"/></g>')
        self.assertTrue(findings(ring, rect('b', .08, 3.84, 'cycleway')))


if __name__ == '__main__':
    unittest.main()
