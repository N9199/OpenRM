import { shown } from "../../viewer/layers.js";
// Only loaded for an explicit terrain comparison.
export async function load(model, scene) {
  if (!["GEDTM30", "ANADEM"].includes(model)) throw Error("Unknown terrain");
  const central=scene.id==="centro";
  const url = new URL((central?"../../data/centro/":"./generated/") + model, import.meta.url);
  const digest=new URL(import.meta.url).searchParams.get("data");
  const retry=new URL(location.href).searchParams.has("retry");
  const fetchAsset=async ext=>{
    const response=await fetch(url+ext+(digest?"?v="+digest:""),{cache:retry?"reload":"default"});
    if(!response.ok)throw Error(model+ext+" "+response.status);
    return response;
  };
  const [meta, texture, bytes, nav] = await Promise.all([
    fetchAsset(".json").then((r) => r.json()),
    fetchAsset(".heights").then((r) => r.arrayBuffer()),
    fetchAsset(".bin").then((r) => r.arrayBuffer()),
    fetchAsset(".nav.json").then(r=>r.json()),
  ]);
  if (nav.model!==model || nav.release!==scene.release || scene.release !== meta.release || bytes.byteLength !== meta.triangles * 48 ||
      (central && (meta.id!==scene.id || meta.source!==scene.source || nav.id!==scene.id || nav.radius!==scene.radius || nav.origin.join()!==scene.origin.join())) || meta.side !== 2*(scene.radius||750)/5+1 || texture.byteLength !== meta.side ** 2 * 4)
    throw Error("Terrain and scene do not match");
  // Sample the rendering texture locally. Keep the OSM scene unchanged.
  const heights = new Float32Array(texture), n = meta.side;
  const coord = x => Math.max(0, Math.min(n - 1, x / 50 + (n - 1) / 2));
  function sample([x, z]) {
    const u = coord(x), v = coord(z);
    const i = Math.min(n - 2, Math.floor(u)), j = Math.min(n - 2, Math.floor(v));
    const row = k => heights[k*n+i] * (1-u+i) + heights[k*n+i+1] * (u-i);
    return row(j) * (1-v+j) + row(j+1) * (v-j);
  }
  const bases = {};
  for (const [id,,,,ring] of scene.buildings) {
    const h = ring.map(sample).sort((a,b) => a-b);
    const mid = Math.floor(h.length / 2);
    // Keep the roof datum stable. Sample long edges for dips between corners.
    let low = h[0];
    if (central) ring.forEach(([x,z], i) => {
      const [u,v] = ring[(i+1)%ring.length];
      const count = Math.ceil(Math.hypot(u-x,v-z)/25); // decimetres, half a texel
      for (let j=1;j<count;j++)
        low = Math.min(low, sample([x+(u-x)*j/count,z+(v-z)*j/count]));
    });
    bases[id] = [(h[mid] + h[Math.floor((h.length-1)/2)]) / 2, low - 0.6];
  }
  // Compact the disposable triangle buffer before either engine uploads it.
  const floats = new Float32Array(bytes);
  const ranges = [];
  let read = 0, write = 0;
  for (const [kind, count] of meta.ranges) {
    const end = read + count * 12;
    // Centro park triangles replace bare terrain. Hiding parks removes their tint.
    if (central && kind==="park" && !shown(kind)) {
      const sand = [225,217,197].map(v => (v/255)**2.2);
      for(let i=read;i<end;i+=12) floats.set(sand,i+9);
      ranges.push(["land",count]);
      if(write!==read) floats.copyWithin(write,read,end);
      write+=end-read;
    } else if (shown(kind)) {
      ranges.push([kind, count]);
      if (write !== read) floats.copyWithin(write, read, end);
      write += end - read;
    }
    read = end;
  }
  if (read !== floats.length) throw Error("Invalid surface ranges");
  const link = document.createElement("a");
  link.textContent = "‹ " + model + " · Fuentes · No comercial";
  link.href = new URL("./", import.meta.url);
  link.style.cssText = "display:block;font:600 12px system-ui;color:#106760;pointer-events:auto;padding:4px 0";
  if(central){
    link.textContent="‹ GEDTM30 · Ho y Hengl · CC BY 4.0";
    link.href="https://github.com/N9199/OpenRM/blob/main/docs/centro.md";
  }
  const caption = document.querySelector("#caption small");
  if (caption) caption.replaceChildren(link);
  else document.querySelector("header").append(link);
  return {
    surface: floats.subarray(0, write),
    model, bases, ranges, heights, nav, sample,
    river: [-398, 24, 39, -340, -4, -27],
  };
}
