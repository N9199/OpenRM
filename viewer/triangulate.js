import {angles,direction,local} from "./photo-map.js";
import {capture} from "./capture.js";
import {store} from "./notebook.js";

// Horizontal least squares. Each unit normal contributes one perpendicular constraint.
export function intersect(rays){
  if(rays.length<2)throw Error("Selecciona al menos dos fotos.");
  let aa=0,ab=0,bb=0,ac=0,bc=0,best=0;
  for(const [i,{x,z,u,v,error}] of rays.entries()){
    if(![x,z,u,v].every(Number.isFinite)||Math.abs(Math.hypot(u,v)-1)>1e-6)throw Error("Rumbo inválido.");
    const c=v*x-u*z;
    aa+=v*v;ab-=u*v;bb+=u*u;ac+=v*c;bc-=u*c;
    for(const r of rays.slice(0,i)){
      const distance=Math.hypot(x-r.x,z-r.z);
      if(distance<1)throw Error("Hay tomas desde el mismo lugar. Usa posiciones distintas.");
      if(distance>=Math.max(5,(error||0)+(r.error||0)))best=Math.max(best,Math.abs(u*r.v-v*r.u));
    }
  }
  const det=aa*bb-ab*ab;
  if(best<Math.sin(Math.PI/9)||det<1e-8)throw Error("Separación o ángulo insuficiente. Prueba otra vista lateral.");
  const x=(ac*bb-bc*ab)/det,z=(bc*aa-ac*ab)/det;
  let miss=0;
  for(const r of rays){
    const dx=x-r.x,dz=z-r.z,forward=dx*r.u+dz*r.v;
    if(forward<=0||forward>300)throw Error("Cruce detrás de una cámara o a más de 300 m.");
    const offset=Math.abs(dx*r.v-dz*r.u);
    if(offset>Math.max(3,r.error||0)+forward*.1)throw Error("Las vistas discrepan. Revisa los puntos y rumbos.");
    miss=Math.max(miss,offset);
  }
  return {x,z,miss,angle:Math.asin(Math.min(1,best))*180/Math.PI};
}

export function matching(panel,area,scene){
  const details=document.createElement("details");
  details.className="cross-photo";
  details.innerHTML=`<summary>Triangular entre fotos · experimental</summary>
    <p>En cada borrador marca un recuadro pequeño centrado en el mismo detalle fijo. Usa dos o más fotos del sector desde distintos lugares. Selecciona una zona por foto.</p>
    <button type="button">Actualizar lista</button><div></div>
    <button type="button">Estimar posición local</button>
    <p role="status"></p><small>Solo en este dispositivo. Resultado temporal en planta, sin altura ni edición del mapa. La brújula, el GPS y la inclinación introducen errores.</small>`;
  panel.after(details);details.style.cssText="margin:12px 0";
  details.querySelector("summary").style.cssText="cursor:pointer;font-weight:bold;color:#10645a";
  const [refresh,solve]=details.querySelectorAll("button"),list=details.querySelector("div"),status=details.querySelector("p[role]");
  let options=[];
  async function reload(){
    status.textContent="";list.replaceChildren();options=[];
    const drafts=await store(["drafts"],"readonly",s=>s.getAll());
    for(const draft of drafts.sort((a,b)=>b.time-a.time)){
      if(draft.context.area!==area||!draft.photo||["satellite","aerial"].includes(draft.fields.viewpoint))continue;
      for(const subject of draft.subjects){
        if(!subject.box)continue;
        const label=document.createElement("label"),check=document.createElement("input"),heading=document.createElement("input");
        check.type="checkbox";check.style.width="auto";
        label.append(check," "+subject.label+" · "+(draft.fields.source||"Foto")+" · "+new Date(draft.time).toLocaleString());
        heading.type="text";heading.inputMode="decimal";heading.autocomplete="off";
        heading.placeholder="Rumbo real de cámara (°) · opcional";
        heading.setAttribute("aria-label","Rumbo de "+subject.label);
        heading.hidden=true;check.onchange=()=>{heading.hidden=!check.checked;};
        list.append(label,heading);options.push({draft,subject,check,heading});
      }
    }
    if(!options.length)status.textContent="Sin regiones disponibles. Guarda fotos con zonas y abre de nuevo la lista.";
  }
  const update=()=>reload().catch(()=>{status.textContent="No se pudieron leer los borradores.";});
  details.ontoggle=()=>{if(details.open)update();};
  refresh.onclick=update;
  list.oninput=()=>{status.textContent="";};
  solve.onclick=async()=>{
    solve.disabled=true;refresh.disabled=true;list.inert=true;
    try{
      const selected=options.filter(o=>o.check.checked);
      const rays=[],hashes=new Set();
      for(const {draft,subject,heading} of selected){
        const current=await store(["drafts"],"readonly",s=>s.get(draft.id));
        if(current?.time!==draft.time)throw Error("Borrador modificado. Actualiza la lista.");
        const file=await store(["images"],"readonly",s=>s.get(draft.id));
        if(!file)throw Error("Falta la foto local.");
        const {width,height,sha256}=draft.photo;
        if(hashes.has(sha256))throw Error("Elige una sola zona por foto distinta.");
        hashes.add(sha256);
        const meta=capture(await file.arrayBuffer());
        if(!meta.position||!meta.eq)throw Error(subject.label+" · falta GPS o focal equivalente.");
        if(heading.value.trim()){
          const value=Number(heading.value.trim().replace(",","."));
          if(!(value>=0&&value<360))throw Error("Rumbo fuera de rango.");
          meta.ref="T";meta.bearing=value;
        }
        const cone=angles(meta,width,height,subject.box);
        if(!cone)throw Error(subject.label+" · indica el rumbo real de la cámara.");
        const [x,z]=local(area,meta.position),[u,v]=direction(area,cone[1]);
        if(Math.max(Math.abs(x),Math.abs(z))>(scene.radius||750))throw Error("Cámara fuera del sector.");
        rays.push({x,z,u,v,error:meta.accuracy});
      }
      const {x,z,angle,miss}=intersect(rays);
      if(Math.max(Math.abs(x),Math.abs(z))>(scene.radius||750))throw Error("Cruce fuera del sector.");
      const east=Math.round(scene.origin[0]+x),north=Math.round(scene.origin[1]-z);
      status.textContent="Hipótesis UTM 19S · "+east+" E, "+north+" N · "+rays.length+" fotos · ángulo útil "+Math.round(angle)+"°. "+
        (rays.length===2?"Dos vistas no validan la coincidencia.":"Desvío lateral máximo "+miss.toFixed(1)+" m. No mide la precisión del GPS.");
    }catch(error){status.textContent=error.message;}
    finally{solve.disabled=false;refresh.disabled=false;list.inert=false;}
  };
}
