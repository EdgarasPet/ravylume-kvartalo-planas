"""K11 – a single parametric P stem/bowl for the two existing symbols."""
import re
import math

def build(root):
    ids=('j-parking-east-20261210','j-cycle-mark-20261210')
    groups={n.get('data-object-id'):n for n in root.iter() if n.get('data-object-id') in ids}
    ops=[]
    for key in ids:
        group=groups[key]
        idx,mark=next((i,n) for i,n in enumerate(group) if n.get('data-part')=='parking')
        pts=[complex(float(a),float(b)) for a,b in re.findall(r'[ML]([0-9.]+) ([0-9.]+)',mark.get('d'))]
        assert len(pts)==9 and mark.get('fill')=='none'
        # Preserve position and type size. Two mirrored quarter-ellipses
        # tangent to the horizontal strokes replace six polygon segments.
        foot,origin,top=pts[:3]
        u=(top-origin)/abs(top-origin)
        v=1j*u
        width=abs(top-origin)
        h=abs(pts[-1]-origin)
        radius=max(((p-top)/u).real for p in pts[3:-1])
        k=4*(math.sqrt(2)-1)/3
        def f(z):return f'{z.real:.8f} {z.imag:.8f}'
        def p(x,y):return f(top+u*(x*radius)+v*(y*h/2))
        d=(f'M{f(foot)} L{f(origin)} L{f(top)} '
           f'C{p(k,0)} {p(1,1-k)} {p(1,1)} '
           f'C{p(1,1+k)} {p(k,2)} {p(0,2)} L{f(origin+v*h)}')
        assert abs(abs(foot-origin)/width-2.31)<.02
        ops.append(dict(op='set_attributes',object_id=key,target=[idx],attributes={'d':d}))
    return ops
