// Local metres. +x east, +z south.
export function segment(x,z,[ax,az],[bx,bz]) {
  const dx=bx-ax, dz=bz-az;
  const t=Math.max(0, Math.min(1, ((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz || 1)));
  return Math.hypot(x-ax-t*dx,z-az-t*dz);
}

export function contains(x,z,ring,radius=0) {
  let inside=false, a=ring.at(-1);
  for (const b of ring) {
    if (radius && segment(x,z,a,b)<radius) return true;
    if ((a[1]>z)!==(b[1]>z) && x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])
      inside=!inside;
    a=b;
  }
  return inside;
}

const cell = x => Math.floor(x/15);
const key = (i,j) => i*4096+j;
// The collision product has no reference to draw buffers or visible layers.
export function groundIndex({nav, heights, plaza}, rows) {
  const radius=nav?.radius??750, side=2*radius/5+1;
  if(nav?.version!==1 || !Number.isInteger(side) || heights.length!==side*side) throw Error("Invalid walking data");
  const buildings=new Map(), walls=new Set(nav.wallSolids||[]);
  function register(ring) {
    const xs=ring.map(v=>v[0]), zs=ring.map(v=>v[1]);
    for(let i=cell(Math.min(...xs)-1);i<=cell(Math.max(...xs)+1);i++)
      for(let j=cell(Math.min(...zs)-1);j<=cell(Math.max(...zs)+1);j++){
        const k=key(i,j);
        if(!buildings.has(k))buildings.set(k,[]);
        buildings.get(k).push(ring);
      }
  }
  for(const row of rows){
    const pieces=nav.groundSolids?.[row[0]]?.rings;
    if(pieces)pieces.forEach(register);
    else register(row[4].map(([x,z])=>[x/10,z/10]));
  }
  for(const ring of nav.wallSolids||[])register(ring);
  for(const ring of nav.courtWalls||[]){walls.add(ring);register(ring);}
  function axis(d){
    const dx=d.b[0]-d.a[0], dz=d.b[1]-d.a[1], len=Math.hypot(dx,dz);
    return {...d,len,ux:dx/len,uz:dz/len};
  }
  const decks=nav.decks.map(axis);
  const flight=nav.flight && axis(nav.flight);
  const along=(x,z,d)=>(x-d.a[0])*d.ux+(z-d.a[1])*d.uz;
  const across=(x,z,d)=>Math.abs((x-d.a[0])*d.uz-(z-d.a[1])*d.ux);
  const near=(lines,x,z,r)=>lines.some(line=>line.some((b,i)=>i && segment(x,z,line[i-1],b)<r));
  // Index vertical paths separately. An underpass and the sidewalk above
  // share x,z, so proximity alone must never transfer the walker.
  const routes=new Map(),gates=[];
  for(const r of nav.routes||[]){
    if(r.mode==="private")continue;
    for(let j=1;j<r.path.length;j++){
      const leg=axis({...r,a:r.path[j-1],b:r.path[j],lo:r.y[j-1],hi:r.y[j]});
      if(!leg.len)continue;
      if(j===1 && r.ends.includes(0))gates.push(leg);
      const pad=r.width/2+1;
      for(let i=cell(Math.min(leg.a[0],leg.b[0])-pad);i<=cell(Math.max(leg.a[0],leg.b[0])+pad);i++)
        for(let k=cell(Math.min(leg.a[1],leg.b[1])-pad);k<=cell(Math.max(leg.a[1],leg.b[1])+pad);k++){
          const id=key(i,k);
          if(!routes.has(id))routes.set(id,[]);
          routes.get(id).push(leg);
        }
    }
  }
  function support(x,z,group,margin){
    let best=Infinity,hit;
    for(const leg of routes.get(key(cell(x),cell(z)))||[]){
      const t=along(x,z,leg);
      if(!group && leg.mode==="portal" && t>(margin?0:.35) && t<leg.len && across(x,z,leg)<leg.width/2)
        return null;
      if(leg.group!==group)continue;
      const d=segment(x,z,leg.a,leg.b);
      if(d>=best || d>leg.width/2-margin)continue;
      if(leg.mode==="hill" && (t<0 || t>leg.len))continue;
      best=d;
      const f=Math.max(0,Math.min(1,t/leg.len));
      const y=leg.lo+(leg.hi-leg.lo)*f;
      hit={x,y,z,kind:leg.mode,upper:group||false};
    }
    return hit;
  }
  const accesses=(nav.metro||[]).map(m=>{
    let length=0;
    const legs=m.path.slice(1).map((b,i)=>{
      const leg=axis({a:m.path[i],b,offset:length});
      length+=leg.len;
      return leg;
    });
    return {...m,legs,length};
  });
  function metro(x,z,margin){
    for(const m of accesses){
      const first=m.legs[0],last=m.legs.at(-1);
      if(along(x,z,first)<0)continue;
      let best=Infinity,t;
      for(const leg of m.legs){
        const d=segment(x,z,leg.a,leg.b);
        if(d<best){
          best=d;
          t=leg.offset+Math.max(0,Math.min(leg.len,along(x,z,leg)));
        }
      }
      const end=along(x,z,last)-last.len;
      if(best>m.width/2+margin || end>margin)continue;
      if(best>m.width/2-margin || end>-margin)return null;
      return {x,z,y:m.y-m.depth*t/m.length,kind:"metro",upper:false,ref:m.ref};
    }
  }
  function grade(x,z){
    const u=(x+radius)/5,v=(z+radius)/5,i=Math.min(side-2,Math.floor(u)),j=Math.min(side-2,Math.floor(v));
    const row=k=>heights[k*side+i]*(1-u+i)+heights[k*side+i+1]*(u-i);
    return row(j)*(1-v+j)+row(j+1)*(v-j);
  }
  function floor(x,z,upper=false,margin=0.35) {
    if(!Number.isFinite(x+z)||Math.max(Math.abs(x),Math.abs(z))>radius)return null;
    if(typeof upper==="string"){
      const hit=support(x,z,upper,margin);
      if(hit)return hit;
      if(!margin && gates.some(g=>g.group===upper && along(x,z,g)<0 && along(x,z,g)>-0.4 &&
          across(x,z,g)<g.width/2))return {y:grade(x,z)};
      return null;
    }
    if(upper && flight && across(x,z,flight)<=flight.width/2){
      const t=along(x,z,flight);
      // A small overlap at the angled joint keeps the support continuous.
      if(t>=-0.4 && t<=flight.len+0.08){
        const [a,b]=flight.y;
        const y=a+(b-a)*Math.max(0,Math.min(1,t/flight.len));
        return {x,y,z,kind:"flight",upper:true};
      }
    }
    let transition;
    for(const d of decks) {
      if(!!d.upper!==upper || across(x,z,d)>d.width/2)continue;
      const t=along(x,z,d);
      if(t<0 || t>d.len){
        const gap=Math.max(-t,t-d.len);
        if(!upper && gap<2)transition={weight:1-gap/2,y:t<0?d.y[0]:d.y[2]};
        continue;
      }
      const [a,b,c]=d.y;
      const y=t<d.mid?a+(b-a)*t/d.mid:b+(c-b)*(t-d.mid)/(d.len-d.mid);
      return {x,y,z,kind:upper?"viaduct":"bridge",upper};
    }
    if(upper || contains(x,z,nav.bank))return null;
    if(nav.basins?.some(r=>contains(x,z,r)))return null;
    const overWater=nav.channels?.some(r=>contains(x,z,r));
    if(overWater && !nav.spans.some(r=>contains(x,z,r)))return null;
    if(near(nav.canals,x,z,3.5) && !near(nav.crossings,x,z,5.5) && !near(nav.footbridges||[],x,z,1.15))return null;
    const trial=plaza?.floor(x,z);
    if(trial)return trial;
    const entry=metro(x,z,margin);
    if(entry!==undefined)return entry;
    const path=support(x,z,"",0);
    if(path!==undefined)return path;
    const base=grade(x,z);
    const court=nav.court;
    if(court && contains(x,z,court.outer)){
      const d=contains(x,z,court.ring)?0:Math.min(...court.ring.slice(1).map((b,j)=>segment(x,z,court.ring[j],b)));
      return {x,z,y:court.bottom+Math.min(1,d/court.run)*(base-court.bottom),kind:d?"courtSteps":"court",upper:false};
    }
    const y=transition?base+(transition.y-base)*transition.weight:base;
    return {x,y,z,kind:overWater?"bridge":"land",upper:false};
  }
  function reason(x,z,upper=false){
    if(Math.max(Math.abs(x),Math.abs(z))>radius-0.34)return "Límite del piloto";
    for(const d of decks){
      if(!!d.upper!==upper)continue;
      const t=along(x,z,d),side=across(x,z,d);
      if(Math.hypot(Math.max(-t,t-d.len,0),side-d.width/2)<0.38)return "Pretil";
      if(upper && (t<0.34 || (t>d.len-0.34 && d.id!==flight?.deck)))
        return "Extremo sin conexión verificada";
    }
    const obstruction=!upper && plaza?.obstacle(x,z);
    if(obstruction)return obstruction;
    const tile=buildings.get(key(cell(x),cell(z)));
    if(!upper && tile?.some(ring=>walls.has(ring)&&contains(x,z,ring,0.38)))return "Muro";
    if(tile?.some(ring=>!walls.has(ring)&&contains(x,z,ring,0.38)))
      return near(nav.stairs,x,z,2)?"Escalera · acceso sin verificar":"Edificio · sin paso modelado";
    return null;
  }
  function place(x,z,upper=false) {
    if(reason(x,z,upper))return null;
    const hit=floor(x,z,upper);
    if(!hit)return null;
    for(const [dx,dz] of [[0.34,0],[-0.34,0],[0,0.34],[0,-0.34]]) {
      const side=floor(x+dx,z+dz,upper,0);
      if(!side || Math.abs(side.y-hit.y)>0.65) return null;
    }
    return hit;
  }
  function warning(at,dx,dz) {
    const {x,z,upper}=at;
    const margin=radius-Math.max(Math.abs(x),Math.abs(z));
    if(margin<18)return "Límite del piloto · "+Math.round(margin)+" m · Gira";
    const len=Math.hypot(dx,dz);
    if(len)for(const r of [0.05,0.18,0.38,0.65]){
      const msg=reason(x+r*dx/len,z+r*dz/len,upper);
      if(msg)return msg;
    }
    if(at.kind==="metro")return "Metro · acceso "+at.ref+" · profundidad estimada · fin del modelo";
    if(at.kind==="hill")return "Escalera · desnivel estimado";
    if(typeof upper==="string")return upper.startsWith("under")?"Paso inferior · ensayo":"Paso elevado · ensayo";
    if(at.kind==="flight")return "Escalera · pendiente estimada";
    if(flight && segment(x,z,flight.a,flight.b)<2.2)return "";
    if(near(nav.stairs,x,z,2.2))return "Escalera · acceso sin verificar";
    return "";
  }
  function move(start,dx,dz) {
    let at=start;
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/0.12));
    for(let n=0;n<steps;n++) {
      const x=at.x+dx/steps, z=at.z+dz/steps;
      let upper=at.upper;
      // Change level only by crossing the foot, never from the street below.
      if(flight && across(x,z,flight)<flight.width/2-0.34){
        const t=along(x,z,flight), prev=along(at.x,at.z,flight);
        if(prev<0 && t>=0)upper=true;
        if(prev>=0 && t<0)upper=false;
      }
      for(const gate of gates){
        if(upper && upper!==gate.group)continue;
        if(across(x,z,gate)>gate.width/2-0.36)continue;
        const t=along(x,z,gate),prev=along(at.x,at.z,gate);
        if(!upper && prev<=0 && t>0)upper=gate.group;
        else if(upper && prev>=0 && t<0)upper=false;
      }
      const next=place(x,z,upper);
      if(!next || Math.abs(next.y-at.y)>0.56) break;
      at=next;
    }
    return at;
  }
  // Preserve the component along an obstacle. Only try directions within
  // 60 degrees of the request, so a head-on collision stays stopped.
  function glide(start,dx,dz) {
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/0.12));
    dx/=steps; dz/=steps;
    let at=start;
    for(let n=0;n<steps;n++) {
      let next=move(at,dx,dz);
      if(next===at) {
        for(const degrees of [10,20,30,45,60]) {
          const angle=degrees*Math.PI/180, c=Math.cos(angle), s=Math.sin(angle);
          for(const side of [-1,1]) {
            next=move(at,c*(dx*c-side*dz*s),c*(dz*c+side*dx*s));
            if(next!==at) break;
          }
          if(next!==at) break;
        }
      }
      if(next===at) break;
      at=next;
    }
    return at;
  }
  return {floor, place, move, glide, warning};
}

export function crossing(scene,id,offset=0) {
  const [,points]=scene.ground.find(r=>r[0]==="bridge" && r[2]===id);
  const [a,b]=points.map(([x,z])=>[x/10,z/10]).sort((a,b)=>b[1]-a[1]);
  const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz);
  return {x:a[0]+offset*dx/length,z:a[1]+offset*dz/length,
          yaw:Math.atan2(dx,-dz),length};
}
