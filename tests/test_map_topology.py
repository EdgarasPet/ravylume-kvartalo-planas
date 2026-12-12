"""Shared-edit regressions. Independent touching corners must not follow."""
import unittest

from map_engine.patches import _build
from map_engine.topology import Topology, expand_request


def scene(extra="", walk="M0 0 L2 0 L2 4 L0 4 Z"):
    return f"""<svg xmlns="http://www.w3.org/2000/svg">
    <g data-object-id="walk" data-kind="walk"><path fill="url(#walkway-bond)" d="{walk}"/></g>
    <g data-object-id="green" data-kind="lawn"><path fill="#858585" d="M2 4 L2 0 L4 0 L4 4 Z"/></g>
    <g data-object-id="rim">
      <path d="M2 0 L2 4" stroke="#74736c" fill="none"/>
      <path d="M2 0 L2 4" stroke="#bcb9ae" fill="none"/>
    </g>{extra}</svg>""".encode()


def move(a=(2, 0), b=(2.1, 0), owner="walk"):
    return {"object_id": owner, "from": a, "to": b}


class TestSharedEdges(unittest.TestCase):
    def test_isolated_wedge_is_not_a_kerb_or_a_real_approach(self):
        svg = b"""<svg><g data-object-id="drive" data-kind="drive">
        <path fill="#555" d="M0 0 H10 V6 H0Z"/></g>
        <g data-object-id="thin" data-kind="walk"><path fill="#aaa" d="M2 0 L2.014 0 L2 2.5Z"/></g>
        <g data-object-id="broad" data-kind="walk"><path fill="#aaa" d="M4 0 L4.2 0 L4 2.5Z"/></g>
        <g data-object-id="other" data-kind="walk"><path fill="#aaa" d="M12 0 L12.01 0 L12 2Z"/></g>
        </svg>"""
        [wedge] = Topology(svg, {}).stray_walks()
        self.assertEqual(wedge["object_id"], "thin")
        self.assertAlmostEqual(wedge["width_m"], .014, places=6)
        edge = b'<g data-object-id="rim"><path d="M2 0 V2.5" stroke="#74736c"/></g>'
        self.assertFalse(Topology(svg.replace(b"</svg>", edge+b"</svg>"), {}).stray_walks())

    def test_patch_rebuild_preserves_pair_and_detached_vertex(self):
        svg = scene('<g data-object-id="independent" data-kind="road">'
                    '<polygon points="2,0 1,-1 3,-1" fill="#333"/></g>')
        request = dict(title="demo", reason="paired", shared_moves=[move()])
        proposed = expand_request(svg, {}, request)
        self.assertNotIn("operations", request)
        self.assertEqual(["green", "rim", "walk"], proposed["shared_impact"]["objects"])
        candidate, changes = _build(svg, proposed)
        self.assertEqual(len(changes), 4)
        self.assertEqual(candidate.count(b"2.1 0"), 4)
        self.assertIn(b'points="2,0 1,-1 3,-1"', candidate)
        self.assertEqual(len(Topology(candidate, {}).shared), 1)
        self.assertEqual(expand_request(svg, {}, request), proposed)

    def test_guards(self):
        graph = Topology(scene(), {})
        for moves in ([move(), move(b=(2.15, 0), owner="green")],
                      [move(b=(2, 4))], [move(b=(6, 2))], [move(b=(1, float("nan")))],
                      [move(a=(2.00001, 0))], [move(owner="unknown")]):
            with self.subTest(moves=moves), self.assertRaises(ValueError):
                graph.expand(moves)
        self.assertEqual(graph.expand([move(b=(2, 0))]), ([], {}))
        with self.assertRaises(ValueError):
            expand_request(scene(), {}, dict(shared_moves=[move()], operations=[]))

    def test_lock_or_subdivision_stops_whole_change(self):
        for svg, registry in [
                (scene(), {"zones": [{"enforcement": "required", "protected_object_ids": ["green"]}]}),
                (scene('<g data-object-id="split"><path fill="none" stroke="#74736c" d="M2 0 L2 2 L2 4"/></g>'), {}),
                (scene('<g data-object-id="new" data-kind="parking"><path fill="#999" d="M2 0 L2 4 L4 4 L4 0 Z"/></g>'), {})]:
            with self.assertRaises(ValueError):
                Topology(svg, registry).expand([move()])

    def test_rigid_parking_and_markings(self):
        svg = scene().replace(b'data-kind="lawn"', b'data-kind="parking"').replace(
            b'L4 4 Z"/>', b'L4 4 Z"/><path stroke="#faf4df" d="M2 2 L4 2" fill="none"/>')
        svg = svg.replace(b'</svg>', b'<g data-object-id="far">'
                          b'<path stroke="#74736c" d="M4 0 L4 4" fill="none"/></g></svg>')
        moves = [move((x, y), (x+.1, y), "green") for x in (2, 4) for y in (0, 4)]
        ops, _ = Topology(svg, {}).expand(moves)
        self.assertIn("M2.1 2 L4.1 2", [op["attributes"]["d"] for op in ops])

    def test_nearby_only_and_unknown_curve(self):
        svg = scene('<g data-object-id="beyond" data-kind="road">'
                    '<path d="M60 100 L90 90 L90 120 Z" fill="#555"/></g>'
                    '<g data-object-id="curve"><path d="M2 0 Q1 3 2 4" stroke="#74736c" fill="none"/></g>')
        graph = Topology(svg, {})
        self.assertEqual(graph.skipped["curve_or_compound"], 1)
        _, impact = graph.expand([move()])
        self.assertLess(impact["checked_parts"], impact["total_parts"])
        self.assertNotIn("beyond", impact["neighbours"])
