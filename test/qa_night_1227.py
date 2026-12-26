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
    r = page.evaluate("""async()=>{const B=window.AndroidBridge, G=B.httpGet; let n=0; const u='https://example.test/qa-same';
      B.httpGet=function(x,id,age){if(!String(x).includes('qa-same'))return G.apply(this,arguments); n++; const k=n; setTimeout(()=>window.__nativeCb(id,200,'{"n":'+k+'}'),150);};
      try{const a=await Promise.all([__QA.rawGet(u,60),__QA.rawGet(u,60),__QA.rawGet(u,90)]); const one=n; const b=await Promise.all([__QA.rawGet(u+'b',60),__QA.rawGet(u+'b',1)]); return [one,new Set(a.map(x=>x.text)).size,n-one,a[0].status,b[1].status];}finally{B.httpGet=G;}}""")
    check('N6 같은 자료를 함께 물으면 한 번만 받고, 더 새것을 바라면 따로 받는다', r == [1, 1, 2, 200, 200], r)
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
    check('N5 화면 오류 없음', not errors, errors)
    browser.close()
