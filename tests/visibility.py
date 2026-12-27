"""Profile GEDTM30 camera tracks in Chromium after generating the pilot products."""
import http.server,threading,os,statistics
from playwright.sync_api import sync_playwright
from pathlib import Path
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-proxy-server'])
 p=b.new_page(viewport={'width':800,'height':500})
 p.on('pageerror',lambda e: print('ERR',e))
 js=Path('viewer/app.js').read_text().replace('  function resize() {','''  window.probe=async ([y,z])=>{
    const gl=renderer.getContext(), pixel=new Uint8Array(4);
    camera.position.set(745,y,z);
    controls.target.set(545,y-(y===100?40:5),z);
    camera.lookAt(controls.target);
    const meshes=[...ground.children,...blocks.children];
    const queries=new Map();
    for(const m of meshes){
      m.onBeforeRender=()=>{
        const q=gl.createQuery();
        queries.set(m,q);
        gl.beginQuery(gl.ANY_SAMPLES_PASSED,q);
      };
      m.onAfterRender=()=>gl.endQuery(gl.ANY_SAMPLES_PASSED);
    }
    draw();
    const total=renderer.info.render.triangles;
    for(const m of meshes)m.onBeforeRender=m.onAfterRender=()=>{};
    const invisible=[];
    let hidden=0, skipped=0;
    for(const [m,q] of queries){
      while(!gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE))await new Promise(requestAnimationFrame);
      if(!gl.getQueryParameter(q,gl.QUERY_RESULT)){
        invisible.push(m);
        hidden++;
        skipped+=m.geometry.index.count/3;
      }
      gl.deleteQuery(q);
    }
    // Trial LOD removes only distant path paint. Keep the physical surface.
    const detail=new Set();
    let offset=0;
    for(const [kind,n] of terrain.ranges){
      if(kind==="walk")for(let i=offset;i<offset+n;i++)detail.add(i*3);
      offset+=n;
    }
    const variants=[];
    for(const m of ground.children){
      if(m.geometry.boundingBox.distanceToPoint(camera.position)<500)continue;
      const index=m.geometry.index, ids=[];
      for(let i=0;i<index.count;i+=3)
        if(!detail.has(index.array[i]))ids.push(...index.array.subarray(i,i+3));
      m.geometry.setIndex(ids);
      variants.push([m.geometry,index,m.geometry.index]);
    }
    const ms=[[],[],[]];
    let reduced;
    for(let i=0;i<36;i++){
      const mode=[0,1,2,2,1,0][i%6];
      // Optimistic upper bound at this fixed camera. No query overhead charged.
      for(const m of invisible)m.visible=mode!==2;
      for(const v of variants)v[0].setIndex(v[mode===1?2:1]);
      await new Promise(requestAnimationFrame);
      const start=performance.now();
      draw();
      gl.readPixels(400,250,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      if(i>=6)ms[mode].push(performance.now()-start);
      if(mode===1)reduced=renderer.info.render.triangles;
    }
    for(const m of invisible)m.visible=true;
    for(const v of variants)v[0].setIndex(v[1]);
    return {total,reduced,draws:queries.size,hidden,skipped,ms};
  };
  function resize() {''',1)
 p.route('**/viewer/app.js',lambda r:r.fulfill(body=js,content_type='text/javascript'))
 p.goto('http://127.0.0.1:%s/?terrain=GEDTM30'%srv.server_port)
 p.wait_for_function('typeof probe==="function"')
 for y in [(100,0),(100,-40),(28.14,-40),(23.64,70)]:
  result=p.evaluate('y=>probe(y)',y)
  print(y,[round(statistics.median(run),1) for run in result.pop('ms')],result,flush=True)
 b.close()
