import {extract} from './primitives.js';
self.onmessage=({data})=>{
 try{self.postMessage({record:extract(data)})}
 catch{self.postMessage({error:true})}
};
