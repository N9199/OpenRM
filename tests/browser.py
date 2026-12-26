import threading, http.server

server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler
)
threading.Thread(target=server.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright
import json

with sync_playwright() as p:
    for width in (1280, 390, 540):
        b = p.chromium.launch(
            executable_path=__import__("os").getenv("CHROMIUM"),
            args=["--no-sandbox", "--no-proxy-server"]
            + (
                ["--disable-webgl"]
                if width == 540
                else [
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                ]
            ),
        )
        t = b.new_page(viewport={"width": width, "height": 810})
        t.on("pageerror", lambda e: print("ERR", e))
        t.on("console", lambda e: print(e.text[:400]) if e.type == "error" else None)
        t.set_default_timeout(10000)
        t.goto(f"http://127.0.0.1:{server.server_port}/")
        t.wait_for_function(
            "!document.querySelector('#hint').textContent.includes('Cargando')"
        )
        print(width, t.locator("#hint").inner_text())
        print(t.locator("canvas").evaluate("c=>({...c.dataset})"))
        if width == 1280:
            t.mouse.click(548, 322)
            assert t.inner_text("#name") == "Gran Torre Costanera"
            t.click("#close")
        t.screenshot(path=f"/tmp/home{width}.png")
        t.click("#tower")
        assert t.inner_text("#height") == "300 m"
        t.click("#lens")
        t.screenshot(path=f"/tmp/lens{width}.png")
        t.fill("#metres", "210")
        t.click("form button")
        assert t.inner_text("#height") == "210 m"
        with t.expect_download() as dl:
            t.click("#download")
        assert json.load(open(dl.value.path()))["height_m_by_way"] == {
            "1179710949": 210
        }
        t.reload()
        t.wait_for_selector("#panel")
        assert t.inner_text("#height") == "210 m"
        t.click("#tower")
        assert t.inner_text("#height") == "210 m"
        t.click("#undo")
        assert t.inner_text("#height") == "300 m"
        t.click("#close")
        t.click("#river")
        t.click("#light")
        t.click("#plan")
        print("ok", width)
        b.close()
