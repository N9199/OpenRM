// Diagnostics for walking to map observations. No inference of legal access.
import {readFileSync as read} from "node:fs";
import assert from "node:assert/strict";
import {groundIndex} from "../viewer/ground.js";
import {visible} from "../viewer/model.js";

const rows=visible(JSON.parse(read("data/costanera/scene.json")).buildings);
const {points}=JSON.parse(read("data/costanera/transit.json"));
for(const model of ["GEDTM30","ANADEM"]){
  const path="experiments/terrain/generated/"+model;
  const bytes=read(path+".heights");
  const heights=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
  const nav=JSON.parse(read(path+".nav.json"));
  const grid=groundIndex({nav,heights},rows);
  const {a,b,deck}=nav.flight;
  const length=Math.hypot(b[0]-a[0],b[1]-a[1]);
  const dx=(b[0]-a[0])/length, dz=(b[1]-a[1])/length;
  let at=grid.place(a[0]-dx*4,a[1]-dz*4);
  const sequence=[at.kind];
  for(let i=0;i<2000;i++){
    const next=grid.glide(at,dx*0.055,dz*0.055);
    if(next===at)break;
    at=next;
    if(at.kind!==sequence.at(-1))sequence.push(at.kind);
  }
  assert.deepEqual(sequence,["land","flight","viaduct"]);
  const [x,z]=nav.decks.find(d=>d.id===deck).a;
  const gap=Math.hypot(at.x-x,at.z-z);
  assert.ok(gap<1 && gap>0.33);
  console.log(model,sequence,gap.toFixed(2),"m from mall end",grid.warning(at,dx,dz));
  for(const kind of ["bus","metro"]){
    const list=points.filter(p=>p.kind===kind);
    const blocked=list.filter(({x,z})=>!grid.place(x,z));
    const ends=new Set(nav.metro.map(d=>d.node));
    console.log(kind,"unsupported at exact node",blocked.length,"of",list.length,
      "including modeled end walls",blocked.filter(p=>ends.has(p.id)).length);
    for(const {x,z,id,tags} of blocked){
      let radius=null;
      for(let r=0.5;r<=10 && !radius;r+=0.5){
        for(let n=0;n<32;n++){
          const angle=n*Math.PI/16;
          if(grid.place(x+r*Math.cos(angle),z+r*Math.sin(angle))){
            radius=r;
            break;
          }
        }
      }
      console.log(id,tags.ref,tags.name,"first supported radius",radius);
    }
  }
}
