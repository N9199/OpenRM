import {flow} from './flow.js';
import {calibrate} from './calibrate.js';
import {relative} from './relative.js';
import {benchmark} from './kernels.js';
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
<h1>Escáner · Relieve 3D</h1>
<figure><span id="intro">Apunta a una fachada<br>o usa un video de tu dispositivo</span><video playsinline muted></video><canvas></canvas></figure>
<p id="hint" role="status">Sin audio, ubicación ni envío de imágenes.</p>
<div class="row"><button id="camera">Cámara</button><button id="file">Abrir video</button><button id="stop" disabled>Detener</button></div>
<input type="file" accept="video/*" hidden>
<div class="row"><select aria-label="Resolución preferida"><option>720p</option><option>1080p</option><option>480p</option></select><button id="sensor" disabled>Probar movimiento</button></div>
<div class="row"><select id="cadence" aria-label="Frecuencia de análisis"><option value="60">Auto ≤60 Hz</option><option value="15">15 Hz · ahorro</option><option value="30">30 Hz · detalle</option></select><small>PROFUNDIDAD RELATIVA</small></div>
<section><output id="geometry"></output><output id="stats">Esperando captura</output><output id="metrics"></output><output id="motion"></output><details open><summary>Diagnóstico 3D</summary><output id="reasons"></output></details></section>
<details open><summary>Diagnóstico de este equipo</summary><output id="cap"></output><output id="gpu"></output><output id="mode"></output><button id="bench">Comparar JS, SIMD y GPU</button><output id="scores"></output></details>
<p>Verde indica seguimiento y amarillo puntos nuevos. Los anillos azules indican profundidad tentativa en varias vistas. Un anillo mayor indica menor distancia dentro del grupo. Se estima con desplazamiento lateral, sin escala en metros. Movimiento usa el giroscopio local si está disponible.</p>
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
const pct=(a,p)=>[...a].sort((x,y)=>x-y)[Math.ceil(a.length*p)-1]?.toFixed(1)??'–';
function report(s){
  const r=s.result;
  const elapsed=(performance.now()-s.start)/1000;
  const duration=s.stream?elapsed:Math.max(0,s.time);
  const source=s.fallback?'Muestreo alternativo (puede repetir imágenes)':'Callback de video';
  const status=source+' · '+s.callbacks+' avisos · '+s.repeats+' tiempos repetidos';
  if(!r){write('metrics',status+' · sin análisis');return}
  const g=r.pose;
  const labels={overlap:'Buscando coincidencias',still:'Poco movimiento',rotation:'Compatible con giro',uncertain:'Movimiento ambiguo',candidate:'Verificando profundidad',lateral:'Desplazamiento lateral'};
  const names={wait:'Inicio o espera',tracks:'Pocas correspondencias',timeout:'Fin de ventana',singular:'Ajuste inestable',still:'Casi inmóvil',rotation:'Compatible con giro',angle:'Giro excesivo',baseline:'Desplazamiento corto',gyro:'Conflicto con giroscopio',inliers:'Pocos puntos válidos',spread:'Poca separación',flat:'Profundidad uniforme',repeat:'Falta otra vista',scale:'Escala inconsistente',accepted:'Aceptado',sign:'Dirección opuesta',small:'Paralaje bajo',large:'Paralaje alto',vertical:'Error vertical',eligible:'Aptos'};
  const counts=obj=>Object.entries(obj).sort((a,b)=>b[1]-a[1]).map(([k,v])=>names[k]+' '+v).join(' · ');
  write('reasons',r.tracks+' pistas activas · '+g.support+' comunes en el último ajuste\n'+
    'Objetivo '+s.target+' Hz · geometría '+(r.heavy/Math.max(.1,elapsed)).toFixed(1)+' Hz · '+s.assisted+' con giroscopio\n'+
    'Focal '+(r.calibration.f?r.calibration.f.toFixed(1)+' px estimados':'supuesta')+' · '+r.calibration.support+' votos\n'+
    'Evaluaciones ('+r.heavy+') · '+counts(g.gates)+'\n'+
    'Puntos · '+(counts(g.losses)||'sin triangulación')+'\n'+
    'Pérdidas · flujo '+r.fail.forward+' · retorno '+r.fail.reverse+' · celda '+r.fail.collision);
  write('geometry',labels[g.state]+(g.angle!=null?' · '+g.angle.toFixed(1)+'°':'')+(g.gyro?' · giro asistido':'')+
    '\n'+g.marks.length+' puntos 3D ahora · máximo '+g.peak+' · '+g.windows+' grupos con profundidad');
  write('stats',r.tracked+'/24 zonas ('+(s.total/s.done).toFixed(1)+' promedio) · '+r.keys+' vistas clave · '+r.lines+' líneas en '+r.held+' vistas');
  write('metrics',status+'\n'+duration.toFixed(1)+' s · '+s.seen+' muestreos · '+s.done+' analizados\n'+
    s.throttled+' por límite · '+s.skip+' omitidos por carga · '+s.gaps+' saltos de presentación\n'+
    'Inicio '+s.first[0].toFixed(1)+' ms · '+(s.done<2||elapsed<1?'Faltan muestras para medir rendimiento':
      (s.done/elapsed).toFixed(1)+' análisis/s · p50 / p95 / p99 sin inicio (ms, n='+s.times.length+') '+[.5,.95,.99].map(p=>pct(s.times,p)).join(' / '))+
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
  for(const q of ['#camera','#file','select','#clear','#cadence','#bench'])$(q).disabled=active;
  $('#stop').disabled=!active;
  $('#sensor').disabled=true;
}
function clearResults(){
  for(const id of ['metrics','motion','mode','geometry','scores','reasons'])write(id,'');
  write('stats','Esperando captura');
}
$('#sensor').onclick=async()=>{
  const s=current;
  $('#sensor').disabled=true;
  let m=0,o=0;
  const show=()=>write('motion','Eventos con datos · giroscopio '+m+' · orientación '+o);
  s.motion=e=>{
    const r=e.rotationRate;
    if(!r||![r.alpha,r.beta,r.gamma].every(Number.isFinite))return;
    const now=performance.now(),dt=(now-s.tick)/1000,a=(screen.orientation?.angle??window.orientation??0)*Math.PI/180;
    if(!(dt>0&&dt<.15)||a!==s.screenAngle){s.epoch++;s.angles=[0,0,0]}
    else{
      const rates=[-r.beta*Math.cos(a)+r.gamma*Math.sin(a),r.gamma*Math.cos(a)+r.beta*Math.sin(a),r.alpha];
      s.angles=s.angles.map((x,i)=>x+rates[i]*dt*Math.PI/180);
    }
    s.tick=now;s.screenAngle=a;
    if(++m%10===1)show();
  };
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
    overlay.beginPath();overlay.arc(x,y,1.35,0,7);overlay.fill();overlay.stroke();
  }
  overlay.strokeStyle='#41cbff';overlay.lineWidth=1.5;
  for(const [x,y,z] of r.pose.marks){overlay.beginPath();overlay.arc(x,y,Math.max(3,Math.min(9,5/z)),0,7);overlay.stroke()}
  write('hint',r.light<32?'Busca más luz':r.tracked<6?'Mantén el encuadre y reduce la velocidad':r.pose.state==='lateral'?'Profundidad tentativa · mantén el encuadre':r.pose.state==='candidate'?'Continúa despacio en la misma dirección':r.pose.reason==='tracks'?'Reduce la velocidad y busca detalles':r.pose.state==='rotation'?'Evita girar. Si es seguro, desplázate de lado.':'Mantén la fachada a la vista y muévete de lado si es seguro');
  if(!s.reported||performance.now()-s.reported>250){report(s);s.reported=performance.now()}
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
      if(time<s.next-.004)s.throttled++;
      else if(s.busy)s.skip++;
      else try{
        s.next=(time-s.next>1/s.target?time:s.next)+1/s.target;
        s.busy=performance.now();
        const w=scratch.width,h=scratch.height;
        ctx.drawImage(v,0,0,w,h);
        const data=ctx.getImageData(0,0,w,h).data;
        s.worker.postMessage({data,width:w,height:h,time,fitRate:s.fitRate,imu:now-s.tick<150?{epoch:s.epoch,angles:s.angles}:null},[data.buffer]);
      }catch{stop('No se pudo leer la imagen');return}
    }
    schedule(s);
  };
  s.id=s.fallback?requestAnimationFrame(cb):v.requestVideoFrameCallback(cb);
}
async function begin(file){
  if(current||document.hidden)return;
  const s=current={assisted:0,fitRate:8,auto:$('#cadence').value==='60',checkpoint:0,target:Number($("#cadence").value),next:-Infinity,throttled:0,epoch:0,fallback:!frameAPI,callbacks:0,repeats:0,sampledAt:-Infinity,times:[],first:[],time:-1,seen:0,total:0,done:0,skip:0,gaps:0};
  controls(true);clearResults();write('hint','Preparando video…');
  try{
    const url=URL.createObjectURL(new Blob(['const run=('+tracker+')('+extract+',('+relative+')(),('+flow+')(),('+calibrate+')());onmessage=e=>postMessage(run(e.data))'],{type:'text/javascript'}));
    try{s.worker=new Worker(url)}finally{URL.revokeObjectURL(url)}
    s.worker.onerror=()=>{if(current===s)stop('Error al iniciar el análisis')};
    s.worker.onmessage=({data})=>{
      if(current!==s)return;
      const elapsed=performance.now()-s.busy;
      s.busy=0;s.done++;s.result=data;s.total+=data.tracked;
      if(s.first.length<30)s.first.push(elapsed);
      if(s.done>1)s.times.push(elapsed);if(s.times.length>300)s.times.shift();
      if(data.fit&&data.pose.gyro)s.assisted++;
      if(s.auto&&s.done>=15&&s.done-s.checkpoint>=15){
        const latency=[...s.times.slice(-15)].sort((a,b)=>a-b)[11];
        const cap=Math.min(60,s.rate||60);
        const next=[60,45,30,24,20,15].find(hz=>hz<=cap&&latency*hz<820)||Math.min(15,cap);
        s.target=Math.min(cap,Math.max(1,next));s.fitRate=s.target<24?6:9;
        s.checkpoint=s.done;
      }
      draw(s,data);
      if(s.ended)stop('Video completado');
    };
    let mode='';
    v.muted=true;
    if(file)v.src=s.url=URL.createObjectURL(file);
    else{
      const height=parseInt($('select').value);
      const stream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:Math.round(height*16/9)},height:{ideal:height},frameRate:{ideal:s.auto?60:30}}});
      if(current!==s){stream.getTracks().forEach(t=>t.stop());return}
      s.stream=stream;
      const t=stream.getVideoTracks()[0],cfg=t.getSettings(),cap=t.getCapabilities?.();
      s.rate=Math.min(60,cfg.frameRate||30);if(s.auto)s.target=s.rate;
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
    if(file&&s.auto)s.target=60;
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

$('#bench').onclick=async()=>{
  if(current)return;
  controls(true);$('#stop').disabled=true;
  write('scores','Prueba sintética sin cámara…');
  try{
    const frames=Array.from({length:24},(_,t)=>{
      const data=new Uint8Array(256*192*4);
      for(let i=0;i<256*192;i++){
        const x=(i%256)+(i<24576?t:Math.floor(t/2)),y=i>>8;
        data.fill(128+60*Math.sin(x*.31+y*.42)+55*Math.cos(y*.33-x*.19),4*i,4*i+3);
      }
      return data;
    });
    const result=await benchmark(Array.from({length:120},(_,i)=>frames[i%24]),()=>tracker(extract,relative()));
    write('scores','Sintético (ms) · medias por cuadro y pose por ajuste. Luminancia p50 / p95 / p99. Solo luminancia cambia de motor.\n'+Object.entries(result).map(([name,v])=>name+' · '+(Array.isArray(v)?v.map(x=>x===0?'≈0':x.toFixed(2)).join(' / '):v)).join('\n'));
  }catch{write('scores','Prueba no disponible')}finally{controls(false)}
};
