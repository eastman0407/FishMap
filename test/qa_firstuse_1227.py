"""처음 쓰는 사람의 순서에서 막히던 곳: 검색·조석 다시 받기·GPS·연타·끝내기·백업·알림 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    r = page.evaluate("""async()=>{const f=window.fetch, st=window.setTimeout; window.fetch=(u,o)=>String(u).includes('nominatim')?new Promise((_,no)=>o.signal.addEventListener('abort',()=>no(new Error('abort')))):f(u,o); window.setTimeout=(g,ms,...a)=>st(g,ms===15000?200:ms,...a);
      const q=document.querySelector('#q'); __QA.showMain('map'); q.value='없는동네이름'; document.querySelector('#sform').dispatchEvent(new Event('submit',{cancelable:true}));
      const end=performance.now()+6000; let t=''; do{await new Promise(r=>st(r,100)); t=document.querySelector('#results').textContent;}while(!t.includes('실패')&&performance.now()<end); window.fetch=f; window.setTimeout=st; q.value=''; __QA.showResults(''); return t;}""")
    check('U1 지역 검색의 답이 안 오면 실패를 알리고 할 일을 말한다', '검색 중' not in r and '다시 검색해 주세요' in r, r[-80:])

    page.evaluate("()=>__QA.showMain('today')")
    r = page.evaluate("""()=>{const T=__QA.TIDE; T.fail.set('시험',{n:3,until:Date.now()+9e5}); const c=T.cur; T.cur=null; const d=__QA.todayData, dt=d.tide; d.tide=null; document.querySelector('#todayTide').click(); const n=T.fail.size; T.cur=c; d.tide=dt; return n;}""")
    check('U2 물때를 눌러 다시 받을 때는 쉬는 시간을 기다리지 않는다', r == 0, r)

    start_fishing(page)
    r = page.evaluate("""()=>{const F=__QA.FOLLOW, fix=F.fix, w=F.weak; F.on=true; F.error=''; F.fix=null; F.weak=false; __QA.renderFishLocation(); const a=document.querySelector('#fishLocation').textContent; F.weak=true; __QA.renderFishLocation(); const b=document.querySelector('#fishLocation').textContent; F.fix=fix; F.weak=w; __QA.renderFishLocation(); return [a,b];}""")
    check('U3 GPS가 안 잡히면 이유와 할 일을 말하고 경고가 안 뜬다는 말도 남긴다', '찾고 있어요' in r[0] and '하늘이 트인 곳' in r[1] and '물 차오름 경고' in r[1], r)

    r = page.evaluate("""()=>{const n=__QA.loadLog().length; for(let i=0;i<3;i++)document.querySelector('#depthBox [data-step="1"]')?.click(); const b=document.querySelector('#depthBite'); b.click(); b.click(); return __QA.loadLog().length-n;}""")
    check("U4 '이 층에서 히트'를 연달아 눌러도 한 건만 남는다", r == 1, r)

    page.wait_for_timeout(500)
    before = page.evaluate("[JSON.parse(AndroidBridge.getPref('fishingSession')).started, Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length]")
    page.locator('#fishEnd').click()
    page.wait_for_timeout(300)
    ended = page.evaluate("[document.body.dataset.main, AndroidBridge.getPref('fishingSession'), Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length]")
    back = page.evaluate("()=>{const B=window.AndroidBridge, n=B.notifyStatus; const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide; T.cur=null; d.tide=null; document.querySelector('#toast .undo:not([data-endrec])').click(); const k=Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length; T.cur=c; d.tide=t; return k;}")
    page.wait_for_timeout(1500)
    after = page.evaluate("[JSON.parse(AndroidBridge.getPref('fishingSession')).started, Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length, document.body.dataset.main]")
    check('U5 잘못 끝낸 낚시는 되돌리면 안전 알림까지 그대로 이어진다', ended == ['today', 'null', 0] and before[1] > 0 and back == before[1] and after == [before[0], before[1], 'fish'], [before, ended, back, after])

    r = page.evaluate("""()=>{const B=window.AndroidBridge, s=B.setPref, k=B.getPref('vworldKey'); B.setPref=(n,v)=>n==='vworldKey'?false:s.call(B,n,v); const a=__QA.xferApply({p:{vworldKey:'시험'}}); B.setPref=s; const b=__QA.xferApply({p:{vworldKey:'시험'}}); B.setPref('vworldKey',k||''); return [a,b];}""")
    check('U5b 옮긴 설정을 저장하지 못했으면 성공으로 세지 않는다', r == [{'keys': 0, 'favs': 0, 'miss': 1}, {'keys': 1, 'favs': 0}], r)

    r = page.evaluate("""async()=>{const f=document.querySelector('#bakFile'), t=document.querySelector('#bakText'); t.value='앞서 넣은 글'; const bad={name:'x',text:()=>Promise.reject(new Error('NotReadable'))}; await f.onchange({target:{files:[bad],value:'x'}}); return [t.value,document.querySelector('#bakPreview').textContent];}""")
    check('U6 백업 파일을 못 읽으면 알리고 앞서 넣은 글을 비운다', r[0] == '' and '다시 고르거나' in r[1], r)

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, s=B.scheduleAlarm; let n=0; B.scheduleAlarm=function(){return ++n===1?'err':s.apply(B,arguments);}; const p=__QA.fishSession(), H=36e5, now=Date.now(), t0=now-now%6e5-30*H, T=[...Array(500)].map((_,i)=>t0+i*6e5), tide={k:0,st:{n:'시험',km:1},ser:{at:now,got:now,t:T,h:T.map(t=>150+100*Math.cos((t-now)/H*2*Math.PI/12.4-3)),unit:.01}}; p.rock={ms:now+3*H,dm:20,d:-1};
      AndroidBridge.setPref('alertSet','null'); await __QA.toggleAlert(p,tide,()=>true); B.scheduleAlarm=s; const out=[n,document.querySelector('#toast').textContent]; if(__QA.loadAlert())await __QA.toggleAlert(p,tide,()=>true); return out;}""")
    check('U7 알림 일부를 예약하지 못하면 빠진 알림을 이름으로 알린다', r[0] >= 2 and '예약하지 못했어요' in r[1] and '→' in r[1], r)
    r = page.evaluate("""()=>{const now=Date.now(), s=__QA.fishSession(), a={id:-1,kind:'hi',ms:now+6e5,at:now+3000,deadline:__QA.safetyTime(now+6e5),title:'시험',text:'시험'}; const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide; const al=()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}');
      const go=()=>{__QA.fishSession().alarms=[{...a}]; document.querySelector('#fishEnd').click(); T.cur=null; d.tide=null; document.querySelector('#toast .undo:not([data-endrec])').click(); T.cur=c; d.tide=t; return al()['-1'];};
      const one=go(), was=AndroidBridge.getPref('alertSet'); AndroidBridge.setPref('alertSet',JSON.stringify({lat:s.lat,lng:s.lng,name:'시험',items:[{...a,id:777}]})); const two=go(); AndroidBridge.setPref('alertSet',was||'null'); return [one?.at===a.at,two===undefined];}""")
    check('U5c 되살린 알림은 걸어 둔 시각 그대로이고, 직접 켠 같은 알림과 겹치지 않는다', r == [True, True], r)
    page.evaluate("document.querySelector('#fishEnd').click()")
    check('U8 화면 오류 없음', not errors, errors)
    browser.close()
