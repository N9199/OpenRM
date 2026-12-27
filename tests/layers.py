"""Run after building both terrain and Bevy, with Playwright Chromium."""
import http.server
import os
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

root = Path(os.environ.get("OPENRM_SITE",Path(__file__).resolve().parents[1])).resolve()
os.chdir(root.parent)
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), http.server.SimpleHTTPRequestHandler)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM"),
        args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-proxy-server"],
    )
    for path in ("", "experiments/bevy/"):
        page = browser.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(f"http://127.0.0.1:{server.server_port}/{root.name}/{path}?terrain=GEDTM30")
        page.locator("#open").wait_for()
        page.locator("#walk").tap()
        hud = page.locator("#hud")
        hud.wait_for()
        page.locator("#info").tap()
        page.get_by_text("OSM · historial de la vía 20946920").wait_for()
        page.locator("#evidence button").first.tap()
        before = float(hud.get_attribute("data-z"))
        session = page.context.new_cdp_session(page)
        pad = page.locator("#pad").bounding_box()
        point = dict(id=1, x=pad["x"] + pad["width"]/2, y=pad["y"] + pad["height"]/2)
        session.send("Input.dispatchTouchEvent", dict(type="touchStart", touchPoints=[point]))
        point["x"] += 6  # Slight thumb drift should still walk straight.
        point["y"] -= 40
        session.send("Input.dispatchTouchEvent", dict(type="touchMove", touchPoints=[point]))
        page.wait_for_function("""x => document.querySelector('#pedestrian')
            .shadowRoot.querySelector('#hud').dataset.z < x - 0.5""", arg=before)
        point["y"] += 80
        session.send("Input.dispatchTouchEvent", dict(type="touchMove", touchPoints=[point]))
        page.wait_for_function("""x => +document.querySelector('#pedestrian')
            .shadowRoot.querySelector('#hud').dataset.z > x + 0.2""", arg=before)
        session.send("Input.dispatchTouchEvent", dict(type="touchEnd", touchPoints=[]))
        page.locator("#exit").tap()
        hud.wait_for(state="hidden")
        page.locator("#plan").tap()
        page.locator("#open").tap()
        page.locator("#layers #terrain").select_option("ANADEM")
        for group in ("buildings", "bridge", "water"):
            page.locator(f"input[value={group}]").uncheck()
        page.locator("#apply").tap()
        page.wait_for_url("**/*ANADEM*")
        assert "ANADEM" in page.locator("#open").inner_text()
        assert parse_qs(urlsplit(page.url).query)["hide"] == ["buildings,water,bridge"]
        if path:
            assert page.locator("#status").inner_text().startswith("0 registros")
            assert page.locator("#plan").get_attribute("aria-pressed") == "true"
        else:
            assert page.locator("#plan").get_attribute("class") == "active"
            assert int(page.locator("canvas").get_attribute("data-triangles")) == 58246
        assert not errors, errors
        page.close()
    browser.close()
