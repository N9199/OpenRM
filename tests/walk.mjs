import { readFileSync as read } from "node:fs";
import assert from "node:assert/strict";
import { groundIndex, crossing } from "../viewer/ground.js";
import { visible } from "../viewer/model.js";
const scene=JSON.parse(read("data/costanera/scene.json"));
const decks=[14810222,20946920,23476839,35610253,110768615];
for(const model of ["ANADEM","GEDTM30"]){
  const path="experiments/terrain/generated/"+model;
  const bytes=read(path+".bin");
  const surface=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
  const terrain={...JSON.parse(read(path+".json")),surface};
  const idx=groundIndex(terrain,visible(scene.buildings));
  for(const id of decks){
    const a=crossing(scene,id,-3), b=crossing(scene,id,a.length+3);
    const mid=crossing(scene,id,a.length/2);
    for(const [p,q] of [[a,b],[b,a]]){
      const start=idx.place(p.x,p.z);
      assert.ok(start && start.kind!=="bridge");
      const center=idx.move(start,mid.x-p.x,mid.z-p.z);
      assert.equal(center.kind,"bridge");
      const end=idx.move(center,q.x-center.x,q.z-center.z);
      assert.ok(Math.hypot(q.x-end.x,q.z-end.z)<0.001,model+" "+id);
      assert.notEqual(end.kind,"bridge");
      const edge=idx.move(center,10*Math.cos(a.yaw),10*Math.sin(a.yaw));
      assert.ok(Math.hypot(edge.x-center.x,edge.z-center.z)<5.5);
    }
  }
  assert.equal(idx.place(751,0),null);
  const spawn=crossing(scene,20946920,-3);
  const {x,z}=spawn;
  // A sustained off-axis input used to stop at the rail after ~35 m.
  for(const drift of [-0.15,0.15,-0.3,0.3]){
    const yaw=spawn.yaw+Math.atan(drift);
    let at=idx.place(x,z);
    for(let i=0;i<2500;i++){
      at=idx.glide(at,0.0275*Math.sin(yaw),-0.0275*Math.cos(yaw));
    }
    const progress=(at.x-x)*Math.sin(spawn.yaw)-(at.z-z)*Math.cos(spawn.yaw);
    assert.ok(progress>spawn.length+6,model+" stalled at "+progress);
  }
  const wall=[[0.6,-1],[0.7,-1],[0.7,1],[0.6,1]].map(([a,b])=>[(x+a)*10,(z+b)*10]);
  const blocked=groundIndex(terrain,[[0,"",null,null,wall]]);
  assert.ok(blocked.move(blocked.place(x,z),5,0).x<x+0.4);
  assert.ok(blocked.glide(blocked.place(x,z),5,0).x<x+0.4);
  console.log(model,"PASS ten traversals, deck edges, bounds and thin building");
}
