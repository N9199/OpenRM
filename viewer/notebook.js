// One private database per origin. Photo blobs are written only on change.
let connection;
function open(){
  if(!connection)connection=new Promise((resolve,reject)=>{
    const request=indexedDB.open("OpenRM-field-v1",1);
    request.onupgradeneeded=()=>{
      for(const kind of ["drafts","images","reviews"])request.result.createObjectStore(kind);
    };
    request.onerror=()=>reject(request.error);
    request.onsuccess=()=>resolve(request.result);
  });
  return connection;
}
export async function store(names,mode,run){
  const db=await open();
  return new Promise((resolve,reject)=>{
    const tx=db.transaction(names,mode);
    tx.onabort=()=>reject(tx.error);
    try{
      const result=run(...names.map(k=>tx.objectStore(k)));
      tx.oncomplete=()=>resolve(result?.result);
    }catch(error){tx.abort();reject(error);}
  });
}
export function notebook(panel,capture,restore){
  const box=document.createElement("div");
  box.innerHTML=`<p>Los borradores y las fotos se guardan en este navegador. Exporta el JSON y conserva el original antes de borrar datos.</p>
    <select aria-label="Borradores"></select>
    <button type="button">Abrir</button> <button type="button">Nuevo</button>
    <button type="button">Eliminar</button>
    <p aria-live="polite"></p>`;
  panel.querySelector("summary").after(box);
  const menu=box.querySelector("select"),[load,fresh,remove]=box.querySelectorAll("button");
  const state=box.lastElementChild;
  let id=crypto.randomUUID(),last,revision=0,loading=false,serial=Promise.resolve();
  const form=panel.querySelector("form");
  function failed(){state.textContent="Sin almacenamiento local. Descarga el JSON antes de cerrar.";}
  async function list(select=id){
    const items=await store(["drafts"],"readonly",s=>s.getAll());
    menu.replaceChildren(new Option("Selecciona borrador",""));
    for(const item of items.sort((a,b)=>b.time-a.time)){
      const label=(item.fields.source||item.subjects[0]?.label||"Sin título").slice(0,32);
      menu.add(new Option(label+" · "+new Date(item.time).toLocaleString(),item.id));
    }
    if(items.some(i=>i.id===select))menu.value=select;
  }
  panel.addEventListener("toggle",()=>{if(panel.open)list().catch(failed);});
  function changed(){
    if(loading)return;
    const data=capture();
    if(!data)return;
    const {image,...draft}=data,seq=++revision,key=id;
    state.textContent="Guardando…";
    serial=serial.then(async()=>{
      await store(["drafts","images"],"readwrite",(notes,photos)=>{
        notes.put({...draft,id:key,time:Date.now()},key);
        if(image!==last){
          if(image)photos.put(image,key);else photos.delete(key);
        }
      });
      last=image;
      if(seq===revision){
        state.textContent="Guardado en este dispositivo";
        await list(key);
      }
    }).catch(failed);
  }
  form.addEventListener("input",changed);
  form.addEventListener("change",changed);
  form.addEventListener("click",e=>{
    if(e.target.matches("canvas,button[type=button]"))changed();
  });
  async function switchTo(key,drop=false){
    if(loading)return;
    loading=true;form.inert=true;
    try{
      await serial;
      if(drop){
        await store(["drafts","images"],"readwrite",(d,p)=>{d.delete(key);p.delete(key);});
        if(key!==id){await list();return;}
        key="";
      }
      const draft=key?await store(["drafts"],"readonly",s=>s.get(key)):null;
      const image=key?await store(["images"],"readonly",s=>s.get(key)):null;
      if(key&&!draft)throw Error("Missing draft");
      if(await restore(draft,image)===false){
        id=crypto.randomUUID();last=null;
        state.textContent="No se pudo abrir la foto. El borrador original se conserva.";
        return;
      }
      id=key||crypto.randomUUID();last=image||null;
      state.textContent=draft?"Borrador recuperado · contexto original conservado":"Nuevo borrador";
      await list();
    }catch{failed();}
    finally{loading=false;form.inert=false;}
  }
  load.onclick=()=>menu.value&&switchTo(menu.value);
  fresh.onclick=()=>switchTo("");
  remove.onclick=()=>menu.value&&confirm("¿Eliminar el borrador y su copia local de la foto?")&&switchTo(menu.value,true);
  return changed;
}

