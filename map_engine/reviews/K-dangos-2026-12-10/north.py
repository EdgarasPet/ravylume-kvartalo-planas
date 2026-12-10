"""Read-only K3 check. From project root: python map_engine/reviews/K-dangos-2026-12-10/north.py planas/map.svg"""
import json
import math
import sys
from pathlib import Path
from dataclasses import replace

sys.path.insert(0, str(Path.cwd()))
from map_engine import zones as z
from map_engine.geometry import IDENTITY

APRON = '8703e884-32d7-42e3-9f62-5c9d0535a1b4'
LANE = '15b4fdd6-9d78-43ba-855b-3f20d017f720'
EXTRA = '0b2d2031-7f0c-4a94-ad33-d7ab243d17cf'
OLD = 'd314fb7c-67f5-4526-926e-05ec0702a9e9'
ANCHOR = 'dd0cb4de-ad6e-456a-9030-a479e8527443'
NEW = 'k3-north-asphalt-restoration-20261210'
FILL = 'url(#site-finish-pavement-_234c5c64)'
KERBS = ['de7ad722-389f-4089-a96e-03e9dbacf27d', '870d495e-9f70-4a79-8ecc-8c9ec22c081c',
         'db8f9e03-e603-4f2f-a1b7-09198684a31a', '7d7cf078-47ac-4f80-8fdd-0ea1be64b1e0']
EPS = 1e-8


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def records(doc, owner):
    return [r for r in doc.records if r.owner == owner]


def scan(doc, poly):
    """Resolve conservative overlaps for screen strokes at the wider of both test scales."""
    overlaps, excluded = set(), set()
    for r in doc.records:
        if r.owner == NEW:
            continue
        if r.style.get('vector-effect') == 'non-scaling-stroke':
            if r.style.get('stroke', 'none') != 'none':
                require(r.matrix == IDENTITY, r.owner)
            width = z._number(r.style.get('stroke-width', '1')) / 3.6
            r = replace(r, style=dict(r.style, **{'vector-effect': 'none', 'stroke-width': str(width)}))
        sh = z._shape(r)
        if not sh or not z._shape_intersects(sh, poly):
            continue
        if r.owner == '267159c3-5fa7-4ecb-9237-4b5a52f8a1cf':
            # This large compound road's conservative outer rectangle spans the district.
            parts = z._linear_paths(r.element.get('d'))
            require(r.style['fill-rule'] == 'evenodd' and r.style['stroke'] == 'none'
                    and r.matrix == IDENTITY, r.owner)
            require(sum(z._point_inside(poly[0], ring, EPS) for ring, _ in parts) % 2 == 0,
                    'unexpected road fill')
            for ring, closed in parts:
                require(closed and not z._point_inside(ring[0], poly, EPS), 'road subpath')
                if z.bbox_intersects(z._bbox(ring), z._bbox(poly)):
                    require(not any(z._intersections(*ab, *cd, EPS) for ab in z._edges(ring)
                                    for cd in z._edges(poly)), 'road edges')
            excluded.add(r.owner)
        elif r.owner == 'caa10ecd-cda3-408a-92e9-64e0a85ac4bd':
            # The remote quadratic is contained in the convex hull of its three points.
            require(r.element.get('d') == 'M24.382 178.767 Q35.227 167.107 44.816 154.818'
                    and r.matrix == IDENTITY, r.owner)
            hull = [(24.382, 178.767), (35.227, 167.107), (44.816, 154.818)]
            require(not z._polygons_overlap(poly, hull, EPS) and
                    min(z._segment_distance(*p, *q, EPS) for p in z._edges(poly)
                        for q in z._edges(hull)) > sh.radius, 'remote quadratic')
            excluded.add(r.owner)
        else:
            overlaps.add(r.owner)
    require(overlaps == {LANE, APRON, EXTRA, OLD, *KERBS}, sorted(overlaps))
    return dict(records=len(doc.records), at_px_per_m=3.6, relevant_owners=sorted(overlaps),
                excluded_enclosures=sorted(excluded))


