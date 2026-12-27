"""Fixed-view triangle-order stress test. Run from the repository root."""
import http.server,threading
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
pw=sync_playwright().start()
b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-proxy-server'])
p=b.new_page(viewport={'width':900,'height':570},has_touch=True,is_mobile=True)
p.on('pageerror',lambda e:print('ERR',e))
p.on('console',lambda e:print(e.text) if e.type=='error' else None)
from PIL import Image,ImageChops
import io
app=Path('viewer/app.js').read_text().replace('  function resize() {','''  window.probe=(x,y,z,X,Y,Z,flip)=>{
    if(flip){
      for(const {array} of Object.values(blocks.geometry.attributes)){
        for(let i=0,j=array.length-9;i<j;i+=9,j-=9)
          for(let k=0;k<9;k++) [array[i+k],array[j+k]]=[array[j+k],array[i+k]];
      }
      for(const att of Object.values(blocks.geometry.attributes))att.needsUpdate=true;
    }
    pose([x,y,z,X,Y,Z]);
  };
  function resize() {''',1)
p.route('**/viewer/app.js',lambda r:r.fulfill(body=app,content_type='text/javascript'))
p.goto('http://127.0.0.1:%s/?terrain=GEDTM30'%srv.server_port)
p.wait_for_function('typeof probe==="function"',timeout=15000)
for label,cam in [('plaza',[-296,14,445,-296,14,395]),('station',[85,10,-173,85,10,-179]),('titanium',[200,35,-505,210,48,-610]),('mall',[-195,9,-86,-178,10,-77]),('sky',[-335,6,-1,-67,73,-184]),('west',[-580,4,675,-588,5,634])]:
 ims=[]
 for flip in [False,True,True]:
  p.evaluate('a=>probe(...a)',cam+[flip])
  im=Image.open(io.BytesIO(p.screenshot())).convert("RGB")
  ims.append(im)

 def count(other):
  dif=ImageChops.difference(ims[0],other)
  return sum(max(pixel)>8 for pixel in (dif.get_flattened_data() if hasattr(dif,"get_flattened_data") else dif.getdata()))
 changed, restored=count(ims[1]),count(ims[2])
 print(label,changed,restored,flush=True)
 assert restored==0 and changed<512, label
b.close()
