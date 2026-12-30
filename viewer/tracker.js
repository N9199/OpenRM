import {flow} from './flow.js';
import {calibrate} from './calibrate.js';
export function tracker(extract,estimate,ops=flow(),cal=calibrate()){
  let serial=0,prev,points=[],last=-Infinity,dx=0,dy=0,keys=0,mx=0,my=0;
  let marks=new Map();
  let lastFit=-Infinity,pose,calibration={support:0},heavy=0;
  const active=[],fail={forward:0,reverse:0,collision:0};
  const median=a=>a.sort((x,y)=>x-y)[a.length>>1]||0;
  return function process({data,width:w,height:h,time,imu,fitRate=8,gray,profile}){
    const g=gray?new Uint8Array(gray):new Uint8Array(w*h);
    let sum=0;
    for(let i=0,j=0;i<g.length;i++,j+=4)sum+=gray?g[i]:g[i]=(data[j]+2*data[j+1]+data[j+2])>>2;
    const t0=profile?performance.now():0;
    const pyr=ops.pyramid(g,w,h),bins=Array(144);
    const nx=w>=h?6:4,ny=24/nx;
    const xs=[],ys=[],zones=new Set();
    for(const [x,y,,id,age] of points){
      const p=ops.follow(prev,pyr,x,y,mx,my,2);
      if(!p){fail.forward++;continue}
      const [u,v]=p;
      const q=ops.follow(pyr,prev,u,v,x-u,y-v,0);
      if(!q||Math.hypot(x-q[0],y-q[1])>.85){fail.reverse++;continue}
      const cell=Math.floor(u*12/w)+12*Math.floor(v*12/h);
      if(bins[cell]){
        fail.collision++;
        if(bins[cell][4]>=age+1)continue;
      }
      bins[cell]=[u,v,true,id,age+1,u-x,v-y];
    }
    for(const p of bins)if(p){
      xs.push(p[5]);ys.push(p[6]);zones.add(Math.floor(p[0]*nx/w)+nx*Math.floor(p[1]*ny/h));
    }
    mx=median(xs);my=median(ys);
    const tracked=zones.size;
    const t1=profile?performance.now():0;
    ops.corners(g,w,h,bins);
    points=bins.filter(Boolean);
    for(const p of points)if(!p[2]){p[3]=++serial;p[4]=0}
    prev=pyr;
    if(tracked>=6){dx+=mx;dy+=my}else dx=dy=0;
    const fit=time-lastFit>=1/fitRate-.002;
    const key=fit&&points.length>=8&&(keys===0||(tracked>=6&&time-last>=.499&&Math.hypot(dx,dy)>=.04*Math.min(w,h)));
    if(key){
      const lines=extract({data,width:w,height:h}).lines.filter(([x,y,u,v])=>Math.hypot(x-u,y-v)>=24).slice(0,80);
      active.push(lines);if(active.length>5)active.shift();
      calibration=cal(lines,w,h);
      last=time;dx=dy=0;keys++;
    }
    const t2=profile?performance.now():0;
    if(fit){
      lastFit=time;heavy++;
      pose=estimate?.(points,w,h,time,imu,calibration.f);
      marks=new Map(pose?.marks.map(([x,y,z,id])=>[id,z]));
    }
    if(profile){
      profile.flow+=t1-t0;profile.features+=t2-t1;profile.geometry+=performance.now()-t2;
      profile.fits+=Number(fit);
    }
    const visible=points.map(([x,y,ok])=>[x,y,ok]);
    return {points:visible,tracked,tracks:xs.length,fail,heavy,calibration,fit,
      pose:pose&&{...pose,marks:points.filter(p=>marks.has(p[3])).map(p=>[p[0],p[1],marks.get(p[3])])},key,keys,
      lines:active.reduce((n,l)=>n+l.length,0),held:active.length,
      light:sum/g.length,speed:Math.hypot(mx,my)};
  };
}
