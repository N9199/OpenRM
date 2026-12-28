// Read projected positions from stdin. Only aggregate counts leave this process.
import {readFileSync} from "node:fs";
import {groundIndex} from "../../viewer/ground.js";
const points=JSON.parse(readFileSync(0,"utf8"));
const file=k=>readFileSync(new URL("../terrain/generated/centro/"+k,import.meta.url));
const nav=JSON.parse(file("GEDTM30.nav.json"));
const scene=JSON.parse(file("scene.json"));
const bytes=file("GEDTM30.heights");
const heights=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.length/4);
for(const trial of [false,true]){
  const n=structuredClone(nav);
  if(!trial){
    delete n.groundSolids[37356526];
    delete n.courtWalls;
  }
  const grid=groundIndex({nav:n,heights},scene.buildings);
  const accepted=points.filter(([x,z])=>grid.place(x,z)).length;
  console.log(trial?"trial":"previous",accepted,"of",points.length);
}
