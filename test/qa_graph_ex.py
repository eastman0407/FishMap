"""지점 상태창 그래프: 평평한 꼭대기가 만조 여러 개로 잡혀 시각 글자가 겹치던 것(2026-12-18) + 최대 유속 글자 폭.
단독 실행: python test/qa_graph_ex.py   (QA_INDEX=<다른 index.html> 로 옛 판과 비교 가능)"""
import sys, os, pathlib, threading, functools, math, random
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
ROOT = pathlib.Path(__file__).resolve().parents[1]
IDX = pathlib.Path(os.environ.get("QA_INDEX") or ROOT / "app/src/main/assets/index.html")
class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ROOT / "app/src/main/assets")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
res = []
def check(name, ok): res.append(bool(ok)); print(("✅" if ok else "❌"), name)
from qa_paths import no_server
src = no_server(IDX.read_text(encoding="utf-8")).replace("const TIDE={", "const TIDE=window.TIDE={", 1).replace("function graphData(){", "window.graphData=graphData;window.getT0=()=>t0;function graphData(){", 1)
with sync_playwright() as p:
    b = launch_chromium(p)
    pg = b.new_context(viewport={"width": 390, "height": 844}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/index.html", lambda r: r.fulfill(body=src, content_type="text/html; charset=utf-8"))
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html", wait_until="domcontentloaded"); pg.wait_for_timeout(2500)
    random.seed(3)
    out = pg.evaluate("""() => {
      const T0=getT0().getTime()-864e5, N=6*24*4, t=[],h=[];
      for(let i=0;i<N;i++){const ms=T0+i*6e5; const ph=(ms-T0)/36e5/12.42*2*Math.PI; let v=Math.sin(ph);
        v=Math.max(-.93,Math.min(.93,v*1.25));            // 꼭대기·바닥을 평평하게
        v+=(Math.sin(i*12.9898)*43758.5453%1)*0.004;      // 아주 작은 떨림 = 평평한 곳에 가짜 극값이 여러 개 생김
        t.push(ms); h.push(1.5+v);}
      TIDE.cur={st:null,ser:{t,h,unit:1},k:0};
      const G=graphData(); return {ex:G.ex.map(e=>({k:e.k,hi:e.hi,h:e.h})), n:G.hs.length};
    }""")
    ex = out["ex"]; hi = [e for e in ex if e["hi"]]; lo = [e for e in ex if not e["hi"]]
    check("G1 하루 만조·간조가 각각 3개 이하(한 번의 물때가 여러 개로 안 쪼개짐)", len(hi) <= 3 and len(lo) <= 3)
    check("G2 같은 종류 극값은 3시간(18칸) 넘게 떨어져 있다", all(b["k"] - a["k"] > 18 for L in (hi, lo) for a, b in zip(L, L[1:])))
    check("G3 극값이 하나 이상 잡힌다", len(ex) >= 2)
    check("G4 페이지 오류 없음", not errs)
    print("DBG 극값:", [(e["k"], "만" if e["hi"] else "간") for e in ex])
    b.close()
srv.shutdown()
print(f"결과 {sum(res)}/{len(res)}"); sys.exit(0 if all(res) else 1)
