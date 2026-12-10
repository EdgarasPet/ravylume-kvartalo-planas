"""Read-only K2 asphalt audit. Run from repository root with a map SVG argument."""
from dataclasses import replace
from pathlib import Path
import json
import math
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY

ROAD = '267159c3-5fa7-4ecb-9237-4b5a52f8a1cf'
LANE = '15b4fdd6-9d78-43ba-855b-3f20d017f720'
CASES = {
    'south': (ROAD, '1e35016f-1918-45bb-9f9d-36ba749f9208',
              (1.161, 258.218), (46.127, 261.431), .10, .30),
    'nw': ('b6a6c298-0344-4b7e-837a-ed3eb0a0d3f4', LANE,
           (19.966, 196.751), (24.528, 201.039), .45, .10),
    'court': (ROAD, 'court-redesign-west-road-edge',
              (60.92, 291.992), (62.759, 271.847), 1., 1.),
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def paint_at_4px(r):
    if r.style.get('vector-effect') == 'non-scaling-stroke':
        if r.style.get('stroke', 'none') != 'none':
            require(r.matrix == IDENTITY, r.key)
        width = z._number(r.style.get('stroke-width', '1')) / 4
        r = replace(r, style=dict(r.style, **{'vector-effect': 'none', 'stroke-width': str(width)}))
    return z._shape(r)


def inside(p, parts, rule):
    hits = [ring for ring, _ in parts if z._point_inside(p, ring, 1e-8)]
    if rule == 'evenodd':
        return len(hits) % 2 == 1
    # Nonzero case: a single simple outer ring is hit here, never a hole.
    require(rule == 'nonzero' and len(hits) <= 1, 'compound winding')
    for ring in hits:
        simple = [v for i, v in enumerate(ring) if not i or ring[i-1] != v]
        if simple[-1] == simple[0]:
            simple.pop()
        z._simple_polygon(simple)
    return bool(hits)


def check_asphalt(doc, names=CASES):
    all_paint = [paint_at_4px(r) for r in doc.records]
    result = {}
    for name in names:
        left, right, a, b, d, e = CASES[name]
        oid = 'k2-' + name + '-asphalt-underpaint-20261210'
        group = doc.objects[oid]
        require(group.get('data-kind') == 'graphic-detail' and
                group.get('data-source-status') == 'proposal' and
                group.get('data-render-role') == 'surface-underpaint', oid)
        fill = 'url(#site-finish-pavement-_' + ('234c5c64' if name == 'nw' else '2362717a') + ')'
        require(doc.ids[fill[5:-1]].get('patternUnits') == 'userSpaceOnUse', 'pattern phase')
        def record(owner):
            r, = [r for r in doc.records if r.owner == owner]
            require(r.visible and r.opacity == 1 and r.matrix == IDENTITY and
                    r.effects == (('clip-path', 'url(#district)'),), owner)
            return r
        u, v, art = map(record, (left, right, oid))
        require(art.order < u.order < v.order, 'underpainting order')
        require(art.style['stroke'] == fill and art.style['fill'] == 'none' and
                art.style['stroke-linecap'] == 'butt' and art.style['stroke-linejoin'] == 'round' and
                art.style.get('vector-effect', 'none') == 'none' and
                float(art.style['stroke-width']) == .12, 'paint')
        ((axis, closed),) = z._linear_paths(art.element.get('d'))
        p, q = axis
        require(not closed and all(z._point_segment_distance(pt, a, b) < 1e-8 for pt in axis) and
                abs(math.dist(p, a)-d) < 1e-8 and abs(math.dist(q, b)-e) < 1e-8, 'axis and setbacks')
        # No nonshared boundary can enter the closed radius-.06 corridor.
        # Consequently one interior test in each half suffices for its entire length.
        nx, ny = .03*(b[1]-a[1])/math.dist(a, b), .03*(a[0]-b[0])/math.dist(a, b)
        tests = [((p[0]+q[0])/2+sign*nx, (p[1]+q[1])/2+sign*ny) for sign in (-1, 1)]
        sides, gap = [], math.inf
        for r in [u, v]:
            require(r.style['fill'] == fill and r.style['stroke'] == 'none' and
                    float(r.style.get('fill-opacity', '1')) == 1, 'original surface')
            parts = z._linear_paths(r.element.get('d'))
            require(all(closed for _, closed in parts), 'open boundary')
            edges = [(c, t) for ring, _ in parts for c, t in z._edges(ring) if c != t]
            require(sum({c, t} == {a, b} for c, t in edges) == 1, 'shared edge')
            gap = min(gap, min(z._segment_distance(p, q, c, t, 1e-8) - .06
                               for c, t in edges if {c, t} != {a, b}))
            sides.append([inside(pt, parts, r.style['fill-rule']) for pt in tests])
        require(sorted(sides) == [[False, True], [True, False]] and gap > .03, 'interior clearance')
        # Conservative enclosures can include clips, cutouts and stroke joins. Earlier
        # layers must never contain a marking. All later paint stays above the repair.
        hits = [r for r, sh in zip(doc.records, all_paint) if sh and r.owner not in (left, right, oid)
                and z._shapes_overlap(all_paint[art.order], sh)]
        earlier = sorted({r.owner for r in hits if r.order < art.order})
        later = sorted({r.owner for r in hits if r.order > art.order})
        first_gap = None
        for r in hits:
            if r.order >= art.order:
                continue
            require(name == 'south' and r.owner == '60887bca-f47c-4a6a-a0de-451a0daabefc'
                    and r.matrix == IDENTITY and r.style['fill-rule'] == 'evenodd'
                    and r.style['fill'] == 'url(#walkway-bond)' and r.style['stroke'] == 'none',
                    'unexpected earlier layer')
            parts = z._linear_paths(r.element.get('d'))
            require(all(closed for _, closed in parts) and not inside(p, parts, 'evenodd'),
                    'unexpected earlier fill')
            first_gap = min(z._segment_distance(p, q, c, t, 1e-8) - .06
                            for ring, _ in parts for c, t in z._edges(ring))
            require(first_gap > .15, 'earlier ground clearance')
        result[name] = dict(shared_m=math.dist(a, b), graphic_m=math.dist(p, q),
                            earlier_walk_clearance_m=first_gap,
                            other_edge_clearance_m=gap, interior_sides=sides,
                            tested_records=len(all_paint), earlier_envelopes=earlier,
                            later_envelopes=later)
    return result


if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'planas/map.svg')
    print(json.dumps(check_asphalt(z._Document(path.read_bytes()), sys.argv[2:] or CASES), indent=2))
