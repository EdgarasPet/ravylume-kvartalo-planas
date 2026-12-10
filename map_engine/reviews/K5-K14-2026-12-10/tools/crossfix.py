"""K6: preserve measured stripe endpoints and remove the cycle-side overpaint."""
from copy import deepcopy
import math
import re
import xml.etree.ElementTree as ET

CROSS='4e877112-1378-410e-8bc4-0b7aeb477a77'
RESTORE='g-north-cycle-full-union-restoration-20261209'
STRIPES=['paint-'+t for t in (
    'e94b69c1-6622-5253-a47b-3af7b1bea99a','129c7397-9589-5848-8cf1-62b9aa2fa6ed',
    'c16f54b9-567c-53a4-ae7f-cabc0f09dd51','63993a9f-7356-589b-8416-0d7350de6159',
    '0254ade8-8937-57ea-be2a-be2fe88ca965','0ea40afc-adf5-5d47-b8bc-29a6c84970eb',
    'f92d270f-19ac-55c3-8244-1f3355390a3d')]
def points(node):
    d=node.attrib['d']
    assert not re.search('[^MLZ0-9. -]',d)
    pts=[(float(x),float(y)) for x,y in re.findall(r'[ML](-?[0-9.]+) (-?[0-9.]+)',d)]
    if pts[-1]==pts[0]:pts.pop()
    return pts
def path(pts):
    return 'M'+' L'.join(f'{x:.10f} {y:.10f}' for x,y in pts)+' Z'
def trim(pts,a,b,gap=.035):
    # Clip the original seven polygons against one shared offset half-plane.
    vx,vy=b[0]-a[0],b[1]-a[1]
    norm=math.hypot(vx,vy)
    def offset(p):return ((p[1]-a[1])*vx-(p[0]-a[0])*vy)/norm-gap
    out=[]
    for p,q in zip(pts,pts[1:]+pts[:1]):
        f,h=offset(p),offset(q)
        if f>=0:out.append(p)
        if (f>=0)!=(h>=0):
            t=f/(f-h)
            out.append(tuple(u+t*(v-u) for u,v in zip(p,q)))
    assert len(out)==4 and sum(abs(offset(p))<1e-8 for p in out)==2
    return out
def build(root):
    groups={n.get('data-object-id'):n for n in root.iter() if n.get('data-object-id')}
    guard=deepcopy(groups[RESTORE])
    p,q=points(guard[0]),points(guard[1])
    cross=points(groups[CROSS][0])
    assert [p[1],q[2],q[5],p[9]]==cross
    assert cross[2:]==[(26.186,184.722),(21.744,189.479)]
    ops=[]
    for key in STRIPES:
        d=path(trim(points(groups[key][0]),cross[3],cross[2]))
        ops.append(dict(op='set_attributes',object_id=key,target=[0],attributes={'d':d}))
    # Reuse only the exterior of the two G patches and actual crossing.
    # This one polygon removes transverse seams without enlarging the path.
    patch=guard[0]
    patch.set('d',path(p[1:10]+q[5:]+q[:3]))
    patch.set('data-restoration-for',' '.join([patch.get('data-restoration-for'),guard[1].get('data-restoration-for'),CROSS]))
    guard[:]=[patch]+[n for n in guard if n.get('data-paint-id') and n.get('data-paint-id') not in STRIPES]
    assert len(guard)==3
    guard.attrib.pop('data-restoration-half-width-m',None)
    guard.set('data-name','Šiaurinio dviračių kirtimo vientisas paviršius')
    guard.set('data-source','G dangų išoriniai kraštai ir esamas kirtimas. Vienas grafinis paviršius be skersinių siūlių. Perėjos dažų 0,035 m atitraukimas yra grafinis. Prieigų aukščiai netikrinti.')
    for n in guard.iter():n.tag=n.tag.split('}')[-1]
    ops.append(dict(op='replace_object',object_id=RESTORE,xml=ET.tostring(guard,encoding='unicode')))
    return ops
