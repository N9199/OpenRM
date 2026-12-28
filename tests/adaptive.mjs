import assert from 'node:assert/strict';
import {adaptiveLevels,regions} from '../viewer/sparse.js';
for(const [count,levels] of [[0,1],[10,3],[24,3],[25,1]]){
  assert.equal(adaptiveLevels({w:640,h:480,lines:Array(count).fill([5,1,100,1])}),levels);
}
const data=new Uint8Array(640*480*4);
for(let i=0;i<data.length;i+=4)data.set([60,130,230,255],i);
const tags=atob(regions({width:640,height:480,data}));
assert.equal(tags.length,75);
assert([...tags].every(x=>x.charCodeAt(0)===85));
