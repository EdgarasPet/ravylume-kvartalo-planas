"""Exercise parking consistency without needing historical IDs, the ledger or a browser."""
import importlib.util
import unittest
from xml.etree import ElementTree as ET

from map_engine.parking_quality import scan


def audit(data):
    findings = []
    scan(ET.fromstring(f'<svg><g clip-path="url(#district)">{data}</g></svg>'),
         lambda code, ids, x, y, message, **kw: findings.append((code, kw.get('severity'))))
    return findings


def row(*centres):
    parts = ['<g data-object-id="row"><path fill="url(#court-bond)" d="M0 0H15V5H0Z"/></g>']
    for i, x in enumerate(centres):
        parts.append(f'<g data-object-id="paint-{i}"><path fill="none" stroke="#faf4df" '
                     f'stroke-width="0.12px" d="M{x} 0L{x} 5"/></g>')
    return ''.join(parts)


@unittest.skipUnless(importlib.util.find_spec('shapely'), 'Install Shapely to run spatial QA')
class ParkingQualityTests(unittest.TestCase):
    def test_aisle_sliver_at_wall_and_flush_repair(self):
        lot = row(2.5, 5, 7.5, 10, 12.5)
        wall = '<g data-object-id="wall" data-kind="building"><path d="M15.5 0H21V5H15.5Z"/></g>'
        drive = '<g data-object-id="base"><path fill="url(#court-weave)" d="M0 0H15.5V5H0Z"/></g>'
        apron = '<g data-object-id="walk"><path fill="url(#walkway-bond)" d="M15 0H15.5V5H15Z"/></g>'
        self.assertEqual(audit(lot + wall + drive), [('parking.end_strip', None)])
        self.assertEqual(audit(lot + wall + drive + apron), [])
        self.assertEqual(audit(lot + drive), [])
        self.assertEqual(audit(lot + wall.replace('15.5', '18') + drive), [])

    def test_bonded_pavers_preserve_declared_use_and_legacy_rows(self):
        from map_engine.surface_quality import _sheets

        for kind, part, expected in (("", "", "parking"), ("parking", "", "parking"),
                                     ("paved-surface", "", "walk"),
                                     ("paved-surface", "parking-surface", "parking")):
            with self.subTest(kind=kind, part=part):
                root = ET.fromstring(f'<svg><g data-object-id="a" data-kind="{kind}">'
                                     f'<path data-part="{part}" fill="url(#court-bond)" '
                                     'd="M0 0H15V5H0Z"/></g></svg>')
                metrics = scan(root, lambda *args, **kwargs: self.fail(args))
                self.assertEqual(metrics["row_surfaces"], int(expected == "parking"))
                self.assertEqual([sheet.kind for sheet in _sheets(root, [])], [expected])

    def test_uniform_row_leaves_open_ends_alone(self):
        self.assertEqual(audit(row(2.5, 5, 7.5, 10, 12.5)), [])

    def test_missing_line_is_a_review_not_a_blocker(self):
        self.assertEqual(audit(row(2.5, 5, 10, 12.5)), [('parking.gap', None)])

    def test_double_paint(self):
        self.assertIn(('parking.duplicate', None), audit(row(2.5, 5, 5, 7.5, 10)))

    def test_misaligned_and_short_separators(self):
        source = row(2.5, 5, 7.5, 10, 12.5)
        self.assertIn(('parking.paint', None), audit(source.replace('L5 5', 'L5 3')))
        self.assertIn(('parking.angle', None), audit(source.replace('L5 5', 'L5.8 5')))

    def test_explicit_overlapping_bays_and_capacity(self):
        parts = '<path data-part="bay-surface" d="M0 0H5V2.5H0Z"/>'
        result = audit(f'<g data-object-id="R" data-bay-count="3">{parts}{parts}</g>')
        self.assertIn(('parking.overlap', 'error'), result)
        self.assertIn(('parking.capacity', 'error'), result)

    def test_reference_geometry_and_reservations_are_excluded(self):
        data = row(2.5, 5, 10, 12.5)
        self.assertEqual(audit(f'<defs>{data}</defs>'), [])
        self.assertEqual(audit(f'<g transform="translate(1 1)">{data}</g>'), [])
        self.assertEqual(audit('<g data-object-id="access" data-use="accessible-reservation" '
                               'data-bay-count="1"><path data-part="bay-surface" '
                               'd="M0 0H8V5H0Z"/></g>'), [])
