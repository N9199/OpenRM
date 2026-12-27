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
