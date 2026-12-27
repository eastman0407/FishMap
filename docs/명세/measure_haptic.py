"""명세 요소를 실제로 눌러서 '진동 요청 횟수·종류'와 '새로 뜬 토스트 문구'를 잰다(브라우저 측정).
- 코드를 글로 읽는 방식(make_spec.py)은 길게 누르기 진동을 탭으로 잘못 읽는 등 틀릴 수 있어서 측정으로 바로잡는다.
- 요소마다 새 화면으로 열어 한 번 탭한다(서로 영향 없게). 결과는 docs/명세/measured.json.
- 한계: '앱이 진동을 요청했는가'까지만 안다. 폰이 실제로 울리는지는 폰 설정·기종 몫이라 실기기 확인(confirmed.json)이 따로 필요하다.
실행: PYTHONUTF8=1 python docs/명세/measure_haptic.py [화면코드 ...]   (오래 걸린다 — 백그라운드 권장)"""
import sys, json, os, functools, threading, subprocess, datetime, pathlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import make_spec as ms
sys.path.insert(0, str(ms.ROOT / "test"))
from qa_paths import no_server

OUT = ms.OUT
KEEP = """([root,vw])=>{const R=document.querySelector(root); if(!R) return [];
const visible=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>4&&r.height>4&&s.visibility!=='hidden'&&s.display!=='none'&&e.closest('[hidden]')==null;};
const els=[...R.querySelectorAll('button,a[href],input,select,textarea,summary,[role=button],[role=tab],[onclick]')].filter(visible);
const seen=new Set();const out=[];
for(const e of els){
  const lab=(e.getAttribute('aria-label')||e.title||e.innerText||e.placeholder||'').trim().replace(/\\s+/g,' ').slice(0,40);
  const key=(e.id||'')+'|'+lab+'|'+e.tagName; if(seen.has(key))continue; seen.add(key);
  const r=e.getBoundingClientRect();
  if(!(r.width<vw*0.99||e.tagName.toLowerCase()!=='div'))continue;
  out.push([r.left+r.width/2,r.top+r.height/2,e.type||'']);
}
return out;}"""
HOOK = """(()=>{window.__h0=window.__hap||0;window.__kinds=[];const t=document.querySelector('#toast');window.__t0=t?t.innerText:'';})()"""
READ = """(()=>{const t=document.querySelector('#toast');const v=t&&getComputedStyle(t).visibility!=='hidden'&&t.innerText;const n=(window.__hap||0)-(window.__h0||0);return {hk:n>0?Array(n).fill(window.__hapLast||'tick'):[],toast:(v&&t.innerText!==window.__t0)?t.innerText.replace(/\\s+/g,' ').slice(0,90):''};})()"""


def open_page(b, sc):
    kw = dict(viewport={"width": 390, "height": 3000 if sc["mode"] == "panel" else 844}, device_scale_factor=1, has_touch=True)
    if sc.get("geo"):
        kw.update(geolocation={"latitude": 37.5, "longitude": 127.0}, permissions=["geolocation"])
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    if sc.get("fc"):
        pg.clock.set_fixed_time(datetime.datetime.now().replace(hour=10, minute=0, second=0, microsecond=0))
        pg.add_init_script(ms.BRIDGE.replace("__MOCK__", ms.MOCK))
    # 다른 시험과 같은 페이지로 잰다: 실제 서버를 부르지 않고, 처음 켤 때의 위치 물음이 화면을 덮지 않게
    html = no_server((ms.ASSETS / "index.html").read_text(encoding="utf-8"))
    pg.route(ms.SRC, lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8"))
    pg.goto(ms.SRC); pg.wait_for_timeout(2200)
    ms.run_pre(pg, sc["pre"]); pg.wait_for_timeout(300)
    return ctx, pg


def main():
    want = set(sys.argv[1:])
    class H(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ms.ASSETS)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ms.SRC = f"http://127.0.0.1:{srv.server_port}/index.html"
    mock = subprocess.Popen(["node", "test/mock_roms_real.js"], cwd=ms.ROOT, stdout=subprocess.PIPE, env={**os.environ, "QA_EPHEMERAL_MOCK": "1"})
    ms.MOCK = f"http://127.0.0.1:{mock.stdout.readline().decode().strip()}"
    mp = OUT / "measured.json"
    res = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=ms.CHROME)
            for sc in ms.SCREENS:
                if want and sc["code"] not in want:
                    continue
                ctx, pg = open_page(b, sc)
                pts = pg.evaluate(KEEP, [sc["root"], 390]); ctx.close()
                print(sc["code"], len(pts), "요소 측정 시작", flush=True)
                for i, (x, y, typ) in enumerate(pts):
                    n = f"{sc['code']}-{i+1}"
                    if typ == "file":
                        res[n] = {"skip": "파일 선택 칸"}; continue
                    try:
                        ctx, pg = open_page(b, sc)
                        pg.evaluate(HOOK)
                        pg.touchscreen.tap(x, y); pg.wait_for_timeout(700)
                        r = pg.evaluate(READ)
                        res[n] = {"n": len(r["hk"]), "kinds": r["hk"], "toast": r["toast"]}
                    except Exception as e:  # 한 요소 실패가 전체를 멈추지 않게
                        res[n] = {"err": str(e)[:80]}
                    finally:
                        try: ctx.close()
                        except Exception: pass
                    print(" ", n, res[n], flush=True)
                mp.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            b.close()
    finally:
        mock.terminate(); srv.shutdown()
        mp.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
