window.latestPlanChange={"revision":"court-v65-20261206-clear-access","pose":[75.29,283.123,47.545]};
// Targeted bootstrap data migration until the monolithic index is split.
// Reuse existing world-space court patterns and marking palette, without changing survey geometry or saved local edits.
(()=>{
function patchCourt(config, onUpdated){
  const item=config.personalSeed?.find(r=>r.id==="f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0");
  if(!item||item.kind!=="parking"||item.planRelation?.role!=="courtyardSurvey")return false;
  const boundary=[[319583.344,6181133.067],[319585.183,6181153.212],[319611.839,6181151.633],[319612.083,6181148.641],[319610.916,6181133.15],[319610.778,6181130.66],[319593.614,6181132.184],[319591.225,6181132.445],[319583.344,6181133.067]];
  if(JSON.stringify(item.geometry.coordinates[0])!==JSON.stringify(boundary))return false;
  const previous=item.planRelation.proposal;
  if(!Array.isArray(previous))return false;
  const legacy=previous.length===18&&previous[0]?.material==="bays"&&previous[0]?.points[0]?.[0]===12.502;
  const t=4.31*Math.PI/180,c=Math.cos(t),s=Math.sin(t);
  const local=(u,v)=>[+(u*c-v*s).toFixed(3),+(u*s+v*c).toFixed(3)];
  function layout(rows){
    const proposal=[], bays=[];
    function field(u0,v0,u1,v1,material){
      return {points:[local(u0,v0),local(u1,v0),local(u1,v1),local(u0,v1)],material};
    }
    function paint(u0,v0,u1,v1){proposal.push(field(u0,v0,u1,v1,"paint"));}
    for(const {u0,u1,v0,count,back} of rows){
      const end=v0+count*2.5;
      bays.push(field(u0,v0,u1,end,"bays"));
      // Stop each crossbar at the inner edge of the long line so the paint never doubles.
      const west=back===u0;
      for(let i=0;i<=count;i++){
        const v=v0+i*2.5;
        paint(u0+(west?.05:0),v-.05,u1-(west?0:.05),v+.05);
      }
      paint(back-.05,v0-.05,back+.05,end+.05);
    }
    return [...bays,...proposal];
  }
  // Accept the untouched original seed or the exact earlier design, never a custom arrangement.
  const legacyRows=[{u0:7.65,u1:12.65,v0:-16.1,count:5,back:7.65},{u0:22.1,u1:27.1,v0:-17.3,count:6,back:27.1}];
  const old=[], oldBays=[];
  for(const {u0,u1,v0,count,back} of legacyRows){
    const field=(a,b,c,d,material)=>({points:[local(a,b),local(c,b),local(c,d),local(a,d)],material});
    oldBays.push(field(u0,v0,u1,v0+count*2.5,"bays"));
    for(let i=0;i<=count;i++){const v=v0+i*2.5;old.push(field(u0,v-.05,u1,v+.05,"paint"));}
    old.push(field(back-.05,v0,back+.05,v0+count*2.5,"paint"));
  }
  if(!legacy&&JSON.stringify(previous)!==JSON.stringify([...oldBays,...old]))return false;
  // Keep the 11 places, but separate the vehicle approach from the pedestrian
  // link. These are proposal surfaces; the observed atlas layer remains unchanged.
  const proposal=layout([
    {u0:8.2,u1:13.2,v0:-16.1,count:5,back:8.2},
    {u0:21.9,u1:26.9,v0:-16.1,count:6,back:26.9},
  ]);
  const area=(material,points)=>({material,points:points.map(p=>local(...p))});
  const approach=area("drive",[
    [.39,-20.15],[6.55,-20.22],[8.65,-19.74],[10.9,-18.95],
    [12.95,-17.35],[12.95,-16.53],[10.85,-16.62],
    [8.14,-17.00],[6.55,-17.30],[.39,-17.30],
  ]);
  const walk=area("walk",[
    [6.50,-15.65],[8.10,-15.65],[8.10,-3.38],[9.55,-1.23],
    [9.55,.077],[7.95,.029],[7.95,-.75],[6.50,-2.90],
  ]);
  item.planRelation.proposal=[...proposal.slice(0,2),approach,walk,...proposal.slice(2)];
  if(onUpdated)onUpdated(item, [previous,[...oldBays,...old]], config.origin);
  item.note="Projektas: 11 vietų (5 ir 6), 2,50 × 5,00 m, vienoda pradžios ašis, 0,10 m linijos. Įvaža išlaikyta šiaurinėje pusėje ir vizualiai atskirta nuo pėsčiųjų jungties į įstrižą taką. Prie konteinerių numatyta 1,60 m trinkelių juosta, tarp eilių 8,70 m. Vejos ir bordiūrų kontūrai pagal esamą atlaso ir ortofoto brėžinį. Automobiliai atlase rodomi atskirai.";
  return true;
}
function installSharedParkingStyle(){
  const id="ravylume-shared-parking-design";
  if(document.getElementById(id))return;
  const style=document.createElement("style");
  style.id=id;
  // Reuse the main renderer's exact SVG patterns, with its existing tones as fallbacks.
  // Leave observed atlas geometry and other surface types untouched.
  style.textContent=`
body[data-court-view="proposal"] path:has(+ g.court-proposal) {
  fill: url(#court-weave) #878984;
}
.court-proposal > polygon:nth-child(-n+2)[fill="url(#walkway-bond)"] {
  fill: url(#court-bond) #b3aa99;
}
/* 19 = two rows, two distinct approaches, 15 paint polygons. Do not
   restyle older/saved custom drawings that only contain their original rows. */
.court-proposal:has(> polygon:nth-child(19):last-child) > polygon:nth-child(3) {
  fill: url(#court-weave) #878984;
  filter: brightness(.89);
}
.court-proposal:has(> polygon:nth-child(19):last-child) > polygon:nth-child(4) {
  fill: url(#walkway-bond) #c8bfaa;
}
.court-proposal > polygon[fill="#f8f2df"],
path[data-paint-id^="paint-row"][fill="#faf2dd"],
path[data-paint-id^="paint-service-row-"][fill="#faf2dd"] {
  fill: #faf4df;
}
`;
  document.head.append(style);
}
// A previously saved stock layout can still render the new proposal after
// Pages reloads. Do not write to that drawing or overwrite custom polygons.
function updateStockRendering(item, old, mapOrigin){
  const round=n=>Math.round(n*1000)/1000;
  const [e,n]=item.geometry.coordinates[0][0];
  const anchor=[round(e-mapOrigin[0]),round(mapOrigin[1]-n)];
  const svgNS="http://www.w3.org/2000/svg";
  const points=f=>f.points.flatMap(([x,y])=>[x+anchor[0],y+anchor[1]]);
  const match=(nodes,layout)=>nodes.length===layout.length&&nodes.every((node,i)=>{
    const actual=node.getAttribute("points").trim().split(/[ ,]+/).map(Number);
    const expected=points(layout[i]);
    return actual.length===expected.length&&actual.every((n,j)=>Math.abs(n-expected[j])<.001);
  });
  const handled=new WeakSet();
  function upgrade(){
    for(const group of document.querySelectorAll('#corrections .court-proposal')){
      if(handled.has(group))continue;
      handled.add(group);
      const outline=group.previousElementSibling;
      if(outline?.getAttribute("data-line")!==item.id)continue;
      if(!old.some(layout=>match([...group.children],layout)))continue;
      const nodes=item.planRelation.proposal.map(field=>{
        const node=document.createElementNS(svgNS,"polygon");
        node.setAttribute("points",points(field).join(" "));
        node.setAttribute("fill",field.material==="paint"?"#f8f2df":"url(#walkway-bond)");
        return node;
      });
      group.replaceChildren(...nodes);
    }
  }
  document.addEventListener("DOMContentLoaded",()=>{
    const source=document.getElementById("map");
    if(!source)return;
    new MutationObserver(upgrade).observe(source,{childList:true,subtree:true});
    upgrade();
  },{once:true});
}
function installCourtPatch(){
  // The marker is also fetched periodically to check for a new revision.
  // Never modify an already-running editor or its saved local work.
  if(document.readyState!=="loading"||new URL(document.currentScript.src,location.href).searchParams.has("t")||window.__ravylumeCourtV65)return;
  window.__ravylumeCourtV65=true;
  const mode=new URLSearchParams(location.search).get("vaizdas");
  if(mode!=="mano"&&mode!=="redagavimas"&&mode!=="braizymas")return;
  installSharedParkingStyle();
  let patched=false, configDone=false;
  const observer=new MutationObserver(prepareConfig);
  function prepareConfig(){
    if(configDone)return;
    const node=document.getElementById("draw-config");
    // Its following script only exists once the HTML parser has closed the JSON.
    if(!node||!node.nextElementSibling?.matches('script[src*="polygon-clipping"]'))return;
    try{
      const data=JSON.parse(node.textContent);
      patched=patchCourt(data,mode==="mano"?updateStockRendering:null);
      if(patched)node.textContent=JSON.stringify(data);
    }catch(error){console.warn("RAVYLUME court patch skipped:",error);}
    configDone=true;
    observer.disconnect();
    chooseProposal();
  }
  let modeObserver;
  function chooseProposal(){
    if(mode!=="mano")return;
    const button=document.getElementById("court-survey-mode");
    if(!button||!configDone)return;
    if(patched&&document.body?.dataset.courtView==="atlas")button.click();
    modeObserver?.disconnect();
  }
  if(mode==="mano"){
    modeObserver=new MutationObserver(chooseProposal);
    modeObserver.observe(document.documentElement,{childList:true,subtree:true});
  }
  observer.observe(document.documentElement,{childList:true,subtree:true});
  document.addEventListener("DOMContentLoaded",()=>{prepareConfig();chooseProposal();},{once:true});
  prepareConfig();
}
installCourtPatch();
})();
