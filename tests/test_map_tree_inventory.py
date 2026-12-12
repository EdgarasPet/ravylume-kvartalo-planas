"""Municipal tree matching must also work in CI without a network or local captures."""

import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from map_engine.tree_inventory import CACHE, _refresh, inventory


SVG = b"""<svg xmlns="http://www.w3.org/2000/svg"><metadata>{
"units":"meters", "coordinateSystem":"LKS94 / EPSG:3346",
"origin":[200,500], "center":["10","20"]}</metadata></svg>"""


def points(*records):
    features = []
    for oid, x, y in records:
        features.append({
            "geometry": {"x": x, "y": y},
            "attributes": {"OBJECTID": oid, "Zeldinio_rusis": " Liepa ", "Aukštis": 8,
                           "Skersmuo": 24, "Invent_data": None, "Pastabos": "not for export"},
        })
    return {"geometryType": "esriGeometryPoint", "features": features,
            "spatialReference": {"wkid": 2600, "latestWkid": 3346}}


class InventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def pair(self, trees, survey):
        data = dict(bounds=[108, 378, 312, 582], layers=[trees, survey])
        (self.work / CACHE).write_text(json.dumps(data), encoding="utf-8")
        return inventory(SVG, work=self.work)

    def test_registration_precision_dates_and_order(self):
        trees = points((1, 210, 480), (2, 220, 481), (3, 210, 580), (4, 210, 581.01))
        trees["features"][0]["attributes"]["Invent_data"] = 0
        survey = points((10, 211.000001, 480), (20, 221, 481), (30, 210, 580))
        rows = self.pair(trees, survey)
        self.assertEqual([(r["id"], r["kind"]) for r in rows],
                         [(3, "same"), (2, "same"), (1, "rev")])
        self.assertEqual((rows[1]["x"], rows[1]["z"], rows[1]["gx"], rows[1]["gz"]),
                         (20, 19, 21, 19))
        self.assertIsNone(rows[1]["year"])
        self.assertEqual(rows[2]["year"], 1970)
        self.assertEqual(rows[1]["name"], "Liepa")
        self.assertNotIn("not for export", str(rows))
        for layer in (trees, survey):
            layer["features"].reverse()
        self.assertEqual(rows, self.pair(trees, survey))

    def test_ties_reverse_candidates_and_close_neighbours_are_ambiguous(self):
        trees = points((1, 210, 480), (2, 220, 480), (3, 221.5, 480),
                       (4, 230, 480), (5, 230.3, 480))
        survey = points((10, 210.5, 480), (11, 209.5, 480), (20, 220.75, 480),
                        (30, 229.2, 480), (31, 231.1, 480))
        rows = self.pair(trees, survey)
        self.assertEqual([r["kind"] for r in rows], ["amb"] * 5)
        self.assertEqual((rows[0]["near"], rows[0]["gid"]), (2, 11))
        self.assertEqual((rows[1]["second"], rows[1]["others"]), (2, [3]))
        self.assertEqual((rows[-1]["second"], rows[-1]["close"]), (1, [4]))
        survey["features"].reverse()
        self.assertEqual(rows, self.pair(trees, survey))

    def test_outside_disc_can_block_a_false_positive(self):
        rows = self.pair(points((1, 310, 480), (2, 311.8, 480)), points((10, 310.9, 480)))
        self.assertEqual([(r["id"], r["kind"], r["second"]) for r in rows], [(1, "amb", 2)])

    def test_invalid_or_incomplete_sources_fail_closed(self):
        tree = points((1, 210, 480))
        for invalid in [dict(tree, spatialReference={"wkid": 4326}),
                        dict(tree, exceededTransferLimit=True),
                        dict(tree, geometryType="esriGeometryPolygon"),
                        points(), points((2, float("nan"), 480)),
                        points((2, 210, 480), (2, 212, 480))]:
            with self.assertRaises(ValueError):
                self.pair(tree, invalid)
        with self.assertRaises(ValueError):
            inventory(SVG.replace(b"3346", b"4326"), work=self.work)
        with self.assertRaises(ValueError):
            inventory(SVG.replace(b"200", b"300"), work=self.work)

    @patch("map_engine.tree_inventory.urlopen")
    def test_network_opt_in_and_failed_refresh_preserves_both_samples(self, fetch):
        with self.assertRaises(FileNotFoundError):
            inventory(SVG, work=self.work)
        fetch.assert_not_called()
        tree, survey = points((1, 210, 480)), points((2, 210, 480))
        fetch.side_effect = [io.BytesIO(json.dumps(data).encode())
                             for data in (tree, survey, tree, {"error": {"code": 500}})]
        _refresh(SVG, work=self.work)
        self.assertNotIn("not for export", (self.work / CACHE).read_text(encoding="utf-8"))
        url = fetch.call_args_list[1].args[0].full_url
        self.assertEqual(parse_qs(urlparse(url).query)["outFields"], ["OBJECTID"])
        original = inventory(SVG, work=self.work)
        self.assertEqual(original[0]["kind"], "same")
        with self.assertRaises(ValueError):
            _refresh(SVG, work=self.work)
        self.assertEqual(inventory(SVG, work=self.work), original)
        self.assertEqual(fetch.call_count, 4)
