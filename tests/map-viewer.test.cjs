const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const path=require('node:path');
const template=fs.readFileSync(path.join(__dirname,'../planas/index.html'),'utf8');
const source=template.match(/<script>([\s\S]*?)<\/script>/)[1];
const oldHash='a'.repeat(64),viewer='b'.repeat(64),nextViewer='c'.repeat(64);
const svg='<svg xmlns="http://www.w3.org/2000/svg"><g data-object-id="new"/></svg>';
const svgHash=crypto.createHash('sha256').update(svg).digest('hex');
const settle=()=>new Promise(r=>setImmediate(r));
function fixture(responses,initial={}){
 const storage=new Map(Object.entries(initial.storage||{})), navRelease=[], timers=new Map();let timerId=0;
 const liveUrl=new URL(initial.url||'https://example.test/planas/'); const location={href:liveUrl.href,pathname:liveUrl.pathname,hash:liveUrl.hash};
 const actions={},listeners={},calls=[],navigations=[];let replaces=0,handler;
 const node=()=>({dataset:{},attrs:{},classList:{toggle(){}},setPointerCapture(){},addEventListener(e,cb){this.listeners??={};this.listeners[e]=cb;},setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k];}});
 const canvas=node();canvas.children=['old'];canvas.getBoundingClientRect=()=>({left:0,top:0,width:900,height:600});canvas.replaceChildren=(...children)=>{canvas.children=children;replaces++;};
 const controls={'#rv-plan-canvas':canvas,'[data-map-action="in"]':node(),'[data-map-action="out"]':node(),'[data-map-action="full"]':node(),'[data-map-status]':node()};
 const root=node();root.dataset={mapHash:oldHash,viewerHash:viewer,revision:'old',buildTime:String(initial.buildTime??1000)};root.querySelector=s=>controls[s];
 const document={hidden:false,getElementById:id=>id==='rv-simple-plan'?root:null,addEventListener(e,cb){listeners[e]=cb;},importNode:n=>({...n})};
 class DOMParser{parseFromString(text,type){if(type==='text/html'){const hash=text.match(/data-viewer-hash="([a-f0-9]+)"/)?.[1];return{getElementById:id=>id==='rv-simple-plan'&&hash?{dataset:{viewerHash:hash}}:id==='rv-plan-canvas'&&text.includes('id="rv-plan-canvas"')?{}:null};}return{querySelector:s=>null,documentElement:{localName:'svg',namespaceURI:'http://www.w3.org/2000/svg',childNodes:[{key:'new'}],querySelector:s=>s==='[data-object-id]'?{}:null,querySelectorAll:s=>[]}};}}
 const context={document,window:{addEventListener(e,cb){actions[e]=cb;}},sessionStorage:{getItem:key=>storage.get(key)??null,setItem:(key,value)=>storage.set(key,String(value))},history:{replaceState(_state,_title,value){const next=new URL(value,location.href);Object.assign(location,{href:next.href,pathname:next.pathname,hash:next.hash});}},location:Object.assign(location,{replace:url=>{navigations.push(url);navRelease.push(storage.get('ravylume-simple-plan-release'));}}),navigator:{onLine:true},URL,URLSearchParams,Map,Number,Math,Date,JSON,Uint8Array,TextDecoder,AbortController,DOMParser,crypto:{subtle:{digest:async(_,bytes)=>crypto.createHash('sha256').update(Buffer.from(bytes)).digest()}},setInterval:cb=>{handler=cb;},setTimeout:(fn,delay)=>{timers.set(++timerId,{fn,delay});return timerId;},clearTimeout:id=>timers.delete(id),fetch:async(url)=>{calls.push(String(url));const r=responses.shift();if(r instanceof Error)throw r;if(!r)throw Error('unexpected fetch');return r;}};
 vm.runInNewContext(source,context);return{root,canvas,controls,calls,navigations,storage,navRelease,responses,location,actions,listeners,flushViewLink:()=>{for(const [id,t] of [...timers])if(t.delay===180){timers.delete(id);t.fn();}},get replaces(){return replaces;},run:()=>handler()};
}
const manifest=(map_hash=svgHash,viewer_hash=viewer,build_time=2000)=>({ok:true,json:async()=>({map_hash,viewer_hash,revision:'new',build_time})});
const asset=(body=svg)=>({ok:true,arrayBuffer:async()=>Buffer.from(body)});
(async()=>{
 for(const response of [{ok:false},{ok:true,json:async()=>{throw Error('bad json');}},new Error('offline')]){const f=fixture([response]);await settle();assert.deepEqual(f.canvas.children,['old']);assert.equal(f.replaces,0);}
 let f=fixture([manifest(),asset('wrong bytes')]);await settle();assert.equal(f.replaces,0);assert.equal(f.root.dataset.mapHash,oldHash);
 f=fixture([manifest(),asset()]);const before=f.canvas.getAttribute('viewBox');f.controls['[data-map-action="in"]'].listeners.click();const zoomed=f.canvas.getAttribute('viewBox');assert.notEqual(before,zoomed);await settle();assert.equal(f.replaces,1);assert.equal(f.canvas.getAttribute('viewBox'),zoomed);assert.equal(f.root.dataset.mapHash,svgHash);
 f=fixture([manifest(oldHash)]);await settle();assert.equal(f.calls.length,1);assert.equal(f.replaces,0);assert.equal(f.navigations.length,0);
 for(const html of [null,'<main id="rv-simple-plan" data-viewer-hash="'+viewer+'"><svg id="rv-plan-canvas"></svg></main>','<main id="rv-simple-plan" data-viewer-hash="'+nextViewer+'"></main>']){f=fixture([manifest(svgHash,nextViewer),html===null?{ok:false}:{ok:true,text:async()=>html}]);await settle();assert.equal(f.navigations.length,0);assert.equal(f.replaces,0);}
 f=fixture([manifest(svgHash,nextViewer),{ok:true,text:async()=>'<main id="rv-simple-plan" data-viewer-hash="'+nextViewer+'"><svg id="rv-plan-canvas"></svg></main>'}]);await settle();assert.equal(f.navigations.length,1);assert.equal(new URL(f.navigations[0]).pathname,'/planas/index.'+nextViewer+'.html');assert.ok(new URL(f.navigations[0]).hash.includes('view='));assert.equal(f.replaces,0);
 assert.equal(f.storage.get('ravylume-simple-plan-release'),'2000');assert.deepEqual(f.navRelease,['2000'],'persist new release before navigation');
 f=fixture([manifest(svgHash,nextViewer),{ok:true,text:async()=>'<main id="rv-simple-plan" data-viewer-hash="'+nextViewer+'"><svg id="rv-plan-canvas"></svg></main>'}],{url:'https://example.test/planas/#view=50,260,30,20'});
 f.controls['[data-map-action="in"]'].listeners.click();const beforeReload=f.canvas.getAttribute('viewBox').split(' ').map(Number);await settle();
 const nextCamera=new URLSearchParams(new URL(f.navigations[0]).hash.slice(1)).get('view').split(',').map(Number);
 beforeReload.forEach((v,i)=>assert.ok(Math.abs(v-nextCamera[i])<.00001,'UI reload must use the current camera even before its URL debounce'));
 for(const initial of [{buildTime:2000},{storage:{'ravylume-simple-plan-release':'2000'}}]){f=fixture([manifest(oldHash,nextViewer,1500)],initial);await settle();assert.equal(f.calls.length,1,'stale manifest must not fetch HTML or SVG');assert.equal(f.replaces,0);assert.equal(f.navigations.length,0);}
 f=fixture([manifest(),asset()]);await settle();assert.equal(f.storage.get('ravylume-simple-plan-release'),'2000');f.responses.push(manifest(oldHash,viewer,1500));await f.run();assert.equal(f.calls.length,3,'after successful swap, older build only fetches manifest');assert.equal(f.replaces,1);assert.equal(f.root.dataset.mapHash,svgHash);
 f=fixture([manifest(oldHash,viewer,2500)]);await settle();assert.equal(f.storage.get('ravylume-simple-plan-release'),'2500','same hashes still advance release watermark');
 f=fixture([manifest(oldHash)],{url:'https://example.test/planas/#view=50,260,30,20'});await settle();assert.equal(f.canvas.getAttribute('viewBox'),'50 260 30 20');assert.equal(f.root.dataset.viewBox,'50,260,30,20');
 const beforeLink=f.location.href;f.controls['[data-map-action="in"]'].listeners.click();f.flushViewLink();assert.notEqual(f.location.href,beforeLink);const sharedView=new URLSearchParams(new URL(f.location.href).hash.slice(1)).get('view').split(',').map(Number);assert.ok(Math.abs(sharedView[3]-20/1.5)<.00001);
 f.actions.pagehide();const restored=fixture([manifest(oldHash)],{storage:Object.fromEntries(f.storage),url:f.location.href});await settle();assert.ok(Math.abs(Number(restored.root.dataset.viewSpan)-20/1.5)<.00001);
 restored.controls['[data-map-action="in"]'].listeners.click();const latestSpan=Number(restored.root.dataset.viewSpan);restored.actions.pagehide();
 const immediateReload=fixture([manifest(oldHash)],{storage:Object.fromEntries(restored.storage),url:restored.location.href});await settle();assert.ok(Math.abs(Number(immediateReload.root.dataset.viewSpan)-latestSpan)<.00001,'pagehide flushes the latest camera before a manual reload');
 f=fixture([manifest(oldHash)],{url:'https://example.test/planas/#view=NaN,0,20,20'});await settle();assert.ok(f.canvas.getAttribute('viewBox').split(' ').every(v=>Number.isFinite(Number(v))));
 assert.equal((template.match(/<button /g)||[]).length,3,'viewer must keep only the three view controls');
 console.log('PASS: monotonic build gate, persisted watermark before UI navigation, stale manifest after successful SVG swap, same-hash watermark advance;  manifest/network failures, SVG hash rejection, atomic replacement preserving current zoom, unchanged-version no-op, viewer fetch/matching-root gates.');
})().catch(e=>{console.error(e);process.exitCode=1;});
