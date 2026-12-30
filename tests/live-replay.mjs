import {relative} from '../viewer/relative.js';
// Supply local raw RGBA frames over stdin. Export only aggregate diagnostics.
import {tracker} from '../viewer/tracker.js';
import {extract} from '../viewer/primitives.js';
import {setTimeout as sleep} from 'node:timers/promises';
const [width,height,fps]=process.argv.slice(2).map(Number);
if(![width,height,fps].every(x=>Number.isFinite(x)&&x>0)||Math.max(width,height)>256||
  !Number.isInteger(width)||!Number.isInteger(height)||Math.min(width,height)<20)
  throw Error('Expected width height fps');
const states={},run=tracker(extract,relative()),frame=Buffer.alloc(width*height*4),times=[];
let pose,calibration,tracks=0;let used=0,start,zones=0,stable=0,keys=0,peak=0;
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
    times.push(performance.now()-before);pose=r.pose;calibration=r.calibration;tracks+=r.tracks||0; if(r.fit!==false)states[pose.state]=(states[pose.state]||0)+1;
    zones+=r.tracked;stable+=Number(r.tracked>=6);keys=r.keys;peak=Math.max(peak,r.held);
  }
}
if(used||!times.length)throw Error('Incomplete input');
const n=times.length;
times.shift();times.sort((a,b)=>a-b);
console.log({calibration,meanTracks:tracks/n,gates:pose.gates,losses:pose.losses,states,peakPoints:pose.peak,windows:pose.windows,frames:n,keys,peak,stable,meanZones:zones/n,p:[.5,.95,.99].map(x=>times[Math.ceil(x*times.length)-1]),
  overBudget:times.filter(x=>x>1000/fps).length,elapsedMs:performance.now()-start});
