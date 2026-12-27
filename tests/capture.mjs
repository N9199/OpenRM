import {captureDay} from "../viewer/capture.js";
import assert from "node:assert/strict";
for(const le of [true,false]){
  const b=new ArrayBuffer(76),v=new DataView(b);
  new Uint8Array(b).set([255,216,255,225,0,72,69,120,105,102,0,0]);
  const w=(i,x)=>v.setUint16(i+12,x,le),d=(i,x)=>v.setUint32(i+12,x,le);
  w(0,le?0x4949:0x4d4d);w(2,42);d(4,8);
  w(8,1);w(10,0x8769);w(12,4);d(14,1);d(18,24);
  w(24,1);w(26,0x9003);w(28,2);d(30,20);d(34,44);
  new Uint8Array(b,56).set(new TextEncoder().encode("2024:02:29 11:23:56"));
  assert.equal(captureDay(b),"2024-02-29");
  for(let i=0;i<b.byteLength;i++)assert.equal(captureDay(b.slice(0,i)),null);
  v.setUint8(59,51);
  assert.equal(captureDay(b),null);
  v.setUint8(59,52);w(10,0x8825);
  assert.equal(captureDay(b),null);
}

import {capture} from "../viewer/capture.js";
import {local,angles,vicinity} from "../viewer/photo-map.js";
// Synthetic little-endian APP1 with south/west DMS, focal metadata and heading.
const buf=new ArrayBuffer(280),v=new DataView(buf);
new Uint8Array(buf).set([255,216,255,225,1,20,69,120,105,102,0,0]);
const w=(i,x)=>v.setUint16(i+12,x,true),d=(i,x)=>v.setUint32(i+12,x,true);
function tag(i,id,type,n,value){w(i,id);w(i+2,type);d(i+4,n);d(i+8,value);}
w(0,0x4949);w(2,42);d(4,8);w(8,2);
tag(10,0x8769,4,1,40);tag(22,0x8825,4,1,72);
w(40,2);tag(42,0x920a,5,1,168);tag(54,0xa405,3,1,26);
w(72,7);
tag(74,1,2,2,83);tag(86,2,5,3,176);tag(98,3,2,2,87);tag(110,4,5,3,200);
tag(122,16,2,2,84);tag(134,17,5,1,224);tag(146,31,5,1,232);
for(const [j,[n,q]] of [[57,10],[33],[26],[2996,100],[70],[38],[1616,100],[174],[7]].entries()){
  d(168+8*j,n);d(172+8*j,q??1);
}
const meta=capture(buf);
assert.equal(meta.mm,5.7);assert.equal(meta.eq,26);assert.equal(meta.accuracy,7);
const [x,z]=local("centro",meta.position);
assert.ok(Math.hypot(x-40,z-630)<.2);
assert.equal(vicinity("costanera",{},meta.position),undefined);
const cone=angles(meta,400,300);
assert.equal(cone[1],174);
assert.ok(angles(meta,300,400)[2]<cone[2]);
assert.ok(angles(meta,400,300,[0,0,.25,.5])[1]<174);
assert.equal(angles({...meta,eq:null},400,300,[0,0,.25,.5]),null);
d(130,77);
assert.equal(angles(capture(buf),400,300),null);
d(180,0);
assert.equal(capture(buf).position,undefined);
