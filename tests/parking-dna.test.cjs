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
assert.deepEqual(court.planRelation.proposal,square.proposal);
assert.equal(court.planRelation.parkingDNA.geometry,"architectural-proposal");
assert.equal(square.metrics.side,24);
assert.equal(square.metrics.area,576);
assert.equal(square.metrics.bays,12);
assert.equal(square.metrics.westCount,square.metrics.eastCount);
assert(Math.abs(square.metrics.aisle-7.20)<.01);
const outline=closed(square.outline.points);
const sides=square.outline.points.map((a,i)=>{
  const b=square.outline.points[(i+1)%4];
  return [b[0]-a[0],b[1]-a[1]];
});
for(let i=0;i<4;i++){
 const a=sides[i],b=sides[(i+1)%4];
 assert(Math.abs(Math.hypot(...a)-24)<.002,"square side must be exactly 24m");
 assert(Math.abs(a[0]*b[0]+a[1]*b[1])<.05,"square corner must be right angled");
}
const islands=square.proposal.filter(x=>x.material==="kerbTrim");
assert.equal(islands.length,4); // east lawn, container rim and two twin grass blocks
const serviceSolid=closed(islands[1].points);
for(const f of square.proposal.filter(x=>["bayZone","paint","containerPad","containerRim"].includes(x.material)))
  assert.deepEqual(poly.difference(closed(f.points),outline),[],f.material+" is outside square");
const zoneBoxes=square.proposal.filter(p=>p.material==="bayZone").map(p=>closed(p.points));
const [westZone,eastZone]=zoneBoxes;
assert.deepEqual(poly.intersection(westZone,serviceSolid),[]);
assert.deepEqual(poly.intersection(westZone,eastZone),[]);
assert.equal(square.containers.length,6);
for(let i=1;i<6;i++)assert(Math.abs(Math.hypot(...square.containers[i].map((p,j)=>p-square.containers[i-1][j]))-square.metrics.containerPitch)<.002);
const active=poly.union(outline,local(court)(road),closed(square.proposal.find(f=>f.material==="entryApron").points));
assert.equal(square.vehicle.poses.length,301);
for(const [i,p] of square.vehicle.poses.entries()){
  assert(areaM2(poly.difference(closed(p.corners),i<130?active:outline))<.003,`new proposal pose ${i} outside driving surface`);
  for(const z of [serviceSolid,...zoneBoxes])
    assert.deepEqual(poly.intersection(closed(p.corners),z),[],`new proposal pose ${i} overlaps occupied area`);
}
const eastApron=closed(square.proposal.find(f=>f.material==="walkSurface").points);
for(const b of base.personalSeed.filter(r=>r.kind==="building"&&r.geometry.type==="Polygon")){
 assert.deepEqual(poly.intersection(outline,local(court)(b)),[],"square reaches a building");
 assert.deepEqual(poly.intersection(eastApron,local(court)(b)),[],"east apron reaches a building");
}
const currentPath=find(base,"fb9a0582-ec81-4dbc-925e-c34b358653b5");
const pathJoint=closed(square.proposal.filter(f=>f.material==="walkSurface")[1].points);
assert(areaM2(poly.intersection(pathJoint,local(court)(currentPath)))>.7,"southern connection must match the path");
// Independent profile: the very same template must scale, rotate and reject bad widths.
const other=load("parkingLayout({rotation:31,start:0,backWest:1,backEast:21,westCount:3,eastCount:4})");
assert.equal(other.metrics.bays,7);
assert.equal(other.metrics.aisle,10);
assert.equal(other.metrics.entry,null);
assert.equal(other.proposal.length,22);
assert.throws(()=>load("parkingLayout({rotation:31,start:0,backWest:1,backEast:16,westCount:3,eastCount:4})"),/does not fit/);
console.log("Parking DNA: 24m square, mirrored 6+6 rows, six centered containers, connected path, full vehicle approach, and original survey passed.");
