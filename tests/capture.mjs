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
