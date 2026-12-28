import {fieldNote} from "./field.js";
import {historical,compare,central,area} from "./snapshots.js";
import {proposal} from "./proposal.js";
import {contains,segment} from "./ground.js";
import {resolve} from "./model.js";
import {shown} from "./layers.js";

const title={field:"Ensayo de campo · geometría aproximada",partition:"Muro · altura estimada",supports:"Pilar inferido · posición sin verificar",canopy:"Cubierta sin cerramiento verificado",theatre:"Teatro Puente",basin:"Fuente de Parque Bustamante",rim:"Borde de fuente",lip:"Borde de peldaño",portal:"Rampa de paso inferior",ramp:"Acceso a desnivel",passage:"Paso inferior",tread:"Peldaño",riser:"Contrahuella",cheek:"Muro lateral",handrail:"Pasamanos",cycle:"Ciclovía",zebra:"Cruce demarcado",sanCarlos:"Canal San Carlos",sanBed:"Lecho del canal",canalWall:"Muro del canal",nosing:"Escalera de Metro",metro:"Escalera de Metro",lining:"Acceso al Metro",flight:"Escalera de la pasarela",steps:"Escalera",viaduct:"Pasarela elevada",parapet:"Pretil de pasarela",land:"Suelo",bridge:"Puente",rail:"Pretil",stripe:"Demarcación",girder:"Viga",
  wall:"Talud del cauce",water:"Agua",bed:"Lecho",walk:"Vía peatonal",major:"Avenida",road:"Calle",
  park:"Área verde",canal:"Canal",river:"Río"};
const width={cycle:1.15,bridge:5.5,road:3.5,major:6,walk:1.15,river:17,canal:3.5};
const category=k=>({lip:"walk",portal:"walk",ramp:"bridge",passage:"walk",tread:"walk",riser:"walk",cheek:"walk",handrail:"walk",zebra:"walk",sanCarlos:"canal",sanBed:"canal",canalWall:"canal",nosing:"walk",metro:"walk",lining:"walk",flight:"walk",steps:"walk",viaduct:"walk",parapet:"walk",rail:"bridge",stripe:"bridge",girder:"bridge",bed:"river",wall:"river",water:"river"}[k]||k);
const report="https://repositoriodirplan.mop.gob.cl/biblioteca/handle/20.500.12140/25855";
const root=new URL("../",import.meta.url);
const repo="https://github.com/N9199/OpenRM";
const cache=new Map();
function read(path){
  if(!cache.has(path)) cache.set(path,fetch(new URL(path,root)).then(r=>{
    if(!r.ok) throw Error(r.status);
    return r.json();
  }).catch(e=>{cache.delete(path);throw e;}));
  return cache.get(path);
}

function nearby(scene,x,z,kind) {
  const list=[];
  for(const [k,points,id] of scene.ground){
    if(kind && category(kind)!==k || !kind && !shown(k))continue;
    const ring=points.map(([a,b])=>[a/10,b/10]);
    let d=Infinity;
    if(k==="park") d=contains(x,z,ring)?0:Infinity;
    else for(let n=1;n<ring.length;n++) d=Math.min(d,segment(x,z,ring[n-1],ring[n]));
    if(d<=(width[k]||0)+0.25) list.push({id,d,k});
  }
  return list.sort((a,b)=>a.d-b.d);
}

