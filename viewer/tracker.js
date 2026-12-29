// Self-contained so the worker can run under a network-denying CSP.
export function tracker(extract,estimate){
  let serial=0;
  let prev,points=[],last=-Infinity,dx=0,dy=0,keys=0;
  const active=[];
  const median=a=>a.sort((x,y)=>x-y)[a.length>>1]||0;
  return function process({data,width:w,height:h,time,imu}){
    const g=new Uint8Array(w*h);
    let sum=0;
    for(let i=0,j=0;i<g.length;i++,j+=4)sum+=g[i]=(data[j]+2*data[j+1]+data[j+2])>>2;
    const nx=w>=h?6:4,ny=24/nx;
    const cell=(x,y)=>Math.floor(x*nx/w)+nx*Math.floor(y*ny/h);
    // Dense search only around the 24 selected patches. Reject repetitive patterns.
    function match(a,b,x,y){
      let best=Infinity,second=Infinity,u,v;
      for(let j=-7;j<=7;j++)for(let i=-7;i<=7;i++){
        let err=0;
        for(let k=(y-2)*w+x;k<=(y+2)*w+x&&err<second;k+=w)
          for(let l=k-2;l<=k+2;l++)err+=Math.abs(a[l]-b[l+j*w+i]);
        if(err<best){second=best;best=err;u=x+i;v=y+j}
        else if(err<second)second=err;
      }
      if(best<550&&best<second*.88&&u>=10&&v>=10&&u<w-10&&v<h-10)return [u,v];
    }
    const found=[];
    for(const [x,y,,id] of points){
      const p=match(prev,g,x,y);
      if(!p)continue;
      const q=match(g,prev,...p);
      if(q&&Math.hypot(x-q[0],y-q[1])<=1)found.push([...p,p[0]-x,p[1]-y,id]);
    }
    const mx=median(found.map(p=>p[2])),my=median(found.map(p=>p[3]));
    const bins=Array(24),scores=new Float32Array(24);
    for(const [x,y,a,b,id] of found)if(Math.hypot(a-mx,b-my)<=3)bins[cell(x,y)]=[x,y,true,id];
    const tracked=bins.filter(Boolean).length;
    // Replenish vacant cells by minimum structure tensor eigenvalue.
    for(let y=10;y<h-10;y+=3)for(let x=10;x<w-10;x+=3){
      const c=cell(x,y);
      if(bins[c]?.[2])continue;
      let a=0,b=0,d=0;
      for(let j=y-1;j<=y+1;j++)for(let i=x-1;i<=x+1;i++){
        const k=j*w+i,u=g[k+1]-g[k-1],v=g[k+w]-g[k-w];
        a+=u*u;b+=u*v;d+=v*v;
      }
      const score=a+d-Math.hypot(a-d,2*b);
      if(score>3000&&score>scores[c]){scores[c]=score;bins[c]=[x,y,false]}
    }
    points=bins.filter(Boolean);
    for(const p of points)if(!p[2])p[3]=++serial;
    prev=g;
    if(tracked>=6){dx+=mx;dy+=my}else dx=dy=0;
    const key=points.length>=8&&(keys===0||(tracked>=6&&time-last>=.5&&Math.hypot(dx,dy)>=.04*Math.min(w,h)));
    if(key){
      active.push(extract({data,width:w,height:h}).lines.filter(([x,y,u,v])=>Math.hypot(x-u,y-v)>=24).slice(0,80));
      if(active.length>5)active.shift();
      last=time;dx=dy=0;keys++;
    }
    return {pose:estimate?.(points,w,h,time,imu),points,tracked,key,keys,lines:active.reduce((n,l)=>n+l.length,0),held:active.length,
      light:sum/g.length,speed:Math.hypot(mx,my)};
  };
}
