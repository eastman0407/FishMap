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

    r = page.evaluate("""()=>{const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide, B=__QA.nearestStation(34.92,128.07), far=__QA.nearestStation(35.02,128.07), ser={at:Date.now(),got:Date.now(),t:[Date.now()-36e5,Date.now()+36e5],h:[100,100],unit:.01};
      T.cur={k:0,st:far,la:35.02,lo:128.07,ser}; d.tide={k:0,st:B,ser}; const same=far.c===B.c, a=__QA.tideFor(34.92,128.07)?.st.c===B.c; d.tide=null; const b=__QA.tideFor(34.92,128.07)?.st.c===far.c; T.cur=c; d.tide=t; return [same,a,b];}""")
    check('V3 이 자리를 덮는 조석이 있으면 지도 가운데 것보다 먼저 쓴다', r[1:] == [True, True], r)

    r = page.evaluate("""()=>{const W=__QA.WX, N=__QA.WIND, x=W.data, n=N.data, g=__QA.kmaGrid(34.92,128.07), h=Date.now(), a3=v=>[v,v,v], mk=dx=>({grid:{nx:g.nx+dx,ny:g.ny},times:[h-36e5,h,h+36e5],wav:a3(1.7),wsp:a3(7),pcp:a3(0),sky:a3(1),pty:a3(0),u:a3(3),v:a3(4)});
      const f=dx=>{W.data=mk(dx); N.data=mk(dx); try{const q=__QA.biteRecord(34.92,128.07,'시험'); return [q.wav,q.wind];}catch(e){return String(e);}}; const out=[f(0),f(9)]; W.data=x; N.data=n; return out;}""")
    check('V4 멀리 있는 칸의 바람·파고를 이 자리 기록에 적지 않는다', r == [[1.7, 5], [None, None]], r)

    r = page.evaluate("()=>{"+SER+"const R=__QA.RISE, was=R.ev, down={...tide,ser:{...tide.ser,h:tide.ser.t.map(t=>300-(t-base)/M/60*10)}}, f=t=>{R.ev={ms:Date.now()+6e5,dm:10,d:-1,tide:t,key:'시험'}; __QA.riseShow(); return document.querySelector('#riseTide').textContent.includes('들어오는 중');}; const o=[f(tide),f(down)]; R.ev=null; __QA.riseShow(); R.ev=was; return o;}")
    check("V5 물이 내려가는 중이면 경고에 '들어오는 중'이라 하지 않는다", r == [True, False], r)
    check('V6 화면 오류 없음', not errors, errors)
    browser.close()
