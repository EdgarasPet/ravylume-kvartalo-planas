from pathlib import Path
import sys,hashlib,json,re
from playwright.sync_api import sync_playwright
from PIL import Image
D=Path('.map-work')
before=Path('planas/map.svg').read_bytes()
after=(Path(sys.argv[1]) if len(sys.argv)>1 else D/'preview16.svg').read_bytes()
views=[('Šiaurinė eilė',36.2,185,6,4.5),('Prie P',82,183,22,36),('Salelė',7.8,216.9,3.6,2.8),('Sankirta',16.9,181.25,11.4,10),('Bortelis',18,186.85,3.9,2.6),('Stovėjimo kampas',-15,229.8,4.5,3.4),('Gatvės galai',-40,221.5,10,8),('Pietūs',-32,231,25,13),('Gatvė',18,143,30,25),('Privažiavimas',-21,193,19,20),('Pietinis kiemas',-3,262,36,31),('Šiaurinis pakraštys',81,121,43,44),('Vakarinis kraštas',-45,207,20,19),('Rytinis takas',137,246,15,12),('Kiemo kraštas',24,292,11,10),('Pietrytinė jungtis',114,289,8,6),('Pastato briauna',20,198,10,13),('Vakarinė įvaža',-44,198,26,31),('Kvartalas',-51.12,114.07,208,208)]
html="""<!doctype html><html lang=lt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>RAVYLUME · Kvartalo peržiūra</title>
<style>*{box-sizing:border-box}body{margin:0;background:#10191b;color:#e6efec;font:14px system-ui;height:100dvh;display:flex;flex-direction:column}header,footer{display:flex;gap:7px;align-items:center;padding:11px 16px;flex-wrap:wrap}strong{letter-spacing:2px;font-size:12px;margin-right:10px}button,select{background:#213134;color:#f0f6f5;border:1px solid #425455;font:inherit;padding:8px 12px;border-radius:8px;cursor:pointer}button:hover,select:hover{border-color:#82cfb9}button[aria-pressed=true]{background:#9ee4cc;color:#102421}main{display:flex;min-height:0;flex:1;touch-action:none;cursor:grab;gap:2px}main:active{cursor:grabbing}section{position:relative;flex:1;overflow:hidden;min-width:0;background:#202c2d}section svg{width:100%;height:100%;display:block}small{position:absolute;left:10px;top:10px;background:#142426e8;border-radius:6px;padding:5px 9px;pointer-events:none}footer{font-size:12px;color:#aec7c3}section pattern:is([id$="site-finish-pavement-_2362717a"],[id$="site-finish-pavement-_234c5c64"]) circle{opacity:.07} @media(max-width:740px){main{flex-direction:column}strong{display:none}header{padding:7px}button,select{font-size:12px;padding:6px}footer{font-size:11px}}/* K16. Only legacy pairs of open strokes, never filled polygons. */
    #new svg g[data-object-id]:not([data-kind="reference-line"]):has(> path:last-child:nth-of-type(2)[fill="none"][vector-effect="non-scaling-stroke"]:is([stroke="rgb(225, 207, 173)"],[stroke="rgb(201, 186, 161)"])) > path[fill="none"] {
      vector-effect: none;
      stroke-linecap: butt;
      stroke-linejoin: round;
      stroke: #74736c;
      stroke-width: .15;
      stroke-opacity: 1;
      &:nth-of-type(2) {
        stroke: #bcb9ae;
        stroke-width: .134;
        stroke-dasharray: .982 .018;
      }
    }
    #new svg g[data-object-id]:has(> path:last-child:nth-of-type(2)[fill="none"][vector-effect="non-scaling-stroke"]:is([stroke="rgb(223, 132, 108)"],[stroke="rgb(76, 92, 100)"],[stroke="rgb(98, 113, 122)"])) > path[fill="none"],
    #new svg g[data-physical-role="nonphysical-historical-line"][data-kind="reference-line"] > path[fill="none"] {
      stroke: none;
    }
    #new svg g[data-object-id]:has(> path:last-child:nth-of-type(2)[fill="none"][vector-effect="non-scaling-stroke"][stroke="rgb(129, 154, 120)"]) > path[fill="none"] {
      vector-effect: none;
      stroke-width: .018;
      stroke: #697c61;
      stroke-linejoin: round;
      stroke-linecap: round;
    }
    /* Retain the visible projections and parapets with a scale-aware rim. */
    #new svg g[data-object-id]:has(> path:last-child:nth-of-type(2)[fill="none"][vector-effect="non-scaling-stroke"]:is([stroke="#989b96"],[stroke="#b8bbb0"],[stroke="rgb(150, 159, 158)"])) > path[fill="none"] {
      vector-effect: none;
      stroke-width: .12;
      stroke-linejoin: round;
      stroke-linecap: butt;
      &:first-of-type { stroke: #626966; }
      &:nth-of-type(2) { stroke-width: .095; }
    }
    /* The three projection overlays repeat a paired outline at every corner.
       Use a single neutral stroke along the same drawing coordinates. */
    #new svg g[data-kind="architectural-detail"][data-object-id$="neutral-projection-edges-20261209"] > path {
      stroke: #999e94;
      stroke-width: .135;
      stroke-linecap: round;
      &:nth-of-type(even) { stroke: none; }
    }
</style>
<header><strong>RAVYLUME</strong><button id=prev>‹</button><select aria-label="Vieta"></select><button id=next>›</button><button data-mode=0>Prieš</button><button data-mode=1>Greta</button><button data-mode=2>Po</button><button id=plus>＋</button><button id=minus>−</button><button id=home>Atstatyti</button></header>
<main><section id=old>BEFORE<small>K5–K14 · Patvirtinta</small></section><section id=new>AFTER<small>K16 · Siūloma</small></section></main>
<footer>Ratukas keičia mastelį · Tempk pele · Tarpas perjungia versijas · ← → keičia vietą</footer>
<script>
const views=VIEWS, picker=document.querySelector('select'), panels=[...document.querySelectorAll('section')], maps=panels.map(p=>p.querySelector('svg')),buttons=[...document.querySelectorAll('[data-mode]')],stage=document.querySelector('main');
let box,mode=1,drag;
views.forEach(([name],i)=>picker.add(new Option((i+1)+' · '+name,i)));
function draw(){for(const m of maps)m.setAttribute('viewBox',box.join(' '))}
function reset(i=picker.selectedIndex){picker.selectedIndex=(i+views.length)%views.length;box=views[picker.selectedIndex].slice(1);draw()}
function show(k){mode=k;panels[0].hidden=k===2;panels[1].hidden=k===0;buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===k)));draw()}
function zoom(f,x=.5,y=.5){if(box[2]*f<.4||box[2]*f>450)return;box=[box[0]+x*box[2]*(1-f),box[1]+y*box[3]*(1-f),box[2]*f,box[3]*f];draw()}
function point(e){const r=(e.target.closest('section')||panels.find(p=>!p.hidden)).getBoundingClientRect(),s=Math.max(box[2]/r.width,box[3]/r.height);return [s,(e.clientX-r.left-r.width/2)*s/box[2]+.5,(e.clientY-r.top-r.height/2)*s/box[3]+.5]}
buttons.forEach((b,i)=>b.onclick=()=>show(i));picker.onchange=()=>reset();prev.onclick=()=>reset(picker.selectedIndex-1);next.onclick=()=>reset(picker.selectedIndex+1);home.onclick=()=>reset();plus.onclick=()=>zoom(.75);minus.onclick=()=>zoom(4/3);
stage.onwheel=e=>{e.preventDefault();const [s,x,y]=point(e);zoom(e.deltaY>0?1.15:1/1.15,x,y)};
stage.onpointerdown=e=>{drag=[e.clientX,e.clientY,point(e)[0],...box];stage.setPointerCapture(e.pointerId)};
stage.onpointermove=e=>{if(!drag)return;box[0]=drag[3]+(drag[0]-e.clientX)*drag[2];box[1]=drag[4]+(drag[1]-e.clientY)*drag[2];draw()};stage.onlostpointercapture=()=>drag=null;
onkeydown=e=>{if(e.target===picker)return;if(e.code==='Space'){e.preventDefault();show(mode===2?0:2)}if(e.key==='ArrowLeft')prev.click();if(e.key==='ArrowRight')next.click()};
reset(0);show(1);
</script></html>"""
def inline(data,prefix):
 import xml.etree.ElementTree as ET
 ET.register_namespace('', 'http://www.w3.org/2000/svg')
 ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
 s=ET.tostring(ET.fromstring(data),encoding='unicode')
 s=s[s.index('<svg'):]
 s=re.sub('<title[^>]*>.*?</title>','',s,flags=re.S)
 # Prefix definitions and all local links to keep independent paint servers.
 s=re.sub(r'(\sid="|url\(#|href="#)',lambda m:m[0]+prefix,s)
 return s
