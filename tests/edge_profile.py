"""Profile GEDTM30 camera tracks in Chromium after generating the pilot products."""
import http.server,threading,sys,os
from playwright.sync_api import sync_playwright
from pathlib import Path
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-proxy-server'])
 p=b.new_page(viewport={'width':800,'height':500})
 p.on('pageerror',lambda e: print('ERR',e))
 js=Path(sys.argv[1] if len(sys.argv)>1 else 'viewer/app.js').read_text().replace('  function resize() {','''  window.profile=async ([x,z,dx,dz,y])=>{
    const gl=renderer.getContext(), pixel=new Uint8Array(4), times=[], triangles=[], calls=[];
    for(let i=0;i<14;i++){
      await new Promise(requestAnimationFrame);
      const start=performance.now();
      camera.position.set(x+i*dx*2,y,z+i*dz*2);
      controls.target.copy(camera.position).add(new T.Vector3(dx*200,-40,dz*200));
      camera.lookAt(controls.target);
      draw();
      gl.readPixels(400,250,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      if(i>=2){
        times.push(Math.round(performance.now()-start));
        triangles.push(renderer.info.render.triangles);
        calls.push(renderer.info.render.calls);
      }
    }
    return {times,triangles:triangles[6],calls:calls[6]}
  };
  function resize() {''',1)
 p.route('**/viewer/app.js',lambda r:r.fulfill(body=js,content_type='text/javascript'))
 p.goto('http://127.0.0.1:%s/?terrain=GEDTM30'%srv.server_port)
 p.wait_for_function('typeof profile==="function"')
 for name,track in [('center',[0,0,1,0,100]),('east',[720,0,1,0,100]),('north',[0,-720,0,-1,45]),('inward',[745,0,-1,0,100]),('west',[-720,0,-1,0,60]),('south',[0,720,0,1,90])]:
  print(name,p.evaluate('a=>profile(a)',track),flush=True)
 b.close()
