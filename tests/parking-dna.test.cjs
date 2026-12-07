const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const poly = require("../polygon-clipping-0.15.7.js");
const cwd = path.join(__dirname, "..");
const read = f => fs.readFileSync(path.join(cwd,f),"utf8");
const focus = read("pakopos-ir-iejimai-25-etapas.focus.js");
const cfg = () => JSON.parse(read("index.html").match(/<script[^>]+id="draw-config"[^>]*>(.*?)<\/script>/s)[1]);
const load = (expression, config = cfg()) => JSON.parse(vm.runInNewContext(
  focus.replace("installCourtPatch();","result=JSON.stringify("+expression+");")+"\nresult;",
  {window:{},config,result:null}));
const base=cfg(), plan=load("(patchCourt(config),patchApron(config),config)");
// Reject malformed or ambiguous annotations before publishing a new plan.
function validateAnnotations(records) {
  const ids = new Set();
  for (const {id, geometry} of records) {
    assert.ok(typeof id === "string" && id.length > 0 && !ids.has(id), "Invalid or duplicate annotation ID: " + id);
    ids.add(id);
    const {type, coordinates} = geometry;
    function checkPoint(point) {
      assert.ok(Array.isArray(point) && point.length >= 2 && point.every(Number.isFinite), id);
    }
    function checkLine(points) {
      assert.ok(Array.isArray(points) && points.length >= 2, id);
      points.forEach(checkPoint);
    }
    if (type === "Point") checkPoint(coordinates);
    else if (type === "LineString") checkLine(coordinates);
    else {
      assert.equal(type, "Polygon", id);
      assert.ok(coordinates.length > 0, id);
      for (const ring of coordinates) {
        checkLine(ring);
        assert.ok(ring.length >= 4, id);
        assert.deepEqual(ring[0], ring[ring.length - 1], id);
      }
    }
  }
}
validateAnnotations(base.personalSeed);
validateAnnotations(plan.personalSeed);

const courtId="f9bbc222-1eb7-4dc4-b981-2ea3b1bd75f0", serviceId="court61-service-strip";
const find=(c,key)=>c.personalSeed.find(r=>r.id===key);
const court=find(plan,courtId), service=find(plan,serviceId), before=find(base,courtId);
const rest=c=>c.personalSeed.filter(r=>![courtId,serviceId].includes(r.id));
assert.equal(JSON.stringify(rest(base)),JSON.stringify(rest(plan)));
assert.deepEqual(court.geometry,before.geometry);
assert.deepEqual(court.planRelation.vehicles,before.planRelation.vehicles);
const oldService=find(base,serviceId);
assert.deepEqual(service.geometry,oldService.geometry);
assert.deepEqual(service.planRelation.fields.slice(8,-1),oldService.planRelation.fields.slice(2).filter(f=>f.fill!=="#868d88"));
const design=load("parkingLayout(SMALL_COURT)");
assert.equal(design.metrics.bays,11);
assert(Math.abs(design.metrics.aisle-8.38)<.01);
assert(Math.abs(design.metrics.entry-2.85)<.01);
assert(Math.abs(design.metrics.service-2.31)<.01);
const local=(r)=>{const[e,n]=r.geometry.coordinates[0][0];return k=>k.geometry.coordinates.map(ring=>ring.map(([p,q])=>[p-e,n-q]));};
const closed=(pts)=>[[...pts,pts[0]]];
for(const f of design.proposal){
  assert.deepEqual(poly.difference(closed(f.points),local(court)(court)),[],f.material+" is outside the site");
  for(const id of [serviceId,"9886e3f1-fcf4-4bab-85c5-ca3aed85afcf","75675c48-73ad-4538-ba2b-fde01e3b15de"])
    assert.deepEqual(poly.intersection(closed(f.points),local(court)(find(plan,id))),[],f.material+" overlaps "+id);
}
for(const f of [...service.planRelation.fields.slice(0,8),service.planRelation.fields.at(-1)])
  assert.deepEqual(poly.difference(closed(f.points),local(service)(service)),[]);
