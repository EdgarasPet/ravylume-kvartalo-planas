import unittest
from xml.etree import ElementTree as ET
from map_engine.path_widths import profiles
from map_engine.quality import audit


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

    def test_junction_step_uses_nearby_measurements_and_names_both_sides(self):
        root = self.corridor("M0 2 L4 2")
        root.append(ET.fromstring('''<g data-object-id="c">
            <path d="M4 3 L8 3" stroke="#74736c" stroke-width=".15"/></g>'''))
        steps = [step for row in profiles(root) if row['edge'] == 'a'
                 for step in row['width_steps']]
        self.assertEqual(len(steps), 1)
        step = steps[0]
        self.assertAlmostEqual(step['at'][0], 4, delta=.2)
        self.assertEqual((step['before'], step['after']), (2, 3))
        self.assertEqual((step['opposite_before'], step['opposite_after']), ('b', 'c'))

        report = audit(ET.tostring(root))
        items = [i for i in report["issues"] if i["code"] == "surface.walk_width_step"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["objects"], ["a", "b", "c"])
        self.assertEqual(items[0]["severity"], "review")

    def test_gradual_taper_or_isolated_notch_is_not_a_sustained_step(self):
        for path in ('M0 2 L8 3', 'M0 2 L3.7 2 L3.7 3 L4.3 3 L4.3 2 L8 2'):
            with self.subTest(path=path):
                result = profiles(self.corridor(path))
                self.assertTrue(result)
                self.assertFalse(any(row['width_steps'] for row in result))
