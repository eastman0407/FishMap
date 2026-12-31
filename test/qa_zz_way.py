from pathlib import Path
exec((Path(__file__).parent / 'qa_zz_ny.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
a, b = "['UUU','4'],['VVV','-3'],['WAV','0.7']", "['UUU','8'],['VVV','-3'],['WAV','1.2']"
assert BRIDGE.count(a) == 1; BRIDGE = BRIDGE.replace(a, b)
c = "item.push({category,fcstValue,fcstDate:day,fcstTime:'1000'});"
assert BRIDGE.count(c) == 1; BRIDGE = BRIDGE.replace(c, "for(let h=0;h<72;h++){const x=new Date(Date.parse(day.replace(/(....)(..)(..)/,'$1-$2-$3')+'T00:00:00Z')+h*36e5).toISOString(); item.push({category,fcstValue,fcstDate:x.slice(0,10).replaceAll('-',''),fcstTime:x.slice(11,13)+'00'});}")
num = lambda t: int(''.join(c for c in t.split('점')[0] if c.isdigit()) or -1)
TOD = "()=>document.querySelector('#todayWinScoreText').textContent"
REC3 = "()=>[...document.querySelectorAll('#nowRec .rr .sc')].map(e=>e.textContent)"
def ready(page): page.wait_for_function("()=>document.querySelectorAll('#nowRec .rr').length&&/\\d점/.test(document.querySelector('#todayWinScoreText').textContent)&&!__QA.REC.busy", timeout=25000); page.wait_for_timeout(400)
def week(page):
    page.locator('#todayWeek').click(); page.wait_for_function("()=>document.querySelector('#weekBody [data-wscore]')", timeout=15000); page.wait_for_timeout(300)
    r = page.evaluate("()=>document.querySelector('#weekBody [data-wscore]').innerText"); page.locator('#weekClose').click(); page.wait_for_timeout(200); return r
def way(page, box, v): page.locator(f'{box} [data-way={v}]').click(); page.wait_for_timeout(350)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = opent(browser, [], errors, when(2026,12,31,10,0)); page.wait_for_timeout(600)
    print('날씨', page.evaluate("()=>{const w=__QA.WX.data; return w&&[w.times.length,w.wav.slice(0,2),w.wsp.slice(0,2)]}"))
    way(page, '#todayWay', 'w'); ready(page); w0, r0 = page.evaluate(TOD), page.evaluate(REC3); k0 = week(page)
    page.locator('#todayWinScore').click(); page.wait_for_timeout(200); box0 = page.locator('#todayScoreBox').inner_text()
    way(page, '#todayWay', 'b'); w1, box1 = page.evaluate(TOD), page.locator('#todayScoreBox').inner_text()
    check('1 오늘 탭 점수가 바로 낮아짐', 0 < num(w1) < num(w0), [w0, w1]); check("2 근거에 '선상 기준'", '선상 기준' in box1 and '선상 기준' not in box0, [box0[-60:], box1[-70:]])
    page.wait_for_timeout(1500); ready(page); r1 = page.evaluate(REC3); check('3 오늘 추천도 낮아짐', num(r1[0]) < num(r0[0]), [r0, r1])
    k1 = week(page); check('4 이번 주 보기도 같은 점수', num(k1) < num(k0) and num(k1) == num(w1), [k0, k1, w1])
    # 자리 추천 목록(출조 도우미)에 받아 둔 것
    page.evaluate("()=>{const T=__QA.REC.today; __QA.REC.res={...T,pick:T.pick.map(c=>({...c}))}; document.querySelector('#todayPlan').click();}"); page.wait_for_timeout(500)
    page.evaluate("()=>document.querySelector('.ptabs [data-tab=rec]').click()"); LIST = "()=>[...document.querySelectorAll('#recList .rcs b')].map(e=>+e.textContent)"
    l1 = page.evaluate(LIST); page.evaluate("()=>document.querySelector('#planPanel').classList.remove('show')"); way(page, '#todayWay', 'w'); l2 = page.evaluate(LIST)
    check('5 받아 둔 자리 추천 목록도 새 기준', bool(l1) and l2 and l2[0] > l1[0] and l2 == sorted(l2, reverse=True), [l1, l2])
    ready(page); r2 = page.evaluate(REC3); check('6 다시 워킹이면 처음 점수', r2 == r0 and page.evaluate(TOD) == w0, [r2, r0]); check('7 다시 맞춘 값과 새로 계산한 값이 같음', l2[:3] == [num(x) for x in r2], [l2, r2])
    page.evaluate("()=>{const c=__QA.REC.today.pick[0]; window._p=[c.la,c.lo]; __QA.REC.res=null;}")
    # 낚시 중 바꾸기와 기록 점수
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(700); BITE = "()=>{const r=__QA.biteRecord(%f,%f,'시험'); return [r.sc,r.scs];}" % tuple(SPOT)
    b0 = page.evaluate(BITE); page.locator('#fishWayPick [data-way=b]').click(); b1 = page.evaluate(BITE); page.wait_for_timeout(2500); b2 = page.evaluate(BITE)
    P = "()=>{const c=window._p; const r=__QA.biteRecord(c[0],c[1],'시험'); return [r.sc,r.scs];}"
    check('8b 추천 자리에서 남긴 기록 점수도 선상 기준', (lambda q: q[0] == num(r1[0]))(page.evaluate(P)), [page.evaluate(P), r1[0], r0[0]])
    check('8 낚시 중 선상으로 바꾸면 기록 점수도 선상 기준', b1[0] < b0[0] and b2[0] < b0[0], [b0, b1, b2])
    page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(500); check('9 오늘 탭으로 돌아와도 새 점수', num(page.evaluate(TOD)) == num(w1), page.evaluate(TOD))
    # 낚시 쪽은 선상, 설정은 워킹인 채 앱을 다시 엶 (합치기·백업 뒤)
    page.evaluate("()=>__QA.setPref('fishWay','w')"); page.reload(); page.wait_for_timeout(2500)
    x = page.evaluate("()=>[__QA.fishSession()?.way,__QA.pref('fishWay','')]"); page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(2500)
    p = page.evaluate("()=>[...document.querySelectorAll('#todayWay [aria-pressed=true]')].map(e=>e.textContent)"); check('10 이어 하는 낚시와 설정이 어긋나지 않음', x == ['b', 'b'] and num(page.evaluate(TOD)) == num(w1), [x, p, page.evaluate(TOD)])
    page.close(); check('오류 없음', not errors, errors); browser.close()
