"""Render the actual viewer CSS against the supplied SVG and check all legacy pairs."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import sys,json,hashlib,collections
source=Path(sys.argv[1]).read_bytes()
html=Path("planas/index.html").read_text(encoding="utf8")
head=html[:html.index('<!-- MAP_SVG -->')]
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome')
 page=browser.new_page(viewport={'width':1050,'height':680},color_scheme='dark')
 page.set_content(head+'<svg id="rv-plan-canvas"></svg></div></main></body></html>')
 page.evaluate("""data=>{
 const root=document.querySelector('#rv-plan-canvas');
 const svg=new DOMParser().parseFromString(data,'image/svg+xml').documentElement;
 root.replaceChildren(...Array.from(svg.children,x=>document.importNode(x,true)));
 }""",source.decode())
 rows=page.evaluate("""()=>Array.from(document.querySelectorAll('#rv-plan-canvas g[data-object-id]')).filter(g=>g.children.length===2&&g.children[0].getAttribute('stroke-width')==='5.4px').map(g=>{
 const [a,b]=g.children, x=getComputedStyle(a),y=getComputedStyle(b);
 return [g.dataset.objectId,b.getAttribute('fill'),b.getAttribute('stroke'),x.stroke,x.strokeWidth,y.stroke,y.strokeWidth,y.vectorEffect]})""")
 counts=collections.Counter()
 for k,fill,original,a,w,b,t,vector in rows:
    if fill!='none':
        assert w=='5.4px',k
        counts['unchanged_filled']+=1
    elif original in ['rgb(223, 132, 108)','rgb(76, 92, 100)','rgb(98, 113, 122)'] or k=='88505005-c9f4-41b7-b78e-a8957768da12':
        assert a==b=='none',k
        counts['nonphysical_strokes']+=1
    elif original in ['rgb(225, 207, 173)','rgb(201, 186, 161)']:
        assert w=='0.15px' and t=='0.134px' and vector=='none',k
        counts['metric_edges']+=1
    elif original=='rgb(129, 154, 120)':
        assert w==t=='0.018px' and vector=='none',k
        counts['lawn_edges']+=1
    elif original in ['#989b96','#b8bbb0','rgb(150, 159, 158)']:
        assert w=='0.12px' and t=='0.095px' and vector=='none',k
        counts['projection_edges']+=1
    else:
        counts['other']+=1
        print('other',k,original)
 assert not counts['other'] and counts['metric_edges']>=2 and counts['nonphysical_strokes']>=4
 print(counts)
 for box in ['82 183 22 36','89 190 8 8','36 185 6 4','-44 198 26 31']:
    page.locator('#rv-plan-canvas').evaluate('(svg,b)=>svg.setAttribute("viewBox",b)',box)
    page.screenshot(path='.map-work/actual'+box.split()[0]+'.png')
 browser.close()
 Path('.map-work/audit16.json').write_text(json.dumps(dict(svg=hashlib.sha256(source).hexdigest(),counts=counts,rows=rows),indent=1),encoding='utf8')
