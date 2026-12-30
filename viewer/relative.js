// Small-angle relative pose in camera coordinates (right, down, forward).
// Short windows only. Models lateral camera motion, with no metric scale.
export function relative(onCloud){
  const gates={},losses={};
  const count=(group,key)=>{group[key]=(group[key]||0)+1};
  const median=a=>a.slice().sort((a,b)=>a-b)[a.length>>1]??0;
  let anchor,started=0,prior,last,cloud=new Map(),pairs=0,peak=0,windows=0;
  function reset(points,time,imu){
    anchor=new Map(points.map(([x,y,,id])=>[id,[x,y]]));
    started=last=time;prior=imu;cloud=new Map();
  }
  function solve(rows,n){
    const a=Array.from({length:n},(_,i)=>Array.from({length:n+1},(_,j)=>
      rows.reduce((s,r)=>s+r[i]*r[j],0)));
    for(let c=0;c<n;c++){
      let k=c;
      for(let i=c+1;i<n;i++)if(Math.abs(a[i][c])>Math.abs(a[k][c]))k=i;
      [a[c],a[k]]=[a[k],a[c]];
      const v=a[c][c];
      if(Math.abs(v)<1e-7)return null;
      a[c]=a[c].map(x=>x/v);
      for(let i=0;i<n;i++)if(i!==c)a[i]=a[i].map((x,j)=>x-a[i][c]*a[c][j]);
    }
    return a.map(row=>row[n]);
  }
  return (points,w,h,time,imu,focal)=>{
    const f=focal||Math.max(w,h)*.9;
    const result={state:'overlap',pairs,peak,windows,marks:[],support:0};
    result.gates=gates;result.losses=losses;
    function finish(reason){
      result.reason=reason;count(gates,reason);
      return result;
    }
    if(!anchor)reset(points,time,imu);
    const obs=[];
    for(const [u,v,,id] of points){
      const a=anchor.get(id);
      if(!a)continue;
      const x=(a[0]-w/2)/f,y=(a[1]-h/2)/f;
      obs.push({id,u,v,x,y,dx:(u-a[0])/f,dy:(v-a[1])/f,
        X:[-x*y,1+x*x,-y],Y:[-1-y*y,x*y,x]});
    }
    result.support=obs.length;
    if(obs.length<8||time-started>1.3){reset(points,time,imu);return finish(obs.length<8?'tracks':'timeout')}
    if(time-started<.1)return finish('wait');
    const gyro=imu&&prior&&imu.epoch===prior.epoch?imu.angles.map((v,i)=>v-prior.angles[i]):null;
    const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
    function fit(set,lateral){
      const rows=[];
      for(const p of set){
        rows.push(lateral?[...p.X,1,p.dx]:[...p.X,p.dx],lateral?[...p.Y,0,p.dy]:[...p.Y,p.dy]);
      }
      if(gyro)for(let i=0;i<3;i++){
        const row=Array(lateral?5:4).fill(0);
        row[i]=1.5;row[row.length-1]=1.5*gyro[i];rows.push(row);
      }
      return solve(rows,lateral?4:3);
    }
    const rot=fit(obs,false),pose=fit(obs,true);
    if(!rot||!pose)return finish('singular');
    const residual=(p,r)=>Math.hypot(p.dx-dot(p.X,r),p.dy-dot(p.Y,r))*f;
    const angle=Math.hypot(...rot)*180/Math.PI;
    const err=median(obs.map(p=>residual(p,rot)));
    Object.assign(result,{angle,gyro:!!gyro,state:angle<.55?'still':'rotation'});
    result.error=err;
    if(err<1.25)return finish(result.state);
    if(time-last<.09)return finish('wait');
    last=time;
    result.state='uncertain';
    // Remove rotation and triangulate in units of the lateral baseline.
    // Positive depth, vertical reprojection, parallax and spread gates.
    if(Math.hypot(...pose.slice(0,3))>.14){reset(points,time,imu);return finish('angle')}
    if(Math.abs(pose[3])*f<3)return finish('baseline');
    if(gyro&&Math.hypot(...gyro.map((v,i)=>v-pose[i]))>.035)return finish('gyro');
    const candidates=[];
    for(const p of obs){
      const disparity=p.dx-dot(p.X,pose);
      if(disparity*pose[3]<=0){count(losses,'sign');continue}
      if(Math.abs(disparity)<.017){count(losses,'small');continue}
      if(Math.abs(disparity)>.18){count(losses,'large');continue}
      if(Math.abs(p.dy-dot(p.Y,pose))*f>1.4){count(losses,'vertical');continue}
      count(losses,'eligible');
      const z=1/Math.abs(disparity);
      candidates.push({...p,xyz:[p.x*z,p.y*z,z]});
    }
    if(candidates.length<Math.max(7,obs.length*.72))return finish('inliers');
    const span=k=>Math.max(...candidates.map(p=>p[k]))-Math.min(...candidates.map(p=>p[k]));
    if(span('x')<.28||span('y')<.23)return finish('spread');
    // Image-only fits require differential parallax across multiple depths.
    const zs=candidates.map(p=>p.xyz[2]);
    const mid=median(zs);
    if(!gyro&&median(zs.map(z=>Math.abs(z-mid)))/mid<.115)return finish('flat');
    const direction=-Math.sign(pose[3]);
    const ratios=candidates.filter(p=>cloud.get(p.id)?.direction===direction)
      .map(p=>cloud.get(p.id).xyz[2]/p.xyz[2]);
    const scale=median(ratios);
    const next=new Map();
    for(const p of candidates){
      const old=cloud.get(p.id);
      if(scale>0&&old?.direction===direction&&Math.abs(old.xyz[2]/(scale*p.xyz[2])-1)<.18)
        result.marks.push([p.u,p.v,p.xyz[2]/mid,p.id]);
      next.set(p.id,{xyz:p.xyz,direction});
    }
    cloud=next;
    if(result.marks.length<6){result.marks=[];result.state='candidate';return finish(ratios.length<6?'repeat':'scale')}
    onCloud?.(candidates.filter(p=>result.marks.some(([x,y])=>x===p.u&&y===p.v)).map(p=>({id:p.id,xyz:p.xyz})));
    result.state='lateral';result.angle=Math.hypot(...pose.slice(0,3))*180/Math.PI;
    result.direction=direction;result.pairs=++pairs;
    if(!anchor.counted){anchor.counted=true;result.windows=++windows}
    result.peak=peak=Math.max(peak,result.marks.length);
    return finish('accepted');
  };
}
