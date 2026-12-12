"""Exercise parking consistency without needing historical IDs, the ledger or a browser."""
import importlib.util
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from map_engine.drawing import make_request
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

    def test_missing_terminal_separator_requires_two_full_bays_on_row_surface(self):
        for centres in ((2.5, 5, 7.5, 10), (5, 7.5, 10, 12.5)):
            self.assertEqual(audit(row(*centres)), [('parking.end_gap', None)])
        apron = row(2.5, 5, 7.5, 10).replace('H15V5', 'H15V2H12.5V5')
        self.assertEqual(audit(apron), [])
        drive = '<g data-object-id="base"><path fill="url(#court-weave)" d="M0 0H25V5H0Z"/></g>'
        self.assertEqual(audit(row(2.5, 5, 7.5, 10, 12.5) + drive), [])

    def test_terminal_cut_is_detected_with_and_without_outer_stripe(self):
        for end in ((), (14.94,)):
            data = row(2.5, 5, 7.5, 10, 12.5, *end)
            # Both stripes retain their full lengths over a recessed edge.
            data = data.replace('H15V5', 'H15V5H14.8V3H12.7V5')
            self.assertEqual(audit(data), [('parking.end_depth', None)])

    def test_single_parallel_bay_uses_outer_paint_edges_and_excludes_aprons(self):
        data = ('<g data-object-id="parallel" data-proposal-count="1" '
                'data-proposal-bay-width="2.20" data-proposal-bay-depth="6.50">'
                '<path fill="url(#court-bond)" d="M0 0H10V2.2H0Z"/>'
                '<path fill="#faf4df" d="M.6 .08H.72V2.12H.6Z M6.98 .08H7.10V2.12H6.98Z"/></g>')
        self.assertEqual(audit(data), [])
        self.assertEqual(audit(data.replace('6.50', '7.00')), [('parking.dimensions', None)])
        self.assertEqual(audit(data.replace('2.20', '2.50')), [('parking.dimensions', None)])
        self.assertEqual(audit(data.replace('M6.98 .08H7.10V2.12H6.98Z', '')), [('parking.count', None)])

    def test_parallel_pair_measures_each_pitch_at_shared_mark_and_checks_full_width(self):
        middle = 'M7.94 .08H8.06V2.12H7.94Z'
        data = ('<g data-object-id="pair" data-proposal-count="2" '
                'data-proposal-bay-width="2.20" data-proposal-bay-depth="7.00">'
                '<path fill="url(#court-bond)" d="M0 0H16V2.2H0Z"/>'
                f'<path fill="#faf4df" d="M1 .08H1.12V2.12H1Z {middle} M14.88 .08H15V2.12H14.88Z"/></g>')
        self.assertEqual(audit(data), [])
        self.assertEqual(audit(data.replace(middle, '')), [('parking.count', None)])
        # A shifted centre divider changes two bays even with an unchanged total.
        shifted = data.replace(middle, 'M8.14 .08H8.26V2.12H8.14Z')
        self.assertEqual(audit(shifted), [('parking.dimensions', None)] * 2)
        shallow = data.replace('H16V2.2H0', 'H16V2.2H14.2V1.6H9V2.2H0')
        self.assertEqual(audit(shallow), [('parking.dimensions', None)])

    def test_drawn_diagonal_rows_include_outer_bars_and_exclude_rear_stripe(self):
        registry = {"materials": [{"id": "parking-pavers", "definition_ids": ["court-bond"]}]}
        svg = ET.fromstring('<svg><defs><pattern id="court-bond"/></defs></svg>')
        for count in (1, 2, 6):
            with self.subTest(count=count), patch("map_engine.drawing._read_sources", return_value=(registry, svg)):
                spec = dict(type="parking-row", id="diagonal", name="Diagonal", source="fixture",
                            center=[1, 2], angle=-48.4, count=count, depth=5.1,
                            footprint=[[-20, -20], [20, -20], [20, 20], [-20, 20]])
                group = ET.fromstring(make_request(".", spec)["operations"][0]["xml"])
                self.assertEqual(audit(ET.tostring(group, encoding="unicode")), [])
                group.remove(group[1])
                self.assertIn(('parking.count', None), audit(ET.tostring(group, encoding="unicode")))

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
