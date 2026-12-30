// Orthogonal vanishing directions, centered principal point, square pixels.
// Require independent line support and multiple agreeing keyframes.
export function calibrate(){
  const votes=[];
  return (lines,w,h)=>{
    const size=Math.max(w,h);
    const ls=lines.slice(0,36).map(([x,y,u,v])=>{
      const len=Math.hypot(x-u,y-v),a=(y-v)/len,b=(u-x)/len;
      return [a,b,(a*(w/2-x)+b*(h/2-y))/size];
    });
    function best(list){
      let win=[];
      for(let i=0;i<list.length;i++)for(let j=0;j<i;j++){
        const [a,b,c]=list[i],[d,e,g]=list[j],det=a*e-b*d;
        if(Math.abs(det)<.12)continue;
        const x=(b*g-c*e)/det,y=(c*d-a*g)/det;
        if(Math.hypot(x,y)>4)continue;
        const group=list.filter(([A,B,C])=>Math.abs(A*x+B*y+C)<.022*Math.max(1,Math.hypot(x,y)));
        if(group.length>=4&&group.length>(win[2]?.length||0))win=[x,y,group];
      }
      return win;
    }
    const [x,y,set]=best(ls);
    if(set){
      const [u,v]=best(ls.filter(l=>!set.includes(l)));
      const q=Math.sqrt(-x*u-y*v);
      if(q>.6&&q<1.45){votes.push(q);if(votes.length>7)votes.shift()}
    }
    const mid=[...votes].sort((a,b)=>a-b)[votes.length>>1];
    const support=votes.filter(x=>Math.abs(x-mid)<.06).length;
    return {f:support>=3?mid*size:undefined,support};
  };
}
