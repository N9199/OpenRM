"""Benchmark only pinned local public fixtures. Never serve a working directory."""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
assets={"/trial.js":(root/"trial.js").read_bytes(),"/index.html":b"<!doctype html><title>Local registration</title>"}
samples=[]
for line in (root/"SHA256SUMS").read_text().splitlines():
    digest,name=line.split()
    data=(cache/name).read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError("Unexpected contents of "+name)
    assets["/"+name]=data
    if name!="opencv.js":
        samples.append(name)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in assets:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",mimetypes.guess_type(self.path)[0])
        # The pinned Emscripten bindings dynamically construct JS in this local worker.
        extra=" 'unsafe-eval'" if self.path=="/trial.js" else ""
        self.send_header("Content-Security-Policy",f"default-src 'self'; script-src 'self'{extra}; connect-src 'self'")
        self.end_headers()
        self.wfile.write(assets[self.path])


with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=["--no-proxy-server"])
    page=browser.new_page()
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    result=page.evaluate("""async files=>{
      const data=await Promise.all(files.map(async file=>{
        const im=await createImageBitmap(await (await fetch(file)).blob());
        const c=new OffscreenCanvas(im.width,im.height).getContext('2d');
        c.drawImage(im,0,0);im.close();
        return c.getImageData(0,0,c.canvas.width,c.canvas.height);
      }));
      return await new Promise((ok,no)=>{
        const w=new Worker('trial.js');
        w.onerror=e=>no(e.message);
        w.onmessage=e=>ok(e.data);
        w.postMessage(data);
      });
    }""",samples)
    if "error" in result:
        raise RuntimeError(result)
    print(json.dumps(dict(browser=browser.version,samples=samples,**result),indent=2))
    browser.close()
    server.shutdown()
