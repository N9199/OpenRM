"""Replay the Santa Lucía comparison against staged Pages using Playwright.

Test-only module hooks drive the same collision and camera functions as the UI.
Frames 01–05 are a continuous walk. Frames 06–08 reset the walker at each
site. The remaining frames use the ordinary viewer with fixed camera targets.
"""
import os,sys,threading,http.server
from playwright.sync_api import sync_playwright
from pathlib import Path
out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True)
os.chdir(os.getenv('ROOT','.'))
srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-proxy-server'])
 p=b.new_page(viewport={'width':860,'height':540})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 def hook(r):
  file=Path(os.getenv('SITE','_site')+'/viewer/'+r.request.url.split('?')[0].split('/')[-1])
  t=file.read_text().replace('  function resize() {','  window.look=values=>restore(values); function resize() {').replace('  function start(){','''  window.go=(x,z,a,t)=>{at=grid.move(at,x-at.x,z-at.z);yaw=a;pitch=t;draw();return [at.x,at.y,at.z]};
  window.spawn=(x,z,a,t)=>{at=grid.place(x,z);if(!at)return false;yaw=a;pitch=t;draw();return true};
  function start(){''')
  r.fulfill(body=t,content_type="text/javascript")
 p.route('**/viewer/app.js*',hook);p.route('**/viewer/walk.js*',hook)
 p.goto('http://127.0.0.1:%s/'%srv.server_port+os.getenv('SITE','_site')+'/?area=centro&walk=1',timeout=65000)
 p.locator('#hud').wait_for()
 def take(key):
  p.screenshot(path=str(out/(key+'.png')))
  print(key,flush=True)
 take('01')
 for j,args in enumerate([[-471,555,2.4,-.25],[-469.88,562.67,.58,.06],[-466,557,.58,.08],[-460,548,.6,-.3]]):
  print(p.evaluate('a=>go(...a)',args));take('0'+str(j+2))
 for j,args in enumerate([[-126.91,444.88,-.65,-.61],[-141,458,2.44,.02],[-106,513,.9,.12]]):
  if p.evaluate('a=>spawn(...a)',args):take('0'+str(j+6))
 p.locator('#exit').click()
 for key,view in [('09',[-470,104,590,-471,39,550]),('10',[-162,79,488,-130,17,454]),('11',[-105,92,535,-113,15,485]),('12',[50,115,510,-43,17,461]),('13',[0,110,750,525,100,-890]),('14',[55,115,750,525,100,-890]),('16',[.03,110,750,525.03,100,-890]),('15',[525,241,-371,525,146,-880])]:
  p.evaluate('a=>look(a)',view);take(key)
 for key,view in [('17',[-303,58,699,-310,13,646]),('18',[-20,76,608,-31,12,580]),('19',[-125,43,451,-131,15,447]),('20',[-72,45,567,-110,14,503])]:
  p.evaluate('a=>look(a)',view);take(key)
 b.close()
 assert not errors,errors
 assert all((out/f'{i:02}.png').exists() for i in range(1,21))
