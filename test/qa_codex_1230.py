# 2026-12-30 점검에서 고친 것: 승부시간 전체의 파도 경고, 옮기기 링크가 파일로 왔을 때
import sys
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR

res = []


def ok(name, cond, extra=''):
    res.append(bool(cond)); print(('✅' if cond else '❌'), name, extra)


with sync_playwright() as p:
    br = launch_chromium(p); pg = br.new_page(viewport={'width': 390, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/leaflet*.js', lambda r: r.fulfill(path=str(QA_DIR / 'stub.js')))
    pg.add_init_script("localStorage.setItem('onbSeen','1')")
    pg.goto(APP_URL); pg.wait_for_timeout(2000)
    got = pg.evaluate("""()=>{const s=Date.now()+3600e3, times=[0,1,2,3].map(i=>s+i*3600e3), n=[null,null,null,null];
      const c={wx:{times,wav:[0.5,0.5,1.7,2.7],wsp:[1,1,1,1],pcp:n,sky:n,pty:n},rain:{obs:null}};
      return __QA.weekWarn(c,{lat:34.9,lng:128.0},{s,t:s+3*3600e3}).join('|');}""")
    ok('W1 승부시간 끝의 높은 파도를 알린다', '2.7m' in got and '갯바위 위험' in got and '1.7m' not in got, got)
    bad=pg.evaluate("""()=>{const enc=o=>'#cfg-'+btoa(unescape(encodeURIComponent(JSON.stringify(o)))).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');
      const d=__QA.xferParse(enc({v:1,exp:Date.now()+6e5,f:{length:'<img src=x onerror=window.__hit=1>'},p:{dataKey:5}}));
      const e=__QA.xferParse(enc({v:1,exp:Date.now()+6e5,f:[{a:34.9,o:128,n:{toString:'x'}},{a:'x',o:1}]}));
      return [d.f.length,Object.keys(d.p).length,e.f.length,e.f[0].n];}""")
    ok('X1 링크의 이상한 값은 버린다', bad==[0,0,1,'자리'], bad)
    ok('W2 화면 오류 없음', not errs, errs[:2])
    br.close()

print(f'결과 {sum(res)}/{len(res)}')
sys.exit(0 if all(res) else 1)
