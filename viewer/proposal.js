// Evidence leaves this browser only if its author shares the downloaded file.
export function proposal(dialog,scene,id){
  const history=scene.reviews?.[id]||[];
  const section=document.createElement("div");section.className="height-note";
  dialog.append(section);
  section.innerHTML=`
    <h3>Revisión de altura</h3>
    <div class="decisions"></div>
    <details><summary style="cursor:pointer;padding:10px 0">Proponer una observación</summary>
    <form>
      <label>Fecha de la observación<input name="observed" type="date" required></label>
      <label>Altura sobre el terreno (m)<input name="metres" type="number" inputmode="decimal" step=".001" min=".001" max="600" required></label>
      <label>Incertidumbre ± (m) · opcional<input name="error" type="number" inputmode="decimal" step=".001" min="0" max="600"></label>
      <label>Método y referencia vertical<textarea name="method" maxlength="600" required></textarea></label>
      <label>Evidencia o referencia pública<textarea name="evidence" maxlength="600" required></textarea></label>
      <label>Autoría y permiso de reutilización<textarea name="rights" maxlength="600" required></textarea></label>
      <p>Sin datos personales. El archivo se guarda en tu dispositivo. Para solicitar revisión, pega el JSON en una incidencia pública.</p>
      <button>Descargar observación</button>
      <a target="_blank" rel="noopener">Abrir borrador en GitHub ↗</a>
    </form></details>`;
  const list=section.querySelector(".decisions");
  if(!history.length)list.textContent="Sin decisiones registradas.";
  if(scene.conflicts?.includes(id))list.textContent="Conflicto entre revisiones. Se conserva la referencia de origen.";
  for(const entry of history) {
    const p=entry.proposal;
    const status={accept:"Aceptada",reject:"Rechazada",withdraw:"Retirada"}[entry.action];
    const block=document.createElement("p");
    block.textContent=[status+" · "+entry.recorded+" · "+entry.reviewer+" · "+entry.reason,
      p.observed+" · "+p.height_mm/1000+" m"+(p.uncertainty_mm==null?"":" ± "+p.uncertainty_mm/1000+" m"),
      p.method,p.evidence,p.rights].join(" · ");
    list.append(block);
  }
  if(history.length || new URLSearchParams(location.search).has("original")){
    const link=document.createElement("a"),url=new URL(location.href);
    if(url.searchParams.has("original"))url.searchParams.delete("original");
    else url.searchParams.set("original","1");
    url.hash="way="+id;
    link.href=url;link.textContent=url.searchParams.has("original")?"Comparar con la fuente original":"Volver a las revisiones";
    list.append(link);
  }
  const form=section.querySelector("form");
  form.querySelector("a").href="https://github.com/N9199/OpenRM/issues/new?title="+encodeURIComponent("[Altura] OSM "+id+" · "+scene.release);
  form.onsubmit=e=>{
    e.preventDefault();
    const fields=Object.fromEntries(new FormData(form));
    const data={kind:"openrm:height:1",way:id,release:scene.release,observed:fields.observed,
      height_mm:Math.round(Number(fields.metres)*1000),uncertainty_mm:fields.error===""?null:Math.round(Number(fields.error)*1000),
      method:fields.method.trim(),evidence:fields.evidence.trim(),rights:fields.rights.trim()};
    const link=document.createElement("a");
    link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
    link.download="altura-"+id+"-"+fields.observed+".json";link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  };
}
