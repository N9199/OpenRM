import "./capture.mjs";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {groundIndex} from "../viewer/ground.js";

const path="experiments/terrain/generated/centro/";
const get=name=>JSON.parse(readFileSync(path+name+".json"));
const scene=get("scene"),nav=get("GEDTM30.nav"),meta=get("GEDTM30");
const bytes=readFileSync(path+"GEDTM30.heights");
const heights=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
assert.deepEqual(scene.origin,[347720,6299180]);
assert.deepEqual(nav.origin,scene.origin);
assert.equal(meta.side,401);
assert.equal(meta.triangles*48,readFileSync(path+"GEDTM30.bin").length);
assert.equal(meta.ranges.reduce((n,[,count])=>n+count,0),meta.triangles);
assert.ok(heights.every(Number.isFinite));
assert.equal(scene.starts.length,5);
assert.equal(scene.buildings.length,4299);
assert.ok(scene.buildings.some(b=>b[0]===944936374));
assert.ok(scene.ground.some(r=>r[2]===23321628));
for(const item of ["street","transit"]){
  assert.equal(get(item).source,scene.source);
  assert.equal(get(item).id,scene.id);
}
const idx=groundIndex({nav,heights},scene.buildings);
for(const [,name,x,z,angle] of scene.starts){
  const start=idx.place(x,z);
  assert.ok(start,name);
  const end=idx.move(start,20*Math.sin(angle),-20*Math.cos(angle));
  assert.ok(Math.hypot(end.x-x,end.z-z)>19.99,name+" forward");
  const back=idx.move(end,x-end.x,z-end.z);
  assert.ok(Math.hypot(back.x-x,back.z-z)<0.01,name+" return");
}
assert.equal(idx.place(1001,0),null);
assert.equal(idx.place(-575,-60),null,"museum");
assert.equal(idx.place(277,2),null,"open river");
assert.equal(idx.place(255,2)?.kind,"bridge");
const start=idx.place(254.4,25.4);
const end=idx.move(start,0.9,-45.1);
assert.ok(end.z<-19.6,"Pío Nono traversal");
console.log("PASS five Centro starts, map bounds, museum, river and Pío Nono");

function traverse(points) {
  let at=idx.place(...points[0]);
  assert.ok(at,"invalid start "+points[0]);
  const path=[at];
  for(const [x,z] of points.slice(1)){
    at=idx.move(at,x-at.x,z-at.z);
    assert.ok(Math.hypot(at.x-x,at.z-z)<0.6,"blocked near "+[x,z]);
    path.push(at);
  }
  return path;
}
function approach([[x,z],[u,v]]){
  const f=Math.min(.4,1.25/Math.hypot(x-u,z-v));
  return [x+(x-u)*f,z+(z-v)*f];
}
assert.equal(nav.metro.length,9);
for(const {path} of nav.metro){
  const steps=traverse([approach(path),...path,...path.slice().reverse(),approach(path)]);
  assert.equal(steps[path.length].kind,"metro");
  assert.ok(steps[path.length].y<steps[0].y-.5);
  assert.equal(steps.at(-1).kind,"land");
}
const legs=id=>nav.routes.find(r=>r.way===id).path;
const hill=traverse(legs(675439117));
assert.ok(hill.at(-1).y-hill[0].y>.9);
const borja=[approach(legs(1180651099)),...[1180651099,1180651105,1180651104,1180651107].flatMap(legs)];
const crossing=traverse([...borja,...borja.slice().reverse()]);
assert.equal(crossing[borja.length-1].kind,"deck");
assert.equal(crossing.at(-1).kind,"land");
const street=idx.place(-112.85,502.95);
const deck=idx.place(-112.85,502.95,"borja");
assert.ok(deck.y>street.y+2);
assert.equal(idx.move(street,.25,0).kind,"land");
assert.ok(!nav.routes.some(r=>r.way===1171264964),"private PUC");
const tunnels=nav.routes.filter(r=>r.mode==="passage");
assert.equal(tunnels.length,3);
for(const {group,path} of tunnels){
  const [a,b]=nav.routes.filter(r=>r.group===group&&r.mode==="portal").map(r=>r.path);
  const mid=path[0].map((v,i)=>(v+path[1][i])/2);
  const steps=traverse([approach(a),...a,path[0],mid,...path.slice(1),...b.slice().reverse(),approach(b)]);
  assert.ok(steps.some(s=>s.kind==="passage"));
  assert.equal(steps.at(-1).kind,"land");
}
console.log("PASS Santa Lucía, nine Metro returns, San Borja levels and three underpasses");

