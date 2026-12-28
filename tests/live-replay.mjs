// Supply local raw RGBA frames over stdin. Export only aggregate diagnostics.
import {tracker} from '../viewer/tracker.js';
import {extract} from '../viewer/primitives.js';
import {setTimeout as sleep} from 'node:timers/promises';
const [width,height,fps]=process.argv.slice(2).map(Number);
if(![width,height,fps].every(x=>Number.isFinite(x)&&x>0)||Math.max(width,height)>256||
  !Number.isInteger(width)||!Number.isInteger(height)||Math.min(width,height)<20)
  throw Error('Expected width height fps');
const run=tracker(extract),frame=Buffer.alloc(width*height*4),times=[];
let used=0,start,zones=0,stable=0,keys=0,peak=0;
for await(const chunk of process.stdin){
  let offset=0;
  while(offset<chunk.length){
    const length=chunk.copy(frame,used,offset);
    offset+=length;used+=length;
    if(used!==frame.length)continue;
    used=0;
    start??=performance.now();
    const time=times.length/fps;
    const delay=start+1000*time-performance.now();
    if(delay>0)await sleep(delay);
    const before=performance.now();
    const r=run({data:frame,width,height,time});
    times.push(performance.now()-before);
    zones+=r.tracked;stable+=Number(r.tracked>=6);keys=r.keys;peak=Math.max(peak,r.held);
  }
}
if(used||!times.length)throw Error('Incomplete input');
const n=times.length;
times.sort((a,b)=>a-b);
console.log({frames:n,keys,peak,stable,meanZones:zones/n,p95:times[Math.floor(.95*(n-1))],
  overBudget:times.filter(x=>x>1000/fps).length,elapsedMs:performance.now()-start});
