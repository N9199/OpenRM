import {historical, historyList, central} from "./snapshots.js";
// Layer choices travel with the URL. Camera state is only for the next reload.
const names = {
  ...(central?{temporal:"Alturas Google 2023 · experimento",supports:"Pilares estimados · sin colisión",aerial:"FAU · inferencias aéreas 2022"}:{}),
  buildings: "Edificios y partes", road: "Calles y avenidas", walk: "Vías peatonales",
  park: "Parques", water: "Agua y canales", bridge: "Puentes",
};
const group = {partition:"buildings",canopy:"buildings",forecourt:"aerial",theatre:"bridge",basin:"water",rim:"water",handrail:"walk",ramp:"bridge",cycle:"walk",sanCarlos:"water",zebra:"walk",steps:"walk",flight:"bridge",viaduct:"bridge",parapet:"bridge",major:"road", river:"water", canal:"water", rail:"bridge", girder:"bridge", stripe:"bridge"};
export const pointLayers=(new URLSearchParams(location.search).get("poi")??(central?"metro,street":"bus,metro")).split(",");
const hidden = new Set(new URLSearchParams(location.search).get("hide")?.split(","));
export const shown = kind => kind==="temporal" ? central && new URLSearchParams(location.search).get("heights")==="google" : kind==="supports" ? !hidden.has("bridge") && !hidden.has("supports") : !Object.hasOwn(names, group[kind] ?? kind) || !hidden.has(group[kind] ?? kind);