// The Alameda low point lies between two OSM nodes. Probe across the
// tunnel, independently of the compiler's triangle clipping calculation.
const lira=tunnels.find(r=>r.way===23321627);
for(let i=1;i<lira.path.length;i++){
  const [x,z]=lira.path[i-1], [u,v]=lira.path[i];
  const length=Math.hypot(u-x,v-z);
  for(let j=0;j<=50;j++){
    const f=j/50, roof=lira.y[i-1]*(1-f)+lira.y[i]*f+4.7;
    for(const offset of [-3.5,0,3.5]){
      const a=(x+(u-x)*f+offset*(v-z)/length+1000)/5;
      const b=(z+(v-z)*f-offset*(u-x)/length+1000)/5;
      const col=Math.floor(a),row=Math.floor(b);
      const h=r=>heights[r*401+col]*(1-a+col)+heights[r*401+col+1]*(a-col);
      assert.ok(roof<h(row)*(1-b+row)+h(row+1)*(b-row),"exposed tunnel roof");
    }
  }
}
const points=get("transit").points;
const lifts=points.filter(p=>p.sites?.length);
assert.equal(lifts.length,5);
assert.equal(new Set(points.map(p=>p.id)).size,points.length);
assert.ok(lifts.some(p=>p.id===4259466809 && p.sites.length===2));
assert.ok(!points.some(p=>p.id===1652791883),"hill lift is not Metro");
console.log("PASS Lira cover and five distinct Centro Metro lift nodes");

const rac=legs(29213269), stairs=legs(987546539);
const northToSouth=[approach(rac),...rac,...stairs.slice().reverse(),approach(stairs)];
const racWalk=traverse(northToSouth);
assert.equal(racWalk.at(-1).kind,"land");
assert.equal(traverse(northToSouth.slice().reverse()).at(-1).kind,"hill");
const avenue=idx.place(823.37,-193.52);
const overpass=idx.place(823.37,-193.52,"racamalac");
assert.ok(overpass.y-avenue.y>4.5);
assert.equal(avenue.kind,"land");
assert.equal(idx.place(546,376),null);
assert.equal(idx.place(124,-38)?.kind,"bridge");
assert.ok(meta.ranges.some(([k])=>k==="theatre"));
console.log("PASS Racamalac both ways, separate street, basin and Teatro Puente");
const aerial=get("street").aerial;
assert.equal(aerial.archive,scene.source);
assert.equal(aerial.canopy.length,15);
assert.equal(aerial.added_m2,aerial.apron?2054.6:1737.2);
if(aerial.review)assert.equal(aerial.review.scope,"display");
if(aerial.apron)assert.equal(aerial.apron.length,10);
if(aerial.patches)assert.equal(aerial.patches.length,118);
assert.ok(meta.ranges.some(([kind,n])=>kind==="forecourt"&&n>0));
console.log("PASS FAU inferred layer distinct from OSM observations");

// The aerial cap replaces the flat roof for rendering only, preserving selection.
import {exterior} from "../viewer/shell.js";
const plan=get("shell");
if(plan.aerialRoofs){
  const owners=new Set(), painted=new Set();
  let count=0,total=0;
  for(const [cell,cap] of Object.entries(plan.aerialRoofs)){
    assert.ok(plan.owners[cell].includes(cap.way));
    owners.add(cap.way);
    for(const tri of cap.faces){
      total++;
      assert.equal(tri.length,3);
      assert.ok(tri.every(([x,h,z])=>Number.isFinite(x+z+h)&&h>=0&&h<=1.6));
    }
  }
  assert.equal(owners.size,7);
  exterior(plan,scene.buildings,null,{},(a,b,c,row,tint)=>{
    if(tint && !plan.openings[row[0]]?.cap){painted.add(row[0]);count++;}
  },true);
  assert.deepEqual(painted,owners);
  assert.equal(count,total);
  exterior(plan,scene.buildings,null,{},(a,b,c,row,tint)=>{if(!plan.openings[row[0]]?.cap)assert.equal(tint,undefined)},false);
  console.log("PASS FAU cap ownership, heights and aerial-off fallback");
}

