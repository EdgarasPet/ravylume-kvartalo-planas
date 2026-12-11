"""Check the reference crossing and every guidance strip against the walking surface."""
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from shapely import Point, union_all

from map_engine.geometry import IDENTITY, compose, parse_transform
from map_engine.surface_quality import _shape, _sheets

MAP = Path(__file__).resolve().parents[1] / "planas" / "map.svg"


def fields_by_route(node, routes, matrix=IDENTITY, route_id=None, fill=None):
    matrix = compose(matrix, parse_transform(node.get("transform")))
    if node.get("data-kind") == "pedestrian-guidance":
        route_id = node.attrib["data-object-id"]
        routes[route_id] = []
    fill = node.get("fill", fill)
    if route_id and fill and fill != "none":
        shape = _shape(node, matrix)
        if shape is not None:
            routes[route_id].append(shape)
    for child in node:
        fields_by_route(child, routes, matrix, route_id, fill)


class GuidanceTests(unittest.TestCase):
    def test_walk_surface_and_reference_endpoints(self):
        drawing = ET.parse(MAP).getroot()
        routes = {}
        fields_by_route(drawing, routes)
        pavement = [sheet.shape for sheet in _sheets(drawing, []) if sheet.kind == "walk"]

        self.assertIn("maxima-west-crossing-guidance", routes)
        for key, fields in routes.items():
            with self.subTest(route=key):
                self.assertTrue(fields, "No drawn guidance surface")
                route = union_all(fields)
                self.assertEqual(route.geom_type, "Polygon", "A break separates route sections")
                ground = union_all([area for area in pavement if route.intersects(area)])
                self.assertLess(route.difference(ground).area, .0001, "Strip extends off the walkway")

        reference = union_all(routes["maxima-west-crossing-guidance"])
        # Observed yellow paving beside the crossing and at the covered approach, in map metres.
        for anchor in (Point(-9.65, 238.95), Point(20.30, 241.00)):
            with self.subTest(position=anchor.wkt):
                self.assertTrue(reference.covers(anchor))
