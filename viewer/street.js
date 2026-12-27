import {shown} from "./layers.js";
import {asset,area} from "./snapshots.js";
import {contains} from "./ground.js";

// Mapped point positions with symbolic, unmeasured dimensions. No collisions.
export async function streetObjects(T,scene,terrain,release,buildings){
  const url=asset("street.json");
  url.searchParams.set("v",new URL(import.meta.url).searchParams.get("v")||release);
  const result=await fetch(url);
  if(!result.ok)throw Error("Street "+result.status);
  const data=await result.json();
  if(data.release!==release || (data.id||"costanera")!==area)throw Error("Street snapshot mismatch");
  const batches=new Map();
  function add(type,color,x,y,z,w,h,d){
    const key=type+color;
    if(!batches.has(key))batches.set(key,{type,color,matrices:[]});
    batches.get(key).matrices.push(new T.Matrix4().makeScale(w,h,d).setPosition(x,y,z));
  }
  const bounds=buildings.map(row=>{
    const ring=row[4],xs=ring.map(p=>p[0]),zs=ring.map(p=>p[1]);
    return {ring,x0:Math.min(...xs),x1:Math.max(...xs),z0:Math.min(...zs),z1:Math.max(...zs)};
  });
  let count=0,triangles=0;
  for(const [id,,kind,x,z] of data.observations){
    const y=terrain?.sample([10*x,10*z])||0;
    if(kind==="natural:tree"){
      // Suppress ambiguous tree/building overlaps only in the display.
      if(bounds.some(b=>10*x>=b.x0 && 10*x<=b.x1 && 10*z>=b.z0 && 10*z<=b.z1 &&
          contains(10*x,10*z,b.ring)))continue;
      const size=0.82+(id%17)/50;
      add("pole",0x775442,x,y+1.6,z,0.16,4.6,0.16);
      add("crown",[0x548459,0x719754,0x487e63][id%3],x,y+4.3*size,z,1.85*size,2.4*size,1.85*size);
    }else if(kind==="amenity:bench"){
      add("box",0x865c3c,x,y+0.68,z,1.65,0.14,0.5);
      for(const dx of [-0.57,0.57])add("box",0x47484a,x+dx,y+0.18,z,0.11,0.92,0.38);
    }else if(kind==="highway:street_lamp"){
      add("pole",0x59656d,x,y+2.25,z,0.07,5.5,0.07);
      add("box",0xffeabb,x,y+5,z,0.65,0.22,0.38);
    }else if(kind==="amenity:bicycle_parking"){
      // One illustrative hoop per node. Capacity and bearing are unknown.
      for(const dx of [-0.38,0.38])add("pole",0x59656d,x+dx,y+0.38,z,0.04,1.35,0.04);
      add("box",0x59656d,x,y+1.04,z,0.84,0.08,0.08);
    }else if(kind==="amenity:waste_basket"){
      add("pole",0x225750,x,y+0.45,z,0.24,1.15,0.24);
      add("pole",0x303b3b,x,y+1.03,z,0.21,0.04,0.21);
    }else continue;
    count++;
  }
  // A canopy peak is neither a mapped trunk nor a collision obstacle.
  if(shown("aerial"))for(const [x,z,r] of data.aerial?.canopy??[]){
    const y=terrain?.sample([10*x,10*z])||0;
    add("pole",0x725844,x,y+r*.45,z,.21,r*1.2,.21);
    add("crown",0x598651,x,y+r*1.24,z,r,r*.9,r);
  }
  // A patch can span several crowns. Only its projected extent is inferred.
  if(shown("aerial"))for(const [x,z,r] of data.aerial?.patches??[]){
    const y=terrain?.sample([10*x,10*z])||0;
    const variant=Math.floor(10*Math.abs(x+z))%4;
    add("crown",[0x487858,0x5a8653,0x658e51,0x739552][variant],
        x,y+r*(.77+.02*variant),z,r,r*1.12,r);
  }
  for(const {type,color,matrices} of batches.values()){
    const geo=type==="pole"?new T.CylinderGeometry(1,1,1,6):type==="crown"?new T.IcosahedronGeometry(1,0):new T.BoxGeometry();
    const mesh=new T.InstancedMesh(geo,new T.MeshLambertMaterial({color,flatShading:true}),matrices.length);
    matrices.forEach((m,i)=>mesh.setMatrixAt(i,m));
    triangles+=matrices.length*(geo.index?.count??geo.attributes.position.count)/3;
    scene.add(mesh);
  }
  return {count,triangles};
}