{
  assert.ok(meta.ranges.filter(([k])=>k==="canopy").length>=7*3);
  for(const [x,z] of [[69,911],[14.5,905]]){
    const at=idx.place(x,z);
    assert.equal(at?.kind,"land");
    assert.ok(idx.move(at,0,2).z>z+1.99);
  }
  console.log("PASS San Borja canopies and ground clearance below both hospital links");
}

{
  const records=Object.values(plan.sections);
  assert.equal(records.filter(r=>r.roof?.rise).length,8);
  assert.equal(records.filter(r=>r.roof && !r.enclosure).length,7);
  assert.equal(records.filter(r=>r.enclosure==="partial").length,6);
  assert.equal(records.filter(r=>r.deck?.plane).length,7);
  for(const route of nav.routes.filter(r=>plan.sections[r.way]?.deck?.plane)){
    const [a,b,c]=plan.sections[route.way].deck.plane;
    route.path.forEach(([x,z],i)=>assert.ok(Math.abs(route.y[i]-a*x-b*z-c)<1e-6));
  }
  const peaks=new Map();
  exterior(plan,scene.buildings,null,{},(a,b,c,row)=>{
    if(plan.sections[row[0]]?.roof?.rise){
      peaks.set(row[0],Math.max(peaks.get(row[0])||0,a[1],b[1],c[1]));
    }
  });
  assert.equal(peaks.size,8);
  for(const [id,y] of peaks)assert.equal(y,scene.buildings.find(r=>r[0]===id)[2]/1000);
  const closed=groundIndex({nav:{...nav,groundSolids:null},heights},scene.buildings);
  for(const [a,b,id] of [[[894,-425],[864,-396],807000690],[[485,521],[477.5,490.27],1168315485]]){
    const dx=b[0]-a[0], dz=b[1]-a[1];
    const old=closed.move(closed.place(...a),dx,dz);
    assert.ok(Math.hypot(old.x-b[0],old.z-b[1])>10);
    const end=idx.move(idx.place(...a),dx,dz);
    assert.ok(Math.hypot(end.x-b[0],end.z-b[1])<.01);
    const back=idx.move(end,-dx,-dz);
    assert.ok(Math.hypot(back.x-a[0],back.z-a[1])<.01);
    const {rings,source}=nav.groundSolids[id];
    assert.equal(plan.sections[source].below.host,id);
    assert.equal(rings.length,2);
    for(const ring of rings)assert.equal(idx.place(...ring[0]),null);
  }
  console.log("PASS tagged peaks, shared deck planes, solid flanks and two reversible through streets");
}

{
  const path=[[-726.83,360.94],[-727.88,353.57],[-731.87,325.74],[-720.63,324.17],
    [-703.52,321.77],[-699.83,321.24],[-687.39,319.49],[-681.64,318.69]];
  const both=[...path,...path.slice().reverse()];
  const journey=traverse(both);
  journey.forEach(({x,z},i)=>assert.ok(Math.hypot(x-both[i][0],z-both[i][1])<.01));
  for(const host of [892134653,892134649,892134650]){
    assert.equal(nav.groundSolids[host].rings.length,2);
    assert.ok(plan.openings[host].soffit.length);
    assert.ok(plan.openings[host].segments.some(([a,b,interior])=>interior));
  }
  assert.equal(plan.openings[892134653].ceiling,plan.openings[892134649].ceiling);
  assert.equal(Object.keys(plan.wallReview).length,43);
  const noWalls=groundIndex({nav:{...nav,wallSolids:[]},heights},scene.buildings);
  assert.ok(noWalls.place(-235.42,407));
  assert.equal(idx.place(-235.42,407),null);
  assert.ok(idx.place(-231.75,397.38),"mapped gate");
  assert.ok(plan.trialColumns.length>0);
  for(const post of plan.trialColumns){
    assert.ok(plan.sections[post.parent].deck.plane);
    assert.ok(idx.place(...post.xy),"hypotheses never block the ground");
  }
  console.log("PASS multi-building service route, wall gaps and independent support hypotheses");
}

