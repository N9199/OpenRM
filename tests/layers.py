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
            canvas = page.locator("canvas")
            assert int(canvas.get_attribute("data-total-triangles")) == 60506
            assert 0 < int(canvas.get_attribute("data-triangles")) <= 60506
        assert not errors, errors
        page.close()
    # Compare the central scene, excluding the controls. An active HUD and
    # changing coordinates alone do not prove that the walking frame is visible.
    import io
    from PIL import Image, ImageChops, ImageStat

    page = browser.new_page(viewport={"width":375,"height":812},has_touch=True,is_mobile=True)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    base = f"http://127.0.0.1:{server.server_port}/{root.name}/"
    def frame():
        return Image.open(io.BytesIO(page.screenshot(clip=dict(x=10,y=240,width=350,height=340)))).convert("RGB")

    def difference(a,b):
        return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3

    if os.environ.get("OPENRM_SITE"):
        # Simulate an incompatible cached module at the old unversioned URL.
        page.route("**/terrain/surface.js",lambda r:r.fulfill(body="throw Error('stale')",content_type="text/javascript"))
    page.goto(base+"?terrain=GEDTM30")
    page.locator("#walk").wait_for()
    orbit=frame()
    page.locator("#walk").tap()
    page.locator("#hud").wait_for()
    street=frame()
    assert difference(orbit,street)>12
    page.locator("#exit").tap()
    page.locator("#hud").wait_for(state="hidden")
    assert difference(orbit,frame())<3

    page.goto(base)
    page.locator("#walk").tap()
    page.wait_for_url("**/*walk=1*")
    page.locator("#hud").wait_for()
    assert difference(street,frame())<3
    page.evaluate("""() => sessionStorage.setItem("openrm:nextView",JSON.stringify({
        url:location.href,view:[-620,510,660,-10,80,-110],preset:"home"}))""")
    page.reload()
    page.locator("#hud").wait_for()
    assert difference(street,frame())<3
    page.locator("#exit").tap()
    page.locator("#hud").wait_for(state="hidden")
    assert difference(street,frame())>12

    page.route("**/*.nav.json*",lambda r:r.fulfill(status=404,body="missing"),times=1)
    page.goto(base+"?terrain=GEDTM30&walk=1")
    page.locator("#walkError").wait_for()
    page.locator("#retry").tap()
    page.locator("#hud").wait_for()
    assert difference(street,frame())<3
    assert not errors,errors
    print("PASS camera transition, orbit restoration, flat entry, saved view and data retry")
    page.close()
    # Sample the real camera and target after OrbitControls applies its constraints.
    import math
    page = browser.new_page(viewport={"width": 960, "height": 620}, has_touch=True)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(base)
    page.locator("#walk").wait_for()
    page.evaluate("""async () => {
      const {OrbitControls} = await import(new URL('vendor/OrbitControls.js',location.href));
      const update = OrbitControls.prototype.update;
      OrbitControls.prototype.update = function(...args) {
        const result = update.apply(this,args);
        window.testPose = [this.object.position.toArray(),this.target.toArray()];
        return result;
      };
    }""")
    session = page.context.new_cdp_session(page)
    def touch(kind, points):
        session.send("Input.dispatchTouchEvent", dict(type="touch"+kind, touchPoints=points))
    def pose():
        return page.evaluate("window.testPose")
    def check_turn(first, second):
        assert math.dist(first[0],second[0]) < 1e-6
        assert math.dist(first[1],second[1]) > 1
        assert abs(math.dist(*first)-math.dist(*second)) < 1e-6

    page.locator("#home").click()
    for key, sign in [("q",1),("e",-1)]:
        before = pose()
        page.keyboard.down(key)
        page.wait_for_function("y => Math.abs(window.testPose[0][1]-y)>0.1", arg=before[0][1])
        page.keyboard.up(key)
        after = pose()
        dy = after[0][1]-before[0][1]
        assert dy*sign>0
        for a,b in zip(before,after):
            assert math.dist([a[0],a[1]+dy,a[2]],b)<1e-6
    original = pose()
    page.mouse.move(400,320)
    page.mouse.down()
    page.mouse.move(500,280,steps=3)
    page.mouse.up()
    turned = pose()
    check_turn(original,turned)
    page.keyboard.down("Alt")
    page.mouse.down()
    page.mouse.move(440,320)
    page.mouse.up()
    page.keyboard.up("Alt")
    orbit = pose()
    assert math.dist(turned[0],orbit[0]) > 1
    assert math.dist(turned[1],orbit[1]) < 1e-6
    touch("Start",[dict(id=1,x=400,y=320)])
    touch("Move",[dict(id=1,x=500,y=280)])
    check_turn(orbit,pose())
    touch("End",[])
    first = pose()
    touch("Start",[dict(id=1,x=400,y=320),dict(id=2,x=620,y=320)])
    touch("Move",[dict(id=1,x=360,y=320),dict(id=2,x=660,y=320)])
    touch("End",[])
    assert math.dist(*pose()) < math.dist(*first)
    assert not errors,errors
    print("PASS fixed-eye mouse and touch rotation, Alt orbit and pinch zoom")
    page.goto(base+"?terrain=GEDTM30&walk=159710317&poi=bus,metro")
    page.locator("#hud").wait_for()
    assert page.locator("#hud").get_attribute("data-surface")=="land"
    assert page.locator("canvas").get_attribute("data-markers")=="58"
    page.locator("#info").click()
    page.get_by_text("Escalera de la pasarela",exact=True).wait_for()
    page.locator("#evidence button").first.click()
    page.locator("#exit").click()
    page.locator("#open").click()
    page.locator('input[value="bus"]').uncheck()
    page.locator("#apply").click()
    page.wait_for_function("()=>document.querySelector('canvas')?.dataset.markers==='17'")
    assert not errors,errors
    print("PASS stairs inspection and independent transit layers")
    page.goto(base+"?terrain=GEDTM30&walk=985856806")
    page.locator("#hud").wait_for()
    assert page.locator("canvas").get_attribute("data-markers")=="58"
    # A loaded marker may still be behind the HUD or the wall at a bend.
    page.set_viewport_size({"width":390,"height":844})
    for way in [1167248715,1569689111,1569689113,985856806]:
        page.locator("#pedestrian select").select_option(str(way))
        pixels=Image.open(io.BytesIO(page.screenshot())).convert("RGB")
        assert sum(n for n,(r,g,b) in pixels.getcolors(390*844)
                   if r>145 and g<55 and b<110)>100, way
    page.keyboard.down("Shift")
    page.keyboard.down("w")
    page.wait_for_function("""()=>document.querySelector('#pedestrian')
        .shadowRoot.querySelector('#hud').dataset.surface==='metro'""")
    page.keyboard.up("w")
    page.keyboard.up("Shift")
    page.locator("#exit").click()
    page.locator("#open").click()
    for name in ("metro","bus"):
        page.locator(f'input[value="{name}"]').uncheck()
    page.locator('input[value="street"]').check()
    page.locator("#apply").click()
    page.wait_for_function("()=>document.querySelector('canvas')?.dataset.street==='1048'")
    assert page.locator("canvas").get_attribute("data-markers")=="0"
    assert not errors,errors
    print("PASS Metro descent and street detail switching")
    # Exercise the real viewer stylesheet with synthetic JPEG EXIF.
    from PIL import Image, TiffImagePlugin
    import io
    q=TiffImagePlugin.IFDRational
    exif=Image.Exif()
    exif[0x8769]={0xa405:26,0x920a:q(57,10)}
    exif[0x8825]={1:"S",2:(q(33),q(26),q(2996,100)),3:"W",4:(q(70),q(38),q(1616,100)),
                  16:"T",17:q(174),31:q(7)}
    data=io.BytesIO()
    Image.new("RGB",(400,300)).save(data,format="JPEG",exif=exif)
    for start,x in [(10,485),(11,894),(12,-726.83)]:
        page.goto(base+f"?area=centro&walk={start}&terrain=GEDTM30")
        hud=page.locator("#hud")
        hud.wait_for()
        assert abs(float(hud.get_attribute("data-x"))-x)<.01
    page.goto(base+"?area=centro&walk=1180651093")
    page.locator("#hud").wait_for()
    page.locator("#info").tap()
    note=page.locator("#evidence .field-note")
    note.locator("summary").tap()
    note.locator("[type=file]").set_input_files(dict(name="test.jpg",mimeType="image/jpeg",buffer=data.getvalue()))
    preview=note.locator(".camera svg")
    preview.wait_for()
    assert preview.bounding_box()["width"]>200
    assert "Bloque C" in note.locator(".camera").inner_text()
    assert not errors,errors
    print("PASS local camera preview in the mobile field form")
    browser.close()
