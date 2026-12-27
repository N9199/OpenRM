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
fallback = os.getenv("TEST_FALLBACK") == "1"
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--disable-webgl", "--no-proxy-server"] if fallback else [
            "--use-gl=angle",
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--no-proxy-server",
        ],
    )
    page = browser.new_page(viewport={"width": 390, "height": 844},
                            has_touch=True, is_mobile=True)
    errors = []

    def message(m):
        if m.type in ("error", "warning"):
            print(m.text[:450])
        if m.type == "error":
            errors.append(m.text)

    requested = []
    page.on("request", lambda req: requested.append(req.url))
    page.on("console", message)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/experiments/bevy/")

    def frame():
        return (
            Image.open(io.BytesIO(page.screenshot()))
            .convert("RGB")
            .crop((10, 210, 380, 640))
        )

    for _ in range(40):
        page.wait_for_timeout(500)
        before = frame()
        if errors or min(hi - lo for lo, hi in before.getextrema()) > 40:
            break
    print(page.inner_text("#status"), before.getextrema(), str(errors)[:600])
    expected = "Vista 2D" if fallback else "1542 registros · WebGL 2"
    assert not errors and expected in page.inner_text("#status")
    assert any(url.endswith(".wasm") for url in requested) == (not fallback)
    assert min(hi - lo for lo, hi in before.getextrema()) > 40
    def changed(before, action):
        for _ in range(16):
            page.wait_for_timeout(250)
            after = frame()
            delta = ImageChops.difference(before, after).convert("L")
            if sum(delta.histogram()[24:]) > 5000:
                print("PASS", action, hashlib.sha256(after.tobytes()).hexdigest()[:12])
                return after
        raise AssertionError(action)

    if fallback:
        page.locator("input").fill("90")
        changed(before, "2D rotation")
    else:
        cdp = page.context.new_cdp_session(page)

        def touch(kind, *points):
            cdp.send("Input.dispatchTouchEvent", {
                "type": "touch" + kind,
                "touchPoints": [
                    {"id": i+1, "x": x, "y": y}
                    for i, (x, y) in enumerate(points)
                ],
            })

        touch("Start", (125, 400))
        touch("Move", (220, 430))
        touch("End")
        before = changed(before, "orbit")
        touch("Start", (140, 400), (250, 400))
        touch("Move", (80, 400), (310, 400))
        before = changed(before, "pinch")
        touch("Move", (80, 460), (310, 460))
        before = changed(before, "pan")
        touch("End")
        assert page.locator("aside").is_hidden()
        for view in ("river", "plan", "home", "tower"):
            page.locator("#"+view).tap()
            before = changed(before, view)
        assert page.url.endswith("#way=1179710949")
        page.locator("aside button[aria-label]").tap()
        page.touchscreen.tap(195, 375)
        page.locator("aside").wait_for(state="visible", timeout=3000)
        assert page.locator("aside a").get_attribute("href").endswith(
            "#" + page.url.split("#")[1])
        print("PASS tap", page.inner_text("aside"))
        page.mouse.move(190, 400)
        page.mouse.wheel(0, -500)
        before = changed(before, "wheel")
        page.keyboard.press("w")
        changed(before, "walk")
    assert not errors, errors
    browser.close()
