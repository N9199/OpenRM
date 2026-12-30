// Render repeatable textured frontoparallel planes through a moving pinhole.
import {tracker} from '../viewer/tracker.js';
import {relative} from '../viewer/relative.js';
import {extract} from '../viewer/primitives.js';
import {calibrate} from '../viewer/calibrate.js';
import assert from 'node:assert/strict';
const w=256,h=192,f=.9*w;
const tex=new Uint8Array(512*512);
let seed=11;
for(let i=0;i<tex.length;i++){seed=(1664525*seed+1013904223)>>>0;tex[i]=seed>>>24}
function frame(t,mode){
  const data=new Uint8Array(w*h*4);
  const angle=mode==='pan'?t*.074:0,c=Math.cos(angle),s=Math.sin(angle);
  for(let i=0;i<w*h;i++){
    const x=(i%w-w/2)/f,y=(Math.floor(i/w)-h/2)/f;
    const depth=y<0?5:10;
    const u=128+f*((x*c-s)/(c+x*s)+(mode==='side'?t*.58/depth:0));
    const v=96+f*y/(c+x*s);
    const U=u*.55+80,V=v*.55+80,k=Math.floor(V)*512+Math.floor(U),a=U%1,b=V%1;
    const value=(1-b)*(tex[k]*(1-a)+tex[k+1]*a)+b*(tex[k+512]*(1-a)+tex[k+513]*a);
    data.fill(value,4*i,4*i+3);data[4*i+3]=255;
  }
  return data;
}
for(const fps of [30,60])for(const mode of ['static','pan','side']){
  const run=tracker(extract,relative());
  let r;
  for(let i=0;i<=fps*1.2;i++)r=run({data:frame(i/fps,mode),width:w,height:h,time:i/fps});
  console.log(fps,mode,r.pose.gates,r.pose.peak,r.tracks);
  assert.equal(Object.values(r.pose.gates).reduce((a,b)=>a+b,0),r.heavy);
  assert.ok(r.heavy>=6&&r.heavy<=12);
  if(mode!=='side')assert.equal(r.pose.peak,0);
  else assert.ok(r.pose.peak>=6);
}
const cal=calibrate(),lines=[];
for(const vx of [-f,f])for(let i=-3;i<=3;i++){
  const a=i*19;
  lines.push([128,96+a,128+vx*.4,96+.6*a]);
}
assert.equal(cal(lines,w,h).f,undefined);
cal(lines,w,h);
assert.ok(Math.abs(cal(lines,w,h).f-f)<.01);
