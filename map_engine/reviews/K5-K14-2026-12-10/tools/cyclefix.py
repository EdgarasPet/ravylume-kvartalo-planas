"""Rebuild the north cycle centre marking from both original kerb chains.
Only requires Shapely when preparing the request, not in the published viewer.
"""
import re
from shapely.geometry import LineString, Polygon, Point


NORTH='6d242168-1f4c-4bd2-b76e-ccdefe41ac69'
ANCHOR='2d3b36f6-a737-4f64-801a-ed30503a7f42'
NAME='k6-north-cycle-axis-20261210'

def coords(d):
    return [tuple(map(float,p)) for p in re.findall(r'[ML]([-0-9.]+) ([-0-9.]+)',d)]

def axis(d):
    pts=coords(d)
    assert pts[0]==pts[-1] and pts[1]==(24.199,183.056)
    end=pts.index((77.214,121.224))
    left=LineString(pts[1:end+1])
    right=LineString(pts[end+1:][::-1])
    def midpoint(p,q): return ((p.x+q.x)/2,(p.y+q.y)/2)
    n=round((left.length+right.length)/.32)
    middle=LineString([midpoint(left.interpolate(i/n,normalized=True),right.interpolate(i/n,normalized=True)) for i in range(n+1)])
    # A single normal in a sharp bend can meet two segments. Use closest hits
    # on the correct sides. Smooth tangents only, never move a boundary.
    for _ in range(4):
        result=[]
        for i in range(n+1):
            s=middle.length*i/n
            pt=middle.interpolate(s)
            a=middle.interpolate(max(0,s-1.15))
            b=middle.interpolate(min(s+1.15,middle.length))
            x,y=(b.y-a.y)/a.distance(b),(a.x-b.x)/a.distance(b)
            def sample(line,sign):
                hit=LineString([pt,(pt.x+sign*4*x,pt.y+sign*4*y)]).intersection(line)
                if hit.is_empty:return line.interpolate(i/n,normalized=True)
                if hit.geom_type=='MultiPoint':return min(hit.geoms,key=pt.distance)
                return hit
            result.append(midpoint(sample(left,1),sample(right,-1)))
        middle=LineString(result)
    return middle,left,right

def marks(d):
    middle,left,right=axis(d)
    pavement=Polygon(coords(d))
    assert pavement.is_valid and middle.is_simple
    n=21
    pitch=middle.length/n
    assert 3.8<pitch<4.15
    for i in range(n):
        s=(i+.5)*pitch
        p=middle.interpolate(s)
        a=middle.interpolate(s-.57); b=middle.interpolate(s+.57)
        u,v=(b.x-a.x)/a.distance(b),(b.y-a.y)/a.distance(b)
        # Refine station using the final stripe normal. End caps stay square.
        cross=LineString([(p.x-v*3,p.y+u*3),(p.x+v*3,p.y-u*3)])
        l,r=cross.intersection(left),cross.intersection(right)
        if l.geom_type=='Point' and r.geom_type=='Point' and not l.is_empty and not r.is_empty:
            p=Point((l.x+r.x)/2,(l.y+r.y)/2)
        segment=LineString([(p.x-u*.35,p.y-v*.35),(p.x+u*.35,p.y+v*.35)])
        assert pavement.contains(segment.buffer(.055,cap_style=2))
        yield segment

def build(root):
    objects={e.get('data-object-id'):e for e in root.iter() if e.get('data-object-id')}
    base=objects[NORTH][0]
    assert ANCHOR in objects and base.get('fill-opacity')=='1'
    d=base.get('d')
    assert base.get('fill')=='url(#site-finish-pavement-_23df846c)'
    bars=' '.join('M%.6f %.6f L%.6f %.6f'%(*s.coords[0],*s.coords[1]) for s in marks(d))
    content=(f'<g data-object-id="{NAME}" data-name="Šiaurinio dviračių tako vidurio brūkšniai" '
             'data-kind="surface-restoration" data-source-status="proposal" '
             f'data-source="Pradinės dangos {NORTH} skerspjūvių viduriai. Siūlomas ašies ženklinimas, vietoje nematuota." '
             'data-physical-role="paint-restoration-no-new-cycle-surface">'
             f'<path d="{d}" fill="{base.get("fill")}" fill-rule="evenodd" stroke="none"/>'
             f'<path d="{bars}" fill="none" stroke="#faf2dd" stroke-width="0.11" stroke-linecap="butt"/></g>')
    return [dict(op="add_object",object_id=NAME,before=ANCHOR,xml=content)]

