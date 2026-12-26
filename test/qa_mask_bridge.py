"""흐름선용 바다 지도: ① 물 위 청록 가는 선(OSM 항 입구)이 벽이 되지 않는다 ② 다리 선 위 다리 밑 물길이 열린다(2026-12-18 늑도항·늑도대교).
가짜 타일을 쓰므로 인터넷이 필요 없다. 단독 실행: python test/qa_mask_bridge.py"""
import sys, pathlib, threading, functools, io
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
from qa_browser import launch_chromium
ROOT = pathlib.Path(__file__).resolve().parents[1]
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ROOT / "app/src/main/assets")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
import os
SRC = (pathlib.Path(os.environ["QA_INDEX"]) if os.environ.get("QA_INDEX") else ROOT / "app/src/main/assets/index.html").read_text(encoding="utf-8").replace(
    "function isWater(x,y){", "window.__mk=()=>({mask,mW,mH,BRIDGE:typeof BRIDGE!=='undefined'?BRIDGE:{}});window.__carve=()=>typeof bridgeCarve==='function'&&bridgeCarve(mask,mW,mH,window.__bridgeView);function isWater(x,y){", 1).replace(
    "const map=L.map(", "const map=window.__map=L.map(", 1).replace("const FINE={on:true,", "const FINE={on:false,", 1)  # OSM 타일 읽기만 시험(12m 해안선 덮어쓰기 끔)
from qa_paths import no_server
SRC = no_server(SRC)  # 운영 중인 파이를 부르지 않는다
import math
LAT, LON, Z = 34.9262, 128.0425, 16
n = 2 ** Z; TX = int((LON + 180) / 360 * n); TY = int((1 - math.asinh(math.tan(math.radians(LAT))) / math.pi) / 2 * n)
def tile(feat):
    im = Image.new("RGB", (256, 256), (170, 211, 223)); d = ImageDraw.Draw(im)
    if feat:
        d.line([(0, 100), (256, 100)], fill=(145, 198, 190), width=2)          # 물 위 청록 가는 선(양옆 물)
        d.rectangle([0, 200, 256, 256], fill=(242, 239, 233))                    # 아래쪽 육지
        d.line([(0, 200), (256, 200)], fill=(145, 198, 190), width=2)            # 육지 경계의 선(한쪽이 육지)
        d.line([(180, 20), (180, 90)], fill=(220, 190, 140), width=4)            # 다리(도로 색), 위·아래·양옆이 물
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
PNG_F, PNG_W = tile(True), tile(False)
def tile_route(r):
    u = r.request.url.split("/"); z, x, y = int(u[-3]), int(u[-2]), int(u[-1].split(".")[0])
    r.fulfill(body=PNG_F if (z, x, y) == (Z, TX, TY) else PNG_W, content_type="image/png")
