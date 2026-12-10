"""Propose tangent fillets only on shared, straight-sided two-arm corners.

Distances are in plan metres. The result is a draft, never an instruction to
change an entrance, a protected boundary or a surveyed construction radius.
"""
from collections import defaultdict
from math import acos, ceil, cos, degrees, dist, tan
import re
from xml.etree import ElementTree as ET

from .kerb_repair import _pair

VERTEX = re.compile(r'([ML])(-?[\d.]+) (-?[\d.]+)')


def fillet(a, b, c, radius):
    """Sample one circular arc. Keep adjacent cuts disjoint, even on short arms."""
    def unit(p):
        return tuple((x-y)/dist(p, b) for x, y in zip(p, b))

    if min(dist(a,b), dist(c,b)) < .4 or radius <= 0:
        return []
    u, v = unit(a), unit(c)
    angle = acos(max(-1, min(1, -sum(x*y for x,y in zip(u,v)))))
    if not 5 < degrees(angle) < 78:
        return []
    cut = min(radius*tan(angle/2), .46*min(dist(a,b), dist(c,b)))
    w = cos(angle/2)
    steps = 2*ceil(degrees(angle)/4)
    arc = []
    for i in range(steps+1):
        t = i/steps
        s = 1-t
        arc.append(tuple(round(z+cut*(s*s*x+t*t*y)/(s*s+2*s*t*w+t*t), 8)
                         for z,x,y in zip(b,u,v)))
    return arc


