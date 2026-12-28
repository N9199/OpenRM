// Input is a single already oriented, downsampled RGBA frame. No image retention.
export function extract({data,width:w,height:h}){
 if(!Number.isInteger(w)||!Number.isInteger(h)||Math.min(w,h)<20||Math.max(w,h)>1280||data.length!==4*w*h)throw Error("Invalid frame");
 const gray=new Uint8Array(w*h),bw=Math.ceil(w/4),bh=Math.ceil(h/4),blue=new Uint8Array(bw*bh);
 for(let y=0,k=0;y<h;y++)for(let x=0;x<w;x++,k++){
   const i=k*4,r=data[i],g=data[i+1],b=data[i+2];
   gray[k]=(r*77+g*150+b*29)>>8;
   if(b>r+24&&b>g+10&&g>r+7&&b<163&&g<118)blue[(y>>2)*bw+(x>>2)]++;
 }
 const limit=Math.max(w,h),lines=[],dark=[];
 // Follow signed contrast peaks between scanlines in either orientation.
 for(const vertical of [true,false]){
   const W=vertical?w:h,H=vertical?h:w,dx=vertical?1:w,dy=vertical?w:1;
   const prev=new Int32Array(W),now=new Int32Array(W),sums=new Int32Array(W);
   const slots=[null];const min=Math.round(.024*limit);
   function end(t){
     const n=t.b-t.a+1;
     if(n<min)return;
     const slope=12*(t.xy-(n-1)*t.sum/2)/(n*(n*n-1));
     const x=t.sum/n-(n-1)*slope/2,u=x+(n-1)*slope;
     if(Math.abs(slope)>.98)return;
     const pts=vertical?[x,t.a,u,t.b]:[t.a,x,t.b,u];
     lines.push([...pts.map(Math.round),t.sign,Math.round(t.power/n)]);
   }
   for(let y=1;y<H-1;y++){
     now.fill(0);
     for(let x=1,i=dy*y+dx;x<W-1;x++,i+=dx)sums[x]=gray[i+dx]-gray[i-dx];
     for(let x=2;x<W-2;x++){
       const v=sums[x],m=Math.abs(v);
       if(m<18||m<Math.abs(sums[x-1])||m<=Math.abs(sums[x+1]))continue;
       let id=0;
       for(let off=0;off<3;off++){
         const j=off===0?x:off===1?x-1:x+1;
         if(prev[j]&&slots[prev[j]].sign*v>0){id=prev[j];prev[j]=0;break}
       }
       if(!id){id=slots.length;slots.push({a:y,b:y,sign:Math.sign(v),sum:0,xy:0,power:0})}
       const t=slots[id];t.b=y;t.sum+=x;t.xy+=x*(y-t.a);t.power+=m;now[x]=id;
     }
     for(let j=1;j<W-1;j++)if(prev[j]){end(slots[prev[j]]);slots[prev[j]]=null}
     prev.set(now);
     // Recycle references each row. Memory scales with the longest side.
     const old=slots.splice(1);
     for(let j=1;j<W-1;j++)if(prev[j])prev[j]=slots.push(old[prev[j]-1])-1;
   }
   for(const id of prev)if(id)end(slots[id]);
 }
 // Sparse dark vertical spans. Merge overlapping neighbors before leaving the device.
 for(let x=1;x<w-1;x+=2){
   let a=0;
   for(let y=0;y<=h;y++){
     if(y<h&&gray[y*w+x]<65)continue;
     if(y-a>=limit*.036){
       let hit;
       for(let j=dark.length-1;j>=0;j--){
         const d=dark[j];
         if(x-d[2]===2&&Math.min(y,d[3])-Math.max(a,d[1])>.72*Math.max(y-a,d[3]-d[1])){hit=d;break}
       }
       if(hit){hit[2]=x;hit[1]=Math.min(hit[1],a);hit[3]=Math.max(hit[3],y)}
       else dark.push([x,a,x,y]);
     }
     a=y+1;
   }
 }
 const signs=[];
 for(let k=0;k<blue.length;k++)if(blue[k]>=4){
   const q=[k];blue[k]=0;let l=bw,r=0,a=bh,b=0;
   for(let j=0;j<q.length;j++){
     const i=q[j],x=i%bw,y=Math.floor(i/bw);
     l=Math.min(l,x);r=Math.max(r,x);a=Math.min(a,y);b=Math.max(b,y);
     for(const n of [i-bw,i+bw,x?i-1:-1,x<bw-1?i+1:-1])if(blue[n]>=4){blue[n]=0;q.push(n)}
   }
   if(q.length>10&&r-l>4)signs.push([4*l,4*a,4*(r+1),4*(b+1),q.length]);
 }
 const length=l=>Math.hypot(l[2]-l[0],l[3]-l[1]);
 return {w,h,lines:lines.sort((a,b)=>length(b)-length(a)).slice(0,400),
 dark:dark.sort((a,b)=>b[3]-b[1]-a[3]+a[1]).slice(0,120),blue:signs.sort((a,b)=>b[4]-a[4]).slice(0,20)};
}
