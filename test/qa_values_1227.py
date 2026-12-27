"""화면끼리 어긋나던 값: 바위 잠김 시각·조석 고르기·방향·기록 날씨·이번 주 지난 시간 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    # 물이 한 시간에 1m씩 고르게 오른다. 바위(높이 1m)는 base+62분에 잠긴다
    SER = "const M=6e4, base=Math.floor(Date.now()/6e5)*6e5, T=[...Array(200)].map((_,i)=>base-6e5*6+i*6e5), tide={k:0,st:{n:'시험',km:1},ser:{at:base,got:base,t:T,h:T.map(t=>Math.min(300,Math.max(0,(t-base)/M/60*100-3.3))),unit:.01}};"
    r = page.evaluate("()=>{"+SER+"const f=n=>{const x=__QA.rockSubmergeAfter(-1,base+n*M,tide); return x==null?null:(x-base)/M;}; return [f(0),f(7),f(61.5),f(62.5),f(65),f(69)];}")
    check('V1 바위 잠김 시각은 분 단위로 맞고, 이미 잠긴 바위를 곧 잠긴다고 하지 않는다', r == [62, 62, 62, None, None, None], r)
    r = page.evaluate("()=>{"+SER+"const n=[]; for(let i=1;i<60;i++){const d=-(i/20), x=__QA.rockSubmergeAfter(d,base,tide); if(x!=null&&(__QA.rockExposed(d,__QA.tideAtMs(tide.ser,x))!==false||__QA.rockExposed(d,__QA.tideAtMs(tide.ser,x-M))!==true))n.push(d);} return n;}")
    check('V2 바위 60곳 모두 알린 시각에는 잠겨 있고 1분 전에는 드러나 있다', r == [], r)

    r = page.evaluate("""()=>{const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide, B=__QA.nearestStation(34.92,128.07), far=__QA.nearestStation(35.1,129.03), ser={at:Date.now(),got:Date.now(),t:[...Array(13)].map((_,i)=>Date.now()-36e5+i*6e5),h:Array(13).fill(100),unit:.01};
      T.cur={k:0,st:far,la:35.02,lo:128.07,ser}; d.tide={k:0,st:B,ser}; const same=far.c===B.c, a=__QA.tideFor(34.92,128.07)?.st.c===B.c; d.tide=null; const b=__QA.tideFor(34.92,128.07)?.st.c===far.c; T.cur=c; d.tide=t; return [same,a,b];}""")
    check('V3 이 자리를 덮는 조석이 있으면 지도 가운데 것보다 먼저 쓴다', r == [False, True, True], r)

    r = page.evaluate("""()=>{const W=__QA.WX, N=__QA.WIND, x=W.data, n=N.data, g=__QA.kmaGrid(34.92,128.07), h=Date.now(), a3=v=>[v,v,v], mk=dx=>({grid:{nx:g.nx+dx,ny:g.ny},times:[h-36e5,h,h+36e5],wav:a3(1.7),wsp:a3(7),pcp:a3(0),sky:a3(1),pty:a3(0),u:a3(3),v:a3(4)});
      const f=dx=>{W.data=mk(dx); N.data=mk(dx); try{const q=__QA.biteRecord(34.92,128.07,'시험'); return [q.wav,q.wind];}catch(e){return String(e);}}; const out=[f(0),f(9)]; W.data=x; N.data=n; return out;}""")
    check('V4 멀리 있는 칸의 바람·파고를 이 자리 기록에 적지 않는다', r == [[1.7, 5], [None, None]], r)

    r = page.evaluate("()=>{"+SER+"const R=__QA.RISE, was=R.ev, down={...tide,ser:{...tide.ser,h:tide.ser.t.map(t=>300-(t-base)/M/60*10)}}, f=t=>{R.ev={ms:Date.now()+6e5,dm:10,d:-1,tide:t,key:'시험'}; __QA.riseShow(); return document.querySelector('#riseTide').textContent.includes('차는 중');}; const o=[f(tide),f(down)]; R.ev=null; __QA.riseShow(); R.ev=was; return o;}")
    check("V5 물이 내려가는 중이면 경고에 '차는 중'이라 하지 않는다", r == [True, False], r)
    r = page.evaluate("()=>{"+SER+"const R=__QA.RISE, was=R.ev, f=m=>{R.ev={ms:Date.now()+m*6e4,dm:10,d:-1,tide,key:'시험2'}; __QA.riseShow(); return !document.querySelector('#riseLater').hidden;}; const o=[f(25),f(12)]; R.ev=null; __QA.riseShow(); R.ev=was; return o;}")
    check('V5b 12분 이하로 남으면 10분 뒤 다시 단추를 내지 않는다', r == [True, False], r)
    r = page.evaluate("()=>{"+SER+"const R=__QA.RISE, was=R.ev, W=document.querySelector('#riseWarn'), f=m=>{R.ev={ms:Date.now()+m*6e4,dm:10,d:-1,tide,key:'시험3'}; __QA.riseShow(); return !W.hidden;}; const a=f(20); document.querySelector('#riseLater').click(); const o=[a,f(19),f(8)]; R.ev=null; R.later.delete('시험3'); __QA.riseShow(); R.ev=was; return o;}")
    check('V5c 미룬 뒤 잠김이 앞당겨져 그 전에 잠기면 바로 다시 알린다', r == [True, False, True], r)

    r = page.evaluate("""()=>{const T=__QA.TIDE, c=T.cur, F=__QA.fishData, ft=F.tide, d=__QA.todayData, t=d.tide, B=__QA.nearestStation(34.92,128.07), far=__QA.nearestStation(35.1,129.03), now=Date.now(), ser=o=>({at:now,got:now,t:[...Array(13)].map((_,i)=>now+o-36e5+i*6e5),h:Array(13).fill(100),unit:.01});
      T.cur={k:0,st:far,la:35.02,lo:128.07,ser:ser(0)}; d.tide=null; F.tide={k:0,st:B,ser:ser(-864e5)}; const a=__QA.tideFor(34.92,128.07)===T.cur; F.tide={k:0,st:B,ser:ser(0)}; const b=__QA.tideFor(34.92,128.07)===F.tide; T.cur=c; F.tide=ft; d.tide=t; return [a,b];}""")
    check('V7 지금 시각이 빠진 낚시 자료는 지도 자료를 가리지 않는다', r == [True, True], r)

    r = page.evaluate("""()=>{const W=__QA.WX, x=W.data, R=__QA.RAIN, o=R.obs; W.data=null; R.obs=23; const q=__QA.biteRecord(34.92,128.07,'시험').rain; W.data=x; R.obs=o; return q;}""")
    check('V8 예보를 못 받아도 관측한 비는 기록에 남는다', r == 23, r)

    page.close()
    page = open_page(browser, [[*SPOT, 1, -1.2], [SPOT[0]+.0005, SPOT[1], 1, -2.2]], errors)
    start_fishing(page)
    page.evaluate('([lat,lng])=>gps.move(lat,lng)', SPOT)
    page.wait_for_function("JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]", timeout=20000)
    AL = "JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]"
    first = page.evaluate(AL)
    page.clock.set_fixed_time(START + timedelta(minutes=58))   # 첫 바위(11:25)는 잠겼고 둘째 바위는 아직
    page.wait_for_function(f"{AL}&&{AL}.title!=={first['title']!r}", timeout=20000)
    r = [first['title'], page.evaluate(AL)['title'], read(page, '#fishTime')]
    check('V9 먼저 잠긴 바위가 있어도 더 늦게 잠길 바위의 알림을 예약한다', '11:25' in r[0] and '11:25' not in r[1] and r[2] == '예상 시각 지남', r)

    r = page.evaluate('''async()=>{const R=__QA.ROCK, d=R.data, F=__QA.fishData, p=JSON.parse(localStorage.getItem('qa:fishingSession')), al=()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]?.title||'';
      const was=al(); R.data=null; F.nextRock=null; F.tide={...F.tide}; __QA.renderFish(); await new Promise(r=>setTimeout(r,300)); const mid=al();
      R.data=d; F.tide={...F.tide}; __QA.renderFish(); await new Promise(r=>setTimeout(r,300)); return [was,mid,al()];}''')
    check('V11 바위 자료를 읽기 전에도 걸어 둔 바위 알림은 그대로다', r[0] and r[0] == r[1] == r[2], r)

    before = page.evaluate(AL)
    page.evaluate("""()=>{window.alarmFailure=true; const s=document.querySelector('#alertLead'); s.value='30'; s.dispatchEvent(new Event('change'));}""")
    page.wait_for_timeout(1500)
    kept = page.evaluate(AL)
    page.evaluate("()=>{window.alarmFailure=false;}")
    page.clock.set_fixed_time(START + timedelta(minutes=60))
    page.wait_for_function(f"{AL}&&{AL}.at!=={before['at']}", timeout=20000)
    check('V10 새 예약이 안 되면 앞 예약을 남기고, 1분 뒤 다시 예약한다', kept == before, [before, kept])
    check('V6 화면 오류 없음', not errors, errors)
    browser.close()
