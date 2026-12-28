// Fixed upright binary comparisons at three resolutions. Local and linkable.
export function describe({width:W,height:H,data},levels=3) {
  if(Math.max(W,H)>640||data.length!==W*H*4)throw Error('Frame size');
  const gray=new Uint8Array(W*H),packed=new Uint8Array(600*28);
  for(let k=0;k<gray.length;k++)gray[k]=(77*data[k*4]+150*data[k*4+1]+29*data[k*4+2])>>8;
  let count=0;
  for(const [scale,limit] of [[1,280],[1.38,195],[1.9,125]].slice(0,levels)){
    const w=Math.floor(W/scale),h=Math.floor(H/scale),g=new Uint8Array(w*h);
    const integral=new Int32Array(w*h);
    for(let y=0;y<h;y++){
      let row=0;
      for(let x=0;x<w;x++){
        const i=y*w+x;
        g[i]=gray[Math.floor((y+.5)*scale)*W+Math.floor((x+.5)*scale)];
        row+=g[i];integral[i]=row+(y?integral[i-w]:0);
      }
    }
    const ring=[-3*w,1-3*w,2-2*w,3-w,3,3+w,2+2*w,1+3*w,3*w,3*w-1,2*w-2,w-3,-3,-w-3,-2*w-2,-3*w-1];
    const cells=new Map();
    for(let y=16;y<h-16;y++)for(let x=16;x<w-16;x++){
      const i=y*w+x,t=g[i];
      if(Math.abs(g[i-3*w]-t)<16&&Math.abs(g[i+3*w]-t)<16)continue;
      if(Math.abs(g[i-3]-t)<16&&Math.abs(g[i+3]-t)<16)continue;
      let up=0,down=0,score=0;
      for(let j=0;j<24;j++){
        const d=g[i+ring[j&15]]-t;
        up=d>=16?up+1:0;down=d<=-16?down+1:0;
        if(up>=9||down>=9){
          for(const o of ring)score+=Math.abs(g[i+o]-t);
          break;
        }
      }
      if(!score)continue;
      const key=(x>>4)+64*(y>>4);
      if((cells.get(key)?.score||0)<score)cells.set(key,{i,x,y,score});
    }
    let seed=723;
    function sample(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>16)%25-12}
    const offsets=Int32Array.from({length:384},()=>sample()+sample()*w);
    const box=i=>integral[i+2*w+2]+integral[i-3*w-3]-integral[i+2*w-3]-integral[i-3*w+2];
    for(const {x,y,i} of [...cells.values()].sort((a,b)=>b.score-a.score).slice(0,limit)){
      const pos=28*count++,X=Math.floor((x+.5)*scale),Y=Math.floor((y+.5)*scale);
      packed.set([X,X>>8,Y,Y>>8],pos);
      for(let j=0;j<192;j++)if(box(i+offsets[2*j])<box(i+offsets[2*j+1]))packed[pos+4+(j>>3)]|=1<<(j&7);
    }
  }
  return btoa(String.fromCharCode(...packed.subarray(0,count*28)));
}

// Spare additional scales for views with a moderate number of long edges.
// These thresholds are experimental. Density is only a proxy for overlap.
export function adaptiveLevels(record){
  const min=.075*Math.max(record.w,record.h);
  let long=0;
  for(const [x,y,u,z] of record.lines)if((u-x)**2+(z-y)**2>min*min)long++;
  return long>=10&&long<25?3:1;
}

// Local, uncalibrated appearance hints. Two bits per 32px cell. Never export
// colors or a raster of intensity values. Even these hints can identify a place.
export function regions({width:w,height:h,data}){
  const cols=Math.ceil(w/32),rows=Math.ceil(h/32);
  const tags=new Uint8Array(Math.ceil(cols*rows/4));
  for(let cy=0;cy<rows;cy++)for(let cx=0;cx<cols;cx++){
    let sky=0,leaf=0,neutral=0,n=0;
    for(let y=32*cy+2;y<Math.min(h,32*cy+32);y+=4)
      for(let x=32*cx+2;x<Math.min(w,32*cx+32);x+=4){
        const k=4*(y*w+x),r=data[k],g=data[k+1],b=data[k+2];
        sky+=b>156&&b-r>38&&b>g+10;
        leaf+=g>r+4&&g>b+5&&2*g-r-b>20;
        neutral+=Math.max(r,g,b)-Math.min(r,g,b)<32&&g>46&&g<215;
        n++;
      }
    const tag=sky>.68*n?1:leaf>.37*n?2:neutral>.75*n?3:0;
    const j=cy*cols+cx;
    tags[j>>2]|=tag<<(2*(j&3));
  }
  return btoa(String.fromCharCode(...tags));
}
