// Local metres. +x east, +z south. Triangle offsets refer to the visible stream.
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
const blocked = new Set(["water","bed","wall","canal","rail","girder","stripe"]);
export function groundIndex({surface:s,ranges}, rows) {
  const cells=new Map(), buildings=new Map(), kinds=[];
  function add(map,id,x0,x1,z0,z1) {
    for(let i=cell(x0);i<=cell(x1);i++) for(let j=cell(z0);j<=cell(z1);j++) {
      const k=key(i,j);
      if (!map.has(k)) map.set(k,[]);
      map.get(k).push(id);
    }
  }
  let p=0;
  for(const [kind,count] of ranges) {
    for(let n=0;n<count;n++,p+=12) {
      kinds.push(kind);
      const a=s[p],b=s[p+3],c=s[p+6],d=s[p+2],e=s[p+5],f=s[p+8];
      add(cells,p,Math.min(a,b,c),Math.max(a,b,c),Math.min(d,e,f),Math.max(d,e,f));
    }
  }
  if(p!==s.length) throw Error("Invalid terrain range");
  for(const row of rows) {
    const ring=row[4].map(([x,z])=>[x/10,z/10]);
    const xs=ring.map(v=>v[0]), zs=ring.map(v=>v[1]);
    add(buildings,ring,Math.min(...xs)-1,Math.max(...xs)+1,Math.min(...zs)-1,Math.max(...zs)+1);
  }
  function floor(x,z) {
    const k=key(cell(x),cell(z));
    let best=null, canal=false;
    for(const i of cells.get(k) || []) {
      const kind=kinds[i/12];
      if(blocked.has(kind) && kind!=="canal") continue;
      const ax=s[i],az=s[i+2],bx=s[i+3]-ax,bz=s[i+5]-az,cx=s[i+6]-ax,cz=s[i+8]-az;
      const det=bx*cz-bz*cx;
      if(Math.abs(det)<1e-8) continue;
      const u=((x-ax)*cz-(z-az)*cx)/det,v=(bx*(z-az)-bz*(x-ax))/det;
      if(u < -1e-6 || v < -1e-6 || u+v>1.000001) continue;
      if(kind==="canal"){canal=true;continue;}
      const y=s[i+1]*(1-u-v)+s[i+4]*u+s[i+7]*v;
      if(!best || y>best.y) best={x,y,z,kind};
    }
    return canal && best?.kind!=="bridge" ? null : best;
  }
  function place(x,z) {
    const tile=buildings.get(key(cell(x),cell(z)));
    if(tile?.some(ring=>contains(x,z,ring,0.38))) return null;
    const hit=floor(x,z);
    if(!hit) return null;
    // Leave a foot's width to the edge of the deck, channel or pilot.
    for(const [dx,dz] of [[0.34,0],[-0.34,0],[0,0.34],[0,-0.34]]) {
      const side=floor(x+dx,z+dz);
      if(!side || Math.abs(side.y-hit.y)>0.65) return null;
    }
    return hit;
  }
  function move(start,dx,dz) {
    let at=start;
    const steps=Math.max(1,Math.ceil(Math.hypot(dx,dz)/0.12));
    for(let n=0;n<steps;n++) {
      const next=place(at.x+dx/steps,at.z+dz/steps);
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
  return {floor, place, move, glide, kinds};
}

export function crossing(scene,id,offset=0) {
  const [,points]=scene.ground.find(r=>r[0]==="bridge" && r[2]===id);
  const [a,b]=points.map(([x,z])=>[x/10,z/10]).sort((a,b)=>b[1]-a[1]);
  const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz);
  return {x:a[0]+offset*dx/length,z:a[1]+offset*dz/length,
          yaw:Math.atan2(dx,-dz),length};
}
