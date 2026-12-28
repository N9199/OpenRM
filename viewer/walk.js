import { crossing, groundIndex } from "./ground.js";
import { visible } from "./model.js";
import { shown } from "./layers.js";

export const crossings = new Map([[20946920,"Suecia"],[23476839,"Los Leones"],
  [14810222,"Padre Letelier"],[110768615,"Nueva Tobalaba (OSM)"],[35610253,"Nueva Tajamar (OSM)"],[159710318,"Pasarela · ensayo"],[159710317,"Escalera · Costanera"],[985856806,"Metro Tobalaba · C"],[1569689111,"Metro Tobalaba · A"],[1569689113,"Metro Tobalaba · D"],[1167248715,"Metro Los Leones · A"]]);

export function pedestrian({scene, terrain, view, pose, restore, info}) {
  const starts=scene.starts && [...scene.starts,
    [6,"Santa Lucía · escalera",-470.6,563.76,0.58],
    [7,"San Borja · pasarela",-139.6,460.25,2.47],
    [8,"San Borja · paso inferior",-6.1,559.12,-2.23],
    [9,"Carabineros de Chile",-27.5,449.6,-2.26],
    [10,"José Arrieta · bajo edificio",485,521,-0.24],
    [11,"Fernando Manterola · bajo edificio",894,-425,-2.35],
    [12,"Huérfanos · servicio, acceso sin verificar",-726.83,360.94,-.142],
    [13,"GAM · paso experimental",-142,394,-.716],
    [14,"Parque San Borja · cancha",14,511,0],
    [15,"San Borja · escalera sur",-113,491.7,-.67]
  ];
  if(starts && terrain?.plaza)starts.push([16,"U. Católica · plaza experimental",-144.27,444.15,2.41]);
  const options=starts?new Map(starts.map(([id,name])=>[id,name])):crossings;
  if(starts){
    for(const m of terrain?.nav.metro||[]){
      const name=({1180651093:"U. Católica · B",1152739832:"Santa Lucía · Norte",1152739836:"Santa Lucía · Sur",1149758394:"Bellas Artes"})[m.way];
      options.set(m.way,"Metro · "+(name||m.ref+" · "+m.way));
    }
  }
  let hint="", grid, at, yaw, pitch, previous, last, frame, dragging, stick, blocked;
  const keys=new Set();
  const host=document.createElement("div");
  host.id="pedestrian";
  document.body.append(host);
  const root=host.attachShadow({mode:"open"});
  root.innerHTML=`
    <style>
      *{box-sizing:border-box;font:600 14px system-ui;color:#123d42}
      [hidden]{display:none!important}
      #hud{position:fixed;inset:0;z-index:10;touch-action:none;user-select:none;-webkit-user-select:none}
      #bar,#bottom{position:absolute;left:12px;right:12px;display:flex;justify-content:space-between;gap:8px;align-items:center}
      #bar{top:max(12px, env(safe-area-inset-top));align-items:start}
      #bottom{bottom:max(22px, env(safe-area-inset-bottom));align-items:end}
      button,select,#walkStatus,#pad{border:0;background:#fffef7f5;box-shadow:0 2px 16px #10293126;border-radius:14px;padding:12px;min-height:44px;cursor:pointer}
      select{font-size:16px;width:min(58vw,280px)}
      #walkStatus{position:absolute;left:12px;top:calc(max(12px, env(safe-area-inset-top)) + 52px);font-size:12px;line-height:1.5;pointer-events:none;min-height:auto;padding:8px 12px}
      #walkStatus{max-width:calc(100vw - 24px)}
      #return{position:absolute;left:50%;top:34%;transform:translateX(-50%);background:#123d42;color:white;white-space:nowrap}
      #pad{border:2px solid #fff9;width:118px;height:118px;position:relative;border-radius:50%;background:#123d4277;touch-action:none}
      #pad:before{content:"▲";color:white;position:absolute;top:6px;left:51px}
      #pad:after{content:"▼";color:white;position:absolute;bottom:6px;left:51px}
      #knob{width:46px;height:46px;border-radius:50%;background:#fffef7;position:absolute;left:34px;top:34px;pointer-events:none}
      #info{background:#105853;color:white}
      #target{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);border-radius:50%;border:2px solid white;box-shadow:0 0 0 1px #164846;width:10px;height:10px;pointer-events:none}
      #credit{font-size:11px;text-align:right;max-width:51vw;background:#fffef7eb;border-radius:12px;padding:9px}
      a{font-size:11px}
      @media(max-height:450px){#walkStatus{top:62px}#bottom{bottom:8px}}
    </style>
    <div hidden id="hud" aria-label="Recorrido a pie">
      <div id="bar"><select aria-label="Inicio del recorrido">${[...options].map(([id,name])=>`<option value="${id}">${name}</option>`).join("")}</select><button id="exit">Salir</button></div>
      <div id="walkStatus"></div><div id="target"></div>
      <button id="return" hidden>↶ Volver hacia el centro</button>
      <div id="bottom">
        <div id="pad" role="group" aria-label="Arrastra para caminar o usa WASD"><span id="knob"></span></div>
        <div id="credit"><button id="info">Inspeccionar</button><br><br>
        <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap · ODbL</a><br>
        <a href="${new URL("../experiments/terrain/",import.meta.url)}">Fuentes · Uso no comercial</a></div>
      </div>
    </div>`;
  const $=s=>root.querySelector(s), hud=$("#hud"), pad=$("#pad");
  function draw(){
    const {x,y,z}=at, c=32*Math.cos(pitch);
    pose([x,y+1.65,z,x+c*Math.sin(yaw),y+1.65+32*Math.sin(pitch),z-c*Math.cos(yaw)]);
    $("#return").hidden=Math.max(Math.abs(x),Math.abs(z))<(scene.radius||750)-18;
    const state=hint || (blocked?"Desnivel o cauce · Gira":at.upper?"Pasarela · altura supuesta":at.kind==="bridge"?"Sobre el puente":"En tierra");
    const label=state+" · "+terrain.model+" · "+((scene.datum??612)+y).toFixed(1)+" m aprox.";
    if($("#walkStatus").textContent!==label) $("#walkStatus").textContent=label;
    hud.dataset.x=x.toFixed(2); hud.dataset.z=z.toFixed(2); hud.dataset.surface=at.kind;
  }
  if(starts){
    const link=$("#credit a:last-child");
    link.textContent="GEDTM30 · Ho y Hengl · CC BY";
    link.href="https://github.com/N9199/OpenRM/blob/main/docs/centro.md";
  }
  function start(){
    const id=Number($("select").value);
    if(starts?.some(r=>r[0]===id)){
      const [,name,x,z,angle]=starts.find(r=>r[0]===id);
      at=grid.place(x,z);
      if(!at){exit();return;}
      yaw=angle;pitch=id===16?-.22:id===15?.27:id===13?.02:id===1?-0.28:id===6?0.04:id===7?0.18:id===8?-0.35:-0.08;blocked=false;hint=name+" · recorrido experimental";draw();
      return;
    }
    const entry=terrain.nav.metro?.find(m=>m.way===id);
    if(entry){
      const [[x,z],[u,v]]=entry.path;
      yaw=Math.atan2(u-x,z-v);
      // A distant approach hides the treads behind the top lip on short flights.
      const approach=Math.min(2,0.4*Math.hypot(u-x,v-z));
      at=grid.place(x-approach*Math.sin(yaw),z+approach*Math.cos(yaw))||grid.place(x,z);
      if(!at){exit();return;}
      pitch=starts?-0.58:approach<1.5?-0.60:-0.41;hint="Metro · acceso "+entry.ref+" · profundidad estimada";blocked=false;draw();
      return;
    }
    if(terrain.nav.flight?.id===id){
      const {a:[x,z],b:[u,v]}=terrain.nav.flight;
      yaw=Math.atan2(u-x,z-v);
      at=grid.place(x-4*Math.sin(yaw),z+4*Math.cos(yaw));
      if(!at){exit();return;}
      pitch=0.04;hint="";blocked=false;draw();
      return;
    }
    const upper=terrain.nav.decks.find(d=>d.upper && d.id===id);
    if(upper){
      const [x,z]=upper.a, [u,v]=upper.b;
      at=grid.place((x+u)/2,(z+v)/2,true);
      if(!at){exit();return;}
      yaw=Math.atan2(x-u,v-z);pitch=-0.105;hint="";blocked=false;draw();
      return;
    }
    const spawn=crossing(scene,id,-3);
    hint="";at=grid.place(spawn.x,spawn.z);
    if(!at){exit();return;}
    yaw=spawn.yaw; pitch=-0.105; blocked=false; draw();
    $("#walkStatus").textContent="Círculo ↑ avanzar ↓ retroceder · Arrastra para mirar";
  }
  function tick(now){
    const dt=Math.min(0.08,(now-last)/1000); last=now;
    const right=+keys.has("d")-keys.has("a")+(stick?.x||0);
    const forward=+keys.has("w")-keys.has("s")-(stick?.z||0);
    const turn=+keys.has("arrowright")-keys.has("arrowleft");
    const tilt=+keys.has("arrowup")-keys.has("arrowdown");
    if(turn||tilt||right||forward) {
      yaw+=turn*dt*1.6;
      pitch=Math.max(-1.35,Math.min(1.35,pitch+tilt*dt));
      const dist=dt*(keys.has("shift")?4:1.65)/Math.max(1,Math.hypot(right,forward));
      const dx=dist*(Math.cos(yaw)*right+Math.sin(yaw)*forward);
      const dz=dist*(Math.sin(yaw)*right-Math.cos(yaw)*forward);
      const next=grid.glide(at,dx,dz);
      blocked=!!(dx||dz)&&at===next;
      at=next; hint=grid.warning(at,dx,dz); draw();
    }
    frame=requestAnimationFrame(tick);
  }
  function clear(){
    keys.clear(); dragging=stick=null; $("#knob").style.transform="";
  }
  function exit(){
    if(hud.hidden)return;
    cancelAnimationFrame(frame); clear(); hud.hidden=true;
    document.body.classList.remove("walking");
    restore(previous);
    const url=new URL(location.href);
    url.searchParams.delete("walk"); history.replaceState(null,"",url);
  }
  function enter(locationHint){
    if(!terrain || !shown("bridge") || !shown("buildings")){
      const url=new URL(location.href);
      url.searchParams.set("terrain",terrain?.model||"GEDTM30");
      const version=new URL(import.meta.url).searchParams.get("v");
      if(version)url.searchParams.set("viewer",version);
      url.searchParams.set("walk","1");
      const off=(url.searchParams.get("hide")||"").split(",").filter(k=>k && k!=="bridge" && k!=="buildings");
      if(off.length)url.searchParams.set("hide",off.join(","));
      else url.searchParams.delete("hide");
      if(url.href===location.href)location.reload();
      else location.assign(url);
      return true;
    }
    if(!hud.hidden)return;
    try {
      grid??=groundIndex(terrain,visible(scene.buildings));
    } catch(error) {
      console.warn("No se pudo iniciar el recorrido",error);
      return false;
    }
    const custom=locationHint && grid.place(locationHint.x,locationHint.z,locationHint.upper||false);
    if(locationHint && !custom)return false;
    previous=Array.from(view());
    document.body.classList.add("walking"); hud.hidden=false;
    if(custom){
      hint=grid.warning(custom,0,0);at=custom;yaw=locationHint.yaw;pitch=-0.1;blocked=false;
      if(!$("select").querySelector('[value="custom"]')){
        const opt=new Option("Punto elegido","custom");
        opt.disabled=true;$("select").add(opt);
      }
      $("select").value="custom";
      draw();
    }else{
      const requested=Number(new URLSearchParams(location.search).get("walk"));
      $("select").value=String(options.has(requested)?requested:options.keys().next().value);
      start();
    }
    last=performance.now();
    if(!hud.hidden) frame=requestAnimationFrame(tick);
    return !hud.hidden;
  }
  function drag(e){
    if(stick?.id===e.pointerId){
      const r=pad.getBoundingClientRect(), x=e.clientX-r.left-r.width/2,z=e.clientY-r.top-r.height/2;
      const d=Math.max(36,Math.hypot(x,z));
      // A thumb rarely tracks the exact centre line on a small screen.
      stick.x=Math.abs(x)<=0.22*Math.abs(z)?0:x/d;
      stick.z=Math.abs(z)<=0.22*Math.abs(x)?0:z/d;
      $("#knob").style.transform="translate("+36*stick.x+"px,"+36*stick.z+"px)";
    }else if(dragging?.pointerId===e.pointerId){
      yaw-=(e.clientX-dragging.clientX)*0.005;
      pitch=Math.max(-1.35,Math.min(1.35,pitch+(e.clientY-dragging.clientY)*0.005));
      dragging=e;blocked=false;hint=grid.warning(at,Math.sin(yaw),-Math.cos(yaw));draw();
    }
  }
  hud.onpointerdown=e=>{
    if(e.target.closest("button,select,a,#credit"))return;
    if(e.target===pad)stick={id:e.pointerId};
    else dragging=e;
    hud.setPointerCapture(e.pointerId);drag(e);
  };
  hud.onpointermove=drag;
  hud.onlostpointercapture=hud.onpointercancel=hud.onpointerup=e=>{
    if(stick?.id===e.pointerId){stick=null;$("#knob").style.transform="";}
    if(dragging?.pointerId===e.pointerId)dragging=null;
  };
  addEventListener("blur",clear);
  addEventListener("keydown",e=>{
    if(hud.hidden || document.querySelector("dialog[open]") || e.ctrlKey||e.metaKey||e.altKey)return;
    const k=e.key.toLowerCase();
    if(k==="escape"){e.stopImmediatePropagation();exit();return;}
    if(e.composedPath()[0].tagName==="SELECT" && k.startsWith("arrow"))return;
    if(["w","s","a","d","shift","arrowup","arrowdown","arrowleft","arrowright"].includes(k)){
      e.stopImmediatePropagation();e.preventDefault();keys.add(k);
    }
  },true);
  addEventListener("keyup",e=>keys.delete(e.key.toLowerCase()));
  // Mobile browsers can suppress the click immediately following a drag.
  // Consume a short touch on release and retain click for mouse and keyboard.
  function action(button, run) {
    let startTouch;
    button.onclick=run;
    button.addEventListener("touchstart", e=>{
      startTouch=e.changedTouches[0];
    },{passive:true});
    button.addEventListener("touchcancel",()=>{startTouch=null;});
    button.addEventListener("touchend", e=>{
      if(!startTouch || !e.cancelable)return;
      const end=e.changedTouches[0];
      if(end.identifier!==startTouch.identifier)return;
      e.preventDefault();
      const distance=Math.hypot(end.clientX-startTouch.clientX,end.clientY-startTouch.clientY);
      startTouch=null;
      if(distance<10)run();
    },{passive:false});
  }
  action($("#exit"),exit);
  action($("#return"),()=>{
    clear();yaw=Math.atan2(-at.x,at.z);pitch=-0.105;blocked=false;hint="";draw();
  });
  $("select").onchange=start;
  action($("#info"),()=>{clear();info.point(Array.from(view()));});
  info.setWalk(enter);
  return ()=>enter();
}
