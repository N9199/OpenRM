"""Pipe 256x192 RGBA frames to this offline browser benchmark (max 300)."""
from pathlib import Path
import os,sys
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=[
        "--disable-background-networking","--disable-sync","--enable-unsafe-webgpu",
        "--use-angle=swiftshader","--enable-unsafe-swiftshader","--use-vulkan=swiftshader",
        "--enable-features=Vulkan","--disable-vulkan-surface"])
    c=b.new_context(service_workers='block')
    p=c.new_page()
    p.route("**/*",lambda r:r.fulfill(body="<html></html>",content_type="text/html")
            if r.request.url=="https://local.test/" else r.abort())
    p.goto("https://local.test/")
    c.set_offline(True)
    modules=["flow","calibrate","tracker","relative","primitives","kernels"]
    code="\n".join(line.replace("export ","",1) for name in modules
                   for line in Path(f"viewer/{name}.js").read_text().splitlines()
                   if not line.startswith("import "))
    p.evaluate("()=>{"+code+";window.run=frames=>benchmark(frames,()=>tracker(extract,relative()))}")
    p.set_content('<input type=file>')
    frames=sys.stdin.buffer.read(196608*300)
    assert frames and len(frames)%196608==0
    p.set_input_files("input",dict(name="input",mimeType="application/octet-stream",buffer=frames))
    print(p.evaluate("""async()=>{
      const data=await document.querySelector('input').files[0].arrayBuffer();
      const frames=Array.from({length:data.byteLength/196608},(_,i)=>new Uint8Array(data,i*196608,196608));
      return await run(frames);
    }"""))
    b.close()
