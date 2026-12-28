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
