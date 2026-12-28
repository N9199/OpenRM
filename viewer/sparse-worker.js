import {extract} from './primitives.js';
import {describe} from './sparse.js';
self.onmessage=({data})=>{
  try{
    const record=extract(data);
    record.points=describe(data,data.levels===3?3:1);
    self.postMessage({record});
  }catch{self.postMessage({error:true})}
};