res = []
def check(name, ok): res.append(bool(ok)); print(("✅" if ok else "❌"), name)
with sync_playwright() as p:
    b = launch_chromium(p)
    pg = b.new_context(viewport={"width": 390, "height": 700}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/index.html", lambda r: r.fulfill(body=SRC, content_type="text/html; charset=utf-8"))
    pg.route("**/tile.openstreetmap.org/**", tile_route)
    pg.route("**/bridge-lines.json", lambda r: r.fulfill(body='{"v":1,"rows":[]}', content_type="application/json"))
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_timeout(2500)
    g = lambda js: pg.evaluate(js)
    g("document.querySelector('[data-main-tab=map]').click()"); pg.wait_for_timeout(400)
    g(f"__map.setView([{LAT},{LON}],{Z},{{animate:false}})"); pg.wait_for_timeout(3000)
    # 타일 픽셀(px,py) → 마스크 칸
    cell = lambda px, py: g("(()=>{const v=window.__bridgeView; return [Math.round((%d*256+%d-v.nw.x)*v.f/3),Math.round((%d*256+%d-v.nw.y)*v.f/3)]})()" % (TX, px, TY, py))
    isw = lambda c: g("(()=>{const K=__mk(); const x=%d,y=%d; return K.mask[y*K.mW+x]===1})()" % (c[0], c[1]))
    check("M1 바다 지도가 만들어졌다", g("!!__mk().mask"))
    # 물 위 청록 선(타일 y=100) 위 여러 점이 모두 바다
    pts = [cell(px, 100) for px in (20, 60, 100, 140, 200, 230)]
    check("M2 물 위 청록 가는 선은 벽이 아니다(6곳 모두 바다)", all(isw(c) for c in pts))
    # 육지 쪽(타일 y=230)은 바다가 아니고, 육지 경계의 청록 선(y=200)도 벽으로 남는다
    check("M3 육지 면은 바다가 아니다", not any(isw(cell(px, 230)) for px in (30, 120, 200)))
    check("M4 육지 경계(한쪽이 육지)의 청록 선은 벽으로 남는다", not any(isw(cell(px, 201)) for px in (30, 120, 200)))
    # 다리: 타일 x=180, y=20..90 — 다리 색은 벽(깎기 전), 다리 선을 주면 열린다
    br = cell(180, 55); check("M5 다리(도로색) 자리는 깎기 전엔 벽이다", not isw(br))
    ll = g("""(()=>{const v=window.__bridgeView; const q=(px,py)=>{const c=__map.unproject(L.point(%d*256+px,%d*256+py),v.z); return [c.lat,c.lng];}; const a=q(180,10),b=q(180,98); return [a[0],a[1],b[0],b[1]]})()""" % (TX, TY))
    g("(()=>{__mk().BRIDGE.rows=[[%s]]; window.__carve();})()" % ",".join(map(str, ll)))
    check("M6 다리 선을 주면 다리 밑 칸이 바다가 된다", isw(br))
    # 다리 선이 육지 위(타일 y=200~256, 양옆이 육지)를 지나도 육지는 안 열린다
    llL = g("""(()=>{const v=window.__bridgeView; const q=(px,py)=>{const c=__map.unproject(L.point(%d*256+px,%d*256+py),v.z); return [c.lat,c.lng];}; const a=q(60,210),b=q(200,240); return [a[0],a[1],b[0],b[1]]})()""" % (TX, TY))
    g("(()=>{__mk().BRIDGE.rows=[[%s]]; window.__carve();})()" % ",".join(map(str, llL)))
    check("M7 육지 위로 지나는 다리 선은 육지를 바다로 바꾸지 않는다", not any(isw(cell(px, 230)) for px in (90, 130, 170)))
    # M9: 다리 자료를 처음 못 읽어도 빈 목록으로 굳지 않고, 다음 바다 지도 때 다시 읽는다
    pg2 = b.new_context(viewport={"width": 390, "height": 700}).new_page(); calls = {"n": 0}
    def br_route(r):
        calls["n"] += 1
        if calls["n"] == 1: r.abort()
        else: r.fulfill(body='{"v":1,"rows":[[34.9,128.0,34.91,128.0]]}', content_type="application/json")
    pg2.route("**/index.html", lambda r: r.fulfill(body=SRC, content_type="text/html; charset=utf-8"))
    pg2.route("**/tile.openstreetmap.org/**", tile_route); pg2.route("**/bridge-lines.json", br_route)
    pg2.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg2.wait_for_timeout(2500)
    pg2.evaluate("document.querySelector('[data-main-tab=map]').click()"); pg2.wait_for_timeout(400)
    pg2.evaluate(f"__map.setView([{LAT},{LON}],{Z},{{animate:false}})"); pg2.wait_for_timeout(2500)
    pg2.evaluate(f"__map.setView([{LAT+0.001},{LON}],{Z},{{animate:false}})"); pg2.wait_for_timeout(2500)
    pg2.evaluate(f"__map.setView([{LAT-0.001},{LON}],{Z},{{animate:false}})"); pg2.wait_for_timeout(2500)
    nrows = pg2.evaluate("(__mk().BRIDGE.rows||[]).length")
    check("M9 다리 자료를 처음 못 읽어도 다음에 다시 읽는다(요청 %d번, 다리 %d개)" % (calls["n"], nrows), calls["n"] >= 2 and nrows == 1)
    check("M8 오류 없음", not errs)
    b.close()
srv.shutdown()
print(f"\n결과: {sum(res)}/{len(res)} 통과"); sys.exit(0 if all(res) else 1)
