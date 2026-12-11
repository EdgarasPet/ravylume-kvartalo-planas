import unittest
from xml.etree import ElementTree as ET
from map_engine.path_widths import profiles


class WidthTests(unittest.TestCase):
    def corridor(self, other, material="walk"):
        return ET.fromstring(f'''<svg>
          <g data-object-id="surface" data-kind="{material}">
            <rect x="0" y="0" width="8" height="4" fill="#bbb"/>
          </g>
          <g data-object-id="a"><path d="M0 0 L8 0" stroke="#74736c" stroke-width=".15"/></g>
          <g data-object-id="b"><path d="{other}" stroke="#74736c" stroke-width=".15"/></g>
        </svg>''')

    def test_parallel_taper_and_missing_walk(self):
        values = profiles(self.corridor('M8 2 L0 2'))
        self.assertEqual(len(values), 2)
        self.assertTrue(all(v['minimum'] == v['maximum'] == 2 for v in values))
        self.assertGreater(profiles(self.corridor('M0 2 L8 3'))[0]['variation'], .8)
        self.assertFalse(profiles(self.corridor('M0 2 L8 2', 'road')))
        self.assertFalse(profiles(self.corridor('M4 0 L4 3')))

    def test_curved_pair(self):
        root = self.corridor("M0 2 Q4 4 8 2")
        root[1][0].set('d', 'M0 0 Q4 2 8 0')
        results = profiles(root)
        self.assertTrue(results)
        self.assertTrue(all(1.6 < v['minimum'] <= v['maximum'] <= 2.01 for v in results))
