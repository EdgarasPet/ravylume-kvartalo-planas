window.latestPlanChange={"revision":"court-v81-20261207-saved-courtyard-surface","pose":[75,283,42]};
// Targeted bootstrap data migration until the monolithic index is split.
// Reuse existing world-space court patterns and marking palette, without changing survey geometry or saved local edits.
(()=>{
// Parking DNA: sizes are metres in a surveyed, site-local frame. The
// dimensions below are project targets, not a road or accessibility standard.
const PARKING_DNA=Object.freeze({
  bayWidth:2.5,bayDepth:5,paintWidth:.10,minAisle:7,cap:.32,backBand:.38,thresholdBand:.46,
  palette:Object.freeze({paint:"#faf4df",drive:"#878984",bay:"#676d67",edge:"#acaa9d",kerb:"#bcb9ae",turf:"#819a78",pad:"#a9a89f"}),
});
const COURT_FINISH=Object.freeze({...PARKING_DNA,paintWidth:.12,cap:.42,backBand:0});
const SMALL_COURT=Object.freeze({
  rotation:4.31,start:-15.95,backWest:8.47,backEast:26.85,westCount:5,eastCount:6,
  entryOpen:[-20.15,-17.30],entrySlope:[[.31,-20.15],[.28,-17.30]],
  southWalk:[[7.96,.008],[10.23,.084]],
  streetApproach:{u:-7.5,radius:4.2},
  serviceEast:6.11,driveTurn:{start:2.8,turn:12.9,north:-18.70,radius:4.2,end:-4.7},
});
function parkingFrame(rotation){
  const t=rotation*Math.PI/180,c=Math.cos(t),s=Math.sin(t);
  return (u,v)=>[+(u*c-v*s).toFixed(3),+(u*s+v*c).toFixed(3)];
}
// A low-speed 2D check, not a steering or construction certification.
function parkingApproach(site,length=4.60,width=1.85){
  if(!site.driveTurn)return null;
  const {start,turn,north,radius,end}=site.driveTurn;
  if(![start,turn,north,radius,end,length,width].every(Number.isFinite)||
     start>=turn||radius<=0||end<=north+radius||length<=0||width<=0)throw new RangeError("Invalid vehicle approach");
  const frame=parkingFrame(site.rotation),poses=[];
  function pose(x,z,a){
    const c=Math.cos(a),s=Math.sin(a);
    const corners=[[-length/2,-width/2],[length/2,-width/2],[length/2,width/2],[-length/2,width/2]]
      .map(([u,v])=>frame(x+u*c-v*s,z+u*s+v*c));
    poses.push({center:frame(x,z),corners});
  }
  if(site.streetApproach){
    const u=site.streetApproach.u,r=site.streetApproach.radius;
    if(!Number.isFinite(u)||!Number.isFinite(r)||r<=0||u+r>=start||
      (site.entryOpen&&width>site.entryOpen[1]-site.entryOpen[0]-.20))
      throw new RangeError("Vehicle does not fit the entry");
    const v=north-r;
    for(let i=0;i<=90;i++){
      const a=i*Math.PI/180;
      pose(u+r*(1-Math.cos(a)),v+r*Math.sin(a),Math.PI/2-a);
    }
    for(let i=1;i<40;i++)pose(u+r+(start-u-r)*i/40,north,0);
  }
  for(let i=0;i<=40;i++)pose(start+(turn-start)*i/40,north,0);
  for(let i=1;i<=90;i++){
    const a=i*Math.PI/180;
    pose(turn+radius*Math.sin(a),north+radius*(1-Math.cos(a)),a);
  }
  for(let i=1;i<=40;i++)pose(turn+radius,north+radius+(end-north-radius)*i/40,Math.PI/2);
  return {length,width,poses};
}
function parkingLayout(site,dna=PARKING_DNA){
  const {bayWidth:w,bayDepth:d,paintWidth:line,minAisle,cap}=dna;
  const {backWest,backEast,start,westCount,eastCount,entryOpen,entrySlope,serviceEast}=site;
  const aisle=backEast-backWest-2*d;
  if(![site.rotation,w,d,line,minAisle,cap,start,backWest,backEast,aisle].every(Number.isFinite)||
    w<=0||d<=0||line<=0||line>=w||cap<line/2||minAisle<=0||aisle<minAisle||
    ![westCount,eastCount].every(n=>Number.isSafeInteger(n)&&n>=1&&n<=250))
    throw new RangeError("Parking profile does not fit");
  const frame=parkingFrame(site.rotation),half=line/2;
  const field=(material,points)=>({material,points:points.map(p=>frame(...p))});
  const rect=(material,x0,y0,x1,y1)=>field(material,[[x0,y0],[x1,y0],[x1,y1],[x0,y1]]);
  const zones=[],edges=[],paint=[];
  for(const [back,count,west] of [[backWest,westCount,true],[backEast,eastCount,false]]){
    const u0=west?back:back-d,u1=west?back+d:back;
    zones.push(rect("bayZone",u0,start,u1,start+count*w));
    if(dna.backBand>0)edges.push(rect("backBand",west?back:back-dna.backBand,start,
      west?back+dna.backBand:back,start+count*w));
    for(let i=0;i<=count;i++){
      const v=start+i*w;
      paint.push(rect("paint",west?u0+half:u0,v-half,west?u1:u1-half,v+half));
      paint.push(rect("paint",back-half,v-(i===0?half:cap),back+half,v+(i===count?half:cap)));
    }
  }
  if(entrySlope){
    const [[a,b],[c,e]]=entrySlope;
    if(![a,b,c,e].every(Number.isFinite)||e<=b)throw new RangeError("Invalid entrance profile");
    // Discreet flush joint within the measured seam, not a raised kerb.
    zones.push(field("entryJoint",[[a+.075,b],[a+.075+dna.thresholdBand,b],[c+.075+dna.thresholdBand,e],[c+.075,e]]));
  }
  if(site.southWalk){
    const [[a,b],[c,e]]=site.southWalk;
    if(![a,b,c,e].every(Number.isFinite)||a>=c)throw new RangeError("Invalid footpath seam");
    // Match the existing path mouth with a flush landing; no new path
    // crosses the car park and no kerb blocks the observed mouth.
    zones.push(field("pathJoint",[[a,b-.44],[c,e-.44],[c,e],[a,b]]));
  }
  const metrics={bays:westCount+eastCount,westCount,eastCount,width:w,depth:d,paintWidth:line,aisle,
    entry:entryOpen?entryOpen[1]-entryOpen[0]:null,service:serviceEast==null?null:backWest-half-serviceEast};
  const dimensions=[
    {label:"Manevravimas",value:aisle,points:[[backWest+d,-8],[backEast-d,-8]]},
    {label:"Vietos plotis",value:w,points:[[backEast-d-.65,start],[backEast-d-.65,start+w]]},
    {label:"Vietos gylis",value:d,points:[[backWest,start-.7],[backWest+d,start-.7]]},
    ...(metrics.service==null?[]:[{label:"Konteinerių tarpas",value:metrics.service,points:[[serviceEast,-11.65],[backWest-half,-11.65]]}]),
    ...(entrySlope?[{label:"Įvaža",value:metrics.entry,points:entrySlope.map(([x,y])=>[x-.55,y])}]:[]),
  ].map(x=>({...x,points:x.points.map(p=>frame(...p))}));
  return {proposal:[...zones,...edges,...paint],finishes:[...zones,...edges].map(f=>f.material),dimensions,metrics,vehicle:parkingApproach(site)};
}
// The architectural variant is a separate proposal, not a change to the
// surveyed coordinates. Its parking and service geometry share one frame.
const SQUARE_COURT=Object.freeze({
  ...SMALL_COURT,start:-15.60,backWest:6.75,backEast:23.95,westCount:6,eastCount:6,
  extent:[.45,-20.10,24.45,3.90],service:[.94,-15.34,4.50,1.34],
  eastApron:[24.45,-20.10,30.45,.38],eastGreen:[25.55,-17.16,29.24,-2.36],
  entryOpen:[-19.85,-16.05],entrySlope:[[.32,-19.85],[.26,-16.05]],
  southWalk:[[12.08,3.90],[14.36,3.90]],serviceEast:4.50,
});
function squareCourtDesign(site=SQUARE_COURT){
  const [x0,y0,x1,y1]=site.extent;
  const [sx0,sy0,sx1,sy1]=site.service;
  if(Math.abs(x1-x0-y1+y0)>1e-6||sx0<=x0||sx1>=site.backWest||sy0<=y0||sy1>=y1)
    throw new RangeError("Invalid square or service island");
  const frame=parkingFrame(site.rotation),field=(material,points)=>({material,points:points.map(p=>frame(...p))});
  const rect=(material,a,b,c,d)=>field(material,[[a,b],[c,b],[c,d],[a,d]]);
  const pol=[];
  const box=(m,a,b,c,d)=>pol.push(rect(m,a,b,c,d));
  const outline=rect("drive",x0,y0,x1,y1);
  pol.push(outline);
  box("walkSurface",...site.eastApron);
  function green(b){
    const [a,c,d,e]=b;
    box("kerbTrim",a,c,d,e);
    box("turfSolid",a+.14,c+.14,d-.14,e-.14);
  }
  green(site.eastGreen);
  const [entN,entS]=site.entryOpen;
  // Border is deliberately interrupted at the two real connections.
  box("edgeLine",x0,y0,x1,y0+.125);
  box("edgeLine",x1-.125,y0,x1,y1);
  box("edgeLine",x0,y0,x0+.125,entN);
  box("edgeLine",x0,entS,x0+.125,y1);
  box("edgeLine",x0,y1-.125,site.southWalk[0][0],y1);
  box("edgeLine",site.southWalk[1][0],y1-.125,x1,y1);
  pol.push(field("entryApron",[[.16,entN],[1.32,entN],[1.32,entS],[.12,entS]]));
  box("walkSurface",site.southWalk[0][0],y1-.58,site.southWalk[1][0],y1);
  box("kerbTrim",sx0,sy0,sx1,sy1);
  box("serviceDeck",sx0+.13,sy0+.13,sx1-.13,sy1-.13);
  const cx=(sx0+sx1)/2, greenDepth=2.28;
  green([sx0+.26,sy0+.26,sx1-.26,sy0+.26+greenDepth]);
  green([sx0+.26,sy1-.26-greenDepth,sx1-.26,sy1-.26]);
  const first=sy0+.26+greenDepth+.22,last=sy1-.26-greenDepth-.22;
  const step=(last-first)/6;
  function circle(m,u,v,r){
    pol.push(field(m,Array.from({length:28},(_,i)=>[u+r*Math.cos(i*Math.PI/14),v+r*Math.sin(i*Math.PI/14)])));
  }
  const containers=[];
  for(let i=0;i<6;i++){
    const a=first+i*step,b=a+step,v=(a+b)/2;
    box("containerPad",sx0+.39,a+.045,sx1-.39,b-.045);
    circle("containerRim",cx,v,.52);
    circle("containerBody",cx,v,.43);
    circle(i===3?"containerAccent":"containerInlet",cx,v,.255);
    containers.push(frame(cx,v));
  }
  const layout=parkingLayout(site);
  const dimensions=[
    ...layout.dimensions,
    {label:"Aikštelės kraštinė",value:x1-x0,points:[[x0,y0-1.10],[x1,y0-1.10]].map(p=>frame(...p))},
    {label:"Aikštelės gylis",value:y1-y0,points:[[x1+1.05,y0],[x1+1.05,y1]].map(p=>frame(...p))},
  ];
  const proposal=[...pol,...layout.proposal.filter(p=>p.material!=="pathJoint"&&p.material!=="entryJoint")];
  const metrics={...layout.metrics,side:x1-x0,area:(x1-x0)*(y1-y0),containerCount:containers.length,containerPitch:step};
  return {...layout,square:true,outline,proposal,finishes:proposal.map(f=>f.material),containers,dimensions,metrics};
}
// Hard fit check in the surveyed local frame. Do not clip a parking
// bay into an unusable shape: find a legal row position or reject it.
function polygonWithin(points,ring){
  const eps=.002, cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const near=(p,a,b)=>{
    const dx=b[0]-a[0],dy=b[1]-a[1],q=dx*dx+dy*dy;
    if(q===0)return Math.hypot(p[0]-a[0],p[1]-a[1])<=eps;
    const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/q));
    return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)<=eps;
  };
  function inside(p){
    let hit=false;
    for(let i=0,j=ring.length-1;i<ring.length;j=i++){
      const a=ring[j],b=ring[i];
      if(near(p,a,b))return true;
      if((a[1]>p[1])!==(b[1]>p[1])&&p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])hit=!hit;
    }
    return hit;
  }
  for(let i=0;i<points.length;i++){
    const a=points[i],b=points[(i+1)%points.length];
    if(!inside(a)||!inside([(a[0]+b[0])/2,(a[1]+b[1])/2]))return false;
    for(let j=0;j<ring.length;j++){
      const c=ring[j],d=ring[(j+1)%ring.length];
      // A proper edge crossing can leave a concave boundary even
      // when the vertices and midpoint are inside.
      const ab=Math.hypot(b[0]-a[0],b[1]-a[1]),cd=Math.hypot(d[0]-c[0],d[1]-c[1]);
      if(ab===0||cd===0)continue;
      const p=cross(a,b,c)/ab,q=cross(a,b,d)/ab,r=cross(c,d,a)/cd,t=cross(c,d,b)/cd;
      if(((p>eps&&q< -eps)||(q>eps&&p< -eps))&&((r>eps&&t< -eps)||(t>eps&&r< -eps)))return false;
    }
  }
  return true;
}
function fitParkingToSurvey(site,ring,dna=PARKING_DNA){
  const nudges=[0,.15,-.15,.30,-.30,.45,-.45,.60,-.60];
  for(const z of nudges)for(const x of nudges){
    const profile={...site,start:site.start+z,backWest:site.backWest+x,backEast:site.backEast+x};
    const layout=parkingLayout(profile,dna);
    if(layout.metrics.service!=null&&layout.metrics.service<1.6)continue;
    if(layout.proposal.every(p=>polygonWithin(p.points,ring)))return {...layout,profile};
  }
  throw new RangeError("Parking design does not fit the surveyed boundary");
}
// The mouth is the shared pair of survey vertices, not a separately
// rounded rectangle. Continue both sides along the path heading, into the
// existing parking surface only. Reject incompatible manual geometry.
function surveyPathJoint(courtRing,walkRing,depth=.34){
  if(!(depth>0)||!Array.isArray(courtRing)||!Array.isArray(walkRing)||walkRing.length!==5)return null;
  const [a,b,c,,e]=walkRing;
  const equal=(p,q)=>p.every((x,i)=>Math.abs(x-q[i])<1e-8);
  if(!courtRing.slice(0,-1).some((p,i)=>(equal(p,a)&&equal(courtRing[i+1],b))||
      (equal(p,b)&&equal(courtRing[i+1],a))))return null;
  const extended=(p,q)=>{
    const dx=p[0]-q[0],dy=p[1]-q[1],len=Math.hypot(dx,dy);
    return len>depth?[p[0]+depth*dx/len,p[1]+depth*dy/len].map(rounded):null;
  };
  const ai=extended(a,e),bi=extended(b,c);
  if(!ai||!bi||!polygonWithin([a,b,bi,ai],courtRing))return null;
  return {material:"pathJoint",points:[ai,bi,b,a].map(p=>p.map(rounded))};
}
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
  const v63=[...oldBays,...old], v65=[...proposal.slice(0,2),approach,walk,...proposal.slice(2)];
  const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const markings=[];
  const stripe=(u0,v0,u1,v1)=>area("paint",[[u0,v0],[u1,v0],[u1,v1],[u0,v1]]);
  for(const [u0,u1,count,west] of [[8.47,13.47,5,true],[21.85,26.85,6,false]]){
    const back=west?u0:u1;
    for(let i=0;i<=count;i++){
      const v=-15.95+i*2.50;
      markings.push(stripe(west?u0+.05:u0,v-.05,west?u1:u1-.05,v+.05));
      markings.push(stripe(back-.05,v-(i===0?.05:.32),back+.05,v+(i===count?.05:.32)));
    }
  }
  const oldProfile={...SMALL_COURT,southWalk:null,streetApproach:null};
  const stock67=parkingLayout(oldProfile,{...PARKING_DNA,backBand:0,thresholdBand:.075}).proposal;
  const stock68=parkingLayout(oldProfile).proposal;
  const stock69=parkingLayout(SMALL_COURT).proposal;
  const stock70=squareCourtDesign().proposal;
  const stock71=parkingLayout(SMALL_COURT,{...PARKING_DNA,backBand:.28}).proposal;
  const stock72=parkingLayout(SMALL_COURT,COURT_FINISH).proposal;
  if(!legacy && ![v63,proposal,v65,markings,stock67,stock68,stock69,stock70,stock71,stock72].some(stock=>same(previous,stock)))return false;
  const [e,n]=boundary[0];
  const ring=boundary.map(([x,y])=>[x-e,n-y]);
  const design=fitParkingToSurvey(SMALL_COURT,ring,COURT_FINISH);
  const sourceWalk=config.personalSeed.find(r=>r.id==="fb9a0582-ec81-4dbc-925e-c34b358653b5");
  const walkRing=sourceWalk?.kind==="walk"&&sourceWalk.geometry?.type==="Polygon"?sourceWalk.geometry.coordinates[0]:null;
  const joint=walkRing?surveyPathJoint(ring,walkRing.slice(0,-1).map(([x,y])=>[x-e,n-y])):null;
  if(joint){
    const i=design.proposal.findIndex(f=>f.material==="pathJoint");
    if(i>=0)design.proposal[i]=joint;
  }
  item.planRelation.proposal=design.proposal;
  item.planRelation.parkingDNA={schema:"ravylume.parking-dna.v1",source:"atlas-traced-boundary",geometry:"fitted-proposal",profile:design.profile,...design.metrics};
  if(onUpdated)onUpdated(item,[previous,v63,proposal,v65,markings,stock67,stock68,stock69,stock70,stock71,stock72],config.origin,false,design);
  item.note="Projektas esamose ribose: bendros pilkos dangos ir baltas ženklinimas, dvi eilės nuo vienos ašies, atviri esami sujungimai. Dešinysis želdynas ir jo takai išlaikyti." ;
  return true;
}
const SERVICE_ROAD_KERB=Object.freeze([[319585.4811194141,6181149.936559888],[319584.96925819106,6181145.6351680085],[319583.98429425457,6181135.3564650845],[319583.34388775757,6181133.065770425],[319580.9789999186,6181107.146000007]]);
function patchApron(config,onUpdated){
  const item=config.personalSeed?.find(r=>r.id==="court61-service-strip");
  const fields=item?.planRelation?.fields;
  if(item?.planRelation?.role!=="serviceApron"||fields?.length!==31||
    fields[0]?.fill!=="#879879"||fields[0]?.points?.[0]?.[0]!==5.349||
    fields[1]?.points?.[0]?.[1]!==9.909)return false;
  const angle=Math.atan2(.255,2.689), c=Math.cos(angle),s=Math.sin(angle);
  const local=(u,v)=>[+(u*c-v*s).toFixed(3),+(u*s+v*c).toFixed(3)];
  const field=(fill,points,stroke)=>({fill,points:points.map(p=>local(...p)),...(stroke?{stroke}:{})});
  const outer=field(PARKING_DNA.palette.kerb,[
    [.49,-4.28],[.68,-4.46],[5.05,-4.46],[5.23,-4.28],[5.20,-.94],
    [5.06,-.76],[4.69,-.61],[.66,-.61],[.49,-.77],
  ],"#a5a298");
  const turf=field(PARKING_DNA.palette.turf,[
    [.62,-4.23],[.73,-4.33],[5,-4.33],[5.10,-4.23],[5.07,-.98],
    [4.99,-.87],[4.67,-.74],[.71,-.74],[.62,-.82],
  ]);
  const slab={...fields[1],fill:PARKING_DNA.palette.pad,stroke:PARKING_DNA.palette.kerb};
  const dividers=[1.66,3.23,4.78,6.40,8.11].map(v=>{
    const u=1.347-(v+.114)*.096/9.949;
    return field("#777971",[[u,v-.023],[u+2.7,v-.023],[u+2.7,v+.023],[u,v+.023]]);
  });
  const legacyRim=field(PARKING_DNA.palette.kerb,[
    [.345,-4.58],[.031,0],[.253,10.591],[3.82,10.638],[3.78,10.475],[.414,10.433],[.196,0],[.508,-4.58],
  ],"#a5a298");
  // The mapped road kerb already runs down the west side. A second long
  // strip on the apron drew a parallel double edge ~0.1–0.2 m away.
  // Leave the surveyed kerb untouched; only retain the south return.
  const roadKerb=config.personalSeed.find(r=>r.id==="e30fb92c-7ec1-4d6d-8cf5-92a420f5d273");
  const surveyed=roadKerb?.planRelation?.role==="serviceCourtKerb"&&roadKerb.geometry?.type==="LineString"&&
    JSON.stringify(roadKerb.geometry.coordinates)===JSON.stringify(SERVICE_ROAD_KERB);
  const southReturn=field(PARKING_DNA.palette.kerb,[
    [.253,10.591],[3.82,10.638],[3.78,10.475],[.414,10.433],
  ],"#a5a298");
  const stock=[outer,turf,slab,...dividers,...fields.slice(2).filter(f=>f.fill!=="#868d88")];
  item.planRelation.fields=[...stock,surveyed?southReturn:legacyRim];
  item.note=surveyed
    ?"Prie gatvės paliktas vienas atsektas bortas; salos pietuose tik trumpas užbaigimas. Konteinerių prieiga nuo aikštelės atvira."
    :"Konteinerių padėklai ir veja sudaro vieną salą; prieiga nuo aikštelės atvira.";
  if(onUpdated)onUpdated(item,[fields,stock,[...stock,legacyRim]],config.origin,true);
  return true;
}
// The reference image shows a hardstand beside the technical building,
// on the east part of a polygon formerly painted as entirely grass.
const COURT_ZONE=Object.freeze({
  lawn:"75675c48-73ad-4538-ba2b-fde01e3b15de",
  pavement:"court72-technical-hardstand",
  lawnRing:[[319601.819,6181157.454],[319601.462,6181152.248],[319585.183,6181153.212],[319586.072,6181158.412]],
  roofs:["auto-building-cf6d1711-42bc-528d-9bf4-4a081d1ea2a3","74f21f99-48dd-4845-bbd0-9ed76a4af49f","auto-building-d345e56d-5ba2-5161-99c7-0bfe3e89935a"],
  door:"door-081E37ED",
});
// Old personal snapshots list only their original seed IDs. The V72 split
// updates the lawn via the baseline but its new hardstand is absent from that
// old order. Recover this one observed gap without replacing any saved item.
// Once a snapshot records knownSeedIds/deleted, an intentional removal wins.
function recoverCourtyardOrder(state,stock){
  const order=[...(state.order||[])],id=COURT_ZONE.pavement,lawnId=COURT_ZONE.lawn;
  const changed=state.items||[],seed=new Map(stock.map(item=>[item.id,item]));
  if(order.includes(id)||!order.includes(lawnId)||changed.some(item=>item.id===id)||
    state.deleted?.includes(id)||state.knownSeedIds?.includes(id)||
    (state.history||[]).some(change=>change.ids?.includes(id)||change.previous?.some(item=>item.id===id)||change.start?.id===id))return order;
  const expected=seed.get(lawnId),pave=seed.get(id);
  const lawn=changed.find(item=>item.id===lawnId)||expected;
  if(!expected||!pave||lawn?.kind!=="lawn"||lawn.form!=="area"||
    JSON.stringify(lawn.points)!==JSON.stringify(expected.points)||
    Object.keys(lawn.controls||{}).length||(lawn.holes||[]).length)return order;
  const bounds=points=>[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1])),
    Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))];
  if(!Array.isArray(pave.points)||pave.points.length<3)return order;
  const area=bounds(pave.points),surfaces=new Set(["walk","cycle","lawn","road","drive","parking","building","balcony"]);
  // Conservative bounding-box exclusion: never paint over an independently
  // changed surface. Mere boundary contact and linework are not an overlap.
  if(changed.some(item=>{
    if(item.id===lawnId||item.form!=="area"||!surfaces.has(item.kind)||!item.points?.length)return false;
    const b=bounds(item.points);
    return Math.min(area[2],b[2])-Math.max(area[0],b[0])>1e-8&&
      Math.min(area[3],b[3])-Math.max(area[1],b[1])>1e-8;
  }))return order;
  order.splice(order.indexOf(lawnId)+1,0,id);
  return order;
}
const rounded=(n)=>Math.round(n*1000)/1000;
const nationalToLocal=(p,origin)=>[rounded(p[0]-origin[0]),rounded(origin[1]-p[1])];
const sealed=r=>[...r,r[0]];
// Preserve source provenance and split the existing boundary, not the wall or
// road. The western line follows the visible change in surface, not a curb.
function patchCourtyardZone(config){
  const records=config.personalSeed||[], at=id=>records.find(r=>r.id===id);
  const lawn=at(COURT_ZONE.lawn), door=at(COURT_ZONE.door);
  const roofs=COURT_ZONE.roofs.map(at);
  if(lawn?.kind!=="lawn"||at(COURT_ZONE.pavement)||!lawn.geometry?.coordinates?.[0]||
    JSON.stringify(lawn.geometry.coordinates[0])!==JSON.stringify(sealed(COURT_ZONE.lawnRing)))return null;
  const [a,b,c,d]=lawn.geometry.coordinates[0];
  const lerp=(p,q,t)=>p.map((v,i)=>v+(q[i]-v)*t);
  const seamTop=lerp(a,d,.42),seamBottom=lerp(b,c,.53);
  const grass=[seamTop,seamBottom,c,d], pave=[a,b,seamBottom,seamTop];
  const provenance={sourceImage:"atlasas-vietinei-patikrai.jpg",classification:"atlas-visible-hardstand",confidence:"approximate-material-boundary",geometry:"split-existing-polygon"};
  lawn.geometry={type:"Polygon",coordinates:[sealed(grass)]};
  lawn.planRelation={...lawn.planRelation,courtyardReview:provenance};
  const pavement={...lawn,id:COURT_ZONE.pavement,kind:"walk",label:"Techninio pastato kieta danga",paintColor:"#c8bfaa",
    planRelation:{...provenance},note:"Kieta danga matoma atlase; riba su veja apytikslė. Tai ne naujas takas ir ne ištirtas įėjimas.",
    geometry:{type:"Polygon",coordinates:[sealed(pave)]}};
  records.splice(records.indexOf(lawn)+1,0,pavement);
  return {old:[a,b,c,d],grass,pave,roofs,door};
}
function projectDoor(point,ring,nominalWidth){
  if(!Array.isArray(point)||!Array.isArray(ring)||!Number.isFinite(nominalWidth)||nominalWidth<=0)return null;
  let best=null;
  for(let i=0;i<ring.length-1;i++){
    const [a,b]=ring.slice(i,i+2),dx=b[0]-a[0],dy=b[1]-a[1],span=Math.hypot(dx,dy);
    if(span<nominalWidth+.4)continue;
    const t=((point[0]-a[0])*dx+(point[1]-a[1])*dy)/span**2;
    const room=(nominalWidth/2+.2)/span;
    if(t<room||t>1-room)continue;
    const x=a[0]+t*dx,y=a[1]+t*dy,offset=Math.hypot(x-point[0],y-point[1]);
    if(offset<=.18&&(!best||offset<best.offset))best={x,y,angle:Math.atan2(dy,dx)*180/Math.PI,offset,width:nominalWidth};
  }
  return best;
}
// Municipal TOPO_sedr: surveyed exterior stair edges (2654) and treads (2683).
// Keep as source detail, not editable seed: a saved drawing remains authoritative.
// This does not infer a door, ramp height, route through the building, or material.
const KRETINGOS51_STEPS=[
  [531832,"edge",[[319634.3457,6181161.3174],[319634.44,6181162.4898]]],
  [531833,"edge",[[319631.7378,6181163.2003],[319631.5915,6181161.247]]],
  [531834,"edge",[[319631.4131,6181163.241],[319631.2658,6181161.2732]]],
  [531835,"edge",[[319631.1026,6181163.2643],[319630.9554,6181161.2982]]],
  [531836,"edge",[[319635.3958,6181161.2258],[319635.5173,6181162.588],[319635.544,6181162.887],[319635.799,6181162.869],[319635.6464,6181161.2047]]],
  [531837,"edge",[[319633.665,6181162.5523],[319634.44,6181162.4898],[319634.4538,6181162.4886],[319634.474,6181162.683],[319635.5173,6181162.588]]],
  [531838,"edge",[[319633.2966,6181161.4315],[319633.4294,6181163.0831],[319633.7107,6181163.0637],[319633.665,6181162.5523],[319633.5624,6181161.4102]]],
  [531839,"edge",[[319630.7061,6181163.2939],[319630.7305,6181163.66],[319631.13,6181163.63],[319631.1026,6181163.2643],[319631.4131,6181163.241],[319631.44,6181163.6],[319631.7638,6181163.5757],[319631.7378,6181163.2003],[319633.4294,6181163.0831]]],
  [531840,"edge",[[319630.3319,6181161.392],[319630.4756,6181163.3112],[319630.7061,6181163.2939],[319630.5536,6181161.3754]]],
  [411599,"tread",[[319634.3734,6181161.6623],[319635.4255,6181161.5584]]],
  [411600,"tread",[[319634.394,6181161.9185],[319635.4483,6181161.8143]]],
  [411601,"tread",[[319634.4164,6181162.1961],[319635.4731,6181162.0917]]],
  [411602,"tread",[[319631.6329,6181161.7997],[319633.3153,6181161.6644]]],
  [411603,"tread",[[319631.6594,6181162.154],[319633.3438,6181162.0186]]],
  [411604,"tread",[[319631.6859,6181162.5084],[319633.3723,6181162.3727]]],
  [411605,"tread",[[319631.7125,6181162.8627],[319633.4008,6181162.7269]]],
  [411606,"tread",[[319630.9965,6181161.847],[319631.307,6181161.8237]]],
  [411607,"tread",[[319631.023,6181162.2013],[319631.3335,6181162.178]]],
  [411608,"tread",[[319631.0496,6181162.5556],[319631.3601,6181162.5324]]],
];
function residenceStairDetail(origin){
  return KRETINGOS51_STEPS.map(([id,role,points])=>({id,role,points:points.map(p=>nationalToLocal(p,origin))}));
}
// Only the mapped exterior landing edge, with the first 0.22 m hidden
// against the registered roof. Do not extrapolate treads, a ramp, or a door.
const LIEPOJOS2_LANDING_SOURCE=[[319534.779,6181148.501],[319536.587,6181148.354],[319536.063,6181142.344]];
function liepojos2LandingDetail(origin){
  const [a,b,c]=LIEPOJOS2_LANDING_SOURCE;
  const start=a.map((v,i)=>v+.125*(b[i]-v));
  return [{id:531809,role:"edge",points:[start,b,c].map(p=>nationalToLocal(p,origin))}];
}
// Municipal TOPO_sedr: surveyed exterior edges and treads at the north approach.
// Neither a door nor a passage is inferred.
const LIEPOJOS4_STEPS=[
  [531655,"edge",[[319554.5362,6181146.6563],[319555.1076,6181146.6112]]],
  [532074,"edge",[[319557.3272,6181146.4272],[319557.2249,6181146.4357],[319555.1076,6181146.6112],[319554.9308,6181144.6574],[319554.36,6181144.7091]]],
  [411640,"tread",[[319554.9651,6181145.0369],[319557.1769,6181144.8289]]],
  [411642,"tread",[[319554.9975,6181145.3951],[319557.2106,6181145.187]]],
  [411641,"tread",[[319555.0424,6181145.8908],[319557.2572,6181145.6824]]],
  [411643,"tread",[[319555.0783,6181146.2877],[319557.2945,6181146.0793]]],
];
function liepojos4LandingDetail(origin){
  return LIEPOJOS4_STEPS.map(([id,role,points])=>({id,role,points:points.map(p=>nationalToLocal(p,origin))}));
}
// Municipal TOPO_sedr 531822: one surveyed exterior stair/landing edge.
// Keep the entire source line so the editor's existing district clip cuts
// the stroke cleanly. Trim the last 0.12 m at the recorded roof edge.
// The outside section is not rendered or added to the seed.
const LIEPOJOS6_LANDING_SOURCE=[[319567.2821,6181099.7491],[319568.197,6181111.061],[319566.1792,6181111.207]];
function liepojos6LandingDetail(origin){
  const [a,b,c]=LIEPOJOS6_LANDING_SOURCE;
  const end=b.map((v,i)=>v+.94*(c[i]-v));
  return [{id:531822,role:"edge",points:[a,b,end].map(p=>nationalToLocal(p,origin))}];
}
// TOPO_sedr 493314, concrete tiles (2425/dc4), clipped to the illustrated
// exterior seam between the existing paving and roof. Not an under-roof link.
const LIEPOJOS6_SEAM=[
  [319554.137,6181115.227],[319554.3477812,6181115.227],
  [319554.1966331,6181113.94],[319553.9,6181113.94],
];
function liepojos6Seam(origin){return LIEPOJOS6_SEAM.map(p=>nationalToLocal(p,origin));}
function matchesSeamAnchors(path,anchors,origin){
  const values=(path||"").match(/-?\d+(?:\.\d+)?/g)?.map(Number)||[];
  return anchors.map(p=>nationalToLocal(p,origin)).every(([x,y])=>
    values.some((v,i)=>i%2===0&&Math.abs(v-x)<.002&&Math.abs(values[i+1]-y)<.002));
}
function mountLiepojos6Seam(origin){
  const walkId="60887bca-f47c-4a6a-a0de-451a0daabefc";
  const roofId="auto-building-37b9c739-532c-556a-8230-0181429f0756";
  const id="liepojos6-survey-seam";
  const watch=new MutationObserver(attach);
  function attach(){
    const layer=document.getElementById("corrections");
    if(!layer)return;
    watch.disconnect();
    function draw(){
      if(!layer.isConnected)return;
      const path=id=>layer.querySelector('path[data-line="'+id+'"]')?.getAttribute("d");
      // Saved drawings can remove or reshape either anchor. Never fill in that case.
      const fit=matchesSeamAnchors(path(walkId),[[319553.94,6181113.93],[319554.177,6181115.227]],origin)&&
        matchesSeamAnchors(path(roofId),[[319554.3624,6181115.3515],[319554.1948,6181113.9248]],origin);
      const old=layer.querySelector("#"+id);
      if(!fit){old?.remove();return;}
      if(old||!document.getElementById("walkway-bond"))return;
      const p=document.createElementNS("http://www.w3.org/2000/svg","polygon");
      for(const [k,v] of Object.entries({id,points:liepojos6Seam(origin).map(p=>p.join(",")).join(" "),
        fill:"url(#walkway-bond)","pointer-events":"none","data-source-object":"493314",
        "aria-label":"Liepojos g. 6 esamų plytelių siūlė prieš stogo kraštą"}))p.setAttribute(k,v);
      const roof=layer.querySelector('path[data-line="'+roofId+'"]');
      const face=roof?.getAttribute("fill")==="transparent"?roof.previousElementSibling:roof;
      if(face?.parentElement===layer)face.before(p);
      else layer.prepend(p);
    }
    new MutationObserver(draw).observe(layer,{childList:true});
    draw();
  }
  watch.observe(document.documentElement,{childList:true,subtree:true});
  attach();
}
// Municipal TOPO_sedr 517342 (2653), confirmed above ground in the
// 2026-04-20 orthophoto. The ends disappear under the registered roof.
const LIEPOJOS2_SOUTH_SOURCE=[
  [319524.1741,6181131.392],[319523.8754,6181127.7881],
  [319525.1022,6181127.6923],[319525.1385,6181128.3159],
  [319535.021,6181127.483],[319535.1338,6181128.8652],
  [319527.1659,6181129.5088],[319527.3005,6181131.1329],
];
function liepojos2SouthDetail(origin){
  const [a,b]=LIEPOJOS2_SOUTH_SOURCE;
  const start=a.map((v,i)=>v+.46*(b[i]-v));
  return [{id:517342,role:"edge",points:[start,...LIEPOJOS2_SOUTH_SOURCE.slice(1,-1)].map(p=>nationalToLocal(p,origin))}];
}
function mountResidenceStairs(origin,id="kretingos51-survey-stairs",label="Kretingos g. 51 šiauriniai laiptai",detail=residenceStairDetail){
  // The main editor may still be awaiting its IndexedDB snapshot at DOMContentLoaded.
  const watcher=new MutationObserver(paint);
  function paint(){
    const parent=document.getElementById("corrections");
    if(!parent)return;
    watcher.disconnect();
    if(document.getElementById(id))return;
    const element=(tag,attrs={})=>{
      const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
      return n;
    };
    const g=element("g",{id,role:"img","aria-label":label,"pointer-events":"none"});
    const title=element("title");
    title.textContent=label+" · savivaldybės topografinis planas. Durų anga nepatvirtinta.";
    g.append(title);
    for(const {id,role,points} of detail(origin)){
      const stroke=role==="edge"?.115:.077;
      g.append(element("polyline",{points:points.map(p=>p.join(",")).join(" "),
        "data-source-object":id,"data-stair-role":role,fill:"none",stroke:"#474a46",
        "stroke-width":stroke+.09,"stroke-linecap":"round","stroke-linejoin":"round"}));
      g.append(element("polyline",{points:points.map(p=>p.join(",")).join(" "),
        fill:"none",stroke:role==="edge"?PARKING_DNA.palette.edge:"#e2dbca",
        "stroke-width":stroke,"stroke-linecap":"round","stroke-linejoin":"round"}));
    }
    parent.append(g);
  }
  watcher.observe(document.documentElement,{childList:true,subtree:true});
  paint();
}
function mountCourtyardZone(zone,origin){
  const ns="http://www.w3.org/2000/svg", node=(tag,attrs)=>{
    const x=document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attrs))x.setAttribute(k,v);return x;
  };
  const path=ring=>{
    const pts=ring.map(p=>nationalToLocal(p,origin));
    return "M"+pts[0].join(" ")+pts.slice(1).concat(pts.slice(0,1)).map(p=>" L"+p.join(" ")).join("")+" Z";
  };
  const done=new WeakSet();
  document.addEventListener("DOMContentLoaded",()=>{
    const map=document.getElementById("map");
    if(!map)return;
    const first=id=>map.querySelector('#corrections [data-line="'+id+'"]');
    function update(){
      // Retain saved work. Only upgrade the exact prior stock contour in a
      // saved draft; leave manually edited points/curves alone.
      const turf=first(COURT_ZONE.lawn),base=turf?.previousElementSibling;
      if(base&&!done.has(base)&&base.getAttribute("d")===path(zone.old)&&
          base.getAttribute("fill")?.startsWith("url(#surveyed-turf-")){
        done.add(base);
        base.after(node("path",{d:path(zone.pave),"data-court-zone":"service","pointer-events":"none"}));
      }
      const hardstand=first(COURT_ZONE.pavement)?.previousElementSibling;
      if(hardstand&&hardstand.getAttribute("d")===path(zone.pave)&&!done.has(hardstand)){
        done.add(hardstand);hardstand.setAttribute("data-court-zone","service");
      }
      for(const roof of zone.roofs){
        if(!roof||roof.planRelation?.role!=="atlasRoof"||roof.geometry.coordinates.length!==1)continue;
        const face=first(roof.id)?.previousElementSibling,d=face?.getAttribute("d");
        if(!d||done.has(face)||face.getAttribute("fill")!==roof.planRelation.tone||d!==path(roof.geometry.coordinates[0].slice(0,-1)))continue;
        done.add(face);
        const id="court72-rim-"+roof.id;
        let clip=document.getElementById(id);
        if(!clip){clip=node("clipPath",{id});map.prepend(clip);}
        clip.replaceChildren(node("path",{d}));
        face.after(node("path",{d,"clip-path":`url(#${id})`,"data-court-roof":"rim","pointer-events":"none"}));
      }
      const mark=first(COURT_ZONE.door),host=zone.roofs[0],door=zone.door;
      if(!mark||done.has(mark)||!door||!host)return;
      const pts=host.geometry.coordinates[0].map(p=>nationalToLocal(p,origin));
      const position=nationalToLocal(door.geometry.coordinates,origin);
      const hostId=first(host.id), outline=path(host.geometry.coordinates[0].slice(0,-1));
      const render=hostId?.previousElementSibling;
      if(mark.getAttribute("transform")!=="translate("+position.join(" ")+")"||
         ![render,render?.previousElementSibling].some(el=>el?.getAttribute("d")===outline))return;
      const opening=projectDoor(position,pts,1.05);
      if(!opening)return;
      done.add(mark);
      const title=node("title",{});
      title.textContent="Techninės durys · atlaso žyma; angos plotis scheminis. Naujas įėjimas neprojektuojamas.";
      const half=opening.width/2,p=`M${-half} 0H${half}`;
      mark.setAttribute("transform",`translate(${opening.x} ${opening.y}) rotate(${opening.angle})`);
      mark.setAttribute("data-court-door","facade");
      mark.replaceChildren(title,node("path",{d:p,"data-court-door":"threshold"}),
        node("path",{d:p+` M${-half} -.20v.40 M${half} -.20v.40`,"data-court-door":"opening"}));
    }
    new MutationObserver(update).observe(map,{childList:true,subtree:true});
    update();
  },{once:true});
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
  fill: url(#court-weave) ${PARKING_DNA.palette.drive};
}
.court-proposal > polygon[fill="#f8f2df"],
path[data-paint-id^="paint-row"][fill="#faf2dd"],
path[data-paint-id^="paint-service-row-"][fill="#faf2dd"] {
  fill: ${PARKING_DNA.palette.paint};
}
/* Material roles, not child order: other profiles can omit either seam. */
.court-proposal [data-finish="bayZone"] {
  fill: url(#court-bond) ${PARKING_DNA.palette.bay};
  filter: grayscale(.9) brightness(.80);
  fill-opacity: 1;
}
.court-proposal [data-finish="entryJoint"],
.court-proposal [data-finish="backBand"] {
  fill: ${PARKING_DNA.palette.edge};
  fill-opacity: .81;
}
.court-proposal [data-finish="pathJoint"] {fill:url(#walkway-bond) #c8bfaa}
body[data-court-view="atlas"] #kretingos51-survey-stairs, body.stage-before #kretingos51-survey-stairs {display:none}
#corrections [data-court-roof="rim"] {stroke:#d8d1c2;stroke-opacity:.56;stroke-width:.31;fill:none;stroke-linejoin:round}
#corrections [data-court-zone="service"] {fill:url(#walkway-bond) #c8bfaa}
#corrections [data-court-door="threshold"] {stroke:#263633;stroke-width:.36;fill:none;stroke-linecap:round}
#corrections [data-court-door="opening"] {stroke:#fff1cb;stroke-width:.155;fill:none;stroke-linecap:round}

#court-dna-dims[hidden],#court-dna-note[hidden] {display:none!important}
#court-dna-dims {
  position:absolute;left:16px;bottom:94px;z-index:5;border:1px solid #6d8078;
  border-radius:7px;background:#182926;color:#e5eee9;padding:7px 10px;font:13px system-ui;cursor:pointer;
}
#court-dna-note {position:absolute;left:16px;bottom:135px;z-index:5;max-width:min(320px,74vw);
  background:#182926;color:#e5eee9;padding:8px 10px;border:1px solid #6d8078;border-radius:7px;font:12px system-ui}
body:not([data-court-view="proposal"]) #court-dna-overlay, body.stage-before #court-dna-overlay {display:none}

`;
  document.head.append(style);
}
// A previously saved stock layout can still render the new proposal after
// Pages reloads. Do not write to that drawing or overwrite custom polygons.
function updateStockRendering(item, old, mapOrigin, apron=false, design=null){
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
  function markFinishes(group){
    group.setAttribute("data-parking-dna","v1");
    const outline=group.previousElementSibling;
    const d=outline.getAttribute("d");
    if(d){
      const id="dnaclip-"+item.id;
      let clip=document.getElementById(id);
      if(!clip){
        clip=document.createElementNS(svgNS,"clipPath");
        clip.id=id;
        outline.closest("svg").prepend(clip);
      }
      const p=document.createElementNS(svgNS,"path");
      p.setAttribute("d",d);
      p.setAttribute("clip-rule","evenodd");
      clip.replaceChildren(p);
      group.setAttribute("clip-path",`url(#${id})`);
    }
    design.finishes.forEach((f,i)=>group.children[i]?.setAttribute("data-finish",f));
  }
  const handled=new WeakSet();
  function upgrade(){
    const groups=apron
      ?[...document.querySelectorAll('#corrections [data-line="court61-service-strip"]')].map(n=>n.nextElementSibling).filter(n=>n?.getAttribute("clip-path")?.includes("service-strip-"))
      :document.querySelectorAll('#corrections .court-proposal');
    for(const group of groups){
      if(handled.has(group))continue;
      handled.add(group);
      const outline=group.previousElementSibling;
      if(outline?.getAttribute("data-line")!==item.id)continue;
      if(design&&match([...group.children],design.proposal)){
        markFinishes(group);
        continue;
      }
      if(!old.some(layout=>match([...group.children],layout)))continue;
      const nodes=(apron?item.planRelation.fields:item.planRelation.proposal).map(field=>{
        const node=document.createElementNS(svgNS,"polygon");
        node.setAttribute("points",points(field).join(" "));
        node.setAttribute("fill",apron?field.fill:field.material==="paint"?"#f8f2df":"url(#walkway-bond)");
        if(apron){
          node.setAttribute("stroke",field.stroke||"none");
          node.setAttribute("stroke-width",".065");
          node.setAttribute("stroke-linejoin","round");
        }
        return node;
      });
      group.replaceChildren(...nodes);
      if(design)markFinishes(group);
    }
  }
  document.addEventListener("DOMContentLoaded",()=>{
    const source=document.getElementById("map");
    if(!source)return;
    new MutationObserver(upgrade).observe(source,{childList:true,subtree:true});
    upgrade();
    if(design)mountParkingMeasurements(source,anchor,design);
  },{once:true});
}
function mountParkingMeasurements(map,anchor,design){
  const ns="http://www.w3.org/2000/svg";
  const el=(tag,attrs)=>{const a=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))a.setAttribute(k,v);return a;};
  const button=document.createElement("button"), note=document.createElement("div");
  button.type="button";button.id="court-dna-dims";button.textContent="Matmenys";
  note.id="court-dna-note";note.setAttribute("role","status");
  const fmt=n=>n.toLocaleString("lt-LT",{minimumFractionDigits:2,maximumFractionDigits:2});
  const m=design.metrics;
  note.textContent=`${m.bays} vietų (${m.westCount} + ${m.eastCount}), ${fmt(m.width)} × ${fmt(m.depth)} m · pravažiavimas ${fmt(m.aisle)} m · iki konteinerių ${fmt(m.service)} m. Projektas esamose ribose. Punktyras: 4,60 × 1,85 m automobilio bandymas plane.`;
  button.setAttribute("aria-controls",note.id);
  const g=el("g",{id:"court-dna-overlay","pointer-events":"none",transform:`translate(${anchor.join(" ")})`});
  if(design.vehicle){
    const center=design.vehicle.poses.map(x=>x.center.join(" ")).join(" ");
    g.append(el("polyline",{points:center,fill:"none",stroke:"#244943","stroke-width":.24,
      "stroke-dasharray":".54 .36","stroke-linecap":"round"}),
      el("polyline",{points:center,fill:"none",stroke:"#bde0cd","stroke-width":.095,
        "stroke-dasharray":".54 .36","stroke-linecap":"round"}));
  }
  for(const {points:[[a,b],[c,d]],value,label} of design.dimensions){
    const len=Math.hypot(c-a,d-b),nx=-(d-b)/len*.22,ny=(c-a)/len*.22;
    const marks=`M${a} ${b}L${c} ${d} M${a-nx} ${b-ny}L${a+nx} ${b+ny} M${c-nx} ${d-ny}L${c+nx} ${d+ny}`;
    g.append(el("path",{d:marks,stroke:"#233b3a","stroke-width":.20,fill:"none"}),el("path",{d:marks,stroke:"#eef4e2","stroke-width":.095,fill:"none"}));
    const text=el("text",{x:(a+c)/2,y:(b+d)/2-.26,fill:"#f8faef",stroke:"#233b3a","stroke-width":.145,
      "paint-order":"stroke","font-size":.68,"font-family":"system-ui","font-weight":700,"text-anchor":"middle"});
    text.textContent=`${fmt(value)} m`;
    const title=el("title",{});title.textContent=label;text.append(title);g.append(text);
  }
  map.parentElement.append(button,note);
  let on=false;
  function show(){
    const available=Number(document.getElementById("ink-opacity")?.value||0)>0&&document.body.dataset.courtView==="proposal"&&!document.body.classList.contains("stage-before")&&
      !!map.querySelector("#corrections .court-proposal[data-parking-dna]")&&
      document.getElementById("court-survey-mode")?.hidden===false;
    button.hidden=!available;note.hidden=!available||!on;
    button.setAttribute("aria-pressed",String(on));
    if(available&&on){if(!g.isConnected)map.append(g);}
    else if(g.isConnected)g.remove();
  }
  button.onclick=()=>{on=!on;show();};
  document.getElementById("ink-opacity")?.addEventListener("input",show);
  const state=new MutationObserver(show);
  state.observe(map,{attributes:true,attributeFilter:["viewBox"]});
  state.observe(document.body,{attributes:true,attributeFilter:["class","data-court-view"]});
  state.observe(map,{childList:true,subtree:true});
  show();
}
function installCourtPatch(){
  // The marker is also fetched periodically to check for a new revision.
  // Never modify an already-running editor or its saved local work.
  if(document.readyState!=="loading"||new URL(document.currentScript.src,location.href).searchParams.has("t")||window.__ravylumeCourtV72)return;
  window.__ravylumeCourtV72=true;
  const mode=new URLSearchParams(location.search).get("vaizdas");
  if(mode!=="mano"&&mode!=="redagavimas"&&mode!=="braizymas")return;
  window.ravylumeRecoverCourtOrder=recoverCourtyardOrder;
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
      const apron=patchApron(data,mode==="mano"?updateStockRendering:null);
      const zone=patchCourtyardZone(data);
      if(zone&&mode==="mano")mountCourtyardZone(zone,data.origin);
      if(mode==="mano"){
        mountResidenceStairs(data.origin);
        mountResidenceStairs(data.origin,"liepojos2-survey-landing","Liepojos g. 2 rytinės laiptų aikštelės briauna",liepojos2LandingDetail);
        mountResidenceStairs(data.origin,"liepojos2-south-approach","Liepojos g. 2 pietinės prieigos išorinė briauna",liepojos2SouthDetail);
        mountResidenceStairs(data.origin,"liepojos4-survey-landing","Liepojos g. 4 šiauriniai laiptai",liepojos4LandingDetail);
        mountResidenceStairs(data.origin,"liepojos6-survey-landing","Liepojos g. 6 laiptų aikštelės briauna ties plano riba",liepojos6LandingDetail);
        mountLiepojos6Seam(data.origin);
      }
      if(patched||apron||zone)node.textContent=JSON.stringify(data);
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
