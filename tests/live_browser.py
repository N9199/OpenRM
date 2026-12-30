"""Offline Chromium smoke test and optional local replay. Run from repo root."""
import os
import re
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

assets = {"index.html", "viewer/style.css", "viewer/start.js", "viewer/live.js",
          "viewer/primitives.js", "viewer/flow.js", "viewer/calibrate.js", "viewer/relative.js", "viewer/kernels.js", "viewer/tracker.js"}


def serve(route):
    prefix = "https://local.test/"
    url = route.request.url.split("?")[0]
    path = url[len(prefix):] or "index.html"
    if url.startswith(prefix) and path in assets:
        route.fulfill(path=Path(path))
    else:
        route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=[
        "--disable-gpu", "--disable-background-networking", "--disable-component-update",
        "--disable-sync", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    context = browser.new_context(viewport={"width": 375, "height": 740}, service_workers="block")
    page = context.new_page()
    page.route("**/*", serve)
    page.goto("https://local.test/?scan=1")
    page.wait_for_selector("#camera")
    context.set_offline(True)
    requests, errors = [], []
    page.on("request", lambda r: requests.append(r.resource_type) if not r.url.startswith("blob:") else None)
    page.on("pageerror", lambda _: errors.append(True))
    page.click("#camera")
    page.wait_for_selector("#metrics:not(:empty)", timeout=5000)
    page.evaluate("""() => {
        const video = document.body.shadowRoot.querySelector('video');
        window.track = video.srcObject.getVideoTracks()[0];
        window.dispatchEvent(new Event('pagehide'));
    }""")
    assert page.evaluate("track.readyState === 'ended'")
    assert page.is_disabled("#stop")
    page.click("#clear")
    assert not page.locator("#metrics").inner_text()
    # Camera streams may advance with frozen metadata or stop notifying entirely.
    for fault in ("zero", "stall"):
        page.evaluate("""fault => {
            const proto=HTMLVideoElement.prototype;
            const original=proto.requestVideoFrameCallback;
            window.restore=()=>{proto.requestVideoFrameCallback=original};
            let count=0;
            proto.requestVideoFrameCallback=function(cb){
                return original.call(this,(t,m)=>{
                    if(fault==="stall" && ++count>1)return;
                    cb(t,{...m,mediaTime:0});
                });
            };
        }""", fault)
        page.click("#camera")
        page.wait_for_timeout(2300)
        page.click("#stop")
        report = page.locator("#metrics").inner_text()
        print(report)
        assert int(re.search(r"(\d+) analizados", report)[1]) > 3
        assert ("Muestreo alternativo" in report) == (fault == "stall")
        if fault == "zero":
            assert int(re.search(r"(\d+) tiempos repetidos", report)[1]) > 1
        page.evaluate("restore()")
        page.click("#clear")
    page.select_option("#cadence",os.getenv("SCAN_RATE","15"))
    for clip in sys.argv[1:]:
        page.set_input_files("input[type=file]", clip)
        page.wait_for_function("""() => document.body.shadowRoot.querySelector('#hint')
            .textContent === 'Video completado' || document.body.shadowRoot.querySelector('#hint').textContent.includes('incompatible')""", timeout=120000)
        assert page.locator('#hint').inner_text() == 'Video completado'
        assert page.is_disabled("#stop")
        print(page.locator("section").inner_text())
        page.click("#clear")
        assert not page.locator("#metrics").inner_text()
    assert not requests and not errors
    browser.close()
