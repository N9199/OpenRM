// A local field note is neither a map correction nor permission to publish a photo.
export function fieldNote(dialog,area,release,target){
  const panel=document.createElement("details");
  panel.className="field-note";
  panel.innerHTML=`
    <summary style="cursor:pointer;padding:14px 0;color:#10645a;font-weight:bold">Registrar evidencia de terreno</summary>
    <form>
      <label>Fecha observada · opcional<input type="date" name="observed"></label>
      <label>Elemento <select name="feature" style="font:inherit;padding:6px">
        <option value="lift">Ascensor</option><option value="stairs">Escalera</option>
        <option value="entrance">Acceso</option><option value="passage">Paso a desnivel</option>
        <option value="building">Edificio</option><option value="sidewalk">Vereda</option>
        <option value="other" selected>Otro</option></select></label>
      <label>Qué se ve o se midió<textarea name="observation" required maxlength="800" placeholder="Ej. Hay 18 peldaños y un descanso."></textarea></label>
      <label>Interpretación o dudas · opcional<textarea name="interpretation" maxlength="800"></textarea></label>
      <label>Fuente y referencia<input name="source" maxlength="300" required></label>
      <label>Reutilización <select name="rights" style="font:inherit;padding:6px">
        <option value="unknown">Sin verificar</option><option value="private">Solo privado</option>
        <option value="own">Material propio</option></select></label>
      <label>Foto local · opcional<input type="file" accept="image/*"></label>
      <p>La foto queda en tu dispositivo. Toca dos esquinas para marcar una zona. El JSON guarda la huella SHA-256, las dimensiones y la zona, sin archivo, nombre ni metadatos EXIF.</p>
      <canvas hidden style="width:100%;cursor:crosshair;touch-action:manipulation"></canvas>
      <button type="button" hidden>Quitar foto</button>
      <p role="status"></p><button type="submit">Descargar nota JSON</button>
    </form>`;
  dialog.append(panel);
  const form=panel.querySelector("form"),canvas=form.querySelector("canvas");
  const file=form.querySelector('[type=file]'),status=form.querySelector('[role=status]');
  const reset=form.querySelector('[type=button]'),save=form.querySelector('[type=submit]');
  let photo=null,first=null,serial=0;
  const ctx=canvas.getContext("2d");
  let preview;
  function clear(){
    serial++;photo=preview=first=null;status.textContent="";
    canvas.hidden=reset.hidden=true;save.disabled=false;
  }
  reset.onclick=()=>{file.value="";clear();};
  file.onchange=async()=>{
    clear();
    const image=file.files[0],ticket=serial;
    if(!image)return;
    reset.hidden=false;save.disabled=true;status.textContent="Leyendo foto local…";
    try{
      const digest=await crypto.subtle.digest("SHA-256",await image.arrayBuffer());
      const bitmap=await createImageBitmap(image,{imageOrientation:"from-image"});
      if(ticket!==serial){bitmap.close();return;}
      const {width,height}=bitmap,scale=Math.min(1,900/Math.max(width,height));
      canvas.width=Math.max(1,Math.round(width*scale));canvas.height=Math.max(1,Math.round(height*scale));
      ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
      preview=ctx.getImageData(0,0,canvas.width,canvas.height);
      photo={sha256:Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join(""),
             width,height,region:null};
      status.textContent=width+" × "+height+" · foto local";
      canvas.hidden=false;save.disabled=false;
    }catch{
      if(ticket===serial)status.textContent="No se pudo leer la foto. Prueba con JPEG o quita la foto.";
    }
  };
  canvas.onclick=e=>{
    if(!photo)return;
    const box=canvas.getBoundingClientRect();
    const unit=n=>Math.max(0,Math.min(1,n));
    const x=unit((e.clientX-box.left)/box.width),y=unit((e.clientY-box.top)/box.height);
    ctx.putImageData(preview,0,0);
    const w=canvas.width,h=canvas.height;
    if(!first){
      first=[x,y];photo.region=null;save.disabled=true;
      ctx.fillStyle="#ff5434";ctx.fillRect(x*w-5,y*h-5,10,10);
      status.textContent="Toca la esquina opuesta.";return;
    }
    const [u,v]=first;
    if(u===x || v===y)return;
    photo.region=[Math.min(u,x),Math.min(v,y),Math.max(u,x),Math.max(v,y)];
    ctx.strokeStyle="#ff5434";ctx.lineWidth=4;ctx.strokeRect(u*w,v*h,(x-u)*w,(y-v)*h);
    first=null;save.disabled=false;status.textContent="Zona marcada. Toca para reemplazarla.";
  };
  form.onsubmit=e=>{
    e.preventDefault();
    const fields=Object.fromEntries(new FormData(form));
    if(!fields.observation.trim() || !fields.source.trim()){
      status.textContent="Completa la observación y la fuente.";return;
    }
    const note={kind:"openrm:field:1",area,release,target,...fields,observed:fields.observed||null,photo};
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(note,null,2)],{type:"application/json"}));
    a.download="openrm-"+area+"-"+fields.feature+".json";a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    status.textContent="Descarga solicitada. Sin envío al servidor.";
  };
}
