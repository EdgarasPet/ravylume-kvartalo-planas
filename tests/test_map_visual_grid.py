"""District coverage and pixel classification without launching Chrome."""
import unittest
from importlib.util import find_spec

from scripts.audit_visual_grid import cameras, folder, sample_pixels, western_grid


class CameraGridTest(unittest.TestCase):
    def test_west_mask_includes_join_but_excludes_blank_corner(self):
        import numpy as np
        poses, mask = western_grid((52.879, 218.075, 100))
        self.assertEqual(len(poses), 100)
        bg = [32, 43, 45]
        image = np.full((180, 180, 3), 130, dtype="uint8")
        image[25:28, 20:22] = bg
        self.assertIsNone(sample_pixels(image, poses["r00c00"], mask, bg))
        image[120:123, 130:132] = bg
        self.assertEqual(sample_pixels(image, poses["r00c00"], mask, bg)["pixels"], 6)
        image[:] = 130
        image[90, 90] = bg
        self.assertEqual(sample_pixels(image, [-56, 209, 18, 18], mask, bg)["pixels"], 1)

    def test_metric_coverage_and_neighbour_overlap(self):
        poses = cameras(52.879, 218.075, 100)
        self.assertEqual(len(poses), 169)
        self.assertEqual(poses["r00c00"], [-52, 113, 18, 18])
        for i in range(13):
            for j in range(12):
                x, y, w, h = poses[f"r{i:02}c{j:02}"]
                self.assertEqual(w, h)
                self.assertEqual(poses[f"r{i:02}c{j+1:02}"][0], x + w - 2)

    def test_keep_reports_out_of_the_site(self):
        for name in ["..", "../public", "bad/name", "a\\b"]:
            with self.assertRaises(ValueError):
                folder(name)

    @unittest.skipUnless(find_spec("numpy"), "Install NumPy for pixel QA")
    def test_ignore_mask_and_overlap_but_find_a_small_interior_gap(self):
        import numpy as np
        bg = [32, 43, 45]
        canvas = np.full((180, 180, 3), 130, dtype="uint8")
        canvas[5:9, 80:90] = bg
        canvas[20, 20] = bg
        pose = [0, 0, 18, 18]
        self.assertIsNone(sample_pixels(canvas, pose, (9, 9, 9), bg))
        canvas[80:82, 90:93] = bg
        issue = sample_pixels(canvas, pose, (9, 9, 9), bg)
        self.assertEqual(issue["pixels"], 6)
        self.assertEqual(issue["area_m2"], .06)
        self.assertEqual(issue["bounds"], [9.05, 8.05, 9.25, 8.15])
