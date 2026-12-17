"""따라가기(B1-3)를 켠 채 상태창을 닫으면 다음 GPS 위치가 와도 다시 안 열려야 한다(2026-12-18 고침).
단독 실행: python test/qa_follow.py  (로컬 서버를 직접 띄운다)"""
import sys, pathlib, threading, functools
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
ROOT = pathlib.Path(__file__).resolve().parents[1]
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ROOT / "app/src/main/assets")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
res = []
def check(name, ok): res.append(bool(ok)); print(("✅" if ok else "❌"), name)
with sync_playwright() as p:
    b = launch_chromium(p)
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, geolocation={"latitude": 34.95, "longitude": 128.0}, permissions=["geolocation"])
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_timeout(2300)
    g = lambda js: pg.evaluate(js)
    card = lambda: g("document.querySelector('#fCard').classList.contains('show')")
    g("document.querySelector('[data-main-tab=map]').click()"); pg.wait_for_timeout(500)
    pg.click("#locBtn"); pg.wait_for_timeout(1800); check("F1 내 위치를 누르면 상태창이 열린다", card())
    pg.click("#locBtn"); pg.wait_for_timeout(1000); check("F2 한 번 더 누르면 따라가기가 켜진다", g("document.querySelector('#locBtn').classList.contains('follow')"))
    pg.click("#fcClose"); pg.wait_for_timeout(500); check("F3 상태창을 닫으면 닫힌다", not card())
    stay = True
    for i in range(3):
        ctx.set_geolocation({"latitude": 34.95 + 0.0003 * (i + 1), "longitude": 128.0}); pg.wait_for_timeout(1500)
        stay = stay and not card()
    check("F4 새 GPS 위치가 세 번 와도 상태창이 다시 안 열린다", stay)
    check("F5 따라가기는 계속 켜져 있다", g("document.querySelector('#locBtn').classList.contains('follow')"))
    check("F6 페이지 오류 없음", not errs)
    b.close()
srv.shutdown()
print(f"결과 {sum(res)}/{len(res)}")
sys.exit(0 if all(res) else 1)
