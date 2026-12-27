"""끝내기 되돌리기, 오차가 큰 위치의 히트, 화면이 꺼진 동안의 일 (2026-12-27, Codex 33차)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page)
    page.evaluate('([lat,lng])=>gps.move(lat,lng)', SPOT)
    page.wait_for_function("JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]", timeout=20000)
    AL = "JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]?.at||0"
    page.evaluate("()=>{const s=document.querySelector('#alertLead'); s.value='30'; s.dispatchEvent(new Event('change'));}")   # 30분 전(10:55) 알림이라 12분 뒤에도 아직 울리지 않았다
    page.wait_for_function(f"{AL}==={int(START.timestamp() * 1000) + 25 * 60000}", timeout=20000)
    was = page.evaluate(AL)
    page.clock.set_fixed_time(START + timedelta(minutes=12))
    page.locator('#fishEnd').click()
    page.locator('#restSkip').click()
    page.wait_for_timeout(300)
    off = [page.evaluate(AL), page.evaluate("document.body.dataset.main")]
    page.locator('#toast .undo').click()
    page.wait_for_timeout(500)
    back = page.evaluate(AL)
    r = [was > 0, off, back == was, page.evaluate("document.body.dataset.main")]
    check('N1 남기지 않고 끝낸 낚시도 되돌리면 안전 알림까지 돌아온다', r == [True, [0, 'today'], True, 'fish'], [r, was, back])

    r = page.evaluate("""async()=>{const F=__QA.FOLLOW, w=ms=>new Promise(r=>setTimeout(r,ms)), ask=()=>document.querySelector('#biteAsk').style.display==='flex', s=JSON.parse(localStorage.getItem('qa:fishingSession')), n=()=>__QA.loadLog().length, out=[];
      for(const ac of [900,20]){F.fix={lat:s.lat+.004,lng:s.lng,ac,at:Date.now()}; const a=n(); __QA.fishBiteHere(); await w(200); out.push([ask(),n()-a]);} const x=__QA.loadLog()[0]; window.__onBack(); return [out,Math.abs(x.lat-s.lat)<1e-4];}""")
    check('N2 위치 오차가 떨어진 거리보다 크면 낚시 자리에 적고, 정확하면 어디에 적을지 묻는다', r == [[[False, 1], [True, 0]], True], r)

    r = page.evaluate("""()=>{const N=__QA.NOWF, on=N.on; __QA.showMain('map'); N.on=true; const old=Object.getOwnPropertyDescriptor(Document.prototype,'hidden'); __QA.setT(5); Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); __QA.nowFollow(); const a=__QA.tMin(); delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); const b=__QA.tMin(); N.on=on; return [a,b===__QA.nowMin()];}""")
    check('N3 화면이 꺼진 동안에는 지금 시각을 따라 그리지 않고, 다시 보면 바로 맞춘다', r == [5, True], r)

    r = page.evaluate("()=>['35°99′00″ 129°13′40″','35°13′75″ 129°13′40″'].map(t=>__QA.typedCoords(t))")
    check('N4 60을 넘는 분·초는 좌표로 보지 않는다', r == [None, None], r)
    # 새 회차가 막 나온 때: 가까운 칸만 새 회차이고 나머지는 앞 회차를 받는다
    page.evaluate("""()=>{const R=__QA.ROMS, D=__QA.RD; window.phase=1; window.asks=0; window.realFetch=R.fetchCell; R.mem.clear(); D.have=null; D.pts=[]; D.retryN=0;
      const p=n=>String(n).padStart(2,'0'), day=(d,h)=>{const x=new Date(Date.now()+d*864e5); return x.getFullYear()+'-'+p(x.getMonth()+1)+'-'+p(x.getDate())+' '+p(h)+':00:00';};
      let first=null; R.fetchCell=async b=>{window.asks++; const k=b.w+','+b.s; first??=k; const d0=window.phase===1&&k!==first?-1:0, all=[]; await new Promise(r=>setTimeout(r,k===first?5:120));
        for(let d=d0;d<3;d++)for(let h=0;h<24;h++)for(const [i,j] of [[.02,.02],[.05,.05],[.08,.02],[.02,.08]])all.push({predcDt:day(d,h),lat:b.s+i,lot:b.w+j,crdir:90,crsp:.5,wtem:10});
        return {all,total:all.length,pages:1,cached:false,ageMin:0,urls:[],mixed:false};};
      __QA.showMain('map'); __QA.requestReal();}""")
    page.wait_for_function("__QA.RD.failed.length>0&&!__QA.RD.loading", timeout=15000)
    a = page.evaluate("[__QA.RD.failed.length,window.asks,__QA.errText(new Error('이전 회차의 예보 응답'))]")
    page.evaluate("window.phase=2")
    page.wait_for_function("__QA.RD.failed.length===0&&!__QA.RD.loading&&__QA.RD.pts.length>0", timeout=30000)
    check('N7 새 예보로 바뀌는 사이 못 받은 칸을 화면을 움직이지 않아도 다시 받는다', a[0] > 0 and '새 예보' in a[2], a)
    r = page.evaluate("async()=>{const n=window.asks; await new Promise(r=>setTimeout(r,6500)); return window.asks-n;}")
    check('N8 다 받으면 더 묻지 않는다', r == 0, r)
    # 브이월드 지도: 키가 없으면 서버가 넘겨준다. 못 받은 조각만 다른 지도로 채운다
    r = page.evaluate("""()=>{const B=window.AndroidBridge, T=L.tileLayer, U=L.Util, old=B.getPref('serverUrl'), key=B.getPref('vworldKey'), made=[];
      L.Util={...U,template:(s,o)=>s.replace(/\\{(\\w+)\\}/g,(_,k)=>o[k])};
      L.tileLayer=(u,o)=>{const l={u,h:{},on(n,f){l.h[n]=f;return l;},addTo(){l.shown=true;return l;}}; made.push(l); return l;};
      const go=(k,s)=>{made.length=0; B.setPref('vworldKey',k); B.setPref('serverUrl',s); __QA.rebuildLayers(); const names=[]; for(let i=0;i<3;i++){document.querySelector('#layerBtn').click(); names.push(__QA.mode());} return names;};
      try{const names=go('','https://srv.test'), urls=made.map(l=>l.u); window.__spareFn=made[0].h.tileerror;
        const own=go('MYKEY','https://srv.test'), mine=made.map(l=>l.u); return {names,urls,own,mine,spare:!!made[0].h.tileerror};}
      finally{L.tileLayer=T; L.Util=U; B.setPref('vworldKey',key); B.setPref('serverUrl',old); __QA.rebuildLayers();}}""")
    check('N9 키가 없어도 서버로 브이월드 위성·지명·일반지도를 받는다', r['urls'][:3] == ['https://srv.test/tile/%s/{z}/{y}/{x}' % k for k in ('Satellite', 'Hybrid', 'Base')] and r['names'] == ['esri', 'street', 'sat'], [r['urls'][:3], r['names']])
    # 못 받은 조각: 한 번 더 받고, 또 안 되면 Esri로 메웠다가 원래 사진으로 되돌린다
    PNG = __import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
    asked = {}
    def tile(route):
        u = route.request.url; asked[u] = asked.get(u, 0) + 1; fails = int(u.split('fail=')[1])
        route.fulfill(status=502, body='') if asked[u] <= fails else route.fulfill(body=PNG, content_type='image/png')
    page.route('https://srv.test/t/**', tile); page.route('**/World_Imagery/MapServer/tile/14/7/3', lambda route: route.fulfill(body=PNG, content_type='image/png'))
    seen = page.evaluate("""async()=>{const U=L.Util; L.Util={...U,template:(s,o)=>s.replace(/\\{(\\w+)\\}/g,(_,k)=>o[k])}; const go=n=>{const t=document.createElement('img'), log=[]; t.onerror=()=>window.__spareFn({tile:t,coords:{z:14,x:3,y:7}}); t.onload=()=>log.push(t.src.includes('World_Imagery')?'esri':'own'); document.body.append(t); t.src='https://srv.test/t/'+n+'?fail='+n; return [t,log];};
      const a=[go(0),go(1),go(2)]; await new Promise(r=>setTimeout(r,8000)); L.Util=U; a.forEach(([t])=>t.remove()); return a.map(([t,l])=>l);}""")
    check('N10 못 받은 조각은 한 번 더 받고, 또 안 되면 Esri로 메웠다가 원래 사진으로 되돌린다', seen == [['own'], ['own'], ['esri', 'own']], seen)
    check('N11 자기 키가 있으면 브이월드에 직접 묻는다', all(u.startswith('https://api.vworld.kr/req/wmts/1.0.0/MYKEY/') for u in r['mine'][:3]) and r['own'] == ['esri', 'street', 'sat'] and not r['spare'], r['mine'][:3])
    # 사진 없는 바다를 채운 보라색만 바다색으로 바꾸고, 파란 지붕이 흩어진 육지는 그대로 둔다
    src = page.evaluate("[...document.scripts].map(s=>s.textContent).join('\\n')")
    i = src.find('const SEAFILL='); body = src[i:src.index('function setupLayers(){', i)] if i >= 0 else 'const seaFill=()=>"";'
    r = page.evaluate("""async body=>{const f=new Function(body+';return seaFill;')();
      const pic=async draw=>{const c=document.createElement('canvas'); c.width=c.height=256; const x=c.getContext('2d'); draw(x); const im=new Image(); im.src=c.toDataURL(); await im.decode(); return im;};
      const at=async(u,x,y)=>{const im=new Image(); im.src=u; await im.decode(); const c=document.createElement('canvas'); c.width=c.height=256; const g=c.getContext('2d'); g.drawImage(im,0,0); return [...g.getImageData(x,y,1,1).data].slice(0,3);};
      const sea=await pic(x=>{x.fillStyle='rgb(17,63,74)';x.fillRect(0,0,256,256);x.fillStyle='rgb(59,82,113)';x.fillRect(60,60,120,140);});
      const strip=await pic(x=>{x.fillStyle='rgb(17,63,74)';x.fillRect(0,0,256,256);x.fillStyle='rgb(59,82,113)';x.fillRect(0,20,12,90);});
      const land=await pic(x=>{x.fillStyle='rgb(110,115,100)';x.fillRect(0,0,256,256);x.fillStyle='rgb(59,82,113)';for(let k=0;k<30;k++)x.fillRect(k%6*40+3,(k/6|0)*48+5,12,7);});
      const u=f(sea,12), v=f(strip,12); return {hole:u&&await at(u,120,120), keep:u&&await at(u,20,20), strip:v&&await at(v,4,60), land:f(land,14)};}""", body)
    near = lambda c, t: bool(c) and all(abs(a - b) < 14 for a, b in zip(c, t))
    check('N12 사진 없는 바다의 보라색 네모를 바다색으로 바꾸고, 육지의 파란 지붕은 그대로 둔다', near(r['hole'], (17, 65, 75)) and near(r['keep'], (17, 63, 74)) and near(r['strip'], (17, 65, 75)) and r['land'] == '', r)
    check('N5 화면 오류 없음', not errors, errors)
    browser.close()
