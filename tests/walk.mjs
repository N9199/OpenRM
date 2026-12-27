import { readFileSync as read } from "node:fs";
import assert from "node:assert/strict";
import { groundIndex, crossing } from "../viewer/ground.js";
import { visible } from "../viewer/model.js";
const scene=JSON.parse(read("data/costanera/scene.json"));
const decks=[14810222,20946920,23476839,35610253,110768615];
for(const model of ["ANADEM","GEDTM30"]){
  const path="experiments/terrain/generated/"+model;
  const bytes=read(path+".heights");
  const heights=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
  const terrain={nav:JSON.parse(read(path+".nav.json")),heights};
  const idx=groundIndex(terrain,visible(scene.buildings));
  assert.equal(terrain.nav.widths[1192569135],3.2);
  assert.equal(idx.place(-213.8,-149),null,"Canal San Carlos outlet");
  assert.equal(terrain.nav.footbridges.length,5);
  for(const [a,b] of terrain.nav.footbridges){
    assert.ok(idx.place((a[0]+b[0])/2,(a[1]+b[1])/2),"mapped canal walkway");
  }
  let probes=0;
  for(const id of decks){
    const a=crossing(scene,id,-3), b=crossing(scene,id,a.length+3);
    for(let m=0;m<a.length;m+=0.5){
      const {x,z,yaw}=crossing(scene,id,m);
      const start=idx.place(x,z);
      for(const sign of [-1,1]){
        const dx=sign*Math.cos(yaw),dz=sign*Math.sin(yaw);
        for(const advance of [idx.move,idx.glide]){
          const end=advance(start,7*dx,7*dz);
          assert.ok((end.x-x)*dx+(end.z-z)*dz<5.5,model+" rail "+id+" at "+m);
        }
        probes++;
      }
    }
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
  assert.equal(probes,1054);
  const street=idx.place(99.05,-102.73), deck=idx.place(99.05,-102.73,true);
  assert.ok(deck.y-street.y>4);
  assert.ok(!idx.move(street,2,5).upper);
  assert.ok(idx.move(deck,2,5).upper);
  const {a,b}=terrain.nav.flight;
  const dx=b[0]-a[0], dz=b[1]-a[1];
  const from=idx.place(a[0]-dx/4,a[1]-dz/4);
  const mid=idx.move(from,dx*0.75,dz*0.75);
  assert.equal(mid.kind,"flight");
  assert.ok(mid.y>from.y+1);
  const top=idx.move(mid,dx*0.6,dz*0.6);
  assert.equal(top.kind,"viaduct");
  const back=idx.move(top,-dx*1.35,-dz*1.35);
  assert.ok(!back.upper && Math.hypot(back.x-from.x,back.z-from.z)<0.001);
  const below=idx.place(mid.x,mid.z);
  assert.ok(!idx.move(below,dx/4,dz/4).upper);
  assert.ok(idx.move(mid,5,0).upper);
  assert.equal(terrain.nav.metro.length,4);
  for(const m of terrain.nav.metro){
    const [a,b]=m.path;
    const len=Math.hypot(b[0]-a[0],b[1]-a[1]);
    const start=idx.place(a[0]-0.5*(b[0]-a[0])/len,a[1]-0.5*(b[1]-a[1])/len);
    assert.ok(start && start.kind==="land",m.way);
    let pos=start;
    for(const [x,z] of m.path.slice(1))pos=idx.move(pos,x-pos.x,z-pos.z);
    const [x,z]=m.path.at(-1);
    const gap=Math.hypot(x-pos.x,z-pos.z);
    assert.ok(gap>0.30 && gap<0.55 && pos.kind==="metro" && start.y-pos.y>0.8,m.way+" gap "+gap);
    for(const [x,z] of m.path.slice(0,-1).reverse())pos=idx.move(pos,x-pos.x,z-pos.z);
    pos=idx.move(pos,start.x-pos.x,start.z-pos.z);
    assert.ok(pos.kind==="land" && Math.hypot(pos.x-start.x,pos.z-start.z)<0.001,m.way);
  }
  const curb=idx.place(644.2,93.8);
  assert.ok(Math.abs(idx.move(curb,-0.00755,-0.02383).y-curb.y)<0.003);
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

// A shell remains stable if the source rows are enumerated in another order.
import {exterior} from "../viewer/shell.js";
for(const file of ["data/costanera/scene.json","data/costanera/2024/scene.json"]){
  const data=JSON.parse(read(file));
  const plan=JSON.parse(read("experiments/terrain/generated/shell-"+data.release+".json"));
  const rows=visible(data.buildings);
  const triangles=order=>{
    const unique=new Set();
    exterior(plan,order,null,{},(a,b,c,row)=>{
      const key=JSON.stringify([a,b,c].sort());
      assert.ok(!unique.has(key),"duplicate triangle "+row[0]);
      unique.add(key);
    });
    return unique;
  };
  assert.deepEqual(triangles(rows),triangles(rows.reverse()));
  console.log(data.release,"PASS unique triangles and order-independent exterior");
}
const ring=[[0,0],[10,0],[0,10]];
const plan={owners:[[1,2]],aliases:{2:1},edges:[],roofs:[[ring]]};
const duplicate=[[1,"",null,12,ring],[2,"",8500,null,ring]];
for(const [trial,expected] of [[{},8.5],[{1:12},12]]){
  const roofs=[];
  exterior(plan,duplicate,null,trial,a=>roofs.push(a[1]));
  assert.deepEqual(roofs,[expected]);
}
