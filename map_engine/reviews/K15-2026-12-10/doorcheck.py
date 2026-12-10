from pathlib import Path
import sys, json, hashlib, math
from xml.etree import ElementTree as ET
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
sys.path.insert(0,str(Path.cwd()))
from map_engine.zones import _linear_paths

NAME='proposed-north-covered-walk-20261210'
ROOF='7c9519b5-bd0d-41f8-80ef-e5966073748b'
WEST='0ea6d938-7237-47b3-8bc0-5c4300b9941d'
NORTH='be351347-ce0f-419a-9a55-614a2d6ddb37'
HOUSE='auto-building-4425e20f-9a10-596f-b64f-b106df9a1b4f'
BAYS='c4eb90dd-3d60-43e3-8556-c3ca868981d6'
VERGE='facade-paving-ebd56251-7e6f-5cb8-b856-2edc111e3851'
KERB='21f922fa-718e-48c7-9c1f-a97ecf0d82d2'
PATH='M30.86 202.295 L30.867311157056317 202.28596857069513 L24.249 201.984 L23.843 207.623 L23.631 209.987 L25.008573294022327 210.0723799896176 L25.008663656086366 210.07102298779333 L25.441622157814884 203.55463062279463 L29.859185029714418 203.84927265848182 L31.110122735593002 202.30256740760552 Z'
def assess(root):
    g={e.get('data-object-id'):e for e in root.iter() if e.get('data-object-id')}
    def points(k):
        assert not g[k].get('transform') and not g[k][0].get('transform')
        return _linear_paths(g[k][0].get('d'))[0][0]
    def poly(k): return Polygon(points(k)).buffer(0)
    patch=Polygon(_linear_paths(PATH)[0][0])
    assert patch.is_valid
    if NAME in g: assert patch.equals(poly(NAME))
    assert g['door-7'].get('data-source-status')=='needs-verification'
    adjacent={k:patch.intersection(poly(k)).area for k in [WEST,NORTH,HOUSE,BAYS,VERGE]}
    assert max(adjacent.values())<1e-6,adjacent
    north,west=poly(NORTH),poly(WEST)
    union=unary_union([north,west,patch]).buffer(1e-7).buffer(-1e-7)
    endpoints=json.loads(Path('map_engine/reviews/G-pedestrian-network-2026-12-09/b-c-corridor-results.json').read_bytes())['endpoint_points']
    axis=LineString([endpoints['c_west_north_walk'],(24.47,210.04),(24.96,203.02),(26.75,202.96),endpoints['c_north_entry_approach']])
    paved=union.difference(LineString(points(KERB)).buffer(.075))
    sweep=axis.buffer(.3001,quad_segs=64)
    assert paved.covers(sweep),sweep.difference(paved).bounds
    assert not unary_union([north,west]).covers(sweep)
    return dict(area_m2=patch.area,under_canopy_m2=patch.intersection(poly(ROOF)).area,
                overlap_m2=adjacent,links_m={k:patch.boundary.intersection(poly(k).boundary).length for k in [WEST,NORTH]},
                proposed_axis_m=list(axis.coords),axis_length_m=axis.length,minimum_clearance_m=axis.distance(paved.boundary),
                missing_before_m2=sweep.difference(unary_union([north,west])).area,missing_after_m2=sweep.difference(paved).area,
                status='Hypothesis only. Exterior walk from historical approach to approach. Real floor, slope, posts, threshold and actual door position remain unverified.')
def build(root):
    assess(root)
    xml=(f'<g data-object-id="{NAME}" data-name="Siūloma tako jungtis po šiauriniu stogeliu" data-kind="walk" data-source-status="proposal" '
         f'data-source="Vakarinio ir šiaurinio takų bei fasado kontūrai. G maršruto hipotezė po stogeliu {ROOF}. Danga ir įėjimo vieta nepatvirtintos." '
         'data-physical-role="proposed-ground-below-canopy">'
         f'<path d="{PATH}" fill="url(#walkway-bond)" stroke="none" fill-rule="evenodd"/></g>')
    return [dict(op='add_object',object_id=NAME,before=WEST,xml=xml)]
if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes()
    root=ET.fromstring(data)
    report=assess(root)
    report.update(map_hash=hashlib.sha256(data).hexdigest(),included=any(e.get('data-object-id')==NAME for e in root.iter()))
    Path('.map-work/doorcheck.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(report)
