import unittest
from math import dist
from xml.etree import ElementTree as ET

from map_engine import patches, shared_turns


def kerb(key, d):
    paths = ''.join(f'<path fill="none" stroke="{colour}" stroke-width="{width}" d="{d}"/>'
                    for colour, width in [('#74736c', '.15'), ('#bcb9ae', '.134')])
    return f'<g data-object-id="{key}">{paths}</g>'.replace('width=".', 'width="0.')


def drawing(extra=''):
    return ('<svg xmlns="http://www.w3.org/2000/svg">' + kerb('a', 'M-4 0 L0 0') + kerb('b', 'M4 4 L0 0') + extra +
            '<g data-object-id="p"><path fill="url(#walkway-bond)" d="M0 0 L4 4 L-4 4 L-4 0 L0 0 Z"/></g>'
            '<g data-object-id="q"><path fill="url(#surveyed-turf-1)" d="M4 4 L0 0 L-4 0 L4 -4 Z"/></g></svg>').encode()


class SharedTurns(unittest.TestCase):
    def test_circular_and_reversible(self):
        a, b, c = (-4,0), (0,0), (4,4)
        arc = shared_turns.fillet(a,b,c,1)
        self.assertGreater(len(arc), 10)
        self.assertEqual(arc, shared_turns.fillet(c,b,a,1)[::-1])
        for pt in arc:
            self.assertAlmostEqual(dist(pt, (arc[0][0],1)), 1)
        self.assertFalse(shared_turns.fillet(a,b,(0,5),1))
        self.assertFalse(shared_turns.fillet(a,b,(.1,.1),1))

    def test_reversed_surfaces_and_cyclic_closure(self):
        src = drawing()
        req = shared_turns.request(src)
        self.assertEqual(len(req['operations']), 6)
        result, records = patches._build(src, req)
        slow = src
        for op, record in zip(req['operations'], records):
            slow, change = patches._operation(slow, op)
            self.assertEqual(change, record)
        self.assertEqual(slow, result)
        self.assertEqual(shared_turns.propose(result), ([], []))
        a,b,p,q = ET.fromstring(result)
        self.assertEqual(a[0].get('d'), a[1].get('d'))
        self.assertEqual(b[0].get('d'), b[1].get('d'))
        def pts(n):
            return [m.groups()[1:] for m in shared_turns.VERTEX.finditer(n.get('d'))]
        self.assertEqual(pts(p[0])[0], pts(p[0])[-1])
        self.assertEqual(pts(p[0])[:-4], pts(q[0])[1:-2][::-1])
        self.assertEqual(pts(a[0])[-1], pts(b[0])[-1])

    def test_no_branch_or_unmatched_move(self):
        for src in [drawing(kerb('c','M0 0 L0 5')), drawing().replace(b'L-4 0 L4', b'L-4 2 L4')]:
            self.assertEqual(shared_turns.propose(src), ([], []))

    def test_protected_and_compound_paving(self):
        self.assertEqual(shared_turns.propose(drawing(), {'p'}), ([], []))
        src = drawing().replace(b'd="M0 0 L4 4 L-4', b'fill-rule="evenodd" d="M6 6 L7 6 L7 7 Z M0 0 L4 4 L-4')
        req = shared_turns.request(src)
        self.assertEqual(req['operations'][-1]['op'], 'add_object')
        self.assertNotIn('p', [op['object_id'] for op in req['operations']])
        result, _ = patches._build(src, req)
        self.assertEqual(shared_turns.propose(result), ([], []))
