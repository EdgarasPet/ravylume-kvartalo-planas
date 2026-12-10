"""One tangent fillet per survey corner, resampled once for all shared boundaries."""
import math,re
from shapely.geometry import Polygon,LineString
from shapely.ops import unary_union
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'K5-K14-2026-12-10'/'tools'))
import cyclefix
def fmt(p):return ' '.join(f'{x:.6f}'.rstrip('0').rstrip('.') for x in p)
def path(ps):return 'M'+' L'.join(map(fmt,ps))
def build(root):
 g={e.get('data-object-id'):e for e in root.iter() if e.get('data-object-id')}
 cycle=g[cyclefix.NORTH][0]
 walk='cf44fbd4-fd5a-41d1-acfc-0a056753e987'
 axis=g[cyclefix.NAME]
 pts=cyclefix.coords(cycle.get('d'))
 edges={}
 for seq in [pts[pts.index((65.08,134.246)):pts.index((77.214,121.224))+1],pts[pts.index((79.948,121.929)):pts.index((63.305,139.294))+1]]:
    cuts={}
    for a,b,c in zip(seq,seq[1:],seq[2:]):
        ba,bc=math.dist(b,a),math.dist(b,c)
        t=min(.48*ba,.48*bc,.90)
        x,y=[tuple(q+t*(r-q)/l for q,r in zip(b,p)) for p,l in [(a,ba),(c,bc)]]
        def quad(f):return tuple(round((1-f)**2*u+2*(1-f)*f*v+f**2*w,6) for u,v,w in zip(x,b,y))
        cuts[b]=[quad(i/16) for i in range(17)]
    for a,b in zip(seq,seq[1:]):
        q=cuts.get(a,[a])[8:] if a in cuts else [a]
        q+=cuts.get(b,[b])[:9]
        edges[a,b]=q;edges[b,a]=q[::-1]
 def curve(d):
    ps=cyclefix.coords(d)
    out=[]
    for a,b in zip(ps,ps[1:]):out.extend(edges.get((a,b),[a,b])[:-1])
    return path(out+[edges.get((a,b),[a,b])[-1]])+(' Z' if d.endswith('Z') else '')
 ops=[]
 def put(k,i,d):ops.append(dict(op='set_attributes',object_id=k,target=[i],attributes={'d':d}))
 old=[cycle.get('d'),g[walk][0].get('d')]
 new=list(map(curve,old))
 a,b=[Polygon(cyclefix.coords(d)).buffer(0) for d in old]
 c,e=[Polygon(cyclefix.coords(d)).buffer(0) for d in new]
 delta=a.union(b).symmetric_difference(c.union(e)).area
 print('Boundary change',delta,'overlap change',c.intersection(e).area-a.intersection(b).area,'offset',a.boundary.hausdorff_distance(c.boundary))
 assert delta<1e-7 and abs(c.intersection(e).area-a.intersection(b).area)<1e-7
 assert a.boundary.hausdorff_distance(c.boundary)<.11
 for k,d in zip([cyclefix.NORTH,walk,cyclefix.NAME],[*new,new[0]]):put(k,0,d)
 bars=' '.join('M%.6f %.6f L%.6f %.6f'%(*s.coords[0],*s.coords[1]) for s in cyclefix.marks(new[0]))
 put(cyclefix.NAME,1,bars)

 # Shared metric surface. Repaint only the paved side of this edge within
 # the existing pedestrian surface, never a protected anchor or a grass verge.
 for side,(start,stop) in enumerate([((65.08,134.246),(77.214,121.224)),((79.948,121.929),(63.305,139.294))]):
    line=LineString(cyclefix.coords(curve(path(pts[pts.index(start):pts.index(stop)+1]))))
    band=e.intersection(line.buffer(.28,cap_style=2,join_style=1))
    if band.geom_type=='MultiPolygon':band=max(band.geoms,key=lambda part:part.area)
    assert band.geom_type=='Polygon' and not band.interiors
    assert band.difference(e).area<1e-8 and band.intersection(c).area<1e-8
    k='north-paver-transition-'+str(side)
    xml=(f'<g data-object-id="{k}" data-name="Trinkelių ir tako sandūra {side+1}" data-kind="surface-restoration" data-source-status="proposal" data-source="Esamų dangų bendras kraštas, grafinė apdaila tik šaligatvio viduje.">'
         f'<path d="{path(list(band.exterior.coords))} Z" fill="url(#walkway-bond)" stroke="none"/>'
         f'<path d="{path(list(line.coords))}" stroke="#856b5d" stroke-width="0.022" stroke-linecap="butt" stroke-linejoin="round" fill="none"/></g>')
    ops.append(dict(op='add_object',object_id=k,before=cyclefix.NAME,xml=xml))
 return ops