def check_k3(doc, scan_layers=True):
    group = doc.objects[NEW]
    require(group.get('data-kind') == 'surface-restoration' and group.get('data-source-status') == 'proposal'
            and group.get('data-source-centreline-ids') == OLD and len(group) == 1, 'metadata')
    outline, core = records(doc, OLD)
    fill, = records(doc, NEW)
    require(core.order+1 == fill.order and fill.order+1 == records(doc, ANCHOR)[0].order,
            'expected immediate insertion')
    require(outline.element.get('d') == core.element.get('d') == 'M46.317 177.269 L37.204 187.02'
            and all(r.style['vector-effect'] == 'non-scaling-stroke' for r in (outline, core))
            and [r.style['stroke-width'] for r in (outline, core)] == ['5.4px', '3.1px'], 'source line')
    require(doc.ids[FILL[5:-1]].get('patternUnits') == 'userSpaceOnUse', 'coordinate system')
    require(fill.style['fill'] == FILL and fill.style['stroke'] == 'none'
            and fill.effects == (('clip-path', 'url(#district)'),), 'pattern')
    require(all(r.matrix == IDENTITY and r.visible and r.opacity == 1 for r in [fill]),
            'visible world coordinates')
    ((poly, closed),) = z._linear_paths(fill.element.get('d'))
    require(closed, 'open overlay')
    poly = z._simple_polygon(poly)
    a, b = (37.204, 187.02), (46.317, 177.269)
    length = math.dist(a, b)
    ux, uy = (b[0]-a[0])/length, (b[1]-a[1])/length

    def xy(s, t):
        return a[0]+s*ux-t*uy, a[1]+s*uy+t*ux

    def local(p):
        dx, dy = p[0]-a[0], p[1]-a[1]
        return dx*ux+dy*uy, -dx*uy+dy*ux

    require(all(-.95-EPS <= s <= length+.95+EPS and abs(t) <= 1.1+EPS
                for s, t in map(local, poly)), 'finite band')
    crossings = sorted(t*length for c, d in z._edges(poly) for t in z._intersections(a, b, c, d, EPS))
    require(len(crossings) == 2 and .555 < crossings[0] < .556 and .166 < length-crossings[1] < .167,
            'only two cuts on the common line')
    sides, clearances = [], []
    for owner in (LANE, APRON):
        record, = records(doc, owner)
        require(record.matrix == IDENTITY and record.style['fill'] == FILL and
                record.style['fill-rule'] == 'evenodd' and record.effects == fill.effects, owner)
        ((ring, closed),) = z._linear_paths(record.element.get('d'))
        edges = [(u, v) for u, v in z._edges(ring) if u != v]
        require(closed and sum({u, v} == {a, b} for u, v in edges) == 1, 'exact shared edge')
        others = [(u, v) for u, v in edges if {u, v} != {a, b}]
        require(not any(z._point_inside(u, poly, EPS) for edge in others for u in edge), 'enclosed edge')
        clearances.append(min(z._segment_distance(*u, *v, EPS) for u in z._edges(poly) for v in others))
        sides.append([z._point_inside(xy(length/2, t), ring, EPS, strict=True) for t in (-.1, .1)])
    # The common chord splits the simple overlay into two connected caps. No other
    # boundary enters either cap, so the interior-side tests establish full containment.
    require(sides == [[True, False], [False, True]] and min(clearances) > .069999, 'asphalt union')
    throat = [xy(x, y) for x, y in [(2.2,-1), (length-2.2,-1), (length-2.2,1), (2.2,1)]]
    require(all(z._segment_inside(*edge, poly, EPS) for edge in z._edges(throat)),
            'full-width center coverage')
    return dict(area_m2=abs(z._area(poly)), common_m=length, central_span_m=length-4.4,
                central_half_width_m=1., source_outer_half_width_m_at_3_6=2.7/3.6,
                source_outer_half_width_m_at_30=2.7/30, source_axis_cuts_m=crossings,
                clearance_m=clearances, interior_sides=sides,
                paint_scan=scan(doc, poly) if scan_layers else None)


if __name__ == '__main__':
    path = Path(sys.argv[1] if len(sys.argv) > 1 else 'planas/map.svg')
    print(json.dumps(check_k3(z._Document(path.read_bytes())), indent=2))
