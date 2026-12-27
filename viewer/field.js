import {matching} from "./triangulate.js";
import {openPhoto,isHeif} from "./heif.js";
import {photoMap} from "./photo-map.js";
import {capture} from "./capture.js";
import {notebook,reviewer} from "./notebook.js";
// Each exported submission is immutable. Its photo stays on the device.
const properties={
  description:"Descripción", classification:"Clase", sign_text:"Texto del letrero",
  map_label:"Rótulo del mapa", visible_count:"Cantidad visible",visible_steps:"Peldaños visibles",
  handrail_visible:"Pasamanos visible",width_mm:"Ancho (mm)",height_mm:"Altura (mm)",
  width_range_mm:"Rango de ancho (mm)",bearing_deg:"Rumbo desde el norte (°)",
  connects_to:"Conecta con",crosses:"Cruza",above:"Sobre",adjacent_to:"Junto a",occlusion:"Oclusión"
};
const relations=["connects_to","crosses","above","adjacent_to"];
const options=items=>Object.entries(items).map(([k,v])=>`<option value="${k}">${v}</option>`).join("");

export function fieldNote(dialog,area,release,target,candidates=[],scene){
  const panel=document.createElement("details");
  panel.className="field-note";
  panel.innerHTML=`
    <style>
      .field-note summary{cursor:pointer;padding:14px 0;color:#10645a;font-weight:bold}
      .field-note label{display:block;margin:7px 0}
      .field-note select{max-width:100%;font:inherit;padding:7px}
      .field-note fieldset{border:1px solid #b8d1c8;border-radius:10px;min-width:0;margin:10px 0;padding:10px}
      .field-note canvas{width:100%;cursor:crosshair;touch-action:manipulation}
      .field-note button{margin:3px 0}
      #evidence .field-note input[type=checkbox]{width:auto}
      #evidence .field-note button:disabled{opacity:.5}
    </style>
    <summary>Registrar evidencia de terreno</summary>
    <form>
      <label>Fuente y referencia<input name="source" maxlength="300" required></label>
      <label>Observador · alias opcional<input name="agent" maxlength="120"></label>
      <label>Fecha de captura u observación · opcional<input type="date" name="observed"></label>
      <label>Reutilización <select name="rights">${options({unknown:"Sin verificar",private:"Solo privado",own:"Material propio"})}</select></label>
      <label><input name="anchor" type="checkbox" checked> Incluir selección del mapa como contexto</label>
      <label>Foto local · opcional<input type="file" accept="image/*,image/heic,image/heif,.heic,.heif"></label>
      <div hidden class="photo">
        <button type="button" hidden class="day"></button>
        <p>El borrador guarda la foto original con sus metadatos en este navegador. No se envía. La fecha sugerida solo se exporta si la eliges. El JSON no incluye GPS del archivo.</p>
        <label>Vista <select name="viewpoint">${options({unknown:"Sin determinar",street:"Calle",window:"Ventana",rooftop:"Azotea",satellite:"Satélite",aerial:"Aérea"})}</select></label>
        <p>Marca dos esquinas por objeto o usa la imagen completa. El JSON solo incluye la huella, dimensiones y zonas. Guarda la foto aparte.</p>
        <canvas></canvas>
        <div class="camera"></div>
        <button type="button" class="undo">Borrar selección</button>
      </div>
      <button type="button" class="reset" hidden>Quitar foto</button>
      <p role="status"></p>
      <label>Nombre local del objeto<input name="label" maxlength="120" placeholder="Ej. escalera izquierda"></label>
      <button type="button" class="new">Añadir objeto</button>
      <p>Agrega propiedades a cada objeto. Para vincular dos objetos, crea ambos y selecciona una relación.</p>
      <div class="subjects"></div>
      <p class="count"></p>
      <button type="submit">Descargar JSON</button>
      <p class="result" aria-live="polite"></p>
    </form>`;
  dialog.append(panel);
  if(scene)matching(panel,area,scene);
  reviewer(dialog,area,release,target,candidates);
  const $=q=>panel.querySelector(q),form=$("form"),f=form.elements;
  const original={area,release,target};
  let context=original,imageBlob=null;
  const file=$("[type=file]"),canvas=$("canvas"),ctx=canvas.getContext("2d");
  const status=$("[role=status]"),add=$(".new"),save=$("[type=submit]");
  let photo=null,preview=null,first=null,box=null,ticket=0,busy=false;
  let updateCamera;
  let serial=0,previous="",submission;
  const subjects=new Map(),rows=new Map();
  function refresh(){
    const locked=subjects.size>0;
    file.disabled=locked || busy;
    $(".reset").hidden=locked || (!busy && !file.value);
    add.disabled=!!first || busy || (!!file.value&&!photo);
    save.disabled=!!first || busy || !rows.size;
    $(".count").textContent=subjects.size+" objetos · "+rows.size+" observaciones";
    $(".result").textContent="";
    for(const row of rows.values()){
      if(!relations.includes(row.prop.value))continue;
      const select=row.input,last=select.value;
      select.replaceChildren(new Option("Selecciona otro objeto",""));
      for(const s of subjects.values())if(s!==row.subject)select.add(new Option(s.label,s.id));
      select.value=subjects.has(last)?last:"";
    }
  }
  function draw(){
    if(!preview)return;
    updateCamera?.(box);
    ctx.putImageData(preview,0,0);
    const w=canvas.width,h=canvas.height;
    function mark(coords,color,name){
      if(!coords)return;
      const [a,b,c,d]=coords;
      ctx.strokeStyle=ctx.fillStyle=color;ctx.lineWidth=3;ctx.font="bold 20px sans-serif";
      ctx.strokeRect(a*w,b*h,(c-a)*w,(d-b)*h);
      ctx.fillText(name,a*w+3,b*h+21);
    }
    for(const s of subjects.values())mark(s.box,"#3fffd5",s.id);
    mark(box,"#ff6535","+");
    if(first){ctx.fillStyle="#ff6535";ctx.fillRect(first[0]*w-5,first[1]*h-5,10,10);}
  }
  $(".undo").onclick=()=>{box=first=null;status.textContent="";draw();refresh();};
  $(".reset").onclick=()=>{
    updateCamera=null;$(".camera").replaceChildren();
    ticket++;imageBlob=null;busy=false;file.value="";photo=preview=first=box=null;
    $(".photo").hidden=true;status.textContent="";refresh();
  };
  file.onchange=async()=>{
    await decode(file.files[0]);changed();
  };
  async function decode(image){
    updateCamera=null;$(".camera").replaceChildren();imageBlob=null;
    const token=++ticket;
    photo=preview=first=box=null;$(".photo").hidden=true;
    if(!image){busy=false;refresh();return;}
    busy=true;refresh();status.textContent="Leyendo foto local…";
    try{
      const bytes=await image.arrayBuffer();
      const digest=await crypto.subtle.digest("SHA-256",bytes);
      const bitmap=await openPhoto(image,bytes);
      if(token!==ticket){bitmap.close();return;}
      const {width,height}=bitmap,scale=Math.min(1,1000/Math.max(width,height));
      canvas.width=Math.max(1,Math.round(width*scale));canvas.height=Math.max(1,Math.round(height*scale));
      try{ctx.drawImage(bitmap.image??bitmap,0,0,canvas.width,canvas.height);}finally{bitmap.close();}
      preview=ctx.getImageData(0,0,canvas.width,canvas.height);
      const meta=capture(bytes),day=meta.day,use=$(".day");
      use.hidden=!day;
      use.textContent=day?"Usar fecha EXIF · "+day:"";
      use.onclick=day?()=>{form.elements.observed.value=day;changed();}:null;
      imageBlob=image;
      photo={type:"photo",sha256:Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join(""),width,height};
      updateCamera=photoMap($(".camera"),area,scene,meta,photo);
      updateCamera?.(null);
      status.textContent=width+" × "+height+(isHeif(bytes)?" · HEIC/HEIF":"")+" · foto local"+(meta.position?"":" · Sin GPS en la copia recibida");
      $(".photo").hidden=false;busy=false;refresh();
    }catch{
      if(token===ticket){busy=false;refresh();status.textContent="No se pudo leer la imagen. Para HEIC usa Safari 17 o posterior y el original en Archivos. También puedes elegir JPEG.";}
    }
  };
  canvas.onclick=e=>{
    const r=canvas.getBoundingClientRect(),unit=n=>Math.max(0,Math.min(1,n));
    const x=unit((e.clientX-r.left)/r.width),y=unit((e.clientY-r.top)/r.height);
    if(!first){first=[x,y];box=null;status.textContent="Toca la esquina opuesta.";}
    else{
      const [u,v]=first;
      if(u===x || v===y)return;
      box=[Math.min(u,x),Math.min(v,y),Math.max(u,x),Math.max(v,y)];
      first=null;status.textContent="Zona lista. Añade el objeto.";
    }
    draw();refresh();
  };
  function appendRow(subject,key){
    const block=document.createElement("fieldset");
    block.innerHTML=`<select aria-label="Propiedad">${options(properties)}</select>
      <div class="value"></div>
      <label>Base <select aria-label="Base">${options({visible:"Observación directa",reported:"Testimonio",measured:"Medición",inferred:"Inferencia",...(photo?{overlay:"Capa del mapa"}:{})})}</select></label>
      <label><input type="checkbox"> Valor desconocido</label>
      <label>Dudas o justificación<input type="text" maxlength="800"></label>
      <button type="button">Eliminar dato</button>`;
    subject.block.insertBefore(block,subject.more);
    const [prop,basis]=block.querySelectorAll("select"),unknown=block.querySelector("input");
    const reason=block.querySelector("[type=text]"),holder=block.querySelector(".value");
    const row={subject,prop,basis,unknown,reason,holder},id=key||"o"+(++serial);
    rows.set(id,row);
    function update(){
      holder.hidden=unknown.checked;
      for(const input of holder.children)input.disabled=unknown.checked;
      reason.required=unknown.checked || basis.value==="inferred";
    }
    unknown.onchange=basis.onchange=update;
    prop.onchange=()=>{
      const k=prop.value;
      if(relations.includes(k))holder.innerHTML='<select aria-label="Destino" required></select>';
      else if(k==="handrail_visible")holder.innerHTML='<select aria-label="Visible" required><option value="">Selecciona</option><option value="true">Sí</option><option value="false">No</option></select>';
      else if(k.endsWith("_mm") || k==="visible_steps" || k==="visible_count" || k==="bearing_deg"){
        const angle=k==="bearing_deg",range=k==="width_range_mm";
        holder.innerHTML=Array.from({length:range?2:1},(_,j)=>`<input type="number" required aria-label="${range?(j?"Máximo":"Mínimo"):"Valor"}" placeholder="${range?(j?"Máximo":"Mínimo"):"Valor"}" min="${k.endsWith("_mm")?1:0}" max="${angle?359.999:k.endsWith("_mm")?10000000:1000000}" step="${angle?"any":1}">`).join("");
      }else holder.innerHTML='<textarea aria-label="Valor" required maxlength="800"></textarea>';
      row.input=holder.firstElementChild;update();refresh();
    };
    block.querySelector("button").onclick=()=>{block.remove();rows.delete(id);refresh();};
    prop.onchange();return row;
  }
  add.onclick=()=>{
    const label=f.label.value.trim();
    if(!label){status.textContent="Indica el nombre del objeto.";f.label.focus();return;}
    makeSubject("s"+(++serial),label,true);
  };
  function makeSubject(id,label,initial){
    const block=document.createElement("fieldset");
    block.innerHTML='<legend></legend><button type="button">+ Dato</button> <button type="button">Eliminar objeto</button>';
    const [more,remove]=block.querySelectorAll("button");
    const s={label,id,box,block,more};
    subjects.set(id,s);$(".subjects").append(block);
    block.querySelector("legend").textContent=id+" · "+label;
    if(updateCamera&&s.box){
      const locate=document.createElement("button");
      locate.type="button";locate.textContent="Ver rumbo de "+id;
      locate.onclick=()=>{
        updateCamera(s.box);
        $(".camera").scrollIntoView({block:"center"});
      };
      block.append(locate);
    }
    more.onclick=()=>appendRow(s);
    remove.onclick=()=>{
      for(const [i,row] of rows)if(row.subject===s)rows.delete(i);
      subjects.delete(id);block.remove();draw();refresh();
    };
    f.label.value="";box=null;status.textContent="";if(initial)appendRow(s);draw();refresh();
  };
  const fields=["source","agent","observed","rights","viewpoint","label"];
  const changed=notebook(panel,()=>{
    if(busy)return;
    return {context,serial,previous,submission,box,first,photo,image:imageBlob,anchor:f.anchor.checked,
      fields:Object.fromEntries(fields.map(k=>[k,f[k].value])),
      subjects:Array.from(subjects.values(),({id,label,box})=>({id,label,box})),
      rows:Array.from(rows,([id,r])=>({id,subject:r.subject.id,prop:r.prop.value,
        basis:r.basis.value,unknown:r.unknown.checked,reason:r.reason.value,
        values:Array.from(r.holder.children,n=>n.value)}))};
  },async(draft,image)=>{
    $(".reset").onclick();form.reset();subjects.clear();rows.clear();$(".subjects").replaceChildren();
    serial=0;previous="";submission=undefined;context=original;refresh();
    if(!draft)return;
    if(image){
      await decode(image);
      if(!photo)return false;
    }
    context=draft.context;serial=draft.serial;previous=draft.previous;submission=draft.submission;
    for(const s of draft.subjects){box=s.box;makeSubject(s.id,s.label,false);}
    for(const data of draft.rows){
      const r=appendRow(subjects.get(data.subject),data.id);
      r.prop.value=data.prop;r.prop.onchange();
      r.basis.value=data.basis;r.unknown.checked=data.unknown;r.reason.value=data.reason;
      r.unknown.onchange();
      data.values.forEach((v,i)=>r.holder.children[i].value=v);
    }
    for(const k of fields)f[k].value=draft.fields[k];
    f.anchor.checked=draft.anchor;first=draft.first;box=draft.box;
    draw();refresh();
  });
  form.onsubmit=e=>{
    e.preventDefault();
    const result=$(".result");
    if(box || first || f.label.value.trim()){result.textContent="Añade o borra el objeto pendiente.";return;}
    if(!f.source.value.trim()){result.textContent="Completa la fuente.";return;}
    const selectors=[{id:"whole",type:"whole",coordinates:null}],objects=[],observations=[];
    for(const s of subjects.values()){
      if(s.box)selectors.push({id:s.id+"box",type:"box",coordinates:s.box});
      objects.push({id:s.id,label:s.label,selectors:[s.box?s.id+"box":"whole"]});
    }
    for(const [id,r] of rows){
      const property=r.prop.value,subject=r.subject.id,uncertainty=r.reason.value.trim();
      let value=r.input.value.trim();
      if(r.unknown.checked)value=null;
      else if(property==="width_range_mm")value=Array.from(r.holder.children,n=>n.valueAsNumber);
      else if(r.input.type==="number")value=r.input.valueAsNumber;
      else if(property==="handrail_visible")value=value==="true";
      if(value==="" || (Array.isArray(value)&&value[0]>value[1]) || (r.reason.required&&!uncertainty)){
        result.textContent="Revisa el valor o la justificación de "+subject;return;
      }
      observations.push({id,subject,selectors:objects.find(s=>s.id===subject).selectors,
        property,value,basis:r.basis.value,uncertainty});
    }
    const note={kind:"openrm:field:2",...(f.anchor.checked?context:{area:null,release:null,target:null}),
      observed:f.observed.value||null,source:f.source.value.trim(),rights:f.rights.value,
      asset:photo?{...photo,viewpoint:f.viewpoint.value}:{type:"field_note"},
      activity:{method:"manual",agent:f.agent.value.trim()||"anonymous"},selectors,subjects:objects,observations};
    const content=JSON.stringify(note);
    if(content!==previous){submission=crypto.randomUUID();previous=content;}
    note.id=submission;changed();
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(note,null,2)],{type:"application/json"}));
    a.download="openrm-"+area+"-"+submission+".json";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    result.textContent="Descarga solicitada. Sin envío al servidor.";
  };
  refresh();
}
