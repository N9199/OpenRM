import {capture} from './capture.js';
import {openPhoto} from './heif.js';

// Only the worker receives the reduced pixels. No fetch, upload or service worker.
const levels=Number(new URLSearchParams(location.search).get('sparse'));
const sparse=levels===1||levels===2||levels===3;
const root=document.body.attachShadow({mode:'open'});
document.title='Relieve · Observaciones locales';
root.innerHTML=`<style>
:host{display:block!important;overflow:auto!important;position:fixed;inset:0;background:#f6f4ec;color:#193938;font:16px/1.55 system-ui}
main{max-width:640px;margin:5vh auto;padding:20px}button,input{font:inherit;max-width:100%;margin:6px 0;padding:9px;border-radius:8px;border:1px solid #93aaa3;background:white;color:inherit}button:disabled{opacity:.45}h1{line-height:1.1}b{color:#146952}progress{width:100%;accent-color:#146952}small{display:block;margin:16px 0}
</style><main><b>OPENRM　 /　 ENSAYO LOCAL</b><h1>Observaciones de arquitectura</h1>
<p>Elige fotos de un mismo recorrido. Cada foto se procesa por separado a 640 px. No se envían imágenes. Safari debe poder abrir el formato original.</p>
<input type=file accept="image/*,.heic,.heif" multiple>
<div><button id=run>Procesar una</button> <button id=more>Procesar hasta 4</button> <button id=pause>Pausar</button></div>
<progress max=1 value=0></progress><p id=msg aria-live=polite></p>
<small>Se guardan en este navegador trazos, dimensiones, focal equivalente si existe y una huella local para evitar duplicados. Al volver, selecciona las mismas fotos. El navegador puede eliminar datos locales. Los trazos pueden identificar lugares.</small>
<button id=save>Guardar copia privada</button> <button id=clear>Borrar datos locales</button>
<p>La copia incluye todas las observaciones guardadas, sin huellas, nombres, fechas, coordenadas ni imágenes. No la publiques.</p></main>`;
if(sparse){
 if(levels===2)root.querySelector('small').prepend('El modo adaptativo añade zonas de apariencia de baja resolución. ');
 root.querySelector('h1').textContent='Rasgos compartidos · '+(levels===2?'adaptativo':levels===1?280:600);
 root.querySelector('small').prepend('Incluye descriptores que permiten vincular fotos y reconocer lugares. Esta colección privada se guarda y borra por separado. ');
}
const $=s=>root.querySelector(s), input=$('input');
let stop=false,busy=true,offset=0;
function state(){
 for(const s of ['#run','#more'])$(s).disabled=busy||offset>=input.files.length;
 $('#pause').disabled=!busy;input.disabled=busy;
 $('#save').disabled=$('#clear').disabled=busy;
 $('progress').max=input.files.length||1;$('progress').value=offset;
}
state();
const db=await new Promise((resolve,reject)=>{
 const r=indexedDB.open(sparse?'openrm-sparse-1-'+levels:'openrm-geometry-1',1);
 r.onupgradeneeded=()=>r.result.createObjectStore('frames');
 r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);
}).catch(()=>null);
function store(action,write=false){
 return new Promise((resolve,reject)=>{
   const tx=db.transaction('frames',write?'readwrite':'readonly');
   const req=action(tx.objectStore('frames'));
   tx.oncomplete=()=>resolve(req.result);
   tx.onabort=()=>reject(tx.error);
 });
}
async function status(text=''){
 const n=await store(s=>s.count());
 $('#msg').textContent=text+' · '+n+' guardadas en este dispositivo.';
 state();
}
function scan(image,worker){
 return new Promise((resolve,reject)=>{
   worker.onmessage=e=>e.data.error?reject(Error('Análisis fallido')):resolve(e.data.record);
   worker.onerror=()=>reject(Error('No se pudo iniciar el análisis'));
   worker.postMessage({levels,width:image.width,height:image.height,data:image.data},[image.data.buffer]);
 });
}
async function one(file,worker){
 if(!file.size||file.size>48*1024*1024)throw Error('Tamaño no compatible');
 const bytes=await file.arrayBuffer();
 const key=await crypto.subtle.digest('SHA-256',bytes);
 if(await store(s=>s.count(key)))return 'Ya procesada';
 const {eq}=capture(bytes);
 if(stop)return;
 const photo=await openPhoto(file,bytes);
 const canvas=document.createElement('canvas');
 let image;
 try{
   const {width:w,height:h}=photo;
   const ratio=Math.min(1,640/Math.max(w,h));
   canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
   const g=canvas.getContext('2d');
   g.drawImage(photo.image||photo,0,0,canvas.width,canvas.height);
   image=g.getImageData(0,0,canvas.width,canvas.height);
 }finally{photo.close();canvas.width=canvas.height=1}
 const record=await scan(image,worker);
 if(eq>=8&&eq<=400)record.eq=eq;
 await store(s=>s.put(record,key),true);
 return 'Guardada';
}
async function run(count){
 if(busy)return;
 stop=false;busy=true;state();
 let worker,failed=0;
 try{
   worker=new Worker(new URL(sparse?'./sparse-worker.js':'./scan-worker.js',import.meta.url),{type:'module'});
   while(!stop&&!document.hidden&&offset<input.files.length&&count-->0){
     $('#msg').textContent='Foto '+(offset+1)+' de '+input.files.length;
     try{if(!await one(input.files[offset],worker))break}
     catch{failed++}
     offset++;state();
     await new Promise(r=>setTimeout(r,0));
   }
   await status((stop?'Pausa. ':'')+offset+' de '+input.files.length+' revisadas. Fallos en esta tanda: '+failed);
 }catch{$('#msg').textContent='Sin acceso al almacenamiento o al módulo local. Vuelve a seleccionar las fotos.'}
 finally{worker?.terminate();busy=false;state()}
}
if(db&&crypto.subtle){
 input.onchange=()=>{offset=0;state()};
 $('#run').onclick=()=>run(1);$('#more').onclick=()=>run(4);
 $('#pause').onclick=()=>{stop=true};
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop=true});
 $('#clear').onclick=async()=>{
   if(!confirm('¿Borrar todas las observaciones locales de este ensayo?'))return;
   await store(s=>s.clear(),true);offset=0;await status('Datos eliminados');
 };
 $('#save').onclick=async()=>{
   const records=await store(s=>s.getAll());
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob([JSON.stringify({schema:sparse?'openrm.sparse.1':'openrm.lines.1',records})],{type:'application/json'}));
   a.download='observaciones-privadas.json';a.click();
   setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 };
 busy=false;await status('Listo');
}else{busy=true;state();$('#msg').textContent='Se necesita almacenamiento local y un contexto seguro.'}
