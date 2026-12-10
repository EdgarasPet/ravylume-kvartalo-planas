"""K5. Refinish the inside of shared concrete kerb ends in true metric units."""
from collections import defaultdict
import math,re
from xml.etree import ElementTree as ET
def _fmt(p):
    return ' '.join(f'{v:.7f}'.rstrip('0').rstrip('.') for v in p)
def _unit(x,y):
    n=math.hypot(x,y)
    return (x/n,y/n) if n>1e-9 else (0.,0.)
def _shift(p,v,l):
    return tuple(x+u*l for x,u in zip(p,v))
def build(root):
    groups=[n for n in root.iter() if n.get('data-object-id')]
    joints=defaultdict(list)
    for i,g in enumerate(groups):
        if len(g)!=2 or g[0].get('stroke') not in ('rgb(116, 115, 108)','#74736c') or g[1].get('stroke') not in ('rgb(188, 185, 174)','#bcb9ae'):continue
        d=g[0].get('d','')
        if not d or d!=g[1].get('d') or re.search('[^MLQ0-9 .-]',d):continue
        vals=list(map(float,re.findall(r'-?[0-9.]+',d)))
        pts=list(zip(vals[::2],vals[1::2]))
        is_k4=g[0].get('stroke-width')=='0.15' and g[0].get('stroke-linecap')=='round' and g[1].get('stroke-linecap')=='butt'
        for p,q in [(pts[0],pts[1]),(pts[-1],pts[-2])]:
            joints[p].append((i,_unit(q[0]-p[0],q[1]-p[1]),is_k4))
    # Explicitly approved areas are not inferred here. The patch engine checks
    # the exact painted footprint of every diagnostic stroke at each location.
    out=[]
    for p,segments in joints.items():
        if len(segments)<2 or not any(k for _,_,k in segments):continue
        if len(segments)==2:
            u,v=[s[1] for s in segments]
            dx,dy=_unit(u[0]-v[0],u[1]-v[1])
            if not dx and not dy: continue
            normal=(-dy,dx)
        else:
            normal=None
        # Bridge each tangent across the old cap. A disk alone would leave
        # a dark arc where the straight concrete joins a curved piece.
        paths = ' '.join(f'M{_fmt(_shift(p,v,.085))} L{_fmt(p)}' for _,v,_ in segments)
        out.append(f'<path d="{paths}" stroke="#bcb9ae" stroke-width="0.134" stroke-linecap="butt" fill="none"/>')
        out.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="0.067" fill="#bcb9ae"/>')
        if normal is not None:
            a,b=_shift(p,normal,-.066),_shift(p,normal,.066)
            out.append(f'<path d="M{_fmt(a)} L{_fmt(b)}" stroke="#74736c" stroke-width="0.018" stroke-linecap="butt" fill="none"/>')
    if not out:return []
    target=next(g for g in groups if g.get('data-object-id')=='entry-walk-west-kerb')
    r='<g data-object-id="k5-kerb-joints-20261210" data-name="Bendrosios bortelių siūlės" data-kind="surface-restoration" data-source="K4 bendri galai, 0,134 m paviršius ir 0,018 m skersinė siūlė" data-source-status="proposal">'+''.join(out)+'</g>'
    return [dict(op='add_object',object_id='k5-kerb-joints-20261210',xml=r,before=target.get('data-object-id'))]