export function layers(model, camera, restore, walk, inspect) {
  const key = "openrm:nextView";
  try {
    const saved = JSON.parse(sessionStorage.getItem(key));
    sessionStorage.removeItem(key);
    if (saved?.url === location.href && saved.view.length === 6 && saved.view.every(Number.isFinite)) {
      restore(saved.view);
      for (const b of document.querySelectorAll("nav button")) {
        if (!document.querySelector("#view")) b.classList.toggle("active", b.id === saved.preset);
        else b.setAttribute("aria-pressed", b.id === saved.preset);
      }
    }
  } catch {}
  const bevy = !!document.querySelector("#view");
  const host = document.createElement("div");
  const root = host.attachShadow({mode:"open"});
  root.innerHTML = `
    <style>
      *{box-sizing:border-box;font: 15px system-ui;color:#103c41}
      button,select{cursor:pointer;background:#fffef7;border:0;border-radius:12px;font-weight:650;padding:11px 14px}
      #tools{display:flex;gap:5px;position:fixed;z-index:4;box-shadow:0 3px 14px #12374725;${bevy?"top:10px;right:10px":"right:24px;top:94px"}}
      @media(max-width:740px){#tools{${bevy?"top:137px;":"left:10px;right:auto;top:116px;"}}#tools button{font-size:12px;padding:9px 7px}}
      dialog{border:none;border-radius:20px;padding:20px;background:#fffef7;width:min(340px,94vw);max-height:90dvh;overflow:auto}
      dialog::backdrop{background:#09293166}
      h2{font-size:22px;font-weight:700;margin:0 0 12px}
      label,footer{display:flex;align-items:center;justify-content:space-between;min-height:44px}
      label{border-bottom:1px solid #dce6df}
      select{background:#e2efe9;font-size:16px}
      input{accent-color:#11675e;width:21px;height:21px}
      p,a{font-size:13px;line-height:1.4}
      #apply{background:#125357;color:white}
    </style>
    <div id="tools"><button id="open" aria-haspopup="dialog"></button><button id="walk">Caminar</button><button id="probe">Ficha</button></div>
    <div id="walkError" role="alert" hidden style="position:fixed;z-index:6;left:12px;bottom:100px;max-width:calc(100vw - 60px);padding:14px;background:#fffef7;border-radius:14px">
      No se pudo iniciar el recorrido. <button id="retry">Reintentar</button>
    </div>
    <dialog aria-labelledby="title"><h2 id="title">Capas</h2>
    ${bevy?"":'<label>Sector<select id="district"><option value="costanera">Costanera · Tobalaba</option><option value="centro">Santa Lucía · Bellavista</option></select></label>'}
    <label>Mapa OSM<select id="date"><option value="">25 dic 2026</option><option value="2024">1 ene 2024</option></select></label>
    <label>Terreno<select id="terrain"><option value="">Plano</option><option>GEDTM30</option><option>ANADEM</option></select></label>
    ${Object.entries(names).map(([id,name])=>`<label>${name}<input type="checkbox" value="${id}" ${shown(id)?"checked":""}></label>`).join("")}
    ${bevy?"":'<div id="poi"><label>Paradas de bus<input type="checkbox" value="bus"></label><label>Accesos al Metro<input type="checkbox" value="metro"></label><label>Árboles y mobiliario urbano · ensayo<input type="checkbox" value="street"></label></div>'}
    <p>2024 usa el plano. El relieve y el recorrido corresponden al ensayo de 2026. Al aplicar se recarga la vista.</p>
    <details id="history"><summary style="cursor:pointer;padding:8px 0">Historial peatonal · 2024 → 2026</summary><p></p></details>
    <p><a href="${new URL("../experiments/terrain/",import.meta.url)}">Fuentes y uso no comercial del perfil del río</a></p>
    <footer><button id="cancel">Cancelar</button><button id="apply">Aplicar</button></footer></dialog>`;
  document.body.append(host);
  const dialog = root.querySelector("dialog"), select = root.querySelector("#terrain");
  const date=root.querySelector("#date");
  date.onchange=()=>{
    if(!bevy)root.querySelector("#poi").hidden=!!date.value;
    select.disabled=central||!!date.value;
    if(date.value)select.value="";
  };
  root.querySelector("#walk").hidden=historical;
  const district=root.querySelector("#district");
  if(central){
    date.disabled=true;
    select.disabled=true;
    root.querySelector("#history").hidden=true;
    root.querySelector("#poi + p").textContent="Ensayo 2026 · Santa Lucía, Lastarria, Bellas Artes, Baquedano y Bellavista. FAU · adaptación de colaboradores de Open Imagery Network vía OpenAerialMap · CC BY 4.0. Alturas experimentales adaptadas de Google Open Buildings Temporal v1 · 2023 · CC BY 4.0.";
    const credit=root.querySelector('a');
    credit.href="https://github.com/N9199/OpenRM/blob/main/docs/centro.md";
    credit.textContent="Fuentes y límites de Santiago Centro";
  }else historyList(root,restore);
  const open = root.querySelector("#open");
  const error=root.querySelector("#walkError");
  function startWalk(){
    error.hidden=walk()!==false;
  }
  root.querySelector("#walk").onclick=startWalk;
  root.querySelector("#retry").onclick=()=>{
    const url=new URL(location.href);
    url.searchParams.set("walk","1");
    url.searchParams.set("terrain",model||"GEDTM30");
    url.searchParams.set("retry",Date.now());
    location.replace(url);
  };
  const probe=root.querySelector("#probe");
  const canvas=document.querySelector("canvas");
  function cancel(){
    canvas.removeEventListener("pointerdown",probePoint,true);
    canvas.style.cursor="";
    probe.textContent="Ficha";
  }
  function probePoint(e){
    e.preventDefault();
    e.stopImmediatePropagation();
    cancel();
    inspect(Array.from(camera()),(2*e.clientX-innerWidth)/innerHeight,1-2*e.clientY/innerHeight);
  }
  probe.onclick=()=>{
    if(canvas.style.cursor==="crosshair")return cancel();
    probe.textContent="Toca el mapa";
    canvas.style.cursor="crosshair";
    canvas.addEventListener("pointerdown",probePoint,true);
  };
  root.querySelector("#walk").addEventListener("click",cancel);
  open.addEventListener("click",cancel);
  host.id="layers";
  const style=document.createElement("style");
  style.textContent="body.walking > :is(header,footer,nav,aside,section,#caption,#layers){display:none!important}";
  document.head.append(style);
  open.textContent = "Capas · " + (historical?"2024":model || "Plano");
  open.onclick = () => {
    if(district)district.value=central?"centro":"costanera";
    date.value=historical?"2024":""; date.onchange();
    select.value = model || "";
    for (const input of root.querySelectorAll("input")) input.checked = input.closest("#poi")
      ? pointLayers.includes(input.value) : shown(input.value);
    dialog.showModal();
  };
  root.querySelector("#cancel").onclick = () => dialog.close();
  root.querySelector("#apply").onclick = () => {
    const url = new URL(location.href);
    if(district && district.value!==(central?"centro":"costanera")){
      url.search=district.value==="centro"?"?area=centro":"?terrain=GEDTM30";
      url.hash="";
      location.assign(url);
      return;
    }
    if(root.querySelector('input[value="temporal"]:checked'))url.searchParams.set("heights","google");
    else url.searchParams.delete("heights");
    const off = [...root.querySelectorAll("input:not(#poi input):not(:checked)")].map(i=>i.value).filter(k=>k!=="temporal");
    const poi=[...root.querySelectorAll("#poi input:checked")].map(i=>i.value);
    if(!bevy && !date.value)url.searchParams.set("poi",poi.join(",")||"none");
    else url.searchParams.delete("poi");
    url.searchParams.delete("walk");
    for (const [k,v] of [["snapshot",date.value],["terrain",select.value],["hide",off.join(",")]]) {
      if (v) url.searchParams.set(k,v);
      else url.searchParams.delete(k);
    }
    if (off.includes("buildings")) url.hash = "";
    dialog.close();
    if (url.href === location.href) return;
    const preset = document.querySelector('nav .active,nav [aria-pressed="true"]')?.id;
    try {
      sessionStorage.setItem(key, JSON.stringify({url:url.href, view:Array.from(camera()), preset}));
    } catch {}
    location.assign(url);
  };
  // Restore the previous orbit first. Walking must be the final camera
  // assignment, and Salir should return to the restored orbit.
  const params=new URLSearchParams(location.search);
  if(!historical && ((central && params.get("plaza")==="1" && params.get("walk")==="16") || (central?/^(?:[1-9]|1[0-5]|[0-9]{8,11})$/:/^(1|159710317|159710318|985856806|1569689111|1569689113|1167248715)$/).test(params.get("walk")))){
    if(!model && params.has("terrain"))error.hidden=false;
    else startWalk();
  }
}