def propose(data, protected=()):
    """Match explicit M/L paths, including reversed and cyclic polygon rings."""
    arms, uses = defaultdict(list), defaultdict(list)
    changes = defaultdict(dict)
    groups = {n.get('data-object-id'): n for n in ET.fromstring(data).iter()
              if n.get('data-object-id')}
    following = dict(zip(groups, list(groups)[1:]))
    for key, group in groups.items():
        if (pair := _pair(group)) and group[1].get('stroke') in ('#bcb9ae', 'rgb(188, 185, 174)'):
            if pair[0].count('L') == 1 and not re.search('[CQ]', pair[0]):
                a, b = [p for _,p in pair[1]]
                arms[a].append((key, b, True))
                arms[b].append((key, a, False))
        for i, node in enumerate(group):
            d = node.get('d', '')
            for m in VERTEX.finditer(d):
                uses[tuple(map(float, m.groups()[1:]))].append((key, i, m))

    audit, inlays, footprints = [], defaultdict(list), {}
    for b, edges in arms.items():
        if len(edges) != 2 or edges[0][0] == edges[1][0]:
            continue
        (left, a, _), (right, c, _) = edges
        faces = [(k,i,m) for k,i,m in uses[b] if k not in (left,right)]
        if any(k in protected for k,_,_ in uses[b]):
            continue
        if len(faces) < 2:
            continue
        paints = {groups[k][i].get('fill','') for k,i,m in faces}
        if 'url(#walkway-bond)' not in paints or len(paints) != 2:
            continue
        road = 'url(#site-finish-pavement-_2362717a)' in paints
        bike = 'url(#site-finish-pavement-_23df846c)' in paints
        grass = any(f.startswith(('url(#surveyed-turf-', 'url(#site-finish-lawn-')) for f in paints)
        if not (road or bike or grass):
            continue
        arc = fillet(a,b,c,8 if road else 6 if bike else 1.25)
        if not arc:
            continue
        pending = []
        for k,i,m in faces:
            node = groups[k][i]
            d = node.get('d')
            if (node.get('fill') == 'none' or node.get('transform') or groups[k].get('transform')
                    or not re.fullmatch(r'[MLZ0-9. \-]+', d)):
                break
            if node.get('fill-rule') == 'evenodd' and d.count('M') > 1:
                if k not in following or 'turn-inlays-' + k in groups:
                    break
            sub = d[d.rfind('M',0,m.start()+1):d.find('Z',m.start())]
            ring = [tuple(map(float, v.groups()[1:])) for v in VERTEX.finditer(sub)]
            if ring and ring[0] == ring[-1]:
                ring.pop()
            if ring.count(b) != 1 or len(ring) < 3 or 'Z' not in d[m.start():]:
                break
            j = ring.index(b)
            prev, nxt = ring[j-1], ring[(j+1)%len(ring)]
            def aligned(p,q):
                # Imported points are rounded to millimetres. Compare the
                # two rays at the cut, without moving their far endpoints.
                cut = dist(arc[0],b)
                if dist(p,b) < cut or not cut:
                    return False
                def contact(r):
                    return tuple(z + (x-z)*cut/dist(r,b) for x,z in zip(r,b))
                return dist(contact(p),contact(q)) <= .0015
            if aligned(prev,a) and aligned(nxt,c):
                seq = arc
            elif aligned(prev,c) and aligned(nxt,a):
                seq = arc[::-1]
            else:
                break
            if j == 0 and len(list(VERTEX.finditer(sub))) > len(ring) and m[1] == 'L':
                seq = seq[:1]
            pending.append((k,i,m,seq))
        else:
            for index,(k,_,start) in enumerate(edges):
                half = arc[len(arc)//2:] if index else arc[:len(arc)//2+1][::-1]
                for i in (0,1):
                    matches = list(VERTEX.finditer(groups[k][i].get('d')))
                    pending.append((k,i,matches[0 if start else -1],half if start else half[::-1]))
            # A district-wide even-odd sheet can span protected buildings.
            # Cut a separate local piece between the two old rays and the
            # shared arc, in the material that grows into the return.
            for k,i,m,seq in pending:
                node = groups[k][i]
                if node.get('fill-rule') == 'evenodd' and node.get('d').count('M') > 1:
                    if len(seq) > 1:
                        from .surface_quality import _shape, IDENTITY
                        from shapely.geometry import Polygon
                        if (k,i) not in footprints:
                            footprints[k,i] = _shape(node, IDENTITY)
                        wedge = Polygon([b] + seq)
                        fill = node.get('fill')
                        if footprints[k,i].covers(wedge.representative_point()):
                            fill = next(iter(paints - {fill}))
                        path = 'M' + ' L'.join(f'{x:.8f} {y:.8f}' for x,y in [b]+seq) + ' Z'
                        inlays[k].append(f'<path fill="{fill}" d="{path}"/>')
                    continue
                chars = ' L'.join(f'{x:.8f} {y:.8f}' for x,y in seq)
                changes[k,i][m.start()] = (m.end(), m[1]+chars)
            audit.append((b, 'road' if road else 'cycle' if bike else 'lawn', dist(b,arc[len(arc)//2])))
    ops = []
    for (k,i), edits in sorted(changes.items()):
        d = groups[k][i].get('d')
        for start,(end,value) in sorted(edits.items(),reverse=True):
            d = d[:start]+value+d[end:]
        ops.append(dict(op='set_attributes',object_id=k,target=[i],attributes={'d':d}))
    for k, paths in inlays.items():
        uid = 'turn-inlays-' + k
        before = following[k]
        xml = (f'<g data-object-id="{uid}" data-kind="surface-restoration" '
               'data-name="Bendrų posūkių dangos" data-source-status="proposal" '
               'data-source="Tarp ankstesnės kraštinės ir bendro lanko. Projektinė forma.">'
               + ''.join(paths) + '</g>')
        ops.append(dict(op='add_object', object_id=uid, before=before, xml=xml))
    return ops, audit


def request(data, protected=()):
    ops, audit = propose(data, protected)
    return {"title": "Bendros gatvės, vejos, takų ir bortų kreivės",
            "reason": f"{len(audit)} posūkių. Spinduliai projektiniai. Patikrinti prieigas ir zonų ribas.",
            "operations": ops}
