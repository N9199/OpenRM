import assert from "node:assert/strict";
import {keyboardPan} from "../viewer/pan.js";

const events = {}, frames = new Map();
let now = 0, id = 0, x = 0, y = 0, z = 0, enabled = true;
globalThis.window = {addEventListener: (k,f) => events[k]=f};
globalThis.document = {...window,querySelector:()=>null};
Object.defineProperty(globalThis,"performance",{value:{now:()=>now}});
globalThis.requestAnimationFrame = f => { frames.set(++id,f); return id; };
globalThis.cancelAnimationFrame = key => frames.delete(key);
keyboardPan(()=>enabled,(forward,right,up,dt)=>{x+=right*dt;y+=up*dt;z+=forward*dt;});
const down = (key,repeat=false)=>events.keydown({key,repeat,preventDefault(){}});
const up = key=>events.keyup({key});
function advance(ms) {
  now+=ms;
  const pending=[...frames.values()];
  frames.clear();
  for(const f of pending) f(now);
}
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,[a,b].join(" vs "));
for(const fps of [30,60,120]){
  x=y=z=0;
  down("w");
  for(let i=0;i<fps;i++){
    if(i%3===0)down("w",true);
    assert.equal(frames.size,1);
    advance(1000/fps);
  }
  up("w");
  close(z,1);
  assert.equal(frames.size,0);
  down("A");down("s");advance(50);
  close(Math.hypot(x,z-1),0.05);
  assert.ok(x<0 && z<1);
  events.blur();
  down("Q");advance(40);close(y,.04);
  down("e");advance(40);close(y,.04);
  up("q");advance(40);close(y,0);
  const [x0,z0]=[x,z];
  down("a");down("w");advance(50);
  close(Math.hypot(x-x0,y,z-z0),.05);
  assert.ok(y<0);
  events.blur();
  assert.equal(frames.size,0);
}
down("w");down("s");
const saved=z;
advance(30);close(z,saved);
up("s");advance(1000);close(z,saved+.08);
enabled=false;advance(20);
assert.equal(frames.size,0);
down("a");assert.equal(frames.size,0);
enabled=true;
document.activeElement={matches:()=>true};
down("d");assert.equal(frames.size,0);
document.activeElement=null;
down("d");now+=5;const previous=x;up("d");close(x,previous+.005);
console.log("PASS held keys, repeat, direction, frame rate, release, focus and mode changes");
