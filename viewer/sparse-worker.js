import {extract} from './primitives.js';
import {describe,adaptiveLevels,regions} from './sparse.js';
self.onmessage=({data})=>{
  try{
    const record=extract(data);
    record.points=describe(data,data.levels===2?adaptiveLevels(record):data.levels===3?3:1);
    if(data.levels===2)record.regions=regions(data);
    self.postMessage({record});
  }catch{self.postMessage({error:true})}
};
