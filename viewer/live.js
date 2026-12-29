import {tracker} from './tracker.js';
import {extract} from './primitives.js';

const policy=document.createElement('meta');
policy.httpEquiv='Content-Security-Policy';
policy.content="default-src 'none'; script-src 'wasm-unsafe-eval'; style-src 'unsafe-inline'; media-src blob:; worker-src blob:; connect-src 'none'; form-action 'none'; base-uri 'none'";
document.head.append(policy);
document.title='OpenRM · Escáner local';
 document.body.replaceChildren();
const root=document.body.attachShadow({mode:'open'});
root.innerHTML=`<style>
:host{display:block;min-height:100svh;background:#f5f4ed;color:#183c38;font:15px system-ui}
*{box-sizing:border-box}article{max-width:620px;margin:auto;padding:18px 14px 48px}
header,.row{display:flex;align-items:center;gap:8px}header{justify-content:space-between}
small{font-weight:700;letter-spacing:.08em;color:#12735f}h1{font-size:26px;margin:10px 0}
figure{margin:0;position:relative;background:#102e2c;border-radius:18px;height:clamp(215px,43svh,520px);overflow:hidden;display:grid;place-items:center;color:#b6dbcd;text-align:center}
video,canvas{position:absolute;width:100%;height:100%;object-fit:contain;inset:0;pointer-events:none}
p{line-height:1.45;margin:10px 0}button,select{font:600 15px system-ui;border-radius:12px;min-height:46px;border:1px solid #b3c9bd;color:inherit;background:white;padding:8px;flex:1}
#camera{background:#076350;color:white}#stop{background:#ffd0aa}button:disabled{opacity:.5}
#hint{font-weight:600}output{display:block;white-space:pre-wrap;line-height:1.6;font-variant-numeric:tabular-nums}
section{background:white;border-radius:16px;padding:14px;margin:12px 0}summary{font-weight:600;padding:8px 0}
#stats{color:#126653;font-weight:650}select{max-width:45%}.row{margin-top:8px}
</style><article><header><b>OpenRM / Laboratorio</b><small>SOLO LOCAL</small></header>
<h1>Escáner de entorno</h1>
<figure><span id="intro">Apunta a una fachada<br>o usa un video de tu dispositivo</span><video playsinline muted></video><canvas></canvas></figure>
<p id="hint" role="status">Sin audio, ubicación ni envío de imágenes.</p>
<div class="row"><button id="camera">Cámara</button><button id="file">Abrir video</button><button id="stop" disabled>Detener</button></div>
<input type="file" accept="video/*" hidden>
<div class="row"><select aria-label="Resolución preferida"><option>720p</option><option>1080p</option><option>480p</option></select><button id="sensor" disabled>Probar movimiento</button></div>
<section><output id="stats">Esperando captura</output><output id="metrics"></output><output id="motion"></output></section>
<details open><summary>Diagnóstico de este equipo</summary><output id="cap"></output><output id="gpu"></output><output id="mode"></output></details>
<p>Verde indica seguimiento entre imágenes. Amarillo indica puntos nuevos. La cobertura se mide en 24 zonas de la imagen. No mide profundidad.</p>
<p>Al detener o salir se descartan las imágenes y las líneas. Solo quedan estadísticas en esta pestaña. Para compartir resultados, detén primero la cámara.</p>
<button id="clear">Borrar resultados</button></article>`;
const $=s=>root.querySelector(s),v=$('video'),canvas=$('canvas'),overlay=canvas.getContext('2d');
const write=(id,value)=>$('#'+id).textContent=value;
const frameAPI=!!v.requestVideoFrameCallback;
async function diagnose(){
  let wasm=false;
  try{await WebAssembly.instantiate(Uint8Array.of(0,97,115,109,1,0,0,0));wasm=true}catch{}
  write('cap','Cámara '+(navigator.mediaDevices?.getUserMedia?'disponible':'no disponible')+' · '+(frameAPI?'Callback de video':'Animación')+' · WASM '+(wasm?'sí':'no'));
  let device;
  try{
    device=await (await navigator.gpu.requestAdapter()).requestDevice();
    const encoder=device.createCommandEncoder();
    const pass=encoder.beginComputePass();
    pass.setPipeline(await device.createComputePipelineAsync({layout:'auto',compute:{module:device.createShaderModule({code:'@compute @workgroup_size(1) fn main() {}'}),entryPoint:'main'}}));
    pass.dispatchWorkgroups(1);pass.end();device.queue.submit([encoder.finish()]);
    await device.queue.onSubmittedWorkDone();write('gpu','WebGPU · prueba completada');
  }catch{write('gpu','WebGPU · sin confirmar')}finally{device?.destroy()}
}
diagnose();
let current;
const scratch=document.createElement('canvas'),ctx=scratch.getContext('2d',{willReadFrequently:true});
const pct=(a,p)=>[...a].sort((x,y)=>x-y)[Math.floor((a.length-1)*p)]?.toFixed(1)??'–';
function report(s){
  const r=s.result;
  const elapsed=(performance.now()-s.start)/1000;
  const duration=s.stream?elapsed:Math.max(0,s.time);
  const source=s.fallback?'Muestreo alternativo (puede repetir imágenes)':'Callback de video';
  const status=source+' · '+s.callbacks+' avisos · '+s.repeats+' tiempos repetidos';
  if(!r){write('metrics',status+' · sin análisis');return}
  write('stats',r.tracked+'/24 zonas ('+(s.total/s.done).toFixed(1)+' promedio) · '+r.keys+' vistas clave · '+r.lines+' líneas en '+r.held+' vistas');
  write('metrics',status+'\n'+duration.toFixed(1)+' s · '+s.seen+' muestreos · '+s.done+' analizados\n'+
    s.skip+' omitidos por carga · '+s.gaps+' saltos de presentación\n'+
    'Inicio '+s.first[0].toFixed(1)+' ms · '+(s.done<2||elapsed<1?'Faltan muestras para medir rendimiento':
      (s.done/elapsed).toFixed(1)+' análisis/s · p50 / p95 sin inicio (ms) '+pct(s.times,.5)+' / '+pct(s.times,.95))+
    '\nMediana inicial / reciente (ms) '+pct(s.first,.5)+' / '+pct(s.times.slice(-30),.5));
}
function stop(reason='Sesión finalizada'){
  const s=current;
  if(!s)return;
  current=null;
  s.stream?.getTracks().forEach(t=>t.stop());
  s.worker?.terminate();
  clearInterval(s.watch);
  if(s.fallback)cancelAnimationFrame(s.id);else v.cancelVideoFrameCallback?.(s.id);
  removeEventListener('devicemotion',s.motion);
  removeEventListener('deviceorientation',s.orientation);
  v.pause();v.srcObject=null;v.removeAttribute('src');v.load();
  if(s.url)URL.revokeObjectURL(s.url);
  canvas.width=scratch.width=0;
  $('#intro').hidden=false;
  if(s.start)report(s);write('hint',reason);
  controls(false);
}
function controls(active){
  for(const q of ['#camera','#file','select','#clear'])$(q).disabled=active;
  $('#stop').disabled=!active;
  $('#sensor').disabled=true;
}
function clearResults(){
  for(const id of ['metrics','motion','mode'])write(id,'');
  write('stats','Esperando captura');
}
$('#sensor').onclick=async()=>{
  const s=current;
  $('#sensor').disabled=true;
  let m=0,o=0;
  const show=()=>write('motion','Eventos con datos · movimiento '+m+' · orientación '+o);
  s.motion=e=>{if(Number.isFinite(e.accelerationIncludingGravity?.x)&&++m%10===1)show()};
  s.orientation=e=>{if(Number.isFinite(e.beta)&&++o%10===1)show()};
  const results=await Promise.allSettled([window.DeviceMotionEvent,window.DeviceOrientationEvent].map(async C=>C&&(C.requestPermission?await C.requestPermission():'granted')));
  if(current!==s)return;
  if(results[0].value==='granted')addEventListener('devicemotion',s.motion);
  if(results[1].value==='granted')addEventListener('deviceorientation',s.orientation);
  if(results.some(r=>r.value==='granted'))show();else write('motion','Sensores sin acceso');
};
function draw(s,r){
  const w=canvas.width,h=canvas.height,n=w>=h?6:4;
  overlay.clearRect(0,0,w,h);
  overlay.strokeStyle='rgba(255,255,255,.25)';overlay.lineWidth=.45;
  for(let i=0;i<24;i++)overlay.strokeRect(i%n*w/n,Math.floor(i/n)*h*n/24,w/n,h*n/24);
  for(const [x,y,ok] of r.points){
    overlay.fillStyle=ok?'#45ffbc':'#ffbe48';overlay.strokeStyle='#103d33';
    overlay.beginPath();overlay.arc(x,y,2.4,0,7);overlay.fill();overlay.stroke();
  }
  write('hint',r.light<32?'Busca más luz':r.tracked<6?'Mantén el encuadre y reduce la velocidad':r.speed<1?'Si es seguro, cambia de posición lateralmente':'Buen seguimiento · conserva parte del encuadre');
  report(s);
}
function schedule(s){
  const cb=(_,meta)=>{
    if(current!==s)return;
    if(s.fallback&&meta)return;
    const now=performance.now();
    // A live frame callback is itself a presentation signal. Camera mediaTime
    // can stay at zero. Keep elapsed time independent from the media clock.
    if(meta){
      s.callbacks++;
      s.lastCallback=now;
      if(meta.mediaTime===s.previousTime)s.repeats++;
      s.previousTime=meta.mediaTime;
    }
    const time=s.stream?(now-s.start)/1000:(meta?.mediaTime??v.currentTime);
    const due=meta||(s.stream?now-s.sampledAt>=1000/s.rate-1:v.currentTime!==s.time);
    if(v.readyState>=2&&due){
      s.sampledAt=now;
      if(Number.isFinite(meta?.presentedFrames)&&s.last)s.gaps+=Math.max(0,meta.presentedFrames-s.last-1);
      s.last=meta?.presentedFrames;
      s.time=time;s.seen++;
      if(s.busy)s.skip++;
      else try{
        s.busy=performance.now();
        const w=scratch.width,h=scratch.height;
        ctx.drawImage(v,0,0,w,h);
        const data=ctx.getImageData(0,0,w,h).data;
        s.worker.postMessage({data,width:w,height:h,time},[data.buffer]);
      }catch{stop('No se pudo leer la imagen');return}
    }
    schedule(s);
  };
  s.id=s.fallback?requestAnimationFrame(cb):v.requestVideoFrameCallback(cb);
}
async function begin(file){
  if(current||document.hidden)return;
  const s=current={fallback:!frameAPI,callbacks:0,repeats:0,sampledAt:-Infinity,times:[],first:[],time:-1,seen:0,total:0,done:0,skip:0,gaps:0};
  controls(true);clearResults();write('hint','Preparando video…');
  try{
    const url=URL.createObjectURL(new Blob(['const run=('+tracker+')('+extract+');onmessage=e=>postMessage(run(e.data))'],{type:'text/javascript'}));
    try{s.worker=new Worker(url)}finally{URL.revokeObjectURL(url)}
    s.worker.onerror=()=>{if(current===s)stop('Error al iniciar el análisis')};
    s.worker.onmessage=({data})=>{
      if(current!==s)return;
      const elapsed=performance.now()-s.busy;
      s.busy=0;s.done++;s.result=data;s.total+=data.tracked;
      if(s.first.length<30)s.first.push(elapsed);
      if(s.done>1)s.times.push(elapsed);if(s.times.length>300)s.times.shift();
      draw(s,data);
      if(s.ended)stop('Video completado');
    };
    let mode='';
    v.muted=true;
    if(file)v.src=s.url=URL.createObjectURL(file);
    else{
      const height=parseInt($('select').value);
      const stream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:Math.round(height*16/9)},height:{ideal:height},frameRate:{ideal:30}}});
      if(current!==s){stream.getTracks().forEach(t=>t.stop());return}
      s.stream=stream;
      const t=stream.getVideoTracks()[0],cfg=t.getSettings(),cap=t.getCapabilities?.();
      s.rate=Math.min(30,cfg.frameRate||30);
      mode=' · '+(cfg.frameRate?.toFixed(1)??'?')+' fps configurados'+(cap?.height?' · alto disponible '+cap.height.min+'–'+cap.height.max:'');
      t.onended=()=>{if(current===s)stop('Cámara desconectada')};
      v.srcObject=stream;
    }
    await v.play();
    if(current!==s)return;
    const scale=256/Math.max(v.videoWidth,v.videoHeight);
    canvas.width=scratch.width=Math.round(v.videoWidth*scale);
    canvas.height=scratch.height=Math.round(v.videoHeight*scale);
    write('mode',v.videoWidth+' × '+v.videoHeight+mode+' · análisis '+canvas.width+' × '+canvas.height);
    $('#intro').hidden=true;$('#sensor').disabled=!!file;
    s.aspect=v.videoWidth/v.videoHeight;
    s.start=s.lastCallback=performance.now();
    s.watch=setInterval(()=>{
      if(current!==s)return;
      const now=performance.now();
      if(!s.fallback&&now-s.lastCallback>1000){
        s.fallback=true;
        v.cancelVideoFrameCallback?.(s.id);
        schedule(s);
      }
      if(s.busy&&now-s.busy>3000)write('hint','El análisis tarda más de 3 segundos');
      else if(s.fallback&&now-s.sampledAt>1500&&now-s.start>1500)write('hint','Sin imágenes. Mantén el video visible o reinicia la cámara.');
      report(s);
    },500);
    schedule(s);
  }catch(e){if(current===s)stop(e.name==='NotAllowedError'?'Permiso denegado. Revisa los ajustes de Safari.':'Video o cámara no disponible')}
}
v.onresize=()=>{if(current?.aspect&&v.videoWidth&&v.videoWidth/v.videoHeight!==current.aspect)stop('Orientación cambiada. Reinicia la captura.')};
v.onended=()=>{if(current?.busy)current.ended=true;else stop('Video completado')};
v.onerror=()=>{if(v.error)stop('Formato de video incompatible')};
$('#camera').onclick=()=>begin();
$('#file').onclick=()=>$('input').click();
$('input').onchange=e=>{const f=e.target.files[0];e.target.value='';if(f)begin(f)};
$('#stop').onclick=()=>stop();
$('#clear').onclick=()=>{clearResults();write('hint','Resultados borrados')};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop('Captura detenida al salir')});
addEventListener('pagehide',()=>stop());
