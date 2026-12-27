"""Synthetic round trip from the phone form to a reviewed scene, kept off Pages."""
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
os.chdir(root.parent)
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/{root.name}/"
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),args=[
        "--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--no-proxy-server"])
    p=b.new_page(viewport={"width":375,"height":812},is_mobile=True,has_touch=True)
    p.set_default_timeout(15000)
    errors=[]
    p.on("pageerror",lambda e:errors.append(str(e)))
    p.goto(url+"#way=1179710949")
    p.locator("#record").tap()
    p.get_by_text("2024-01-01",exact=False).wait_for()
    # Use a screenshot of our own viewer as an offline test asset.
    image=tmp/"sample.png"
    p.screenshot(path=str(image))
    panel=p.locator("#evidence .field-note")
    panel.locator("summary").tap()
    panel.locator("[name=source]").fill("viewer test")
    panel.locator("[type=file]").set_input_files(str(image))
    panel.locator("[name=viewpoint]").select_option("window")
    for subject in ("flight","landing"):
        for xy in (20,90):
            panel.locator("canvas").tap(position={"x":xy,"y":xy})
        panel.locator("[name=label]").fill(subject)
        panel.locator(".new").tap()
        panel.locator("textarea").last.fill("fixture")
    panel.locator(".subjects>fieldset>button").first.tap()
    panel.locator("[aria-label=Propiedad]").nth(1).select_option("connects_to")
    panel.locator("[aria-label=Destino]").select_option(index=1)
    with p.expect_download() as export:
        panel.locator("[type=submit]").tap()
    bundle=tmp/"field.json"
    export.value.save_as(bundle)
    data=json.loads(bundle.read_bytes())
    assert len(data["subjects"])==2 and len(data["observations"])==3
    assert data["asset"]["viewpoint"]=="window"
    assert data["observations"][-1]["value"]==data["subjects"][1]["id"]
    subprocess.run([sys.executable,root/"pipelines/field.py",tmp/"field.sqlite",bundle],check=True)
    expect(panel).to_contain_text("Guardado en este dispositivo")
    p.reload()
    p.locator("#record").tap()
    panel.locator("summary").tap()
    drafts=panel.locator("[aria-label=Borradores]")
    expect(drafts.locator("option")).to_have_count(2)
    drafts.select_option(index=1)
    panel.get_by_text("Abrir",exact=True).tap()
    expect(panel).to_contain_text("Borrador recuperado")
    panel.locator("canvas").wait_for()
    with p.expect_download() as restored:
        panel.locator("[type=submit]").tap()
    restored.value.save_as(tmp/"restored.json")
    assert json.loads((tmp/"restored.json").read_bytes())==data
    panel.locator("summary").tap()
    p.locator("#evidence .height-note summary").tap()
    for name,value in dict(observed="2026-12-25",metres="299.8",error="0.5",method="synthetic",
                           evidence="test only",rights="fixture only").items():
        p.locator('#evidence .height-note [name="'+name+'"]').fill(value)
    with p.expect_download() as dl:
        p.locator("#evidence .height-note form button").tap()
    sample=tmp/"sample.json"
    dl.value.save_as(sample)
    assert json.loads(sample.read_bytes())["height_mm"]==299800
    log=tmp/"log"
    log.touch()
    cmd=[sys.executable,root/"pipelines/review.py","--log",log]
    subprocess.run(cmd+["decide","accept",sample,"--recorded","2026-12-27","--reviewer","synthetic","--reason","test"],check=True)
    subprocess.run(cmd+["build",tmp],check=True)
    p.route("**/data/costanera/scene.json",lambda route:route.fulfill(path=tmp/"scene.json"))
    p.reload()
    expect(p.locator("#height")).to_have_text("299.8 m",timeout=15000)
    p.locator("#record").tap()
    p.get_by_text("Comparar con la fuente original").tap()
    p.wait_for_url("**/*original=1*")
    expect(p.locator("#height")).to_have_text("300 m",timeout=15000)
    p.locator("#close").tap()
    p.locator("#open").tap()
    p.locator("#layers #date").select_option("2024")
    p.locator("#apply").tap()
    p.wait_for_url("**/*snapshot=2024*")
    assert "2024" in p.locator("#open").inner_text()
    assert p.locator("#walk").is_hidden()
    p.locator("#open").tap()
    p.locator("#history summary").tap()
    p.locator("#history ol li").first.wait_for()
    assert p.locator("#history ol li").count()==39
    p.locator("#history ol button").first.tap()
    assert not errors,errors
    print("PASS phone export, review, replay, baseline, 2024 and pedestrian selector")
    b.close()
