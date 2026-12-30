from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = browser.new_context(viewport=dict(width=390, height=844)).new_page(); page.on('pageerror', lambda e: errors.append(str(e)))
    open_page(page); page.wait_for_timeout(800)
    page.evaluate("()=>{__QA.setPref('serverUrl','http://ocean.test');}")
    r = page.evaluate("""async()=>{const W=__QA.WINDMAP, w=ms=>new Promise(r=>setTimeout(r,ms)), real=window.fetch, T=()=>document.querySelector('.windLegT').textContent, out={}; let bad=true, n=0;
      const H=Array.from({length:81},(_,i)=>i*3), g=age=>({cycle:new Date(Date.now()-age*36e5).toISOString(),hours:H,source:'t',scale:10,grid:{lat0:32,lon0:123,dlat:1,dlon:1,ny:8,nx:10},u:H.map(()=>Array(80).fill(30)),v:H.map(()=>Array(80).fill(0))});
      window.fetch=(u,o)=>String(u).includes('/ocean/wind')?(n++,w(100).then(()=>{if(bad)throw new Error('x'); return new Response(JSON.stringify(g(3)),{status:200});})):real(u,o);
      W.data=null; W.at=0; __QA.windMapSet(true); await w(60); out.busy=T(); await w(300); out.fail=T();
      bad=false; window.dispatchEvent(new Event('online')); await w(500); out.ok=T(); out.n=n; __QA.windMapDraw(); await w(100); out.n2=n;
      __QA.vdaySet(15); await w(200); out.far=T(); __QA.vdaySet(0); await w(200); out.back=T();
      W.data=g(40); W.at=0; bad=true; __QA.windMapDraw(); await w(400); out.stale=T(); bad=false; const k=n; window.dispatchEvent(new Event('online')); await w(500); out.staleBack=[n-k,T()]; __QA.windMapSet(false); window.fetch=real; return out;}""")
    print(r)
    ok = [r['busy'] == '바람 받는 중', r['fail'] == '바람 못 받음', r['ok'] == '바람 m/s' and r['n'] == r['n2'], r['far'] == '바람 예보 없음' and r['back'] == '바람 m/s', r['stale'] == '바람 예보 없음' and r['staleBack'] == [1, '바람 m/s'], not errors]
    print(ok, errors[:2]); print(f'결과 {sum(ok)}/{len(ok)}', flush=True); browser.close()
