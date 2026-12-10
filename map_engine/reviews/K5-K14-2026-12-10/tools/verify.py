"""Run from repository root with one draft ID. Never approves or applies a change."""
from pathlib import Path
import json,sys,subprocess,hashlib,re,time
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright
import cyclefix
from shapely.geometry import LineString
sys.path.insert(0,str(Path.cwd()))
from map_engine.zones import public_zones_payload

here=Path(__file__).resolve().parent
work=Path('.map-work')
draft=work/'drafts'/sys.argv[1]
meta=json.loads((draft/'draft.json').read_bytes())
svg=draft/'candidate.svg'
src=svg.read_bytes()
digest=hashlib.sha256(src).hexdigest()
assert digest==meta['candidate_hash']
assert hashlib.sha256(Path('planas/map.svg').read_bytes()).hexdigest()==meta['base_hash']
for script in ('pedestrian','parking_audit'):
    subprocess.run([sys.executable,here/(script+'.py'),svg],check=True)
p=json.loads((work/'pedestrian.json').read_bytes())
a=json.loads((work/'parking-audit.json').read_bytes())['candidate']
assert a['svg_sha256']==p['map_hash']==digest
assert p['cycle_overpaint_m2']<1e-9 and p['stripe_count']==7
assert len(p['tests'])==8 and all(x['pass_at_tolerance'] for x in p['tests'].values())
assert len(a['rows'])==13 and sum(len(x['separator_ids']) for x in a['rows'])==148
root=ET.fromstring(src)
groups={n.get('data-object-id'):n for n in root.iter() if n.get('data-object-id')}
assert sum(n.tag.endswith('circle') for n in groups['k5-kerb-joints-20261210'])==75
cycle=groups[cyclefix.NAME]
assert cycle[0].get('d')==groups[cyclefix.NORTH][0].get('d')
coords=cyclefix.coords(cycle[1].get('d'))
assert len(coords)==42
bars=list(cyclefix.marks(cycle[0].get('d')))
assert len(bars)==21 and all(LineString(coords[2*i:2*i+2]).hausdorff_distance(b)<.000002 for i,b in enumerate(bars))
ET.register_namespace('','http://www.w3.org/2000/svg')
root.attrib.update(id='rv-plan-canvas',role='img',width='100%',height='100%',tabindex='0')
html=Path('planas/index.html').read_text(encoding='utf8')
values={'__MAP_REVISION__':digest,'__MAP_HASH__':digest,'__VIEWER_HASH__':hashlib.sha256(html.encode()).hexdigest(),'__BUILD_TIME__':str(time.time_ns()//1000000),'__ZONE_DATA__':json.dumps(public_zones_payload(Path.cwd())).replace('<',r'\u003c'),'<!-- MAP_SVG -->':ET.tostring(root,encoding='unicode')}
preview=work/'K5-K14-viewer.html'
preview.write_text(re.sub('|'.join(map(re.escape,values)),lambda m:values[m[0]],html).replace('setInterval(checkForUpdate, 20000);',''),encoding='utf8')
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    t=b.new_page(viewport={'width':1152,'height':720},color_scheme='dark')
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.goto(preview.resolve().as_uri())
    v=t.locator('#rv-simple-plan')
    assert v.get_attribute('data-map-hash')==digest
    assert t.locator('#rv-plan-canvas title').count()==0
    t.locator('[data-zone-action="toggle"]').click()
    box=t.locator('[data-grain]')
    for value in [False,True]:
        box.set_checked(value)
        assert v.get_attribute('data-quiet')==str(value).lower()
    t.locator('[data-zone-action="toggle"]').click()
    t.locator('[data-map-action="in"]').click()
    before=v.get_attribute('data-view-box')
    t.mouse.move(500,320)
    t.mouse.down()
    t.mouse.move(580,330,steps=8)
    t.mouse.up()
    after=v.get_attribute('data-view-box')
    assert after and before!=after and not errors,(errors,before,after)
    t.locator('[data-map-action="full"]').click()
    t.screenshot(path=work/'K5-overview.png')
    b.close()
print('PASS',digest,'Unconfirmed connection:',p['unproved'])
