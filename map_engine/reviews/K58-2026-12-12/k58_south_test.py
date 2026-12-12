"""Small independent regression fixtures for the K58 fill audit."""
from pathlib import Path
import sys
import unittest

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from k58_south_gaps import audit
from k58_south import narrow_voids


class PaintedAreaTest(unittest.TestCase):
    def measure(self, content, **kwargs):
        return audit(('<svg xmlns="http://www.w3.org/2000/svg">'
                      '<defs><clipPath id="district"><rect width="8" height="8"/></clipPath>'
                      '<rect width="8" height="8"/></defs>'
                      '<g clip-path="url(#district)">' + content + '</g></svg>').encode(), **kwargs)

    def test_isolated_gaps_sorted_and_filtered(self):
        drawing = '<path fill-rule="evenodd" d="M0 0 H8 V8 H0 Z M1 1 H2 V2 H1 Z M3 3 H6 V5 H3 Z"/>'
        report = self.measure(drawing)
        self.assertEqual([g["area_m2"] for g in report["gaps"]], [6., 1.])
        self.assertEqual(report["gaps"][0]["bounds"], [3., 3., 6., 5.])
        self.assertEqual(self.measure(drawing, minimum=2)["count"], 1)
        self.assertEqual(self.measure(drawing + '<polygon points="1,1 2,1 2,2 1,2"/>')["count"], 1)

    def test_clip_applies_to_fill_and_hidden_objects_do_not_paint(self):
        drawing = ('<clipPath id="west"><rect width="4" height="8"/></clipPath>'
                   '<rect width="8" height="8" clip-path="url(#west)"/>'
                   '<g display="none"><rect width="8" height="8"/></g>')
        self.assertEqual(self.measure(drawing)["count"], 1)
        east = '<g transform="translate(4 0)"><rect width="4" height="8"/></g>'
        self.assertEqual(self.measure(drawing + east)["count"], 0)

    def test_suggest_narrow_internal_holes_only(self):
        path = ("M0 0 H8 V8 H0 Z M1 1 H2 V1.01 H1 Z M3 3 H6 V5 H3 Z "
                "M9 9 H10 V9.01 H9 Z")
        self.assertEqual(len(narrow_voids(path)), 1)


if __name__ == "__main__":
    unittest.main()
