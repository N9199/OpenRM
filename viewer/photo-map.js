// Local linearizations of EPSG:32719 at each pilot origin, from pyproj.
// lon, lat, dX/dlon, dX/dlat, dZ/dlon, dZ/dlat. Scene Z points south.
const grids={
  centro:[-70.63814653968,-33.43596994732,92968.745,-1747.354,-1465.010,-110885.818],
  costanera:[-70.60609526957,-33.41859605075,92986.706,-1712.346,-1435.949,-110884.837]
};
export function local(area,[lon,lat]){
  const [a,b,c,d,e,f]=grids[area];
  return [(lon-a)*c+(lat-b)*d,(lon-a)*e+(lat-b)*f];
}
const rad=Math.PI/180;
// Use diagonal equivalence and the oriented aspect ratio. Assumes a rectilinear lens.
export function angles({eq,bearing,ref},width,height,box){
  if(ref!=="T")return null;
  if(!eq)return box?null:[bearing,bearing,bearing];
  const half=Math.hypot(36,24)*width/Math.hypot(width,height)/(2*eq);
  const left=box?.[0]??0,right=box?.[2]??1;
  return [left,(left+right)/2,right].map(x=>bearing+Math.atan((2*x-1)*half)/rad);
}
function rayHit(points,dx,dz){
  let best=Infinity;
  for(let j=0;j<points.length;j++){
    const [x,z]=points[j],[u,v]=points[(j+1)%points.length];
    const a=u-x,b=v-z,det=dx*b-dz*a;
    if(Math.abs(det)<1e-9)continue;
    const t=(x*b-z*a)/det,k=(x*dz-z*dx)/det;
    if(t>0&&k>=0&&k<=1)best=Math.min(t,best);
  }
  return best;
}
export function vicinity(area,scene,position){
  if(!scene||!position)return;
  const [x,z]=local(area,position),limit=scene.radius||750;
  if(Math.max(Math.abs(x),Math.abs(z))>limit)return;
  const objects=[];
  function add(ring,id,name,building){
    let xmin=Infinity,xmax=-Infinity,zmin=Infinity,zmax=-Infinity;
    const points=ring.map(([a,b])=>{
      const u=a/10-x,v=b/10-z;
      xmin=Math.min(xmin,u);xmax=Math.max(xmax,u);zmin=Math.min(zmin,v);zmax=Math.max(zmax,v);
      return [u,v];
    });
    if(xmin<=100&&xmax>=-100&&zmin<=100&&zmax>=-100)objects.push({points,id,name,building});
  }
  for(const [id,name,,,ring] of scene.buildings)add(ring,id,name,true);
  for(const [kind,line,id] of scene.ground)if(["road","major","walk","bridge"].includes(kind))add(line,id,kind,false);
  return objects;
}
export function photoMap(host,area,scene,meta,photo){
  host.replaceChildren();
  function put(tag,text){
    const el=document.createElement(tag);el.textContent=text;host.append(el);return el;
  }
  const objects=vicinity(area,scene,meta.position);
  const lens=[meta.mm&&meta.mm.toFixed(1)+" mm",meta.eq&&meta.eq+" mm equiv."].filter(Boolean).join(" · ");
  if(!meta.position&&!lens&&meta.bearing==null)return;
  put("strong","Solo en este dispositivo");
  put("p",[!meta.position?"Sin GPS utilizable":objects?"GPS dentro del sector":"GPS fuera del sector",
    meta.accuracy&&"error GPS indicado "+Math.round(meta.accuracy)+" m",lens,
    meta.ref==="M"?Math.round(meta.bearing)+"° magnético sin corregir":meta.ref==="T"?Math.round(meta.bearing)+"° norte real":"Sin rumbo"].filter(Boolean).join(" · "));
  if(!objects)return;
  const label=put("label","Rumbo real manual en grados · opcional");
  const input=document.createElement("input");
  input.type="text";input.inputMode="decimal";input.autocomplete="off";input.placeholder="0–359,9";label.append(input);
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","-100 -100 200 200");svg.style.cssText="width:100%;background:#f1efe4";
  host.append(svg);
  const summary=put("p","");
  put("small","Vista de planta · 200 m de ancho. Cámara al centro. La zona marcada acota el rumbo. No mide profundidad ni comprueba visibilidad. No se exporta.");
  function shape(tag,attrs){
    const el=document.createElementNS(svg.namespaceURI,tag);
    for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
    svg.append(el);return el;
  }
  const vector=(angle,r)=>direction(area,angle).map(k=>k*r);
  function update(box){
    const override=input.value.trim().replace(",",".");
    const camera=override?{...meta,bearing:+override,ref:+override>=0&&+override<360?"T":null}:meta;
    const cone=angles(camera,photo.width,photo.height,box);
    svg.replaceChildren();
    const hits=[];
    for(const {points,id,name,building} of objects){
      const distance=building&&cone?rayHit(points,...vector(cone[1],1)):Infinity;
      if(distance<=100)hits.push({id,name,distance});
      shape(building?"polygon":"polyline",{points:points.join(" "),fill:building?(distance<=100?"#df9a50":"#c4bbae"):"none",stroke:building?"#8d8273":"#a7b4b5","stroke-width":building ? 0.4 : 1.7});
    }
    shape("text",{x:-96,y:-87,"font-size":9}).textContent="N ↑";
    if(meta.accuracy)shape("circle",{r:meta.accuracy,fill:"none",stroke:"#086558","stroke-dasharray":"2 2"});
    if(cone){
      shape("polygon",{points:[[0,0],vector(cone[0],95),vector(cone[2],95)].join(" "),fill:"#158571","fill-opacity":.24});
      shape("polyline",{points:"0,0 "+vector(cone[1],100),stroke:"#075d52","stroke-width":1.3});
    }
    shape("circle",{r:3,fill:"#075d52",stroke:"white"});
    const choices=hits.sort((a,b)=>a.distance-b.distance).slice(0,3).map(h=>
      (h.name||"Vía OSM "+h.id)+" (~"+Math.round(h.distance)+" m)");
    summary.textContent=!cone?(box&&!meta.eq?"Falta focal equivalente para ubicar esta zona.":"Indica el rumbo real para orientar la vista."):
      "Eje estimado "+((cone[1]+360)%360).toFixed(1)+"° · "+(choices.length?"Huellas posibles en ese eje · "+choices.join(", "):"Sin huellas a 100 m en ese eje.");
  }
  let current=null;
  input.oninput=()=>update(current);
  return box=>{current=box;update(box);};
}

// Convert true bearings to the same grid used by the private preview.
export function direction(area,degrees){
  const g=grids[area],a=degrees*rad+Math.atan2(g[3],-g[5]);
  return [Math.sin(a),-Math.cos(a)];
}
