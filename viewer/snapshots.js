const params=new URLSearchParams(location.search);
export const central=params.get("area")==="centro" && !document.querySelector("#view");
export const area=central?"centro":"costanera";
export const base=new URL("../data/"+area+"/",import.meta.url);
export function asset(file){
  const url=new URL(file,base);
  if(central)url.searchParams.set("v",new URL(import.meta.url).searchParams.get("v")||"local");
  return url;
}
export const historical=!central && new URLSearchParams(location.search).get("snapshot")==="2024";
export async function snapshot(old=historical) {
  const response=await fetch(asset(old?"2024/scene.json":"scene.json"));
  if(!response.ok) throw Error("No se pudo cargar la escena");
  const data=await response.json();
  if(data.version!==1 || data.release!==(old?"2024-01-01":"2026-12-25") ||
      (central?data.id!=="centro"||data.origin.join()!=="347720,6299180":data.origin.join()!=="350670,6301153"))throw Error("Escena incompatible");
  return data;
}

let alternative;
export async function compare(row,section){
  section.textContent="Cargando la otra fecha…";
  try {
    alternative??=snapshot(!historical);
    const other=await alternative;
    const match=other.buildings.find(r=>r[0]===row[0]);
    let description="Sin el mismo ID en esta selección. No implica demolición ni construcción.";
    if(match){
      const [,name,height,levels,points]=match;
      const same=JSON.stringify(points)===JSON.stringify(row[4]);
      description=[name||"Mismo ID de vía",height?height/1000+" m":"sin altura",
        levels?levels+" pisos":"sin pisos",same?"misma secuencia de vértices":"cambió la secuencia de vértices"].join(" · ")+
        ". Un ID compartido no prueba continuidad física.";
    }
    section.textContent=other.release+" · "+description;
  } catch { alternative=null;section.textContent="Comparación no disponible."; }
}

const roleLabels={kerb:"Solera",crossing_point:"Cruce marcado",crossing_contact:"Contacto con cruce",steps_contact:"Contacto con escalera"};
const states={proposal:"Propuesta",review:"Para revisar",unresolved:"Sin resolver",ambiguous:"Ambigua",unbracketed:"Sin dos anclas",incomplete:"Búsqueda incompleta"};
export function historyList(root,restore){
  const box=root.querySelector("#history");
  box.addEventListener("toggle",async()=>{
    if(!box.open||box.querySelector("ol"))return;
    const intro=box.querySelector("p");
    intro.textContent="Cargando…";
    try {
      const records=await (await fetch(new URL("2024/selectors.json",base))).json();
      intro.textContent="Roles de nodos en veredas de 2024. Buscamos el mismo rol entre dos nodos vecinos en 2026. Las propuestas no confirman identidad ni accesibilidad.";
      const filter=document.createElement("select");
      filter.setAttribute("aria-label","Estado del vínculo");
      const list=document.createElement("ol");
      for(const [state,label] of Object.entries(states)){
        const count=records.filter(r=>r.state===state).length;
        if(count)filter.add(new Option(label+" · "+count,state));
      }
      function populate(){
        list.replaceChildren();
        for(const r of records.filter(r=>r.state===filter.value)){
          const li=document.createElement("li"), a=document.createElement("a");
          a.textContent=roleLabels[r.role]+" · "+r.node;
          a.href="https://www.openstreetmap.org/node/"+r.node+"/history";
          a.target="_blank";a.rel="noopener";
          const jump=document.createElement("button");
          jump.textContent="Ver";
          jump.onclick=()=>{
            const x=(!historical?r.targetX:null)??r.x, z=(!historical?r.targetZ:null)??r.z;
            root.querySelector("dialog").close();
            restore([x,68,z+0.1,x,0,z]);
          };
          li.append(a,jump);
          const notes=document.createElement("p");
          notes.textContent=r.candidate?"Candidato en 2026 · "+r.candidate:"Se muestra la posición de 2024.";
          li.append(notes);
          list.append(li);
        }
      }
      box.append(filter,list);filter.onchange=populate;populate();
    }catch{intro.textContent="No se pudo cargar el historial.";}
  });
}