assert.deepEqual(poly.intersection(closed(service.planRelation.fields[0].points),closed(service.planRelation.fields[2].points)),[]);
const rect=load("[[13.47,-15.95],[21.85,-15.95],[21.85,-.95],[13.47,-.95]].map(p=>parkingFrame(SMALL_COURT.rotation)(...p))");
assert.deepEqual(poly.difference(closed(rect),local(court)(court)),[]);
assert.deepEqual(poly.intersection(closed(rect),local(court)(service)),[]);
const vehicle=design.vehicle;
const road=find(base,"267159c3-5fa7-4ecb-9237-4b5a52f8a1cf");
const throughRoad=poly.union(local(court)(road),local(court)(court));
// Rounding to millimetres can create a sub-centimetre shared-boundary sliver.
function areaM2(result){
  return result.flat().reduce((sum,r)=>sum+Math.abs(r.slice(1).reduce((a,p,i)=>a+(r[i][0]*p[1]-p[0]*r[i][1])/2,0)),0);
}
assert.equal(vehicle.poses.length,301);
for (const [i,p] of vehicle.poses.entries()){
  assert(areaM2(poly.difference(closed(p.corners),i<130?throughRoad:local(court)(court)))<.003,`vehicle pose ${i} outside driving surface`);
  for(const z of [local(court)(service),...design.proposal.slice(0,2).map(p=>closed(p.points))])
    assert.deepEqual(poly.intersection(closed(p.corners),z),[],`vehicle pose ${i} overlaps occupied area`);
}
assert.throws(()=>load("parkingApproach(SMALL_COURT,4.6,2.7)"),/does not fit/);
const landing=closed(design.proposal.find(f=>f.material==="pathJoint").points);
const edge=design.proposal.find(f=>f.material==="pathJoint").points.slice(2);
const courtBorder=local(court)(court)[0];
const toEdge=(p,a,b)=>{
  const d=[b[0]-a[0],b[1]-a[1]];
  const t=Math.max(0,Math.min(1,((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/(d[0]**2+d[1]**2)));
  return Math.hypot(p[0]-a[0]-t*d[0],p[1]-a[1]-t*d[1]);
};
for (const p of edge)assert(Math.min(...courtBorder.slice(1).map((b,i)=>toEdge(p,courtBorder[i],b)))<.04);
assert.deepEqual(poly.difference(landing,local(court)(court)),[]);
const square=load("squareCourtDesign()");
const priorSquare=cfg();
find(priorSquare,courtId).planRelation.proposal=square.proposal;
assert.deepEqual(find(load("(patchCourt(config),config)",priorSquare),courtId).planRelation.proposal,court.planRelation.proposal);
const survey=local(court)(court);
assert.equal(court.planRelation.parkingDNA.geometry,"fitted-proposal");
assert.equal(court.planRelation.parkingDNA.bays,11);
assert.equal(court.planRelation.parkingDNA.entry,design.metrics.entry);
assert(poly.difference(closed(square.outline.points),survey).length>0,"former square must fail the survey fit");
for(const f of court.planRelation.proposal) {
 assert(areaM2(poly.difference(closed(f.points),survey))<.001,f.material+" is outside the actual pavement");
 assert.deepEqual(poly.intersection(closed(f.points),local(court)(find(base,"9886e3f1-fcf4-4bab-85c5-ca3aed85afcf"))),[],"original east lawn was encroached");
}
for(const id of ["9886e3f1-fcf4-4bab-85c5-ca3aed85afcf","a851f9a6-cf2a-449a-8802-b460b4f1b665","fb9a0582-ec81-4dbc-925e-c34b358653b5"])
 assert.deepEqual(find(plan,id),find(base,id),"existing right lawn or footpath changed");
const fitted=load("fitParkingToSurvey({rotation:0,start:-.10,backWest:1,backEast:21,westCount:2,eastCount:2},[[0,0],[22,0],[22,5.25],[0,5.25]])");
assert.equal(fitted.metrics.bays,4);
assert(Math.abs(fitted.profile.start-.05)<1e-8,"should move rows in, not shrink or cross the outline");
assert.throws(()=>load("fitParkingToSurvey({rotation:0,start:0,backWest:1,backEast:21,westCount:2,eastCount:2},[[0,0],[18,0],[18,5],[0,5]])"),/does not fit/);
assert.equal(load("polygonWithin([[1,1],[9,1],[9,3],[1,3]],[[0,0],[10,0],[10,10],[4,10],[4,2],[3,2],[3,10],[0,10]])"),false);
// Independent profile: the very same template must scale, rotate and reject bad widths.
const other=load("parkingLayout({rotation:31,start:0,backWest:1,backEast:21,westCount:3,eastCount:4})");
assert.equal(other.metrics.bays,7);
assert.equal(other.metrics.aisle,10);
assert.equal(other.metrics.entry,null);
assert.equal(other.proposal.length,22);
assert.throws(()=>load("parkingLayout({rotation:31,start:0,backWest:1,backEast:16,westCount:3,eastCount:4})"),/does not fit/);
console.log("Parking DNA: survey fit, existing lawn and paths untouched, old square rejected, and automatic inward nudge passed.");

// V72 actual output, not merely the generic input profile.
const zoneId="court72-technical-hardstand", turfId="75675c48-73ad-4538-ba2b-fde01e3b15de";
const final=load("(patchCourt(config),patchApron(config),patchCourtyardZone(config),config)");
const changed=new Set([courtId,serviceId,zoneId,turfId]);
assert.equal(JSON.stringify(base.personalSeed.filter(r=>!changed.has(r.id))),JSON.stringify(final.personalSeed.filter(r=>!changed.has(r.id))));
const land=find(final,turfId),hard=find(final,zoneId),full=find(base,turfId);
const toLocal=local(full);
assert(areaM2(poly.xor(toLocal(full),poly.union(toLocal(land),toLocal(hard))))<.001,"split must preserve the whole original footprint");
assert(areaM2(poly.intersection(toLocal(land),toLocal(hard)))<.001,"do not paint the same space twice");
assert(areaM2(poly.intersection(toLocal(hard),toLocal(court)))<.001);
assert(areaM2(poly.intersection(toLocal(hard),toLocal(find(base,"auto-building-cf6d1711-42bc-528d-9bf4-4a081d1ea2a3"))))<.001);
assert.equal(hard.planRelation.confidence,"approximate-material-boundary");
const custom=cfg();find(custom,turfId).geometry.coordinates[0][1][0]-=.2;
assert.equal(load("patchCourtyardZone(config)",custom),null);
const prev71=cfg();find(prev71,courtId).planRelation.proposal=load("parkingLayout(SMALL_COURT,{...PARKING_DNA,backBand:.28}).proposal");
assert.deepEqual(find(load("(patchCourt(config),config)",prev71),courtId).planRelation.proposal,court.planRelation.proposal);
const prior72=cfg();find(prior72,courtId).planRelation.proposal=load("parkingLayout(SMALL_COURT,COURT_FINISH).proposal");
assert.deepEqual(find(load("(patchCourt(config),config)",prior72),courtId).planRelation.proposal,court.planRelation.proposal);
const result72=find(final,courtId).planRelation;
const v73joint=result72.proposal.find(p=>p.material==="pathJoint");
const walk=find(base,"fb9a0582-ec81-4dbc-925e-c34b358653b5");
const roundedPoint=xy=>xy.map(x=>Math.round(x*1000)/1000);
const surveyMouth=local(court)(walk)[0].slice(0,2).reverse().map(roundedPoint);
assert.deepEqual(v73joint.points.slice(2),surveyMouth,"meet the actual two corners of the junction");
assert(areaM2(poly.difference(closed(v73joint.points),survey))<.001);
assert(areaM2(poly.intersection(closed(v73joint.points),local(court)(walk)))<.001);
assert.equal(load("surveyPathJoint([[0,0],[5,0],[5,5],[0,5],[0,0]],[[1,0],[4,0],[4,-2],[2,-3],[1,-2]])"),null);
for(const id of ["a802bc5a-4e57-4122-8bb6-b2782a296b36","b5792bfa-4862-4e59-8623-39364595acc5"]){
 const seam=find(base,id).geometry.coordinates.map(roundedPoint);
 assert(seam.every(p=>before.geometry.coordinates[0].some(q=>roundedPoint(q).every((x,i)=>x===p[i]))),"east seam must already follow the lot outline");
 const walkEdge=find(base,"a851f9a6-cf2a-449a-8802-b460b4f1b665").geometry.coordinates.flat();
 assert(seam.every(p=>walkEdge.some(q=>roundedPoint(q).every((x,i)=>x===p[i]))),"east seam must also touch the existing walk");
 assert.deepEqual(find(final,id),find(base,id));
}
assert.deepEqual(result72.proposal,court.planRelation.proposal);
assert.equal(result72.parkingDNA.paintWidth,.12);
assert.equal(result72.parkingDNA.bays,11);
for(const [i,p] of vehicle.poses.entries())for(const f of result72.proposal.filter(f=>f.material==="bayZone"))
  assert.deepEqual(poly.intersection(closed(p.corners),closed(f.points)),[],`V72 vehicle pose ${i} overlaps a bay`);
const projected=load(`projectDoor([84.657,267.925],[[89.415,273.426],[89.62,268.227],[79.974,267.64],[79.625,272.727],[89.415,273.426]],1.05)`);
assert(projected.offset<.005,"recorded technical door should land on its exact frontage");
assert.equal(load("projectDoor([5,2],[[0,0],[10,0],[10,10],[0,10],[0,0]],1.05)"),null);
assert.equal(load("projectDoor([.08,.04],[[0,0],[10,0],[10,10],[0,10],[0,0]],1.05)"),null);
console.log("Courtyard DNA: atlas hardstand split, unchanged exterior, migration, swept aisle, and observed technical door passed.");

// Reproduce a court61 draft whose saved order predates the new hardstand seed.
// The new baseline already splits the lawn, so restoring only that old order
// otherwise leaves an uncovered hole. Use the actual migrated stock geometry.
{
 const clone=value=>JSON.parse(JSON.stringify(value));
 const decoded=record=>({
  id:record.id,kind:record.kind,form:"area",intent:record.intent,
  points:record.geometry.coordinates[0].slice(0,-1).map(([e,n])=>
   [Math.round((e-final.origin[0])*1000)/1000,Math.round((final.origin[1]-n)*1000)/1000]),
  controls:{},paintColor:record.paintColor,
 });
 const stock=[court,land,hard].map(decoded);
 const lawn=stock.find(item=>item.id===turfId),paving=stock.find(item=>item.id===zoneId);
 const legacy={seedVersion:"court61",order:[courtId,turfId,"untouched-tail"],items:[],history:[],ink:83};
 const expected=[courtId,turfId,zoneId,"untouched-tail"];
 const recover=(snapshot,baseline=stock)=>load(
  "recoverCourtyardOrder(config.testSnapshot,config.testStock)",
  {testSnapshot:snapshot,testStock:baseline});
 const unchanged=(snapshot,message)=>assert.deepEqual(recover(snapshot),snapshot.order,message);

 assert.deepEqual(recover(legacy),expected,"restore exactly the missing stock hardstand beside the split lawn");
 const purity=load("({order:recoverCourtyardOrder(config.testSnapshot,config.testStock),snapshot:config.testSnapshot,stock:config.testStock})",
  {testSnapshot:clone(legacy),testStock:clone(stock)});
 assert.deepEqual(purity.snapshot,legacy,"recovery must not mutate the saved draft or its settings");
 assert.deepEqual(purity.stock,stock,"recovery must not mutate the seed geometry");
 assert.deepEqual(recover({...legacy,order:expected}),expected,"repeated recovery must not duplicate or reorder the hardstand");
 unchanged({...legacy,order:[zoneId,...legacy.order]},"preserve a hardstand already placed in the user's order");
 unchanged({...legacy,items:[clone(paving)]},"an excluded edited hardstand must not be reinserted");
 unchanged({...legacy,deleted:[zoneId]},"respect an explicit hardstand deletion");
 unchanged({...legacy,knownSeedIds:stock.map(item=>item.id)},"a known seed absent from the saved order was deliberately excluded");
 assert.deepEqual(recover({...legacy,knownSeedIds:[courtId,turfId],deleted:["unrelated-deletion"]}),expected,
  "a formerly unknown hardstand can be introduced without reviving unrelated deletions");
 unchanged({...legacy,order:[courtId,"untouched-tail"]},"do not recreate a surface when its lawn anchor was removed");

 const modified=clone(lawn);modified.points[0][0]+=.20;
 unchanged({...legacy,items:[modified]},"preserve a manually reshaped lawn");
 unchanged({...legacy,items:[{...clone(lawn),controls:{0:[...lawn.points[0]]}}]},"do not infer a surface across a custom curved anchor");
 unchanged({...legacy,items:[{...clone(lawn),holes:[[...clone(lawn.points)]]}]},"preserve custom lawn holes");
 unchanged({...legacy,items:[{...clone(lawn),kind:"walk"}]},"respect a lawn converted to another material");
 assert.deepEqual(recover({...legacy,items:[{...clone(lawn),holes:[]}]}),expected,
  "an unchanged explicitly saved stock lawn with no holes remains recoverable");
 assert.deepEqual(recover(legacy,stock.filter(item=>item.id!==zoneId)),legacy.order,
  "never insert a missing or unavailable stock object");

 const occupied={...clone(paving),id:"custom-hardstand",paintColor:"#a1a1a1"};
 unchanged({...legacy,order:[...legacy.order,occupied.id],items:[occupied]},
  "do not paint over a custom surface occupying the missing hardstand");
 const outside={...clone(occupied),id:"custom-outside",points:occupied.points.map(([x,y])=>[x+100,y+100])};
 const outsideState={...legacy,order:[outside.id,...legacy.order],items:[outside],
  history:[{ids:[outside.id],previous:[clone(outside)],start:null}]};
 assert.deepEqual(recover(outsideState),[outside.id,...expected],
  "unrelated custom work and its ordering must not prevent this isolated repair");
 const outsideResult=load("({order:recoverCourtyardOrder(config.testSnapshot,config.testStock),snapshot:config.testSnapshot})",
  {testSnapshot:clone(outsideState),testStock:clone(stock)});
 assert.deepEqual(outsideResult.snapshot,outsideState,"retain the unrelated custom object, history and settings unchanged");
 const right=Math.max(...paving.points.map(p=>p[0])),top=Math.min(...paving.points.map(p=>p[1]));
 const touching={...clone(occupied),id:"custom-touching",points:[[right,top],[right+2,top],[right+2,top+2],[right,top+2]]};
 assert.deepEqual(recover({...legacy,order:[...legacy.order,touching.id],items:[touching]}),[...expected,touching.id],
  "a shared bounding-box edge is not an overlapping filled area");
 const line={...clone(occupied),id:"custom-line",kind:"kerb",form:"line",points:paving.points.slice(0,2)};
 assert.deepEqual(recover({...legacy,order:[...legacy.order,line.id],items:[line]}),[...expected,line.id],
  "an existing line is not a custom filled surface");

 for(const [label,entry] of [
  ["changed IDs",{ids:[zoneId],previous:[],start:null}],
  ["deleted previous object",{ids:[],previous:[clone(paving)],start:null}],
  ["pending previous draft",{ids:[],previous:[],start:clone(paving)}],
 ])unchanged({...legacy,history:[entry]},"respect hardstand editing evidence in history: "+label);
 console.log("Courtyard recovery: legacy order repaired once, custom geometry and explicit or historical deletions preserved.");
}

// Keep the traced western curb and retire only the duplicate design stripe.
const westKerbId="e30fb92c-7ec1-4d6d-8cf5-92a420f5d273";
assert.deepEqual(find(final,westKerbId),find(base,westKerbId));
const fixedFields=find(final,serviceId).planRelation.fields;
const apronEnd=fixedFields.at(-1);
assert(apronEnd.points.every(p=>p[1]>10.3));
const missingKerb=cfg();missingKerb.personalSeed=missingKerb.personalSeed.filter(r=>r.id!==westKerbId);
const guarded=load("(patchApron(config),config)",missingKerb);
const oldRim=find(guarded,serviceId).planRelation.fields.at(-1);
assert(Math.min(...oldRim.points.map(p=>p[1]))<-4,"when the traced kerb is absent keep the legacy strip");
assert.deepEqual(fixedFields.slice(0,-1),find(guarded,serviceId).planRelation.fields.slice(0,-1),"containers, pad and turf must not move");

// Keep the atlas-traced continuous pavement east of Kretingos g. 51.
// This is a geometric map regression, not a claim about real grades,
// accessibility, interior access or the visible end of the district clip.
const eastWalk=find(base,"a851f9a6-cf2a-449a-8802-b460b4f1b665");
const verge=find(base,"fc924f0c-35a0-4365-ba21-0e64604db43d");
const residence=find(base,"74f21f99-48dd-4845-bbd0-9ed76a4af49f");
const facadeStrip=find(base,"facade-paving-dc6ad224-d2f2-523b-93fc-eba968abb6de");
const siteDrawing=r=>r.geometry.coordinates.map(ring=>ring.map(([x,y])=>[x-base.origin[0],base.origin[1]-y]));
const eastRoute=closed([[126.5,270],[128.4,270],[128.4,282],[126.5,282]]);
assert(areaM2(poly.difference(eastRoute,siteDrawing(eastWalk)))<.001,"east-side surveyed path must stay continuous in the reviewed section");
for (const obstacle of [residence,verge])
  assert(areaM2(poly.intersection(eastRoute,siteDrawing(obstacle)))<.001);
assert(areaM2(poly.intersection(siteDrawing(facadeStrip),siteDrawing(residence)))<.001,"the facade paving must stay outside the wall");
assert(areaM2(poly.intersection(siteDrawing(eastWalk),siteDrawing(facadeStrip)))>20,"existing facade paving must connect to the common pavers");
for (const record of [eastWalk,verge,residence,facadeStrip])
  assert.deepEqual(find(final,record.id),record,"court styling must not move this facade, walk or lawn");
console.log("Kretingos 51: continuous eastern paving, clear facade, and unmodified survey boundaries.");

// Maxima west frontage is a different, oblique site: guard the existing
// continuous 2D route and the apron without imposing the courtyard template.
const westMarketWalk=find(base,"0ea6d938-7237-47b3-8bc0-5c4300b9941d");
const westMarketStrip=find(base,"facade-paving-ebd56251-7e6f-5cb8-b856-2edc111e3851-verge0");
const market=find(base,"auto-building-4425e20f-9a10-596f-b64f-b106df9a1b4f");
const marketVerge=find(base,"756dd478-3356-4d08-9195-f963e975156e");
const marketApron=find(base,"maxima-covered-entry-apron");
const marketParking=find(base,"row33-3");
const westWitness=closed([[23.69,211],[25.16,211],[22.87,245.5],[21.21,245.5]]);
const apronWitness=closed([[18,241.1],[23.2,241.45],[23.3,239.88],[21.55,239.77],[21.51,240.3],[18,240.07]]);
const marketPaving=poly.union(siteDrawing(westMarketWalk),siteDrawing(marketApron));
assert(areaM2(poly.difference(westWitness,siteDrawing(westMarketWalk)))<.001,"west facade walkway must remain continuous");
assert(areaM2(poly.difference(apronWitness,marketPaving))<.001,"paved approach must connect to the west entry deck");
for(const obstacle of [market,marketVerge,marketParking])
  for(const witness of [westWitness,apronWitness])
    assert(areaM2(poly.intersection(witness,siteDrawing(obstacle)))<.001,"route witness encroaches on "+obstacle.id);
assert(areaM2(poly.intersection(siteDrawing(westMarketStrip),siteDrawing(westMarketWalk)))>19,"the narrow facade strip is part of the continuous walk");
for(const feature of [westMarketWalk,westMarketStrip,market,marketVerge,marketApron,marketParking])
  assert.deepEqual(find(final,feature.id),feature,"courtyard rules must not reshape existing Maxima site features");
assert.equal(find(base,"door-7").planRelation.uncertain,true,"the northern door is still only approximate");
console.log("Maxima: continuous west facade paving and customer approach, no encroachment, unchanged original site features.");

// Source-only detail, inside the existing 100 m district. Do not silently add
// a door, reuse nearby passage records, or expand the map to draw no. 49.
const stairDetail=load("residenceStairDetail(config.origin)");
assert.deepEqual(stairDetail.filter(s=>s.role==="edge").map(s=>s.id),Array.from({length:9},(_,i)=>531832+i));
assert.deepEqual(stairDetail.filter(s=>s.role==="tread").map(s=>s.id),Array.from({length:10},(_,i)=>411599+i));
for(const {points} of stairDetail){
  assert(points.length>=2);
  for(const [x,z] of points){
    assert(x>107&&x<114&&z>261&&z<264);
    assert(Math.hypot(x-52.879128461057256,z-218.07452327299706)<100);
  }
}
assert.deepEqual(stairDetail.find(f=>f.id===531832).points,[[111.922,263.741],[112.016,262.569]]);
assert(!base.personalSeed.some(r=>r.id==="kretingos51-survey-stairs"));
assert(areaM2(poly.intersection(eastRoute,siteDrawing(residence)))<.001);
console.log("Kretingos 51: 19 surveyed north stair lines, no editable seed or inferred door.");

// Liepojos 2: paint surveyed exterior edge only, on existing paving.
const liepojosLanding=load("liepojos2LandingDetail(config.origin)");
assert.deepEqual(liepojosLanding,[{id:531809,role:"edge",points:[[12.581,276.576],[14.163,276.705],[13.639,282.715]]}]);
const liepojosRoof=siteDrawing(find(base,"auto-building-89381321-bd1a-591b-bd1c-f6c179e9e60a"));
const liepojosWalk=siteDrawing(find(base,"60887bca-f47c-4a6a-a0de-451a0daabefc"));
const liepojosStrip=siteDrawing(find(base,"facade-paving-3893b855-3dd4-57e9-b3e7-534c9942542e"));
const pavedLiepojos=poly.union(liepojosWalk,liepojosStrip);
const vertices=liepojosLanding[0].points;
for(let i=1;i<vertices.length;i++){
  const [x,z]=vertices[i-1],[u,v]=vertices[i];
  for(let k=0;k<=50;k++){
    const a=x+(u-x)*k/50,b=z+(v-z)*k/50,e=.008;
    assert(Math.hypot(a-52.879128461057256,b-218.07452327299706)<100);
    const witness=closed([[a-e,b-e],[a+e,b-e],[a+e,b+e],[a-e,b+e]]);
    assert(areaM2(poly.intersection(witness,liepojosRoof))<1e-8,"landing must not paint the roof");
    assert(areaM2(poly.difference(witness,pavedLiepojos))<2e-6,"landing remains on existing paving");
  }
}
assert(!base.personalSeed.some(r=>r.id==="liepojos2-survey-landing"));
console.log("Liepojos 2: surveyed site edge on existing paving, no roof overlap or inferred door.");

// Liepojos 4: surveyed exterior stair detail, no change to the building or passage.
const liepojos4Landing=load("liepojos4LandingDetail(config.origin)");
assert.deepEqual(liepojos4Landing.filter(x=>x.role==="edge").map(x=>x.id),[531655,532074]);
assert.deepEqual(liepojos4Landing.filter(x=>x.role==="tread").map(x=>x.id),[411640,411642,411641,411643]);
assert.deepEqual(liepojos4Landing[0].points[1],liepojos4Landing[1].points[2],"the landing edges meet exactly");
assert.equal(liepojos4Landing.length,6);
const no4Roofs=["auto-building-89c269b2-d7d6-5235-ab08-84d950e3d1ee","4f6e982f-2a23-462d-8c32-c7c28a652429"].map(id=>find(base,id));
for(const {points} of liepojos4Landing)for(let i=1;i<points.length;i++){
  const [x,z]=points[i-1],[u,v]=points[i];
  for(let k=0;k<=32;k++){
    const a=x+(u-x)*k/32,b=z+(v-z)*k/32,e=.105;
    assert(Math.hypot(a-52.879128461057256,b-218.07452327299706)<99.8);
    const witness=closed([[a-e,b-e],[a+e,b-e],[a+e,b+e],[a-e,b+e]]);
    assert(areaM2(poly.difference(witness,liepojosWalk))<1e-8,"edge and stroke stay on the existing sidewalk");
    for(const roof of no4Roofs)assert(areaM2(poly.intersection(witness,siteDrawing(roof)))<1e-8,"no edge on the roof");
  }
}
assert(!find(final,"liepojos4-survey-landing"),"not a new editable feature or a migration");
for(const roof of no4Roofs)assert.deepEqual(find(final,roof.id),roof);
console.log("Liepojos 4: surveyed connected exterior edges, stroke on existing paving and away from the roofs.");

// Liepojos 6: render an exterior survey stroke through the existing district
// clip. Only the part over existing paving and away from any roof is visible.
const no6=load("liepojos6LandingDetail(config.origin)");
assert.deepEqual(no6,[{id:531822,role:"edge",points:[[44.859,325.31],[45.773,313.998],[43.877,313.861]]}]);
const districtCenter=[52.879128461057256,218.07452327299706];
const byCenter=([x,z])=>Math.hypot(x-districtCenter[0],z-districtCenter[1]);
assert(byCenter(no6[0].points[0])>107&&no6[0].points.slice(1).every(p=>byCenter(p)<97));
assert.match(read("index.html"),/id:'corrections','clip-path':'url\(#district\)'/);
const no6Roofs=["auto-building-37b9c739-532c-556a-8230-0181429f0756","88e0c28a-02b0-50fa-8964-7a5645acaaff","fcfd017a-91f3-55c9-a99a-7481a024222e"].map(id=>find(base,id));
for(let i=1;i<no6[0].points.length;i++){
  const [x,z]=no6[0].points[i-1],[u,v]=no6[0].points[i];
  for(let k=0;k<=250;k++){
    const a=x+(u-x)*k/250,b=z+(v-z)*k/250,e=.105;
    // The outer boundary fringe is cut by the SVG clip itself.
    if(byCenter([a,b])>99.85)continue;
    const witness=closed([[a-e,b-e],[a+e,b-e],[a+e,b+e],[a-e,b+e]]);
    assert(areaM2(poly.difference(witness,liepojosWalk))<1e-8,"visible stroke remains on the sidewalk");
    for(const roof of no6Roofs)assert(areaM2(poly.intersection(witness,siteDrawing(roof)))<1e-8,"visible stroke stays off the roof");
  }
}
assert(!find(final,"liepojos6-survey-landing"));
console.log("Liepojos 6: surveyed edge clipped to the original district, on existing paving, with no route or door inferred.");

// Liepojos 6: only the verified exterior pavement sliver, not a path through the roof.
const patch6=closed(load("liepojos6Seam(config.origin)"));
assert(areaM2(poly.difference(patch6,liepojosWalk))>.26&&areaM2(poly.difference(patch6,liepojosWalk))<.29);
assert(areaM2(poly.intersection(patch6,liepojosWalk))>.045);
for(const roof of no6Roofs)assert(areaM2(poly.intersection(patch6,siteDrawing(roof)))<.001);
const westApproach=closed([[31.51,310.86],[31.78,310.86],[31.78,310.98],[31.51,310.98]]);
assert(areaM2(poly.difference(westApproach,liepojosWalk))>.02,"the current gap must be measurable before filling");
assert(areaM2(poly.difference(westApproach,poly.union(liepojosWalk,patch6)))<.0001);
assert(!find(final,"liepojos6-survey-seam"));
console.log("Liepojos 6: only a local paved seam is filled, source and roof tests pass.");

// Liepojos 2 south: one exterior outline only; no door or ramp grade inferred.
const south=load("liepojos2SouthDetail(config.origin)");
assert.deepEqual(south,[{id:517342,role:"edge",points:[[1.613,295.325],[1.452,297.271],[2.679,297.366],[2.715,296.743],[12.597,297.576],[12.71,296.194],[4.742,295.55]]}]);
const southRoof=find(base,"auto-building-89c269b2-d7d6-5235-ab08-84d950e3d1ee");
for(let i=1;i<south[0].points.length;i++){
  const [x,z]=south[0].points[i-1],[u,v]=south[0].points[i];
  for(let k=0;k<=64;k++){
    const a=x+(u-x)*k/64,b=z+(v-z)*k/64,e=.105;
    assert(byCenter([a,b])<99.8);
    const witness=closed([[a-e,b-e],[a+e,b-e],[a+e,b+e],[a-e,b+e]]);
    assert(areaM2(poly.difference(witness,pavedLiepojos))<1e-8,"visible stroke stays on existing pavement");
    for(const roof of [liepojosRoof,siteDrawing(southRoof)])
      assert(areaM2(poly.intersection(witness,roof))<1e-8,"visible exterior edge cannot paint either roof");
  }
}
assert(!find(final,"liepojos2-south-approach"));
console.log("Liepojos 2 south: exterior limit matches the measured edge; roof ends stay hidden.");
