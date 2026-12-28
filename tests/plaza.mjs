import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {plazaModel,world,local,excavate,profile} from '../viewer/plaza.js';
import {groundIndex} from '../viewer/ground.js';

const dir='experiments/terrain/generated/centro/';
const get=name=>JSON.parse(readFileSync(dir+name+'.json'));
const nav=get('GEDTM30.nav'),scene=get('scene');
const heights=new Float32Array(readFileSync(dir+'GEDTM30.heights').buffer);
const baseline=groundIndex({nav,heights},scene.buildings);
const plaza=plazaModel(([x,z])=>baseline.floor(x/10,z/10).y,get("shell").trialColumns);
const grid=groundIndex({nav,heights,plaza},scene.buildings);
const route=[[2.3,-2],[2.3,0],[2.3,profile.run],[2.3,15],[1,15],[1,22.5],[-8.6,22.5],[-8.6,6],[-4.6,6],[-4.6,-2],[2.3,-2]];
for(const points of [route,[...route].reverse()]){
  let at=grid.place(...world(...points[0]));
  for(const [u,v] of points){
    const [x,z]=world(u,v);
    at=grid.move(at,x-at.x,z-at.z);
    assert.ok(Math.hypot(at.x-x,at.z-z)<.01,JSON.stringify([u,v,local(at.x,at.z)]));
  }
}
for(const p of [[0,2],[2.95,16.8],[-3.35,19],[-5,7],[-7,8],[-6.7,3],[5.4,9]])assert.equal(grid.place(...world(...p)),null,'obstacle '+p);
const h=v=>grid.floor(...world(2.3,v)).y;
assert.ok(Math.abs(h(0)-h(profile.run)-profile.drop)<1e-6);
for(let v=.05;v<profile.run;v+=.05)assert.ok(h(v)<h(v-.05));
const src=new Float32Array([...[-15,0,15].flatMap((u,i)=>{const [x,z]=world(u,i===1?30:-4);return [x,1,z]}),1,1,1]);
assert.deepEqual(excavate(src,[['viaduct',1]]),src);
const trim=excavate(src,[['walk',1]]);
assert.ok(trim.length>12);
for(let k=0;k<trim.length;k+=12){
 const [u,v]=local(...[0,2].map(j=>(trim[k+j]+trim[k+j+3]+trim[k+j+6])/3));
 assert.ok(u<=-10.049||u>=5.399||v<=-2.999||v>=24.999);
}
console.log('PASS plaza loop both directions, barriers, elevation and clipping');
