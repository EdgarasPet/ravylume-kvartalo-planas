"""West stand tests use synthetic elevations and no GIS connection."""

import unittest
from xml.etree import ElementTree as ET

import numpy as np
from shapely import box

from map_engine import extension_trees as west
from map_engine.geometry import element_bounds
from map_engine.zones import _linear_paths


def returns():
    x, z = np.mgrid[-4:4:0.16, -4:4:0.16]
    x, z = x.ravel(), z.ravel()
    ground = np.column_stack((x, z, np.full(x.shape, 74), np.full(x.shape, 2)))
    high = np.column_stack((x, z, 85 - 0.3 * np.hypot(x, z), np.full(x.shape, 5)))
    return np.vstack([ground, high])


def stem(**kw):
    return {
        "id": 7,
        "name": "Beržas Karpotasis",
        "kind": "same",
        "x": 0,
        "z": 0,
        "gx": 0.2,
        "gz": 0,
        "height": 11,
        **kw,
    }


class ExtensionTrees(unittest.TestCase):
    def setUp(self):
        self.svg = ET.Element("svg")
        self.lawn = box(-5, -5, 5, 5) - box(1, -3, 2, 3)

    def test_one_rectangular_inventory_owns_overlap_and_northern_tip(self):
        frame = b"""<svg><metadata>{"coordinateSystem":"LKS94 / EPSG:3346",
                   "units":"meters","origin":[0,0],"center":[0,0]}</metadata></svg>"""

        # A central pair appears in all four discs. The north-east stem is
        # outside a single 100 m disc. Its two possible matches remain ambiguous.
        def layer(points):
            return {
                "geometryType": "esriGeometryPoint",
                "spatialReference": {"wkid": 3346},
                "features": [
                    {
                        "geometry": {"x": x, "y": y},
                        "attributes": {
                            "OBJECTID": i,
                            "Zeldinio_rusis": "Juodalksnis",
                            "Aukštis": 8,
                            "Skersmuo": 22,
                            "Invent_data": None,
                        },
                    }
                    for i, (x, y) in enumerate(points)
                ],
            }

        data = {
            "bounds": [-102, -102, 102, 102],
            "layers": [
                layer([(0, 0), (80, 78)]),
                layer([(0, 0), (80.1, 78), (79.9, 78)]),
            ],
        }
        rows = west._inventory(frame, data)
        self.assertEqual(
            sorted((r["id"], r["kind"]) for r in rows), [(0, "same"), (1, "amb")]
        )
        data["bounds"][0] += 1
        with self.assertRaises(ValueError):
            west._inventory(frame, data)

    def test_surveyed_stem_stays_on_site_and_all_art_uses_lawn_cut(self):
        group, stats = west._draw(self.svg, self.lawn, [stem()], returns())
        self.assertEqual(stats["species"], {"Beržas karpotasis": 1})
        # Both the catalogue and zone checker require native visible shapes.
        self.assertIsNone(group.find(".//use"))
        self.assertIsNotNone(element_bounds(group))
        paint = group.find(f'./g[@clip-path="url(#{west.CLIP})"]')
        tree = paint.find("./g[@data-tree-key]")
        self.assertEqual(tree.get("transform"), "translate(0.00 0.00)")
        self.assertIsNotNone(paint.find("./path[@data-canopy-relief]"))
        cut = group.find("./defs/clipPath/path")
        self.assertEqual(cut.get("clip-rule"), "evenodd")
        self.assertEqual(len(_linear_paths(cut.get("d"))), 2)
        self.svg.append(group)
        _again, stats = west._draw(self.svg, self.lawn, [stem()], returns())
        self.assertEqual(stats["trees"], 0)
        self.assertEqual(stats["review_on_lawn"], {"already-rendered": 1})

    def test_no_invented_trunks_on_a_path_or_from_unconfirmed_pairs(self):
        split = self.lawn - box(1, -5, 2, 5)
        for sample in [
            [],
            [stem(x=1.5)],
            [stem(gx=2.1)],
            [stem(kind="amb")],
            [stem(height=32)],
        ]:
            with self.subTest(sample=sample):
                group, stats = west._draw(self.svg, split, sample, returns())
                self.assertEqual(stats["trees"], 0)
                self.assertEqual(stats["lawn_fragments_with_relief"], 2)
                self.assertIsNone(group.find(".//*[@data-tree-key]"))
                self.assertEqual(len(group.findall(".//*[@data-rv-leaves]")), 2)
                self.assertNotIn(
                    "surveyed-turf", ET.tostring(group, encoding="unicode")
                )

    def test_isolated_clumps_share_material_but_keep_their_own_light_and_holes(self):
        oak = "M0 0L5 0L5 5L0 5Z"
        opening = "M1 1L2 1L2 2L1 2Z"
        other = "M10 0L15 0L15 5L10 5Z"
        self.assertEqual(
            list(west._clumps(oak + opening + other)), [oak + opening, other]
        )

    def test_reject_stale_cloud_or_out_of_survey_ground(self):
        with self.assertRaises(ValueError):
            west._check(returns())
        with self.assertRaises(ValueError):
            west.planting(self.svg, box(45, 122, 67, 144))
        cloud = returns()
        empty, stats = west._draw(
            self.svg, self.lawn, [stem()], cloud[cloud[:, 3] == 2]
        )
        self.assertIsNone(empty)
        self.assertEqual(stats["trees"], 0)
