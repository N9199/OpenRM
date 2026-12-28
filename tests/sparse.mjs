import assert from 'node:assert/strict';
import {describe} from '../viewer/sparse.js';
const im={width:480,height:640,data:new Uint8Array(480*640*4)};
assert.equal(describe(im), '');
let s=13;
for(let i=0;i<im.data.length;i++){s=(Math.imul(s,1664525)+1013904223)>>>0;im.data[i]=s>>>24}
const a=atob(describe(im,1)),b=atob(describe(im,3));
assert.equal(a.length,280*28);
assert.equal(b.length,600*28);
assert(b.startsWith(a));
