from pathlib import Path
import sys,hashlib,json,re
from playwright.sync_api import sync_playwright
from PIL import Image
D=Path('.map-work')
draft=D/'drafts'/sys.argv[1]
before=Path('planas/map.svg').read_bytes()
after=(draft/'candidate.svg').read_bytes()
meta=json.loads((draft/'draft.json').read_bytes())
assert [hashlib.sha256(b).hexdigest() for b in (before,after)]==[meta['base_hash'],meta['candidate_hash']]
views=[('Dviračių tako posūkis',71.75,120.8,10.8,10.2),('Gatvė ir dviračių takas',36,149,21,16),('Perėjos juostos',22.9,184.35,4.6,3.6),('Kirtimo vientisumas',18.4,181.8,10.4,9.5),('Lenktas bortelis',22.39,190.95,2.79,3.1),('Tako siūlės',14.04,186.6,2.50,1.61),('Vakarų aikštelė',3.57,218.97,8.23,5.48),('Įėjimas po stogeliu',19.9,200,14,11),('Medžių lajos',12,138,32,30),('Ženklas',94,192,1.6,.96),('Prieigų patikra',14,197,20,18),('Šiaurinė aikštelė',30,154,68,43),('Rytinis kiemas',74,186,52,70),('Pietinis kiemas',56,256,49,43),('Visas kvartalas',-51.12,114.07,208,208),('Saugomas bortas prie ženklo',83.195946,188,15.608108,11),('Tikrintinas praėjimas',18.2,199,16,15)]
html="""<!doctype html><html lang=lt><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>RAVYLUME · Kvartalo peržiūra</title>
<style>*{box-sizing:border-box}body{margin:0;background:#10191b;color:#e6efec;font:14px system-ui;height:100dvh;display:flex;flex-direction:column}header,footer{display:flex;gap:7px;align-items:center;padding:11px 16px;flex-wrap:wrap}strong{letter-spacing:2px;font-size:12px;margin-right:10px}button,select{background:#213134;color:#f0f6f5;border:1px solid #425455;font:inherit;padding:8px 12px;border-radius:8px;cursor:pointer}button:hover,select:hover{border-color:#82cfb9}button[aria-pressed=true]{background:#9ee4cc;color:#102421}main{display:flex;min-height:0;flex:1;touch-action:none;cursor:grab;gap:2px}main:active{cursor:grabbing}section{position:relative;flex:1;overflow:hidden;min-width:0;background:#202c2d}section svg{width:100%;height:100%;display:block}small{position:absolute;left:10px;top:10px;background:#142426e8;border-radius:6px;padding:5px 9px;pointer-events:none}footer{font-size:12px;color:#aec7c3}#new pattern:is([id="site-finish-pavement-_2362717a"],[id="site-finish-pavement-_234c5c64"]) circle{opacity:.07} @media(max-width:740px){main{flex-direction:column}strong{display:none}header{padding:7px}button,select{font-size:12px;padding:6px}footer{font-size:11px}}</style>
<header><strong>RAVYLUME</strong><button id=prev>‹</button><select aria-label="Vieta"></select><button id=next>›</button><button data-mode=0>Prieš</button><button data-mode=1>Greta</button><button data-mode=2>Po</button><button id=plus>＋</button><button id=minus>−</button><button id=home>Atstatyti</button></header>
<main><section id=old>BEFORE<small>K4 · Paskelbta</small></section><section id=new>AFTER<small>K5–K14 · Siūloma</small></section></main>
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
 s=data.decode()
 s=s[s.index('<svg'):]
 s=re.sub('<title[^>]*>.*?</title>','',s,flags=re.S)
 # Prefix definitions and all local links to keep independent paint servers.
 s=re.sub(r'(\sid="|url\(#|href="#)',lambda m:m[0]+prefix,s)
 return s
html=html.replace('VIEWS',json.dumps(views,ensure_ascii=False)).replace('BEFORE',inline(before,'orig-')).replace('AFTER',inline(after,''))
f=D/'K5-K14.html'
f.write_text(html,encoding='utf8')
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome')
 t=b.new_page(viewport={'width':1180,'height':540})
 t.on('pageerror',lambda x:print(str(x)[:120]))
 t.goto(f.resolve().as_uri())
 for i in range(len(views)):
  t.locator('select').select_option(index=i)
  t.locator('main').screenshot(path=D/f'pair{i}.jpg',quality=94)
 for j in [0,2,1]:t.locator('[data-mode]').nth(j).click()
 t.locator('#plus').click();t.locator('#home').click()
 assert t.locator('section:visible').count()==2
 for k,idx in enumerate([[0,2,4,6],[1,3,5,7],[8,9,10,14],[11,12,13,15]]):
  out=Image.new('RGB',(900,348*len(idx)))
  for j,i in enumerate(idx):out.paste(Image.open(D/f'pair{i}.jpg').resize((900,348)),(0,j*348))
  out.save(D/f'proof{k}.jpg',quality=93)
 b.close()

