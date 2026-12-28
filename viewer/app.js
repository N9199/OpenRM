import {transitMarkers} from "./transit.js";
import {tileMesh} from "./tiles.js";
import {keyboardPan} from "./pan.js";
import {exterior} from "./shell.js";
import { snapshot, historical, central, asset } from "./snapshots.js";
import { inspector } from "./evidence.js";
import { pedestrian } from "./walk.js";
import { layers, shown, pointLayers } from "./layers.js";
import * as T from "../vendor/three.module.min.js";
import { OrbitControls } from "../vendor/OrbitControls.js";
import { resolve, visible, colors, applyTemporal, applyField } from "./model.js";
const $ = (id) => document.getElementById(id);
const data = await snapshot();
if(historical)document.querySelector("footer span").textContent="01 ENE 2024 · Archivo OSM · Plano";
const rows = shown("buildings") ? visible(data.buildings) : [];
let mountLayers;
if(central){
  $("tower").textContent="Baquedano";
  $("river").textContent="Bellas Artes";
  $("home").textContent="Santa Lucía";
  document.title="Relieve · Santiago Centro";
  document.querySelector("h1").textContent="Santa Lucía–Lastarria";
  document.querySelector("footer span").textContent="25 DIC 2026 · 2 × 2 km · Ensayo";
}
const key = (central?"openrm:centro:":"openrm:CO:") + data.release;
let selected,
  edits = {},
  evidence = false,
  evening = false;
try {
  edits = JSON.parse(localStorage.getItem(key)) || {};
} catch {}
const canvas = document.createElement("canvas");
$("world").append(canvas);
let render, reset, pick, locate, infoForPoint;
const initialWay = Number(
  new URLSearchParams(location.hash.slice(1)).get("way"),
);
let terrain,plan;
if (canvas.getContext("webgl2", { antialias: true })) {
  const model = central?"GEDTM30":new URLSearchParams(location.search).get("terrain");
  if (model && !historical) {
    try {
      terrain = await (await import("../experiments/terrain/surface.js")).load(model, data);
    } catch (err) {
      console.warn("No se pudo cargar el relieve", err);
      document.querySelector("header b").textContent = "Sin relieve";
    }
  }
  if(rows.length){
    const url=central?asset("shell.json"):new URL("../experiments/terrain/generated/shell-"+data.release+".json",import.meta.url);
    const response=await fetch(url);
    if(response.ok)plan=await response.json();
    if(plan?.release!==data.release)plan=null;
    if (central && shown("temporal")) applyTemporal(rows,plan?.temporal);
    if(central && terrain && plan)applyField(rows,plan,terrain.bases);
    if(!plan)console.warn("Sin partición de fachadas, usando volúmenes originales");
  }
  await init3D();
}
else initMap();

