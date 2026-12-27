// Point symbols only. No physical entrances, shelters or collision solids inferred.
export async function transitMarkers(T, scene, terrain, release, kinds) {
  if(!kinds.some(k=>k==="bus"||k==="metro"))return [];
  const url=new URL("../data/costanera/transit.json",import.meta.url);
  url.searchParams.set("v",new URL(import.meta.url).searchParams.get("v")||release);
  const result=await fetch(url);
  if(!result.ok)throw Error("Transit "+result.status);
  const data=await result.json();
  if(data.release!==release)throw Error("Transit snapshot mismatch");
  const materials=new Map(), markers=[];
  for(const point of data.points){
    const {kind,x,z}=point;
    if(!kinds.includes(kind))continue;
    if(!materials.has(kind)){
      const canvas=document.createElement("canvas");
      canvas.width=canvas.height=128;
      const c=canvas.getContext("2d");
      c.fillStyle=kind==="metro"?"#ad1943":"#07549b";
      c.strokeStyle="white"; c.lineWidth=6;
      c.beginPath(); c.arc(64,64,58,0,2*Math.PI); c.fill(); c.stroke();
      c.fillStyle="white"; c.textAlign="center"; c.textBaseline="middle";
      c.font=kind==="metro"?"bold 80px sans-serif":"bold 44px sans-serif";
      c.fillText(kind==="metro"?"M":"BUS",64,66);
      const map=new T.CanvasTexture(canvas);
      map.colorSpace=T.SRGBColorSpace;
      materials.set(kind,new T.SpriteMaterial({map,alphaTest:0.4,transparent:true,depthWrite:false,fog:false}));
    }
    const icon=new T.Sprite(materials.get(kind));
    icon.renderOrder=kind==="metro"?3:2;
    icon.position.set(x,(terrain?.sample([10*x,10*z])||0)+2.6,z);
    icon.userData.point=point;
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
