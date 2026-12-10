"""Draw a diagnostic section of the L canopy plan. Usage: python .map-work/doorcheck_view.py FILE.svg"""
from doorcheck import *
from playwright.sync_api import sync_playwright
from map_engine.zones import _linear_paths
import copy
data=Path(sys.argv[1]).read_bytes()
root=ET.fromstring(data)
report=assess(root)
g={n.get("data-object-id"):n for n in root.iter() if n.get("data-object-id")}
def path(k):
    return g[k][0].get('d')
def panel(added):
    drawing='<svg viewBox="19.3 199.6 14.15 13.2" xmlns="http://www.w3.org/2000/svg" style="display:block;background:#263637">'
    for k,color in [(BAYS,'#617377'),(WEST,'#c9c0ad'),(NORTH,'#c9c0ad'),(VERGE,'#c9c0ad'),(HOUSE,'#818b91')]:
        drawing+=f'<path d="{path(k)}" fill="{color}" fill-rule="evenodd"/>'
    if added:
        drawing+=f'<path d="{PATH}" fill="#86c3a7" />'
    drawing+=f'<path d="{path(KERB)}" stroke="#acaea8" stroke-width=".15" fill="none"/>'
    drawing+=f'<path d="{path(ROOF)}" stroke="#e9f7ff" stroke-width=".05" fill="none" stroke-dasharray=".18 .11"/>'
    door=ET.tostring(g['door-7'],encoding='unicode')
    ET.register_namespace('','http://www.w3.org/2000/svg')
    drawing+=ET.tostring(g['door-7'],encoding='unicode')
    pts=report['proposed_axis_m']
    if added:
        d='M'+' L'.join(' '.join(map(str,p))for p in pts)
        drawing+=f'<path d="{d}" fill="none" stroke="#125349" stroke-width=".6002" stroke-linecap="round" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="#e9fff7" stroke-width=".045" stroke-dasharray=".25 .12"/>'
    for x,y in [pts[0],pts[-1]]:
        drawing+=f'<circle cx="{x}" cy="{y}" r=".19" fill="#e2fff0" stroke="#125349" stroke-width=".12"/>'
    return drawing+'</svg>'
page='''<!doctype html><html lang="lt"><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;padding:22px;background:#142123;color:#e1f0ea;font:16px system-ui}main{display:grid;grid-template-columns:1fr 1fr;gap:16px}h2{font-size:18px;margin:0 0 12px}footer{margin-top:15px;color:#c3d9d2;line-height:1.5}</style><body><main><section><h2>Esamos takų dangos be stogelio</h2>'''+panel(False)+'''</section><section><h2>Siūloma jungtis po stogeliu</h2>'''+panel(True)+'''</section></main><footer>Punktyras žymi stogelio ribą. Žalia spalva rodo siūlomą dangą, tamsi juosta – 0,60 m patikros koridorių.<br>Tai brėžinio hipotezė. Danga, kliūtys ir tiksli durų vieta dar nepatvirtintos vietoje.</footer></body></html>'''
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    t=b.new_page(viewport={'width':1060,'height':540})
    t.set_content(page)
    t.screenshot(path='.map-work/doorcheck_view.png',full_page=True)
    b.close()
