import {asset,area} from "./snapshots.js";
// Point symbols only. No physical entrances, shelters or collision solids inferred.
export async function transitMarkers(T, scene, terrain, release, kinds) {
  if(!kinds.some(k=>k==="bus"||k==="metro"))return [];
  const url=asset("transit.json");
  url.searchParams.set("v",new URL(import.meta.url).searchParams.get("v")||release);
  const result=await fetch(url);
  if(!result.ok)throw Error("Transit "+result.status);
  const data=await result.json();
  if(data.release!==release || (data.id||"costanera")!==area)throw Error("Transit snapshot mismatch");
  const materials=new Map(), markers=[];
  for(const point of data.points){
    const {kind,x,z}=point;
    if(!kinds.includes(kind))continue;
    const lift=point.tags.elevator==="yes" || point.tags.highway==="elevator";
    const ref=lift?"↕":point.tags.ref||"", key=kind+":"+ref;
    if(!materials.has(key)){
      const canvas=document.createElement("canvas");
      canvas.width=canvas.height=128;
      const c=canvas.getContext("2d");
      const red="#d50929", ink="#151b21";
      function panel(color,x,y,w,h,r){
        c.fillStyle=color;
        c.beginPath(); c.roundRect(x,y,w,h,r); c.fill();
      }
      c.textAlign="center"; c.textBaseline="middle";
      if(kind==="metro"){
        c.beginPath(); c.ellipse(64,51,59,42,0,0,Math.PI*2);
        c.fillStyle="white"; c.fill();
        c.lineWidth=6; c.strokeStyle=ink; c.stroke();
        c.fillStyle=red;
        for(const x of [32,64,96]){
          c.beginPath(); c.moveTo(x,21); c.lineTo(x+17,51);
          c.lineTo(x,81); c.lineTo(x-17,51); c.fill();
        }
        if(ref){
          panel(red,39,83,50,44,8);
          c.fillStyle="white"; c.font="bold 39px sans-serif";
          c.fillText(ref,64,107,46);
        }
      }else{
        panel("white",6,1,116,126,13);
        panel(ink,10,5,108,118,10);
        panel("white",29,13,70,60,10);
        panel(ink,36,23,56,28,4);
        for(const x of [37,79]){
          panel("white",x,67,12,13,3);
          panel(ink,x,57,12,10,5);
        }
        panel(red,10,84,108,39,[0,0,10,10]);
        c.fillStyle="white"; c.font="bold 31px sans-serif";
        c.fillText(ref,64,105,102);
      }
      const map=new T.CanvasTexture(canvas);
      map.colorSpace=T.SRGBColorSpace;
      materials.set(key,new T.SpriteMaterial({map,alphaTest:0.4,transparent:true,depthWrite:false,fog:false}));
    }
    const icon=new T.Sprite(materials.get(key));
    icon.renderOrder=kind==="metro"?3:2;
    icon.position.set(x,(terrain?.sample([10*x,10*z])||0)+2.6,z);
    icon.userData.point=point;
    if(lift && point.id===4259498951){
      // Keep the node at its source position. Mount the sign above the lift
      // enclosure in plan, and on the southeast face for pedestrians.
      icon.position.y+=5.6;
      icon.userData.sign=icon.position.clone();
      icon.userData.sign.x+=1.35;
      icon.userData.sign.z+=1.65;
      icon.userData.sign.y-=5.8;
    }
    icon.userData.anchor=icon.position.clone();
    const entry=terrain?.nav.metro?.find(m=>m.node===point.id);
    if(entry){
      // Set the walking sign just inside the end wall. The overhead symbol
      // uses the original node even when the entrance is inside a footprint.
      const [ax,az]=entry.path.at(-1),[bx,bz]=entry.path.at(-2);
      const offset=0.27/Math.hypot(bx-ax,bz-az);
      icon.userData.sign=new T.Vector3(ax+(bx-ax)*offset,entry.y+0.55-Math.min(1.45,entry.depth*0.48),az+(bz-az)*offset);
      if(entry.path.length>2){
        // The turn at Los Leones hides the end wall on approach. Mount
        // the wayfinding symbol just inside the first side wall instead.
        const [[x,z],[u,v]]=entry.path;
        const len=Math.hypot(u-x,v-z),dx=(u-x)/len,dz=(v-z)/len;
        icon.userData.sign.set(u-2*dx-dz,entry.y-0.65,v-2*dz+dx);
      }
    }
    scene.add(icon);
    markers.push(icon);
  }
  return markers;
}
