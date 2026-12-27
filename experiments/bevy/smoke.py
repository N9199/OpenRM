"""Exercise the local WebAssembly renderer via a real HTTP subpath."""

import hashlib
import http.server
import io
import os
import threading
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

os.chdir(Path(__file__).resolve().parents[2])
server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler
)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=[
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--no-proxy-server",
        ],
    )
    page = browser.new_page(viewport={"width": 960, "height": 640})
    errors = []

    def message(m):
        if m.type in ("error", "warning"):
            print(m.text[:450])
        if m.type == "error":
            errors.append(m.text)

    page.on("console", message)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/experiments/bevy/")

    def frame():
        return (
            Image.open(io.BytesIO(page.screenshot()))
            .convert("RGB")
            .crop((250, 200, 710, 450))
        )

    for _ in range(40):
        page.wait_for_timeout(500)
        before = frame()
        if errors or min(hi - lo for lo, hi in before.getextrema()) > 40:
            break
    print(page.inner_text("#status"), before.getextrema(), str(errors)[:600])
    assert not errors and "1542" in page.inner_text("#status")
    assert min(hi - lo for lo, hi in before.getextrema()) > 40
    page.locator("input").fill("90")
    for _ in range(12):
        page.wait_for_timeout(300)
        after = frame()
        delta = ImageChops.difference(before, after).convert("L")
        if sum(delta.histogram()[24:]) > 10000:
            break
    assert not errors and sum(delta.histogram()[24:]) > 10000
    for angle, image in [(0, before), (90, after)]:
        print(f"{angle}° RGB crop SHA-256", hashlib.sha256(image.tobytes()).hexdigest())
    print("PASS: city visible and orbit changes the view")
    browser.close()