import {applyTemporal,resolve as buildingHeight} from "../viewer/model.js";
{
  const trial = scene.buildings.filter(row=>Object.hasOwn(plan.temporal,row[0]));
  assert.equal(trial.length,1116);
  for(const row of trial){
    assert.deepEqual(buildingHeight(row,{}),[7,2]);
    applyTemporal([row],plan.temporal);
    assert.deepEqual(buildingHeight(row,{}),[plan.temporal[row[0]],5]);
    assert.deepEqual(buildingHeight(row,{[row[0]]:23}),[23,3]);
    applyTemporal([row],null);
    assert.deepEqual(buildingHeight(row,{}),[7,2]);
  }
  console.log("PASS opt-in Google heights and local override precedence");
}

// Replay synthetic lines between mapped landmarks, never private camera fixes.
{
  const host=37356526, gap=plan.openings[host];
  assert.equal(nav.groundSolids[host].source,1364469727);
  assert.equal(gap.posts.length,32);
  assert.ok(gap.cap.length && gap.soffit.length);
  const baseline=groundIndex({nav:{...nav,groundSolids:null},heights},scene.buildings);
  assert.equal(baseline.place(-162,371),null);
  for(const [x,z,u,v] of [[-142,394,-182,348],[-182,348,-142,394],
      [-113,491.7,-119.21,483.85],[14,511,14,480]]){
    const start=idx.place(x,z);
    assert.ok(start);
    const end=idx.move(start,u-x,v-z);
    assert.ok(Math.hypot(end.x-u,end.z-v)<.1);
  }
  for(const ring of nav.groundSolids[host].rings.slice(2)){
    const [x,z]=ring[0];
    assert.equal(idx.place(x,z),null);
  }
  assert.equal(nav.courtWalls.length,4);
  for(const ring of nav.courtWalls)assert.equal(idx.place(...ring[0]),null);
  console.log("PASS covered passage in both directions, posts, stair approach, court walls and gaps");
}

// Regression paths use public map anchors, never a device track.
{
  const gap=plan.openings[37356526];
  const area=tri=>Math.abs((tri[1][0]-tri[0][0])*(tri[2][1]-tri[0][1])-
    (tri[1][1]-tri[0][1])*(tri[2][0]-tri[0][0]))/2;
  const sum=ts=>ts.reduce((s,t)=>s+area(t),0);
  const cell=plan.owners.findIndex(a=>a.includes(37356526));
  assert.ok(Math.abs(sum(gap.cap)-sum(plan.roofs[cell])/100)<.01);
  assert.ok(sum(gap.soffit)>800);
  const step=legs(1181259104);
  assert.ok(Math.hypot(step[0][0]+386.7,step[0][1]-404.56)>6);
  const stair=legs(1180651102);
  const route=[approach(stair),...stair,...legs(1180651103).slice().reverse(),legs(1180651105)[1]];
  const walk=traverse([...route,...route.slice().reverse()]);
  assert.ok(Math.abs(walk[2].y-walk[3].y)<1e-6);
  assert.equal(walk.at(-1).kind,'land');
  const stairs=legs(1180651126),ramp=legs(1180651140);
  const link=[approach(stairs),...stairs,...legs(1359370519),...ramp.slice().reverse(),approach(ramp)];
  const roundTrip=traverse([...link,...link.slice().reverse()]);
  assert.equal(roundTrip[link.length-1].kind,"land");
  assert.equal(roundTrip.at(-1).kind,"land");
  const profile=[511,506,505,504,503,494,487,480,470,469,468,467,465].map(z=>[14,z]);
  const levels=traverse([...profile,...profile.slice().reverse()]);
  assert.ok(levels[0].y-levels[6].y>1);
  assert.ok(levels[12].y-levels[6].y>.5);
  for(const i of [5,6,7])assert.equal(levels[i].y,nav.court.bottom);
  console.log("PASS continuous GAM canopy, stair landing, raised link, curb setback and sunken court");
}
