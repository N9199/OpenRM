import assert from 'node:assert/strict';
import {relative} from '../viewer/relative.js';
for(const gyro of [true,false])for(const side of [0,1,-1]){
  let cloud;const run=relative(points=>cloud=points);
  let r;
  for(let k=0;k<4;k++){
    const a=.012*k;
    const points=Array.from({length:24},(_,id)=>{
      const x=(id%6-2.5)*.15,y=(Math.floor(id/6)-1.5)*.17;
      const z=(id+Math.floor(id/6))%2?5:10;
      const d=Math.cos(a)-x*Math.sin(a);
      return [128+230.4*(x*Math.cos(a)+Math.sin(a)-k*side*.14/z)/d,96+230.4*y/d,true,id];
    });
    r=run(points,256,192,k*.15,gyro?{angles:[0,a,0],epoch:0}:null);
    if(!side)assert.equal(r.peak,0);
  }
  console.log({gyro,side,state:r.state,peak:r.peak});
  if(side){assert.equal(r.direction,side);assert.ok(r.peak>=6);const z=cloud.map(p=>p.xyz[2]).sort((a,b)=>a-b);console.log(z.at(-1)/z[0]);assert.ok(Math.abs(z[18]/z[5]-2)<.25)}
}