html=html.replace('VIEWS',json.dumps(views,ensure_ascii=False)).replace('BEFORE',inline(before,'orig-')).replace('AFTER',inline(after,''))
f=D/'K16.html'
f.write_text(html,encoding='utf8')
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome')
 t=b.new_page(viewport={'width':1180,'height':540})
 t.on('pageerror',lambda x:print(str(x)[:120]))
 t.goto(f.resolve().as_uri())
 assert t.locator('#new svg [data-object-id="161d38cf-bd60-4e94-ace0-9d7a17491f85"] > path').last.evaluate('e=>getComputedStyle(e).strokeWidth')=='0.134px'
 assert t.locator('#new svg [data-kind="reference-line"] > path').last.evaluate('e=>getComputedStyle(e).stroke')=='none'
 for i in range(len(views)):
  t.locator('select').select_option(index=i)
  t.locator('main').screenshot(path=D/f'area16-{i}.jpg',quality=94)
 for j in [0,2,1]:t.locator('[data-mode]').nth(j).click()
 t.locator('#plus').click();t.locator('#home').click()
 assert t.locator('section:visible').count()==2
 for k,idx in enumerate([[0,1,2],[3,4,5],[6,7],[8,9,10],[11,12,13],[14,15,16],[17,18]]):
  out=Image.new('RGB',(900,348*len(idx)))
  for j,i in enumerate(idx):out.paste(Image.open(D/f'area16-{i}.jpg').resize((900,348)),(0,j*348))
  out.save(D/f'proof16-{k}.jpg',quality=93)
 b.close()