// Decisions reference a frozen export. They never edit a draft or the scene.
export function reviewer(dialog,area,release,target,candidates=[]){
  const panel=document.createElement("details");
  panel.className="field-review";
  panel.innerHTML=`<summary style="padding:12px 0;cursor:pointer">Revisar evidencia local</summary>
    <p>Abre el JSON exportado o retoma una revisión. Las decisiones y la evidencia permanecen aquí.</p>
    <input type="file" accept=".json,application/json" aria-label="Abrir evidencia">
    <select aria-label="Revisiones"></select><button type="button" class="open">Abrir</button>
    <div hidden>
      <h3></h3>
      <select aria-label="Objeto o dato"></select>
      <p class="claim"></p><p class="latest"></p>
      <label>Revisor<input maxlength="120" class="agent"></label>
      <select aria-label="Decisión"></select>
      <fieldset><legend>Identidad · ${area} · ${release}</legend>
        <select aria-label="Candidatos"></select>
        <select aria-label="Tipo OSM"><option value="way">Vía</option><option value="node">Nodo</option></select>
        <input aria-label="ID OSM" inputmode="numeric" placeholder="ID OSM">
        <small>Comprueba la identidad. Las vías cercanas son sugerencias. El importador valida el ID.</small>
      </fieldset>
      <textarea placeholder="Motivo" maxlength="800"></textarea>
      <button type="button" class="decide">Guardar decisión</button>
      <button type="button" class="export">Exportar historial</button>
      <button type="button" class="forget">Borrar revisión local</button>
    </div><p role="status"></p>`;
  dialog.append(panel);
  const $=s=>panel.querySelector(s),status=$('[role=status]'),section=$('div'),file=$('[type=file]');
  const [menu,item,action,near,type]=panel.querySelectorAll("select");
  for(const select of [menu,item,action,near,type])select.style.cssText="font:inherit;max-width:100%;padding:8px;margin:5px 0";
  const agent=$(".agent"),reason=$("textarea"),osm=$("[inputmode]");
  let note,history=[],items=[];
  const options=[...(target.id?[target]:[]),...candidates];
  near.add(new Option("Usar objeto inspeccionado…",""));
  options.forEach((t,i)=>near.add(new Option((t.type==="node"?"Nodo ":"Vía ")+t.id,i)));
  near.onchange=()=>{if(near.value){const t=options[near.value];type.value=t.type;osm.value=t.id;}};
  async function list(){
    const data=await store(["reviews"],"readonly",s=>s.getAll());
    menu.replaceChildren(new Option("Selecciona revisión",""));
    for(const r of data)menu.add(new Option(r.note.source.slice(0,36)+" · "+r.note.id.slice(0,8),r.note.id));
    if(note)menu.value=note.id;
  }
  const fail=()=>status.textContent="No se pudo abrir o guardar. Revisa el archivo, ID y almacenamiento.";
  panel.ontoggle=()=>{if(panel.open)list().catch(fail);};
  function render(){
    const {kind,id,content}=items[item.selectedIndex];
    $(".claim").textContent=content;
    $(".latest").textContent=history.filter(h=>h.kind===kind&&h.item===id)
      .map(h=>h.reviewer+" · "+h.action+(h.target?" · "+h.target.type+" "+h.target.id:"")+" · "+h.reason).join(" / ")||"Pendiente";
    action.replaceChildren(new Option("Elegir decisión",""));
    if(kind==="subject")action.add(new Option("Proponer vínculo","propose"));
    for(const [v,text] of Object.entries({accept:"Aceptar",reject:"Rechazar",defer:"Posponer",withdraw:"Retirar"}))action.add(new Option(text,v));
    near.value="";osm.value="";reason.value="";
    action.onchange=()=>{$("fieldset").hidden=kind!=="subject"||["withdraw","defer"].includes(action.value);};
    action.onchange();status.textContent="";
  }
  item.onchange=render;
  async function openReview(n){
    if(n?.kind!=="openrm:field:2"||!n.id||!n.subjects?.length||!n.observations?.length)throw Error();
    const stored=await store(["reviews"],"readonly",s=>s.get(n.id));
    if(stored && JSON.stringify(stored.note)!==JSON.stringify(n))throw Error();
    const label=id=>n.subjects.find(s=>s.id===id)?.label;
    const entries=n.subjects.map(s=>({kind:"subject",id:s.id,title:"Identidad · "+s.label,content:s.label+" · "+s.id}));
    for(const o of n.observations){
      const value=["above","connects_to","crosses","adjacent_to"].includes(o.property)?label(o.value):o.value;
      entries.push({kind:"observation",id:o.id,title:o.id+" · "+label(o.subject)+" · "+o.property,
        content:[o.basis,value??"Desconocido",o.uncertainty].filter(v=>v!=="").join(" · ")});
    }
    if(!stored)await store(["reviews"],"readwrite",s=>s.add({note:n,history:[]},n.id));
    note=n;history=stored?.history||[];items=entries;
    item.replaceChildren(...items.map(i=>new Option(i.title)));
    $("h3").textContent=note.source+" · "+note.rights;section.hidden=false;render();await list();
  }
  file.onchange=async()=>{
    try{await openReview(JSON.parse(await file.files[0].text()));}catch{fail();}
    file.value="";
  };
  $(".open").onclick=async()=>{
    try{await openReview((await store(["reviews"],"readonly",s=>s.get(menu.value))).note);}catch{fail();}
  };
  $(".decide").onclick=async()=>{
    const {kind,id}=items[item.selectedIndex],decision=action.value;
    if(!decision||!agent.value.trim()||!reason.value.trim()){status.textContent="Indica decisión, revisor y motivo.";return;}
    let ref=null;
    if(!$("fieldset").hidden){
      const n=Number(osm.value);
      if(!Number.isSafeInteger(n)||n<=0||note.area&&(note.area!==area||note.release!==release)){
        status.textContent="Comprueba el ID, sector y fecha del mapa.";return;
      }
      ref={area,release,type:type.value,id:n};
    }
    const reviewer=agent.value.trim();
    if(decision==="withdraw"){
      const last=history.filter(h=>h.kind===kind&&h.item===id&&h.reviewer===reviewer).at(-1);
      if(!last||last.action==="withdraw"){status.textContent="Sin decisión activa para retirar.";return;}
    }
    const event={id:crypto.randomUUID(),kind,item:id,action:decision,reviewer,reason:reason.value.trim(),recorded:new Date().toISOString(),target:ref};
    const next=[...history,event];
    try{
      await store(["reviews"],"readwrite",s=>{
        const read=s.get(note.id);
        read.onsuccess=()=>{
          if(read.result?.history.length!==history.length){s.transaction.abort();return;}
          s.put({note,history:next},note.id);
        };
      });
      history=next;render();status.textContent="Decisión guardada";
    }catch{fail();}
  };
  $(".export").onclick=()=>{
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify({kind:"openrm:reviews:1",submission:note.id,events:history},null,2)],{type:"application/json"}));
    a.download="openrm-review-"+note.id+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  };
  $(".forget").onclick=async()=>{
    if(!confirm("¿Eliminar esta revisión y sus decisiones locales?"))return;
    try{await store(["reviews"],"readwrite",s=>s.delete(note.id));note=null;section.hidden=true;status.textContent="";await list();}catch{fail();}
  };
  return openReview;
}