async function init3D() {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, logarithmicDepthBuffer:true });
  renderer.setPixelRatio(Math.min(1.6, devicePixelRatio));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(44, 1, 1, 6000);
  if(central && terrain && plan && new URLSearchParams(location.search).get("plaza")==="1" && shown("walk") && shown("buildings")){
    const {excavate,plazaModel,drawPlaza}=await import("./plaza.js");
    terrain.plaza=plazaModel(terrain.sample,shown("supports")?plan.trialColumns:[]);
    terrain.surface=excavate(terrain.surface,terrain.ranges,terrain.plaza);
    drawPlaza(T,scene,terrain.plaza);
  }
  const markers=historical?[]:await transitMarkers(T,scene,terrain,data.release,pointLayers).catch(err=>{
    console.warn(err);
    $("hint").dataset.failed="transit";
    return [];
  });
  canvas.dataset.markers=markers.length;
  let streetTriangles=0;
  if(!historical && pointLayers.includes("street")){
    try{
      const {streetObjects}=await import("./street.js");
      const street=await streetObjects(T,scene,terrain,data.release,data.buildings);
      canvas.dataset.street=street.count;
      streetTriangles=street.triangles;
    }catch(error){console.warn(error);$("hint").dataset.failed="street";}
  }
  function symbolHit(ray){
    return ray.intersectObjects(markers.filter(m=>m.visible))
      .filter(h=>h.object.userData.point.kind==="bus" ? Math.abs(h.uv.x-0.5)<0.45 : Math.hypot(h.uv.x-0.5,h.uv.y-0.5)<0.5)
      .sort((a,b)=>b.object.renderOrder-a.object.renderOrder||a.distance-b.distance)[0];
  }
  const controls = new OrbitControls(camera, canvas);
  const view = () => [...camera.position.toArray(), ...controls.target.toArray()];
  const restore = values => {
    controls.enabled=true;
    camera.near=1; camera.updateProjectionMatrix();
    camera.position.fromArray(values);
    controls.target.fromArray(values,3);
    controls.update(); draw();
  };
  const pose = values => {
    if (controls.enabled) stopPan();
    controls.enabled=false;
    camera.near=0.20; camera.updateProjectionMatrix();
    camera.position.fromArray(values);
    controls.target.fromArray(values,3);
    camera.lookAt(controls.target);
    draw();
  };
  const info = inspector(data,terrain,rows,edits,plan,(u,v)=>{
    const ray=new T.Raycaster();
    camera.updateMatrixWorld();
    ray.setFromCamera({x:u/camera.aspect,y:v},camera);
    const symbol=symbolHit(ray),wall=ray.intersectObject(blocks)[0];
    const hit=symbol && symbol.object.material.depthTest && wall?.distance<symbol.distance?wall:symbol||wall;
    if(hit?.object.isSprite)return {point:hit.object.userData.point,distance:hit.distance};
    if(hit)return {row:hit.object.userData.rows[hit.faceIndex],distance:hit.distance};
  });
  infoForPoint=info.transit;
  $("record").onclick=()=>info.building(selected);
  $("record").hidden=false;
  mountLayers = () => layers(terrain?.model, view, restore,
    pedestrian({scene:data,terrain,view,pose,restore,info}), info.point);
  controls.maxPolarAngle = Math.PI - 0.01;
  controls.maxDistance = central?3800:2300;
  controls.minDistance = 22;
  controls.screenSpacePanning = false;
  // OrbitControls still owns capture, panning, pinch zoom and Alt-drag orbit.
  // For a plain drag, turn the sight line around the eye instead of moving it.
  const pointers = new Map();
  const offset = new T.Vector3();
  const polar = new T.Spherical();
  canvas.addEventListener("pointerdown", e => {
    if (!controls.enabled) return;
    const look = e.button === 0 && !e.altKey && !e.shiftKey && !e.ctrlKey && !e.metaKey;
    pointers.set(e.pointerId, {x:e.clientX, y:e.clientY, look});
    controls.enableRotate = !look || pointers.size > 1;
    if (e.altKey && e.button === 0) {
      // Retain the original orbit horizon limit unless already looking up.
      controls.maxPolarAngle = Math.max(Math.PI * 0.486, controls.getPolarAngle());
    }
  });
  canvas.addEventListener("pointermove", e => {
    const point = pointers.get(e.pointerId);
    if (!point || !controls.enabled) return;
    controls.enableRotate = !point.look || pointers.size > 1;
    const dx = e.clientX - point.x, dy = e.clientY - point.y;
    point.x = e.clientX;
    point.y = e.clientY;
    if (!point.look || pointers.size !== 1 || (!dx && !dy)) return;
    const radians = (e.pointerType === "touch" ? -1 : 1) * Math.PI / canvas.clientHeight;
    polar.setFromVector3(offset.subVectors(camera.position, controls.target));
    polar.theta -= dx * radians;
    polar.phi = T.MathUtils.clamp(polar.phi - dy * radians, 0.00001, controls.maxPolarAngle);
    controls.target.copy(camera.position).sub(offset.setFromSpherical(polar));
    controls.update();
  });
  function releasePointer(e) {
    pointers.delete(e.pointerId);
    // Let OrbitControls reset its two-finger gesture when one finger lifts.
    controls.enableRotate = true;
    controls.maxPolarAngle = Math.PI - 0.01;
  }
  canvas.addEventListener("pointerup", releasePointer);
  canvas.addEventListener("pointercancel", releasePointer);
  window.addEventListener("blur", () => {
    pointers.clear();
    controls.enableRotate = true;
    controls.maxPolarAngle = Math.PI - 0.01;
  });

  const sun = new T.DirectionalLight(0xffefd6, 2.15);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {
    left: -990,
    right: 990,
    top: 990,
    bottom: -990,
    near: 20,
    far: 3600,
  });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = 0.42;
  const sky = new T.HemisphereLight(0xe0f4ff, 0xe2c9af, 1.85);
  scene.add(sky, sun);
  const layer = new T.Group();
  scene.add(layer);
  const V = (x, y, z) => new T.Vector3(x, y, z);
  // A single surface batch and a selectable building batch.
  function batch() {
    const pos = [],
      rgb = [],
      owners = [], reveals=[];
    function tri(a, b, c, col, owner, reveal=false) {
      pos.push(...a, ...b, ...c);
      let color = new T.Color(col);
      for (let n = 0; n < 3; n++) rgb.push(color.r, color.g, color.b);
      if (owner) {owners.push(owner); reveals.push(+reveal,+reveal,+reveal);}
    }
    function polygon(p, h, col, row) {
      const q = p.map(([x, z]) => new T.Vector2(x / 10, z / 10));
      const [base, bottom] = (row && terrain?.bases[row[0]]) || [0, 0];
      const roof = q.map((v) => [v.x, h + base, v.y]);
      for (const [a, b, c] of T.ShapeUtils.triangulateShape(q, []))
        tri(roof[a], roof[b], roof[c], col, row);
      if (!row) return;
      for (let j = 0; j < q.length; j++) {
        let a = roof[j],
          b = roof[(j + 1) % q.length],
          c = [a[0], bottom, a[2]],
          d = [b[0], bottom, b[2]];
        tri(c, d, b, col, row);
        tri(c, b, a, col, row);
      }
    }
    function strip(p, width, y, color) {
      for (let i = 1; i < p.length; i++) {
        const [x, z] = p[i - 1].map((v) => v / 10),
          [u, v] = p[i].map((v) => v / 10);
        const len = Math.hypot(u - x, v - z);
        if (!len) continue;
        const dx = (u - x) / len,
          dz = (v - z) / len,
          r = width / 2;
        const at = (d, s) => [
          x + d * dx + s * r * dz,
          y,
          z + d * dz - s * r * dx,
        ];
        const a = at(-0.25, 1),
          b = at(-0.25, -1),
          c = at(len + 0.25, -1),
          d = at(len + 0.25, 1);
        tri(a, b, c, color);
        tri(c, d, a, color);
      }
    }
    function mesh(walls) {
      const geo = new T.BufferGeometry();
      geo.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
      geo.setAttribute("color", new T.Float32BufferAttribute(rgb, 3));
      if (walls && reveals.length) geo.setAttribute("passageFace",new T.Uint8BufferAttribute(reveals,1));
      geo.computeVertexNormals();
      const mat = new T.MeshLambertMaterial({
        vertexColors: true,
        side: T.DoubleSide,
      });
      if (walls)
        mat.onBeforeCompile = (shader) => {
          shader.vertexShader =
            "attribute float passageFace; varying float blankWall; varying vec3 point;\n" +
            shader.vertexShader.replace(
              "#include <begin_vertex>",
              "#include <begin_vertex>\n point=position; blankWall=passageFace;",
            );
          shader.fragmentShader =
            "varying float blankWall; varying vec3 point;\n" +
            shader.fragmentShader.replace(
              "#include <color_fragment>",
              `#include <color_fragment>
 if(abs(dot(normalize(cross(dFdx(point), dFdy(point))),vec3(0.,1.,0.)))<.2){
 float y=point.y/3.6;
 vec3 wallNormal=normalize(cross(dFdx(point), dFdy(point)));
 float x=(abs(wallNormal.x)>abs(wallNormal.z)?point.z:point.x)/2.8;
 float clear=1.-smoothstep(.08,.45,max(fwidth(x),fwidth(y)));
 vec2 w=max(fwidth(vec2(x,y)),vec2(.001));
 vec2 pane=1.-smoothstep(vec2(.40,.35)-w,vec2(.40,.35)+w,abs(fract(vec2(x,y))-.5));
 float windowMask=pane.x*pane.y*(1.-blankWall);
 diffuseColor.rgb *= mix(vec3(.78,.86,.92),mix(vec3(1.),vec3(.32,.55,.66),windowMask),clear);
 }`,
            );
        };
      const obj = new T.Mesh(geo, mat);
      obj.castShadow = walls;
      obj.receiveShadow = !walls;
      obj.userData.rows = owners;
      return obj;
    }
    return { strip, polygon, mesh, tri };
  }
  let ground;
  if (terrain) {
    const { surface } = terrain;
    const pos = new Float32Array(surface.length * 3 / 4);
    const rgb = new Float32Array(pos.length);
    for (let i = 0, j = 0; i < surface.length; i += 12, j += 9) {
      pos.set(surface.subarray(i, i + 9), j);
      const color = surface.subarray(i + 9, i + 12);
      for (let k = 0; k < 9; k += 3) rgb.set(color, j + k);
    }
    const geo = new T.BufferGeometry();
    geo.setAttribute("position", new T.BufferAttribute(pos, 3));
    geo.setAttribute("color", new T.BufferAttribute(rgb, 3));
    geo.computeVertexNormals();
    const surfaceMesh = new T.Mesh(geo, new T.MeshLambertMaterial({
      side: T.DoubleSide, vertexColors: true,
    }));
    surfaceMesh.receiveShadow = true;
    ground = tileMesh(T, surfaceMesh);
  } else {
    const base = batch();
    const edge=(data.radius||750)*10;
    base.polygon(
      [
        [-edge, -edge],
        [edge, -edge],
        [edge, edge],
        [-edge, edge],
      ],
      -0.5,
      "#e3ddce",
    );
    const style = {
      road: [7, 0.1, "#94a4ab"],
      major: [12, 0.2, "#7d8d98"],
      walk: [2.3, 0.35, "#fff6da"],
      canal: [7, 0.42, "#48adbe"],
      river: [34, 0.5, "#319eaf"],
      bridge: [11, 0.7, "#8c939a"],
    };
    let streets;
    if(!historical && !central){
      const url=new URL("../experiments/terrain/generated/streets.json",import.meta.url);
      url.searchParams.set("v",new URL(import.meta.url).searchParams.get("v")||data.release);
      try{
        const response=await fetch(url);
        if(response.ok)streets=await response.json();
      }catch(error){console.warn(error);}
      for(const [kind,faces] of Object.entries(streets||{})){
        if(!shown(kind))continue;
        const [,y,color]=style[kind]||[0,0.32,"#fafafa"];
        for(const face of faces)base.tri(...face.map(([x,z])=>[x/100,y,z/100]),color);
      }
    }
    for (const [k, p] of data.ground) {
      if(streets?.[k])continue;
      if (!shown(k)) continue;
      if (k === "park") base.polygon(p, -0.3, "#96bc83");
      else {
        if (k === "river") base.strip(p, 49, -0.1, "#b2aa91");
        base.strip(p, ...style[k]);
        if (k === "major" || k === "bridge")
          base.strip(p, 0.42, style[k][1] + 0.04, "#ffdd98");
      }
    }
    ground = tileMesh(T, base.mesh(false));
  }
  scene.add(ground);
  let blocks, pending;
  // Pointer events may arrive much faster than the display refresh rate.
  function requestDraw() {
    if (pending == null) pending = requestAnimationFrame(draw);
  }
  function draw() {
    if (pending != null) cancelAnimationFrame(pending);
    pending = null;
    const overhead=controls.enabled && camera.position.y-controls.target.y>55;
    for(const m of markers){
      m.position.copy(!overhead && m.userData.sign || m.userData.anchor);
      const range=camera.position.distanceTo(m.position);
      m.visible=controls.enabled || range<115;
      m.material.depthTest=!overhead;
      const size=(m.userData.point.kind==="metro"?38:34)*range/(camera.projectionMatrix.elements[5]*innerHeight/2);
      m.scale.setScalar(Math.max(0.45,size));
    }
    renderer.render(scene, camera);
    canvas.dataset.triangles = renderer.info.render.triangles;
    canvas.dataset.draws = renderer.info.render.calls;
  }
  render = () => {
    if (blocks) {
      layer.remove(blocks);
      for(const part of blocks.children) part.geometry.dispose();
      blocks.userData.material.dispose();
    }
    const batch3 = batch(), palette=new Map();
    for (const row of rows) {
      const [h, type] = resolve(row, edits);
      let c = evidence
        ? colors[type]
        : h >= 100
          ? "#63a2b7"
          : h >= 45
            ? "#abccd3"
            : ["#ead1af", "#f1dbce", "#f4ede0", "#ded7cb"][row[0] % 4];
      palette.set(row,row===selected?"#ff6038":c);
      if(!plan)batch3.polygon(row[4],h,palette.get(row),row);
    }
    if(plan)exterior(plan,terrain?.plaza?rows.filter(row=>row[0]!==1180651089):rows,terrain?.bases,edits,
      (a,b,c,row,finish,reveal)=>batch3.tri(a,b,c,
        finish && !evidence && row!==selected ? finish : palette.get(row),row,reveal),
      central && shown("aerial"));
    blocks = tileMesh(T, batch3.mesh(true));
    canvas.dataset.totalTriangles = ground.userData.triangles + blocks.userData.triangles + markers.length*2 + streetTriangles;
    layer.add(blocks);
    scene.background = new T.Color(evening ? "#edb69e" : "#c8e0e7");
    scene.fog = new T.FogExp2(scene.background, evening ? 0.00072 : 0.00036);
    sun.position.set(-900, evening ? 420 : 1500, 700);
    sun.color.set(evening ? 0xff9b56 : 0xffefd6);
    sky.intensity = evening ? 1 : 1.55;
    renderer.shadowMap.needsUpdate = true;
    draw();
  };
  function resize() {
    renderer.setSize(innerWidth, innerHeight);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    draw();
  }
  addEventListener("resize", resize);
  controls.addEventListener("change", requestDraw);
  const views = {
    canal: [[-225,123,-134],[-225,0,-144]],
    tobalaba: [[303,94,3],[303,18,-5]],
    home: [
      [-620, 510, 660],
      [-10, 80, -110],
    ],
    river: [
      [-590, 162, 205],
      [-208, 22, -206],
    ],
    tower: [
      [405, 228, 186],
      [-67, 146, -184],
    ],
    plan: [
      [0, 1150, 0.1],
      [0, 0, 0],
    ],
  };
  if (terrain) views.river = [terrain.river.slice(0, 3), terrain.river.slice(3)];
  if(central)Object.assign(views,{
    home:[[-798,305,743],[-476,26,434]],
    river:[[-291,185,132],[-541,22,-67]],
    tower:[[24,220,-198],[354,23,83]],
    plan:[[0,1700,0.1],[0,0,0]],
    teatro:[[161,92,19],[122,5,-37]],
    bustamante:[[574,99,455],[544,15,367]],
    racamalac:[[920,109,-114],[821,13,-194]],
    eyzaguirre:[[-55,30,443],[-47,12,456]],
    victoria:[[-394,39,407.45],[-394,13,407.4]],
    gam:[[-126,39,410],[-161,16,371]],
    cancha:[[35,45,516],[14,11,487]],
    fau:[[65,108,711],[34,6,628]],
    sanborja:[[-181,85,550],[-123,14,481]],
    uc:terrain?.plaza?[[-121,34,462],[-136,13,454]]:[[-157,78,574],[-218,38,522]],
    arrieta:[[485,21,521],[479,21,496]],
    manterola:[[894,39,-425],[874,39,-405]],
    pasarela:[[-125,16,448],[-104,15,462]],
    muros:[[-245,31,404],[-234,16,423]],
    miraflores:[[-726.95,14,360],[-731,15,332]],
    borjasur:[[24,155,904],[24,4,902]],
    lira:[[-303,58,699],[-310,13,646]],
    cristobal:[[0,110,750],[525,100,-890]],
    lastarria:[[-76,158,560],[-278,18,306]],
    bellavista:[[580,196,17],[239,21,-304]]
  });
  reset = (id) => {
    const [from, to] =
      !central && id === "tower" && innerWidth <= 740
        ? [
            [704, 290, 421],
            [-67, 38, -184],
          ]
        : views[id];
    if(id==="plan")from[1]=Math.min(3600,(data.radius||750)*1.55/Math.min(1,camera.aspect));
    camera.position.set(...from);
    controls.target.set(...to);
    controls.update();
  };
  locate = (x, z, h, base = 0) => {
    const distance = Math.max(140, h * 2.5);
    camera.position.set(
      x - distance * 0.56,
      base + h / 2 + distance * 0.6,
      z + distance * 0.7,
    );
    controls.target.set(x, base + h / 2, z);
    controls.update();
  };
  const ray = new T.Raycaster();
  pick = (x, y) => {
    camera.updateMatrixWorld();
    ray.setFromCamera(
      { x: (2 * x) / innerWidth - 1, y: 1 - (2 * y) / innerHeight },
      camera,
    );
    const symbol=symbolHit(ray);
    if(symbol && !symbol.object.material.depthTest)return symbol.object.userData.point;
    const wall=ray.intersectObject(blocks)[0];
    const hit=symbol && (!wall||symbol.distance<wall.distance)?symbol:wall;
    if(hit?.object.isSprite){
      if(ray.intersectObject(ground)[0]?.distance<hit.distance)return;
      return hit.object.userData.point;
    }
    return hit && hit.object.userData.rows[hit.faceIndex];
  };
  const direction = V(0, 0, 0);
  const stopPan = keyboardPan(() => controls.enabled, (forward, right, up, dt) => {
    camera.getWorldDirection(direction);
    direction.y = 0;
    direction.normalize();
    const { x, z } = direction;
    // Pan more slowly close to a building than in the city overview.
    const speed = Math.min(300, Math.max(12, camera.position.distanceTo(controls.target) * 0.28));
    direction.set(x * forward - z * right, up, z * forward + x * right).multiplyScalar(speed * dt);
    controls.target.add(direction);
    camera.position.add(direction);
    controls.update();
  });
  resize();
  $("hint").textContent =
    $("hint").dataset.failed ? "No se pudo cargar una capa opcional" :
    matchMedia("(pointer: coarse)").matches
      ? "Arrastra para mirar · Pellizca para acercar · Toca un edificio"
      : "Arrastra para mirar · Alt + arrastrar para orbitar · WASD · Q subir · E bajar";
}
function initMap() {
  locate = (x, z) => {
    view = [x, z, 320];
  };
  const ctx = canvas.getContext("2d"),
    paths = [];
  let view;
  reset = (id) => {
    view = {
      home: [0, 0, central?2100:1500],
      plan: [0, 0, 1050],
      tower: central?[660,244,520]:[-67, -184, 300],
      river: central?[-578,55,520]:[-240, -140, 530],
    }[id];
    render();
  };
  render = () => {
    canvas.width = innerWidth;
    canvas.height = innerHeight;
    paths.length = 0;
    const [cx, cz, size] = view,
      r = Math.min(innerWidth, innerHeight) / size;
    ctx.fillStyle = evening ? "#dfb898" : "#ede7d7";
    ctx.fillRect(0, 0, innerWidth, innerHeight);
    function path(p) {
      let a = new Path2D();
      for (let [x, z] of p)
        a.lineTo(
          (x / 10 - cx) * r + innerWidth / 2,
          (z / 10 - cz) * r + innerHeight / 2,
        );
      return a;
    }
    for (const [k, p] of data.ground) {
      ctx.strokeStyle = ["river", "canal"].includes(k) ? "#349daa" : "#b7bdba";
      ctx.lineWidth = (k === "river" ? 34 : k === "walk" ? 2 : 8) * r;
      if (k === "park") {
        ctx.fillStyle = "#9fc783";
        ctx.fill(path(p));
      } else ctx.stroke(path(p));
    }
    for (const row of rows) {
      const a = path(row[4]);
      paths.push([a, row]);
      ctx.fillStyle =
        row === selected
          ? "#fc6136"
          : evidence
            ? colors[resolve(row, edits)[1]]
            : "#648897";
      ctx.fill(a);
    }
  };
  pick = (x, y) =>
    paths
      .slice()
      .reverse()
      .find(([a]) => ctx.isPointInPath(a, x, y))?.[1];
  addEventListener("resize", render);
  $("hint").textContent = "Mapa 2D · WebGL 2 no disponible · Toca un edificio";
}
function inspect(row) {
  selected = row;
  history.replaceState(
    null,
    "",
    location.pathname + location.search + (row ? "#way=" + row[0] : ""),
  );
  $("panel").hidden = !row;
  const original=new URLSearchParams(location.search).has("original");
  $("form").hidden=original;
  $("undo").hidden=original;
  $("download").hidden=original;
  if (row) {
    const [id, name, mm, n] = row,
      [h, type] = resolve(row, edits);
    $("source").textContent = [
      "ALTURA OSM",
      "DESDE PISOS",
      "SUPUESTO",
      "ENSAYO LOCAL",
      "REVISADA",
      "GOOGLE 2023 · ENSAYO",
      "GÁLIBO · ENSAYO",
    ][type];
    $("name").textContent = name || (row[5] ? "Parte " : "Edificio ") + id;
    $("height").textContent = Number(h.toFixed(3)) + " m";
    $("desc").textContent =
      (mm ? mm / 1000 + " m en OSM" : "Sin altura en OSM") +
      " · " +
      (n ? n + " pisos" : "sin pisos registrados") +
      ". " +
      [
        "",
        "Se estiman 3,2 m por piso.",
        "Se muestran 7 m por defecto.",
        "Valor de prueba.",
        "Altura revisada. Consulta la ficha.",
        "Mediana estimada de Google Open Buildings Temporal v1. Sin verificar.",
        "Cubierta 1,8 m sobre el paso estimado. Sin medición de altura.",
      ][type];
    $("report").href =
      "https://github.com/N9199/OpenRM/issues/new?template=observacion.md&title=" +
      encodeURIComponent("[Observación] OSM way " + id + " · " + data.release);
    $("osm").href = "https://www.openstreetmap.org/way/" + id;
    $("metres").value = h.toFixed(1);
    $("undo").disabled = type !== 3;
  }
  render();
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(edits));
  } catch {
    $("hint").textContent = "Sin almacenamiento · Exporta antes de salir";
  }
  inspect(selected);
}
$("form").onsubmit = (e) => {
  e.preventDefault();
  edits[selected[0]] = $("metres").valueAsNumber;
  save();
};
$("undo").onclick = () => {
  delete edits[selected[0]];
  save();
};
$("download").onclick = () => {
  let a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            kind: "openrm:scenario:1",
            release: data.release,
            ...(central?{area:data.id}:{}),
            height_m_by_way: edits,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  a.download = "relieve-ensayo.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
};
$("close").onclick = () => inspect(null);
$("lens").onclick = () => {
  evidence = !evidence;
  $("lens").setAttribute("aria-pressed", evidence);
  $("legend").hidden = !evidence;
  render();
};
$("light").onclick = () => {
  evening = !evening;
  $("light").setAttribute("aria-pressed", evening);
  render();
};
let start;
canvas.addEventListener(
  "pointerdown",
  (e) => (start = e.isPrimary ? [e.clientX, e.clientY] : null),
);
canvas.addEventListener("pointerup", (e) => {
  if (start && Math.hypot(start[0] - e.clientX, start[1] - e.clientY) < 5) {
    const hit = pick(e.clientX, e.clientY);
    // A click on empty ground with no selection needlessly rebuilt every
    // building and shadow buffer, especially noticeable near the map limits.
    if(hit?.kind)infoForPoint(hit);
    else if (hit || selected) inspect(hit);
  }
  start = null;
});
for (let b of document.querySelectorAll("nav button"))
  b.onclick = () => {
    document.querySelector("nav .active").classList.remove("active");
    b.classList.add("active");
    reset(b.id);
    inspect(b.id === "tower" ? rows.find((r) => r[0] === 1179710949) : null);
  };
$(terrain && !central ? "river" : "home").click();
const preset=new URLSearchParams(location.search).get("view");
if(terrain && (central?["lastarria","bellavista","river","tower","plan","sanborja","borjasur","uc","muros","miraflores","pasarela","arrieta","manterola","lira","cristobal","teatro","bustamante","racamalac","gam","cancha","eyzaguirre","victoria","fau"]:["canal","tobalaba"]).includes(preset))reset(preset);

const linked = rows.find((row) => row[0] === initialWay);
if (linked) {
  const p = linked[4],
    center = (i) => p.reduce((a, v) => a + v[i], 0) / p.length / 10;
  locate(center(0), center(1), resolve(linked, edits)[0], terrain?.bases[linked[0]][0]);
  inspect(linked);
}

mountLayers?.();