// Intersect the visible triangles on demand. Camera vectors use a 44° vertical FOV.
function trace(values,terrain,rows,edits,u,v,pickShell) {
  const [x,y,z,X,Y,Z]=values;
  const yaw=Math.atan2(X-x,z-Z), pitch=Math.atan2(Y-y,Math.hypot(X-x,Z-z));
  const sn=Math.sin(yaw),cs=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
  const scale=Math.tan(22*Math.PI/180);
  const dx=sn*(cp-v*scale*sp)+u*scale*cs, dy=sp+v*scale*cp,dz=-cs*(cp-v*scale*sp)+u*scale*sn;
  let best=6000,result;
  function hit(t,kind,row){
    if(t>0.01 && t<best) {
      best=t; result={x:x+t*dx,y:y+t*dy,z:z+t*dz,kind,row};
    }
  }
  if(terrain) {
    const a=terrain.surface;
    let i=0;
    for(const [kind,count] of terrain.ranges) {
      for(let n=0;n<count;n++,i+=12) {
        const ax=a[i],ay=a[i+1],az=a[i+2],bx=a[i+3]-ax,by=a[i+4]-ay,bz=a[i+5]-az;
        const cx=a[i+6]-ax,cy=a[i+7]-ay,cz=a[i+8]-az;
        const px=dy*cz-dz*cy,py=dz*cx-dx*cz,pz=dx*cy-dy*cx;
        const det=bx*px+by*py+bz*pz;
        if(Math.abs(det)<1e-9)continue;
        const fx=x-ax,fy=y-ay,fz=z-az;
        const r=(fx*px+fy*py+fz*pz)/det;
        if(r<0||r>1)continue;
        const qx=fy*bz-fz*by,qy=fz*bx-fx*bz,qz=fx*by-fy*bx;
        const s=(dx*qx+dy*qy+dz*qz)/det;
        if(s<0||r+s>1)continue;
        hit((cx*qx+cy*qy+cz*qz)/det,kind);
      }
    }
  } else if(dy<0 && Math.max(Math.abs(x-y*dx/dy),Math.abs(z-y*dz/dy))<=750)hit(-y/dy,null);
  if(pickShell){
    const hitWall=pickShell(u,v);
    if(hitWall?.point)hit(hitWall.distance/Math.hypot(dx,dy,dz),"transit",hitWall.point);
    else if(hitWall)hit(hitWall.distance/Math.hypot(dx,dy,dz),"building",hitWall.row);
    return result;
  }
  for(const row of rows) {
    const [base,low]=terrain?.bases[row[0]]||[0,0];
    const high=base+resolve(row,edits)[0], t=(high-y)/dy;
    const ring=row[4].map(([a,b])=>[a/10,b/10]);
    if(t>0 && t<best && contains(x+t*dx,z+t*dz,ring))hit(t,"building",row);
    let [ax,az]=ring.at(-1);
    for(const [bx,bz] of ring){
      const ex=bx-ax, ez=bz-az, det=dx*ez-dz*ex;
      const f=((ax-x)*dz-(az-z)*dx)/det;
      const depth=((ax-x)*ez-(az-z)*ex)/det;
      if(f>=0 && f<=1 && y+depth*dy>=low && y+depth*dy<=high)hit(depth,"building",row);
      ax=bx;az=bz;
    }
  }
  return result;
}

