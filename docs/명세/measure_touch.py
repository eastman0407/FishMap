"""화면별 누르는 요소의 실제 크기(CSS px ≈ dp)를 잰다 → touch.json. 실행: PYTHONUTF8=1 python docs/명세/measure_touch.py"""
import sys, json, functools, threading, subprocess, os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
import make_spec as ms, measure_haptic as mh
JS = """([root])=>{const R=document.querySelector(root); if(!R) return [];
const vis=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>4&&r.height>4&&s.visibility!=='hidden'&&s.display!=='none';};
const out=[];const seen=new Set();
for(const e of R.querySelectorAll('button,a[href],input:not([type=hidden]),select,summary,[role=button],[role=tab],[onclick]')){
 if(!vis(e))continue; const box=/^(checkbox|radio)$/.test(e.type||'')?(e.closest('label')||(e.id&&document.querySelector(`label[for="${e.id}"]`))||e):e; const r=box.getBoundingClientRect();
 const lab=(e.getAttribute('aria-label')||e.title||e.innerText||e.id||e.tagName).trim().replace(/\\s+/g,' ').slice(0,24);
 const k=(e.id||'')+lab+Math.round(r.width)+Math.round(r.height); if(seen.has(k))continue; seen.add(k);
 out.push([e.id||e.className.toString().split(' ')[0]||e.tagName,lab,Math.round(r.width*10)/10,Math.round(r.height*10)/10,e.type||e.tagName.toLowerCase()]);}
return out;}"""
def main():
    class H(SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    srv=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(H,directory=str(ms.ASSETS)))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    ms.SRC=f"http://127.0.0.1:{srv.server_port}/index.html"
    mock=subprocess.Popen(["node","test/mock_roms_real.js"],cwd=ms.ROOT,stdout=subprocess.PIPE,env={**os.environ,"QA_EPHEMERAL_MOCK":"1"})
    ms.MOCK=f"http://127.0.0.1:{mock.stdout.readline().decode().strip()}"
    res={}
    try:
        def part(screens):   # 화면을 나눠 동시에 잰다(브라우저는 갈래마다 하나)
            got={}
            with sync_playwright() as p:
                b=p.chromium.launch(executable_path=ms.CHROME)
                for sc in screens:
                    ctx,pg=mh.open_page(b,sc); got[sc["code"]]={"name":sc["name"],"els":pg.evaluate(JS,[sc["root"]])}; ctx.close()
                    print(sc["code"],len(got[sc["code"]]["els"]),flush=True)
                b.close()
            return got
        with ThreadPoolExecutor(4) as pool:
            parts=list(pool.map(part,[ms.SCREENS[i::4] for i in range(4)]))
        res={sc["code"]:next(g[sc["code"]] for g in parts if sc["code"] in g) for sc in ms.SCREENS}
    finally:
        mock.terminate(); srv.shutdown()
        (ms.OUT/"touch.json").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
main()
