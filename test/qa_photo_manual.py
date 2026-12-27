"""기록 남기기 창(2026-12-18): 세 길(카메라·앨범·사진 없이)이 같은 모양, 사진 없이 넣기가 기록을 만든다.
단독 실행: python test/qa_photo_manual.py"""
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
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); pg.wait_for_timeout(2300)
    g = pg.evaluate
    g("document.querySelector('[data-main-tab=log]')&&document.querySelector('[data-main-tab=log]').click()"); pg.wait_for_timeout(400)
    g("document.querySelector('#photoAdd').click()"); pg.wait_for_timeout(500)
    check("P1 창 제목이 ‘기록 남기기’", g("document.querySelector('#photoPanel h3').textContent.trim().startsWith('기록 남기기')"))
    w = g("['#photoShoot','#photoPick','#photoManual'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})")
    check("P2 세 단추 폭이 같고 높이 48 이상", len({x[0] for x in w}) == 1 and all(x[1] >= 48 for x in w))
    check("P3 단추마다 아이콘이 있다", g("['#photoShoot','#photoPick','#photoManual'].every(s=>document.querySelector(s+' svg.chartIcon'))"))
    check("P4 처음엔 양식이 숨겨져 있다", g("document.querySelector('#photoBody').hidden"))
    g("document.querySelector('#photoManual').click()"); pg.wait_for_timeout(400)
    check("P5 ‘사진 없이 넣기’를 누르면 양식이 열리고 고르기는 숨는다", g("!document.querySelector('#photoBody').hidden && document.querySelector('#photoChoose').hidden"))
    check("P6 깨진 사진 칸은 안 보이고 시각이 채워진다", g("getComputedStyle(document.querySelector('#photoThumb')).display==='none' && !!document.querySelector('#photoTime').value"))
    g("document.querySelector('#photoFish').value='갑오징어'"); g("document.querySelector('#photoSave').click()"); pg.wait_for_timeout(300)
    check("P6b 자리를 고르지 않으면 저장하지 않고 알려 준다(지도 가운데로 몰래 저장하지 않음)", g("!document.querySelector('#photoPlaceErr').hidden&&document.querySelector('#photoPlaceErr').textContent.includes('자리를 골라')&&document.querySelector('#photoPlace').value===''"))
    g("document.querySelector('#photoPlace').value='map'"); g("document.querySelector('#photoSave').click()"); pg.wait_for_timeout(600)
    saved = g("Object.keys(localStorage).some(k=>/\"src\":\"manual\"/.test(localStorage.getItem(k)||'')&&/갑오징어/.test(localStorage.getItem(k)||''))")
    check("P7 저장하면 사진 없는 기록이 생긴다(src=manual)", saved)
    check("P8 창이 닫힌다", g("!document.querySelector('#photoPanel').classList.contains('show')"))
    g("document.querySelector('#photoAdd').click()"); pg.wait_for_timeout(300); g("document.querySelector('#photoManual').click()"); g("document.querySelector('#photoBack').click()")
    check("P9 ‘다시 고르기’로 세 길 화면으로 돌아간다", g("document.querySelector('#photoBody').hidden && !document.querySelector('#photoChoose').hidden"))
    check("P10 페이지 오류 없음", not errs)
    pg.screenshot(path=str(ROOT / ".qa" / "photo_manual.png")) if (ROOT / ".qa").exists() else None
    b.close()
srv.shutdown()
print(f"결과 {sum(res)}/{len(res)}")
sys.exit(0 if all(res) else 1)