export function inspector(scene,terrain,rows,edits={},plan,pickShell) {
  const datum=scene.datum??612;
  const dialog=document.createElement("dialog");
  dialog.id="evidence";
  dialog.setAttribute("aria-label","Ficha de evidencia");
  document.body.append(dialog);
  const css=document.createElement("style");
  css.textContent=`
    #evidence{background:#fffef7;color:#163d40;border:0;border-radius:20px;width:min(415px,94vw);padding:22px;max-height:86dvh;font:15px/1.45 system-ui;overflow-wrap:anywhere}
    #evidence::backdrop{background:#0d303666}
    #evidence h2{font-size:23px;margin:6px 0 12px}
    #evidence h3{font-size:13px;text-transform:uppercase;letter-spacing:1px;color:#136856;margin:18px 0 4px}
    #evidence p{margin:5px 0} #evidence a{color:#0c6860;text-decoration:underline;display:block;padding:6px 0}
    #evidence button{border:0;color:white;background:#135650;padding:10px 14px;border-radius:12px;font:600 14px system-ui;cursor:pointer;min-height:42px}
    #evidence input,#evidence textarea{width:100%;padding:8px;border:1px solid #9bb5b3;font:16px system-ui;border-radius:8px}
    #evidence label{display:block;margin:12px 0}
    #evidence form{padding-top:8px;margin-top:8px}
  `;
  document.head.append(css);
  let walkHere;
  function put(tag,text,url){
    const e=document.createElement(tag);e.textContent=text;
    if(url){e.href=url;e.target="_blank";e.rel="noopener";}
    dialog.append(e); return e;
  }
  const p=text=>put("p",text), heading=text=>put("h3",text);
  const osm=id=>put("a","OSM · historial de la vía "+id,"https://www.openstreetmap.org/way/"+id+"/history");
  function begin(){

    dialog.replaceChildren();
    const close=put("button","Cerrar");close.style.float="right";close.onclick=()=>dialog.close();
    heading("OpenRM · "+scene.release);
    if(!dialog.open)dialog.showModal();
    dialog.scrollTop=0;
  }
  function sources(){
    if(terrain){
      heading("Relieve · "+terrain.model);
      if(central){
        p("GEDTM30 · grilla interpolada, referencia local "+datum+" m. Desniveles y puentes aproximados.");
        put("a","Ho y Hengl · CC BY 4.0",repo+"/blob/main/docs/centro.md");
      }else{
      p("Grilla de 30 m filtrada e interpolada. Las cotas locales usan un cero provisional de 612 m.");
      put("a","Créditos y condiciones · perfil no comercial",new URL("experiments/terrain/",root));
      }
    }
    put("a","© colaboradores de OpenStreetMap · ODbL","https://www.openstreetmap.org/copyright");
  }
  function building(row){
    begin();
    const [id,name,mm,levels,,part]=row;
    put("h2",name||((part?"Parte ":"Edificio ")+id));
    fieldNote(dialog,area,scene.release,{type:"way",id},[],scene);
    heading("Registro de origen");
    p((mm?mm/1000+" m en OSM":"Sin altura en OSM")+" · "+(levels?levels+" pisos":"Sin pisos registrados"));
    osm(id);
    if(central && id===1180651089)p("El nodo OSM 4259498951 registra un ascensor en esta huella. Asociación inferida. Altura y funcionamiento sin verificar.");
    heading("Representación");
    const [height,type]=resolve(row,edits);
    p(height+" m · "+["altura etiquetada","estimación de 3,2 m por piso","valor supuesto","ensayo local","corrección revisada","Google Open Buildings 2023 · mediana experimental","cubierta sobre el paso · ensayo"][type]);
    if(terrain)p("Base estimada "+(datum+terrain.bases[id][0]).toFixed(1)+" m · mediana de los vértices.");
    if(plan){
      const part=plan.sections?.[id];
      if(part?.roof?.rise){
        p("Techo "+(part.roof.shape==="hipped"?"a cuatro aguas":"piramidal")+" · "+part.roof.rise+" m incluidos en la altura de OSM. Cumbrera estimada.");
      }
      if(part?.opening){
        const gap=plan.sections[part.opening].below;
        p("Paso bajo edificio · ancho estimado "+gap.width+" m · gálibo estimado "+gap.clearance+" m. Acceso sin verificar.");
        if(gap.mode==="field")p("GAM · cubierta continua interpretada con SECTRA 2012 y fotos de calle. Pilares, vigas y altura estimados.");
        osm(part.opening);
      }
      const overlaps=new Set(plan.owners.filter(ids=>ids.includes(id)).flat());
      overlaps.delete(id);
      if(overlaps.size){
        heading("Huellas superpuestas");
        p("Se muestra una sola envolvente. Los registros superpuestos pueden representar partes distintas.");
        for(const other of rows.filter(r=>overlaps.has(r[0]))){
          const [way,label,h,n]=other;
          const same=(plan.aliases[way]??way)===(plan.aliases[id]??id);
          p((same?"Misma huella · ":"")+(label||way)+" · "+(h?h/1000+" m":"sin altura")+" · "+(n?n+" pisos":"sin pisos"));
          osm(way);
        }
      }
    }
    if(!historical){
      heading("Revisión geométrica");
      const status=p("Consultando cruces de datos…");
      read("data/"+area+"/review.json").then(report=>{
        const hit=report.building_asphalt_m2.find(([way])=>way===id);
        status.textContent=hit?"Superposición con calzada estimada · "+hit[1]+" m². Revisar nivel y ancho.":"Sin superposición con calzada de 1 m² o más.";
        if(report.height_mm_levels.some(([way])=>way===id))status.textContent+=" Altura y estimación por pisos difieren en al menos 10 m.";
      }).catch(()=>status.textContent="Revisión sin cargar");
      if(central){sources();return;}
    }
    heading("Comparación de fuentes");
    compare(row,p(""));
    if(!historical)proposal(dialog,scene,id);
    sources();
  }
  function transit({id,version,kind,tags,stairs,sites=[]}){
    begin();
    const lift=tags.elevator==="yes" || tags.highway==="elevator";
    put("h2",(lift?"Ascensor del Metro":kind==="metro"?"Acceso al Metro":"Parada de bus")+(tags.ref?" · "+tags.ref:""));
    fieldNote(dialog,area,scene.release,{type:"node",id,version},[],scene);
    if(tags.name)p(tags.name);
    if(lift){
      p("Ascensor registrado en OSM. "+(tags.railway==="subway_entrance"?"Acceso etiquetado. ":"Vinculado por relación de estación. ")+"Ubicación interior o exterior y funcionamiento sin verificar.");
      for(const [site,v,name] of sites)put("a",name,"https://www.openstreetmap.org/relation/"+site+"/history/"+v);
    }
    if(stairs){
      osm(stairs.way);
      p(terrain?.nav.metro?.some(m=>m.node===id)?"Escalera descendente estimada. Interior sin modelar.":"Escalera vinculada en OSM. Descenso sin modelar en esta vista.");
    }
    p("Ubicación registrada en OSM. Símbolo ilustrativo. Servicio y acceso sin verificar.");
    put("a","OSM · nodo "+id+" · versión "+version,"https://www.openstreetmap.org/node/"+id+"/history/"+version);
  }
  function point(view,u=0,v=0){
    const hit=trace(view,terrain,rows,edits,u,v,pickShell);
    if(hit?.kind==="transit")return transit(hit.row);
    if(hit?.row)return building(hit.row);
    begin();
    if(!hit){p("Sin superficie a la vista. Apunta hacia el suelo.");return;}
    const {x,y,z,kind}=hit;
    const elevated=central && ["viaduct","parapet"].includes(kind);
    const candidates=nearby(scene,x,z,elevated?"bridge":kind);
    const k=kind||candidates[0]?.k||"land";
    put("h2",k==="stripe"?"Puente · demarcación central":title[k]||k);
    fieldNote(dialog,area,scene.release,{type:"point",east:scene.origin[0]+x,north:scene.origin[1]-z,epsg:32719},
      [...(k==="theatre"?[829530211]:["basin","rim"].includes(k)?[39925560]:[]),...candidates.map(c=>c.id)].map(id=>({type:"way",id})),scene);
    if(k==="field")p("GAM y Parque San Borja · cancha hundida y graderías observadas. Medidas y ubicaciones estimadas.");
    if(k==="theatre"){osm(829530211);p("Cubierta y pilares ilustrativos. Altura, interior y acceso sin verificar.");}
    if(k==="basin"||k==="rim"){osm(39925560);p("Fuente ornamental. Borde y nivel de agua estimados.");}
    if(k==="metro"||k==="lining"||k==="nosing"){
      const m=terrain.nav.metro.find(d=>candidates.some(c=>c.id===d.way));
      if(m)put("a","Metro · acceso "+m.ref+" · nodo "+m.node,"https://www.openstreetmap.org/node/"+m.node);
      p("Conexión cartográfica. Ancho, profundidad y peldaños estimados. Sin acceso al interior.");
    }
    if(!central && k==="flight")p("Escalera OSM 159710317. Sentido de subida registrado. Ancho, altura y 30 peldaños ilustrativos. Sin acceso interior verificado.");
    if(k==="steps")p("Escalera registrada. Marcas ilustrativas. Sin cotas ni acceso interior verificados.");
    if(central && ["viaduct","parapet","girder","ramp","passage","cheek","handrail","lip","portal","tread","riser"].includes(k))p("Ensayo de desniveles. Geometría y alturas estimadas. No acredita acceso público.");
    if(!central && (k==="viaduct" || k==="parapet"))p("Viaducto peatonal OSM. Altura de ensayo de 5 m sobre los extremos. Escalera al oriente. Acceso al edificio sin verificar.");
    p("UTM 19S · "+Math.round(x+scene.origin[0])+" E · "+Math.round(scene.origin[1]-z)+" N");
    if(terrain)p("Cota del modelo · "+(datum+y).toFixed(1)+" m aprox.");
    if(terrain && !(central && ["viaduct","flight","bridge","metro","nosing"].includes(k)) && walkHere && !document.body.classList.contains("walking") && shown("bridge") && shown("buildings") &&
       ["viaduct","flight","metro","nosing","steps","land","bridge","road","major","walk","park","stripe","cycle"].includes(k)) {
      const button=put("button","Caminar desde aquí");
      button.onclick=()=>{
        if(walkHere({x,z,upper:k==="viaduct"||k==="flight",yaw:Math.atan2(view[3]-view[0],view[2]-view[5])})) dialog.close();
        else {button.textContent="Sin apoyo seguro en el modelo";button.disabled=true;}
      };
    }
    if(k==="land")p(central?"Terreno estimado a partir de GEDTM30.":terrain?"Terreno suavizado y ajustado junto al río.":"Plano de referencia sin altimetría.");
    if(central && ["river","bridge"].includes(category(k)))p("Cauce y pasos estimados desde ejes OSM y terreno. Sin cotas de ingeniería.");
    if(!central && category(k)==="river" && terrain){
      p("Perfil longitudinal adaptado de las figuras 22, 29 y 35. Fuera de cobertura se supone una caída de 12 m/km. Ancho y taludes ilustrativos. El agua se dibuja 35 cm sobre el lecho.");
      put("a","INH · MOP · DOH, 2017 · Kimen",report);
    }
    if(!central && category(k)==="bridge" && terrain){
      const name=({14810222:"Padre Letelier",20946920:"Suecia",23476839:"Los Leones"})[candidates[0]?.id];
      p(name?"Correspondencia propuesta con "+name+" de la tabla 3. Rasante interpolada en tres puntos. Ancho y pretiles estimados.":"Geometría esquemática. No se asignó una rasante medida a esta vía.");
      put("a","INH · MOP · DOH, 2017 · Tabla 3",report);
    }
    if(category(k)==="canal" && k!=="canal")p("Sección ilustrativa de 7 m. El nivel estimado baja hasta el perfil del Mapocho. Sin levantamiento hidráulico.");
    if(candidates[0]?.id===1192569135)p("Eje visual desplazado hasta 1,75 m para dejar libre el acceso A. Ubicación de la solera sin verificar.");
    if(["walk","major","road","canal"].includes(k))p("Ancho visual de referencia · "+(terrain?.nav.widths?.[candidates[0]?.id]??width[k]*2)+" m. No acredita acceso peatonal.");
    if(candidates.length) {
      heading("Vías candidatas por proximidad");
      p("La cercanía al eje o polígono no confirma la identidad.");
      for(const c of candidates.slice(0,5)){
        const line=p((title[c.k]||c.k)+" · "+c.d.toFixed(1)+" m");
        osm(c.id);
        read("data/"+area+(historical?"/2024":"")+"/tags.json").then(tags=>{
          if(tags[c.id])line.textContent+=" · "+Object.entries(tags[c.id]).map(([a,b])=>a+"="+b).join(" · ");
        }).catch(()=>line.textContent+=" · etiquetas no disponibles");
      }
    }
    if(!central && ["walk","road","major","park"].includes(k)){
      const out=p("");
      read("data/costanera/2024/selectors.json").then(roles=>{
        const near=roles.filter(r=>Math.hypot(r.x-x,r.z-z)<15);
        if(!near.length)return;
        out.textContent="Veredas de 2024 a menos de 15 m · "+near.length+" observaciones, "+
          near.filter(r=>r.state==="proposal").length+" con propuesta de correspondencia en 2026. Consulta Capas → Historial peatonal.";
      }).catch(()=>{out.textContent="Sin comparación histórica disponible.";});
    }
    sources();
  }
  return {building, transit, point, setWalk:fn=>{walkHere=fn;}};
}
