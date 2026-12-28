import assert from 'node:assert/strict';
import {tracker} from '../viewer/tracker.js';
import {extract} from '../viewer/primitives.js';
for(const [width,height] of [[256,192],[144,256]]){
  for(const shift of [0,1]){
    const run=tracker(extract);
    let result;
    for(let t=0;t<=120;t++){
      const data=new Uint8ClampedArray(width*height*4);
      for(let i=0;i<width*height;i++){
        const v=Math.floor(128+120*Math.sin((i%width-shift*t)*143.85+Math.floor(i/width)**2*31.1));
        data.fill(v,i*4,i*4+3);
      }
      result=run({data,width,height,time:t/30});
    }
    assert.ok(result.tracked>=10);
    assert.equal(result.held,shift?5:1);
    assert.ok(shift?result.keys>5:result.keys===1);
  }
}
