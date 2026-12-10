"""K12. Run from repository root: python map_engine/reviews/K5-K14-2026-12-10/tools/pedestrian.py [path/to/candidate.svg]
Re-evaluate archived G representative sweeps on actual supplied SVG paint geometry.
No edits. Requires shapely >=2.0. Does not infer grade or building interiors.
"""
from pathlib import Path
import sys,json,hashlib,math
from xml.etree import ElementTree as ET
from shapely.geometry import Polygon,LineString,GeometryCollection,Point
from shapely.ops import unary_union
from shapely.affinity import translate
from shapely.validation import make_valid
sys.path.insert(0,str(Path.cwd()))
from map_engine.zones import _linear_paths
archive=Path('map_engine/reviews/G-pedestrian-network-2026-12-09')
cross=json.loads((archive/'crossings-results.json').read_bytes())['zebra_links']['north']
bc=json.loads((archive/'b-c-corridor-results.json').read_bytes())
src=Path(sys.argv[1] if len(sys.argv)>1 else 'planas/map.svg').read_bytes()
root=ET.fromstring(src)
objects={n.get('data-object-id'):n for n in root.iter() if n.get('data-object-id')}
def shape(owner,i=0):
    obj=objects[owner]
    n=obj[i]
    assert not obj.get('transform') and not n.get('transform') and n.tag.endswith('path')
    assert n.get('fill')!='none'
    q=GeometryCollection()
    for pts,closed in _linear_paths(n.get('d')):
        assert closed
        part=make_valid(Polygon(pts))
        q=q.symmetric_difference(part) if n.get('fill-rule')=='evenodd' else q.union(part)
    return q
testing={}
def test(name,pts,floor,tol=.000001):
    sweep=LineString(pts).buffer(.3001,quad_segs=64)
    residual=sweep.difference(floor)
    testing[name]=dict(distance_m=LineString(pts).length,axis=pts,raw_outside_m2=residual.area,
        pass_at_tolerance=bool(floor.buffer(tol).covers(sweep)),tolerance_m=tol)
a,b=[shape(x) for x in cross['approach_floor_owners']]
road=shape('15b4fdd6-9d78-43ba-855b-3f20d017f720')
stripes=[shape(i.split('/leaf/')[0]) for i in cross['stripe_leaf_ids']]
red=shape('4e877112-1378-410e-8bc4-0b7aeb477a77')
hull=unary_union(stripes).convex_hull
r=list(hull.minimum_rotated_rectangle.exterior.coords)
l,u,v=max((math.dist(x,y),x,y) for x,y in zip(r,r[1:]))
x,y=((v[i]-u[i])/l*.75 for i in (0,1))
band=unary_union([hull,translate(hull,x,y),translate(hull,-x,-y)]).convex_hull
domain=a.union(b).union(road.intersection(band))
test('north_zebra',cross['proof']['points'],domain,.001)
floors=['0ea6d938-7237-47b3-8bc0-5c4300b9941d','be351347-ce0f-419a-9a55-614a2d6ddb37',
        'dc3c85e0-f973-4783-b145-e10d2d42c757','b6da09d3-911d-42a4-a7bc-9226d20337d6',
        'maxima-return-ramp-deck','maxima-covered-entry-apron','walk-south-outside-0',
        'facade-paving-south-walk-0','stage-b-north-pedestrian-link']
domain=unary_union([shape(s) for s in floors]+[shape('stage-b-north-pedestrian-link',1)])
for name in ['c_west_covered_entry_to_ramp','c_west_covered_entry_to_north_walk','c_south_ramp_to_outer_walk','c_south_outer_to_east','c_door19_to_b_head','c_door21_to_b_head','b_north_link']:
    test(name,bc['routes'][name]['points'],domain)
# Revisit the historical unresolved west/north candidate, within selected floors.
west,north=[Point(bc['endpoint_points'][n]) for n in ('c_west_north_walk','c_north_entry_approach')]
safe=domain.buffer(1e-6).buffer(-.300101)
components=list(safe.geoms) if hasattr(safe,'geoms') else [safe]
wa=[c for c in components if c.covers(west)]
na=[c for c in components if c.covers(north)]
detail=dict(west_on_floor=bool(wa),north_on_floor=bool(na),on_same_eroded_floor=bool(wa and na and wa[0]==na[0]),centres=[list(west.coords[0]),list(north.coords[0])])
if wa and na:detail['eroded_component_distance_m']=wa[0].distance(na[0])
result=dict(west_to_north_recheck=detail,map_hash=hashlib.sha256(src).hexdigest(),reference=str(archive),actual_floor_owners=floors,
             stripe_count=len(stripes),cycle_overpaint_m2=unary_union(stripes).intersection(red).area,
             zebra_to_footway_gap_m=[hull.distance(k) for k in (a,b)],radius_m=.3001,
             tests=testing,unproved=['c_west_north_walk_to_north_entry_approach'],
             limitations='Static plan coverage of G axes on current floor polygons. Does not prove accessibility, door use, slope, obstacle avoidance, parked vehicles, traffic priority or legal compliance. 0.6 m is a geometric sample, not a design width.')
out=Path('.map-work/pedestrian.json')
out.write_text(json.dumps(result,indent=2),encoding='utf8')
for k,v in testing.items():print(k,v['pass_at_tolerance'],v['raw_outside_m2'])
print(detail)
print(result['cycle_overpaint_m2'],result['zebra_to_footway_gap_m'])
