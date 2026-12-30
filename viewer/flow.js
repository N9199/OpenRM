// Inverse-compositional translation update on a 5x5 patch.
// The temporary patch is shared by sequential worker calls.
export function flow(){
  const ref=new Float32Array(25),gx=ref.slice(),gy=ref.slice();
  function pyramid(data,w,h){
    const levels=[{data,w,h}];
    while(levels.length<3&&Math.min(w,h)>=64){
      const u=w>>1,v=h>>1,next=new Uint8Array(u*v);
      for(let y=0;y<v;y++)for(let x=0;x<u;x++){
        const i=2*(y*w+x);
        next[y*u+x]=(data[i]+data[i+1]+data[i+w]+data[i+w+1]+2)>>2;
      }
      levels.push({data:next,w:u,h:v});data=next;w=u;h=v;
    }
    return levels;
  }
  function value(d,i,w,x,y){
    return (d[i]+x*(d[i+1]-d[i]))*(1-y)+(d[i+w]+x*(d[i+w+1]-d[i+w]))*y;
  }
  function follow(a,b,x,y,dx,dy,top){
    for(let l=Math.min(top,a.length-1);l>=0;l--){
      const {data:d,w,h}=a[l],to=b[l].data,s=1<<l;
      const u=(x+.5)/s-.5,v=(y+.5)/s-.5;
      if(u<3||v<3||u>=w-4||v>=h-4){if(l)continue;return}
      const fx=u-(u|0),fy=v-(v|0);
      let aa=0,bb=0,cc=0,k=0;
      for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++,k++){
        const p=((v|0)+j)*w+(u|0)+i;
        ref[k]=value(d,p,w,fx,fy);
        const X=gx[k]=(value(d,p+1,w,fx,fy)-value(d,p-1,w,fx,fy))*.5;
        const Y=gy[k]=(value(d,p+w,w,fx,fy)-value(d,p-w,w,fx,fy))*.5;
        aa+=X*X;bb+=X*Y;cc+=Y*Y;
      }
      const det=aa*cc-bb*bb;
      if(det<60*(aa+cc)+1){if(l)continue;return}
      let err=0;
      for(let it=0;it<6;it++){
        const X=u+dx/s,Y=v+dy/s;
        if(X<2||Y<2||X>=w-3||Y>=h-3){if(l)break;return}
        let ax=0,ay=0;err=0;k=0;
        for(let j=-2;j<=2;j++)for(let i=-2;i<=2;i++,k++){
          const e=ref[k]-value(to,((Y|0)+j)*w+(X|0)+i,w,X-(X|0),Y-(Y|0));
          ax+=gx[k]*e;ay+=gy[k]*e;err+=Math.abs(e);
        }
        const sx=(cc*ax-bb*ay)/det,sy=(aa*ay-bb*ax)/det;
        if(sx*sx+sy*sy>16)return;
        dx+=s*sx;dy+=s*sy;
        if(sx*sx+sy*sy<.0025)break;
      }
      if(!l&&(err>500||x+dx<4||y+dy<4||x+dx>=w-5||y+dy>=h-5))return;
    }
    return [x+dx,y+dy];
  }
  function corners(g,w,h,bins){
    const scores=new Float32Array(144);
    for(let y=6;y<h-6;y+=2)for(let x=6;x<w-6;x+=2){
      const c=Math.floor(x*12/w)+12*Math.floor(y*12/h);
      if(bins[c]?.[2])continue;
      let a=0,b=0,d=0;
      for(let j=y-1;j<=y+1;j++)for(let i=x-1;i<=x+1;i++){
        const k=j*w+i,u=g[k+1]-g[k-1],v=g[k+w]-g[k-w];
        a+=u*u;b+=u*v;d+=v*v;
      }
      const score=a+d-Math.sqrt((a-d)**2+4*b*b);
      if(score>3000&&score>scores[c]){scores[c]=score;bins[c]=[x,y,false]}
    }
  }
  return {pyramid,follow,corners};
}
