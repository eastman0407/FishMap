"""고른 자리와 자료가 어긋나지 않는지 (2026-12-27 Codex 검토): 다른 해역 조석, 이번 주 → 지도, 자정 추천, 되돌리기, 검색 결과, 비 감점."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.evaluate("()=>{__QA.showMain('map')}")
    page.wait_for_function('!!__QA.TIDE.cur')
    page.wait_for_timeout(400)

    r = page.evaluate("""()=>{__QA.todayData.tide=null; __QA.select(34.93,128.06,'삼천포 앞'); const a=__QA.biteRecord(34.92,128.07,'가'), b=__QA.biteRecord(35.10,129.03,'나'); return [a.rg!=null||a.phase!=null&&a.phase!=='',b.rg??null];}""")
    check('P4 기록에도 다른 해역의 조차를 적지 않는다', r[0] and r[1] is None, r)

    r = page.evaluate("""()=>{const T=__QA.TIDE, real=T.cur, n=Date.now(); __QA.select(34.92,128.07,'삼천포 앞'); const near=[!!__QA.tideShort(),!!__QA.tideSummary(),__QA.graphData().rel];
      __QA.todayData.tide=null; __QA.select(35.10,129.03,'부산 앞'); const far=[__QA.tideShort(),__QA.tideSummary(),__QA.graphData().hs.every(v=>v==null)];
      const other={...real,st:{c:'DT_0005',n:'부산',la:35.10,lo:129.03}}; __QA.todayData.tide=other; const own=__QA.tideShort().includes('부산'); return {near,far,own,st:real.st.c};}""")
    check('P1 고른 자리의 조석이 맞으면 물높이를 보인다', r['near'] == [True, True, False], r)
    check('P2 멀리 떨어진 다른 해역의 조석을 고른 자리 값으로 보이지 않는다', r['far'] == ['', '', True], r)
    check('P3 그 자리의 조석을 이미 받아 뒀으면 그것을 보인다', r['own'], r)

    page.evaluate("()=>{__QA.todayData.tide=null; __QA.select(34.93,128.06,'삼천포 앞'); __QA.select(35.10,129.03,'부산 앞')}")
    try:
        page.wait_for_function("__QA.tideShort().includes('부산')", timeout=6000)
    except Exception:
        pass
    r = page.evaluate("[__QA.tideShort(),__QA.TIDE.cur.st.c]")
    check('P3b 못 받아 둔 먼 자리의 조석은 따로 받아 보인다', '부산' in r[0] and r[1] == 'DT_0061', r)
    n = page.evaluate("async()=>{const B=window.AndroidBridge, g=B.httpGet; const n=[]; B.httpGet=(...a)=>{if(/tide|Tide/.test(a[0]))n.push(a[0].replace(/serviceKey=[^&]*/,'').slice(0,160)); return g.apply(B,a);}; for(let i=0;i<5;i++){__QA.updateUI(); await new Promise(r=>setTimeout(r,60));} B.httpGet=g; return n;}")
    check('P3c 받은 뒤에는 다시 묻지 않는다', n == [], n)


    page.evaluate("""()=>{localStorage.setItem('fishmap.fav','x'); __QA.saveFavs([{lat:34.90,lng:128.00,name:'갑',memo:'메모1'},{lat:34.91,lng:128.02,name:'을',memo:'메모2'},{lat:34.92,lng:128.04,name:'병'}]); __QA.renderFavList(); document.querySelector('#favPanel').classList.add('show');
      const row=document.querySelector('#favList .fav'); row.querySelector('.favMore').click(); row.querySelector('[data-del]').click(); document.querySelector('#favPanel').classList.remove('show');}""")
    page.evaluate("()=>{__QA.select(34.91,128.02,'을'); __QA.pointView('card'); document.querySelector('#fcStar').click(); document.querySelector('#pointRemove').click();}")
    left = page.evaluate('__QA.loadFavs().map(f=>f.name)')
    text = page.locator('#toast').inner_text()
    page.evaluate("()=>document.querySelector('#toast .undo').click()")
    back = page.evaluate('__QA.loadFavs().map(f=>[f.name,f.memo||""])')
    check('P5 목록과 별에서 이어 지운 자리를 메모까지 함께 되돌린다', left == ['병'] and '2곳' in text and back == [['갑', '메모1'], ['을', '메모2'], ['병', '']], [left, text, back])

    page.evaluate("""()=>{const one=(memo)=>{__QA.saveFavs([{lat:34.91,lng:128.02,name:'을',memo}]); __QA.select(34.91,128.02,'을'); __QA.pointView('card'); document.querySelector('#fcStar').click(); document.querySelector('#pointRemove').click();}; one('옛 메모'); one('새 메모'); document.querySelector('#toast .undo').click();}""")
    r = page.evaluate('__QA.loadFavs().map(f=>f.memo)')
    check('P5b 같은 자리를 다시 저장했다 지우면 나중 것 하나만 되살린다', r == ['새 메모'], r)

    r = page.evaluate("""()=>{const q=document.querySelector('#q'); __QA.showResults('<div data-lat="34.9" data-lng="128" data-name="가" tabindex="0">가</div>'); const was=document.querySelectorAll('#results [data-lat], .results [data-lat]').length; q.value='나'; q.dispatchEvent(new Event('input',{bubbles:true})); return [was,document.querySelectorAll('#results [data-lat], .results [data-lat]').length];}""")
    check('P6 검색어를 바꾸면 앞 검색 결과가 바로 사라진다', r == [1, 0], r)

    page.evaluate("()=>{__QA.showMain('today')}")
    page.locator('#todayPlace').click()
    page.wait_for_timeout(300)
    page.evaluate("()=>[...document.querySelectorAll('#todayPlacePanel button')].find(b=>/지역 이름/.test(b.textContent))?.click()")
    page.wait_for_timeout(500)
    page.locator('#q').fill('부')
    page.evaluate("()=>__onBack()")
    one = page.evaluate("[document.activeElement?.id,document.body.dataset.main]")
    name = page.evaluate('__QA.todayLocation().name')
    page.evaluate("()=>{__QA.showResults('<div data-lat=\"35.1\" data-lng=\"129.03\" data-name=\"부산항\" tabindex=\"0\">부산항</div>'); document.querySelector('#results [data-lat]').click()}")
    page.wait_for_timeout(300)
    check('P6b 자리 찾기를 뒤로 가기로 그만두면 다음 검색이 오늘 자리를 바꾸지 않는다', one == ['', 'map'] or one == [None, 'map'], one)
    check('P6c 오늘 자리는 그대로다', page.evaluate('__QA.todayLocation().name') == name == '삼천포항', name)

    r = page.evaluate("""async()=>{const d=__QA.tideDay(), at=d+12*36e5, day={wins:[{s:at-36e5,t:at+36e5,x:{ms:at,hi:true}}]}, place={lat:34.92,lng:128.07}; await __QA.recLoad(); const area=__QA.sggOf(place.lat,place.lng);
      const get=(obs)=>__QA.todayRankedWindows(area,place,day,d,{wx:null,rain:{obs}})[0]; const dry=get(0), wet=get(60); return [dry.score,wet.score];}""")
    check('P7 단기예보가 없어도 관측 비가 많으면 추천 점수를 낮춘다', r[0] is not None and r[1] < r[0], r)

    page.evaluate("()=>{__QA.select(34.90,128.10,'다른 자리'); __QA.showMain('today')}")
    page.wait_for_timeout(500)
    page.locator('#todayWeek').click()
    page.wait_for_selector('#weekBody [data-wmap]')
    page.locator('#weekBody [data-wi]').last.click()
    page.locator('#weekBody [data-wmap]').click()
    page.wait_for_timeout(400)
    r = page.evaluate("[document.querySelector('#fCard').innerText.slice(0,80),__QA.todayLocation().name]")
    check('P8 이 날 지도로 가면 오늘 자리의 상태창이 열린다', r[1] in r[0] and '다른 자리' not in r[0], r)
    page.close()

    page = open_page(browser, [], errors)
    page.wait_for_function('!!__QA.NOWREC.request')
    was = page.evaluate('__QA.NOWREC.request.day0')
    page.evaluate('()=>{__QA.NOWF.on=false}')
    page.clock.set_fixed_time(START + timedelta(days=1))
    page.evaluate("()=>{__QA.REC.busy=false; __QA.todayQueue()}")
    page.wait_for_timeout(800)
    r = page.evaluate('[__QA.NOWREC.request.day0,__QA.tideDay()]')
    check('P9 날이 바뀌면 추천도 새 날짜로 다시 만든다', r[0] == r[1] and r[0] > was, [was, r])

    r = page.evaluate("""async()=>{const W=__QA.WEEK; document.querySelector('#weekPanel').classList.add('show'); W.err=0; await __QA.weekShow(); const full=W.err; W.cache.clear(); if(!W.cur)return ['없음']; W.cur.part=true; W.err=1; const html=document.querySelector('#weekBody').innerHTML.length; const p=__QA.weekShow(); const kept=!!document.querySelector('#weekBody [data-wi]'); await p; return [full,kept,W.err,!!W.cur.part];}""")
    check('P10 일부만 받은 달력은 두고 조용히 다시 받는다', r == [0, True, 0, False], r)
    check('P11 화면 오류 없음', not errors, errors)
    browser.close()
