"""12월 31일에서 1월 1일로 넘어갈 때의 조석·추천·기록 날짜와, 비거나 끊긴 자료를 지어내지 않는지 본다."""
from datetime import datetime
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
when = lambda *a: datetime(*a, tzinfo=KST)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    START = when(2026, 12, 31, 22, 0)
    page = open_page(browser, [], errors)
    # 만조 23:13, 간조 05:27, 만조 11:41, 간조 17:55 (해마다 같은 시각으로 둔다)
    page.add_init_script("""(()=>{const was=AndroidBridge.httpGet.bind(AndroidBridge);
      AndroidBridge.httpGet=(url,id,age)=>{if(!url.includes('tideFcstHghLw'))return was(url,id,age);
        const q=new URL(url).searchParams, d=q.get('reqDate').replace(/^(....)(..)(..)$/,'$1-$2-$3'); (window.asked??=[]).push(q.get('reqDate'));
        const item=window.cutAt&&d>=window.cutAt?[]:[['05:27',33,2],['11:41',281,3],['17:55',42,4],['23:13',292,1]].map(([t,h,c])=>({obsvtrNm:'삼천포',lat:'34.92',lot:'128.07',predcDt:d+' '+t,predcTdlvVl:h,extrSe:c}));
        setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({response:{header:{resultCode:item.length?'00':'03'},body:{items:{item},totalCount:item.length}}})),3);};})()""")

    # 1. 새해 0시 10분: 어젯밤 만조(23:13)의 승부시간이 추천에도 남는다
    page.clock.set_fixed_time(when(2027, 1, 1, 0, 10))
    page.goto(APP_URL)
    page.wait_for_timeout(1500)
    wins = page.evaluate("(async()=>{const d=__QA.tideDay(); const f=async x=>(await __QA.recStationWins('DT_0061',x)).map(w=>new Date(w.ms).toISOString()); return [await f(d),await f(d+864e5)]})()")
    check('Y1 자정을 넘겨 이어지는 어젯밤 승부시간이 추천에 든다', wins[0][0].startswith('2026-12-31T14:13') and len(wins[0]) == 5, wins[0])
    check('Y2 내일 추천에는 그 전날 밤 구간을 넣지 않는다', wins[1][0].startswith('2027-01-01T20:27'), wins[1])
    asked = page.evaluate('[...new Set(window.asked)].sort()')
    check('Y3 해를 넘긴 날짜로 조석을 받는다', '20270101' in asked and '20270102' in asked and not any(a.startswith('202601') for a in asked), asked)

    # 어젯밤 구간(00:43까지)이 끝나면 오늘 추천을 다시 고른다
    stale = "t=>{const d=__QA.tideDay(),w=ms=>({ms,s:ms-54e5,t:ms+54e5}); return __QA.todayStale({day0:d,pick:[{best:{w:w(d+t*6e4)}}]})}"
    before = page.evaluate(stale, -47)
    page.clock.set_fixed_time(when(2027, 1, 1, 0, 50))
    after = [page.evaluate(stale, -47), page.evaluate(stale, 327)]
    page.clock.set_fixed_time(when(2027, 1, 1, 0, 10))
    check('Y16 어젯밤 구간이 끝나면 오늘 추천을 다시 고른다', [before, *after] == [False, True, False], [before, *after])

    # 2. 조석표와 지도 그래프·요약이 같은 만조 시각을 말한다
    page.evaluate("(async()=>{const T=await __QA.tideExAt(34.925,128.07,__QA.tideDay(),2); window.exs=T.ex; const s={t:[],h:[],unit:1,ex:T.ex}; for(let i=0;i<T.ex.length-1;i++){const a=T.ex[i],b=T.ex[i+1]; for(let m=Math.ceil(a.ms/6e5)*6e5;m<b.ms;m+=6e5){const f=(m-a.ms)/(b.ms-a.ms); s.t.push(m); s.h.push((a.h+b.h)/2+(a.h-b.h)/2*Math.cos(Math.PI*f));}} __QA.TIDE.cur={ser:s,st:{n:'삼천포'}};})()")
    got = page.evaluate("(()=>{const G=__QA.graphData(); return [G.ex.map(e=>Math.round(G.m0+e.k*10)),__QA.tideSummary()]})()")
    check('Y4 지도 그래프의 만조·간조는 10분 칸이 아니라 예보 시각이다', got[0] == [327, 701, 1075, 1393], got[0])
    check('Y5 지도 요약의 만조·간조도 같은 시각이다', '11:41' in got[1] and '05:27' in got[1], got[1])

    # 3. 지도 시간 막대를 만진 채 자정을 넘기면 첫 칸을 '오늘'이라 하지 않고, '지금'이 새 날로 옮긴다
    page.clock.set_fixed_time(when(2026, 12, 31, 23, 50))
    page.goto(APP_URL)
    page.wait_for_timeout(900)
    page.locator('[data-main-tab=map]').click()
    page.evaluate("(()=>{const s=document.querySelector('#slider'); s.value=600; s.dispatchEvent(new Event('input',{bubbles:true}))})()")
    page.clock.set_fixed_time(when(2027, 1, 1, 0, 5))
    page.evaluate('__QA.slDeco()')
    days = page.evaluate("document.querySelector('#vdayTag').hidden?'':document.querySelector('#vdayTag').textContent")
    check('Y6 자정이 지난 뒤에는 보는 날짜를 적는다', '12/31' in days, days)
    page.evaluate("__QA.comparePoints.push({lat:34.9,lng:128.1,name:'가'})")
    page.evaluate("document.querySelector('#nowBtn').click()")
    page.wait_for_timeout(1500)
    days = page.evaluate("[document.querySelector('#vdayTag').hidden, document.querySelector('.wday[aria-pressed=true]')?.textContent.startsWith('오늘'), __QA.nowMin(), document.body.dataset.main]")
    check("Y7 '지금'을 누르면 새해 첫날이 오늘이 된다", days == [True, True, 5, 'map'], days)
    kept = page.evaluate('__QA.comparePoints.map(p=>p.name)')
    check('Y15 날이 바뀌어 새로 열려도 비교에 담은 자리가 남는다', kept == ['가'], kept)

    # 4. 지난해 기록에는 연도가 붙고 한 줄 폭을 넘지 않는다
    page.evaluate("""()=>{const r=(y,m,d)=>({t:new Date(y,m,d,7,30).getTime(),lat:34.925,lng:128.07,name:'삼천포항 큰방파제 끝자리',fish:'감성돔'});
      localStorage.setItem('fishmap.log.v1',JSON.stringify([r(2027,0,1),r(2026,11,25),r(2020,11,25)])); __QA.renderLog();}""")
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(500)
    heads = page.locator('#logList>li .l1 .rcD').all_inner_texts()
    check('Y8 올해가 아닌 기록에만 연도를 붙인다', heads[0].startswith('1/1(금)') and heads[1].startswith('2026/12/25(금)') and heads[2].startswith('2020/12/25(금)'), heads)
    for width in (320, 390):
        page.set_viewport_size({'width': width, 'height': 844})
        over = page.evaluate("document.documentElement.scrollWidth-innerWidth+[...document.querySelectorAll('#logList>li')].filter(e=>e.scrollWidth>e.clientWidth+1||[...e.querySelectorAll('.rcTx,.rcTx *')].some(x=>x.getBoundingClientRect().right>e.getBoundingClientRect().right+1)).length")
        check(f'Y9 {width}px에서 연도가 붙어도 넘치지 않는다', over <= 0, over)

    # 5. 빈 칸과 끊긴 자료
    nums = page.evaluate("[null,undefined,'',' ',0,'0','-1.5'].map(__QA.numOr).map(v=>Number.isNaN(v)?'없음':v)")
    check('Y10 빈 칸은 없음, 0은 0으로 읽는다', nums == ['없음', '없음', '없음', '없음', 0, 0, -1.5], nums)
    gap = page.evaluate("(()=>{const H=36e5,S={t:[0,H,12*H,13*H],vE:[1,1,3,3],vN:[0,0,0,0]}; return [.5,6,12.5].map(h=>__QA.cfAt(S,h*H))})()")
    check('Y11 조류예보가 끊긴 시간에는 유속을 만들지 않는다', gap[0] and gap[1] is None and gap[2], gap)
    edge = page.evaluate("(()=>{const H=36e5,S={t:[0,H,6*H,7*H],vE:[1,2,3,4],vN:[0,0,0,0]}; return [1,1.4,5.6,6].map(h=>__QA.cfAt(S,h*H)?.vE)})()")
    check('Y14 끊긴 구간 바로 앞뒤의 받은 값은 살린다', edge == [2, 2, 3, 3], edge)

    # 6. 다음 해 자료가 아직 없으면 주간 예보를 완성본으로 기억하지 않는다
    page.clock.set_fixed_time(when(2026, 12, 30, 9, 0))
    page.goto(APP_URL)
    page.wait_for_timeout(1200)
    page.evaluate("window.cutAt='2027-01-01'")
    page.evaluate('__QA.weekShow()')
    page.wait_for_timeout(1500)
    page.evaluate("window.cutAt=''; window.asked=[]")
    page.evaluate('__QA.weekShow()')
    page.wait_for_timeout(1500)
    asked = page.evaluate('window.asked')
    check('Y12 새해 자료가 비어 있었으면 다시 열 때 새로 받는다', '20270103' in asked, asked)
    check('Y13 화면 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
