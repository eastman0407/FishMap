"""실제 낚시 흐름: 선상 히트 위치, 잘못 누른 히트 지우기, 어종 안 적은 기록 모아 보기 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
LOG = "()=>__QA.loadLog().map(r=>[r.lat,r.lng,r.name,r.fish])"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    page = open_page(browser, [], errors)
    page.evaluate("()=>localStorage.setItem('fishmap.log.v1','[]')")
    page.locator('#todayWay [data-way=b]').click()
    start_fishing(page)
    first = [SPOT[0] + .003, SPOT[1]]
    page.evaluate('([a,b])=>gps.move(a,b)', first); page.wait_for_timeout(300)
    page.locator('#fishBite').click(); page.wait_for_timeout(600)
    second = [SPOT[0] + .02, SPOT[1]]
    page.evaluate('([a,b])=>gps.move(a,b)', second); page.wait_for_timeout(300)
    page.locator('#fishBite').click(); page.wait_for_timeout(600)
    r = page.evaluate(LOG)
    check('A1 선상에서는 묻지 않고 히트마다 지금 위치로 남는다', len(r) == 2 and abs(r[1][0] - first[0]) < 1e-4 and abs(r[0][0] - second[0]) < 1e-4 and not visible(page, '#biteAsk'), r)
    check('A2 1km 안이면 자리 이름을, 멀면 내 위치라고 적는다', r[1][2] == '삼천포항' and r[0][2] == '내 위치', r)

    box = page.evaluate("()=>[...document.querySelectorAll('#fishRecentList .frDel')].map(b=>{const c=b.getBoundingClientRect(); return [Math.round(c.width),Math.round(c.height)];})")
    check('B1 최근 기록마다 44px 이상의 지우기가 있다', len(box) == 2 and all(w >= 44 and h >= 44 for w, h in box), box)
    page.evaluate("()=>document.querySelectorAll('#fishRecentList .frDel')[1].click()"); page.wait_for_timeout(300)
    left = page.evaluate(LOG)
    check('B2 고른 기록만 지운다', len(left) == 1 and left[0][2] == '내 위치', left)
    page.locator('#toast .undo').click(); page.wait_for_timeout(300)
    back = page.evaluate(LOG)
    check('B3 되돌리면 같은 순서로 돌아오고 화면에도 다시 보인다', back == r and page.locator('#fishRecentList .frDel').count() == 2, back)
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("()=>localStorage.setItem('fishmap.log.v1','[]')")
    page.locator('#todayWay [data-way=w]').click()
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', second); page.wait_for_timeout(300)
    page.locator('#fishBite').click(); page.wait_for_timeout(400)
    check('A3 워킹은 자리에서 멀면 전처럼 어디에 적을지 묻는다', visible(page, '#biteAsk') and page.evaluate(LOG) == [])
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("""()=>{const now=Date.now(); __QA.saveLog([['',1],['문어',2],['',3]].map(([fish,i])=>({t:now-i*3600e3,lat:34.92,lng:128.07,name:'자리'+i,fish,way:'w'}))); document.querySelector('[data-main-tab=record]').click(); __QA.renderLog();}""")
    page.wait_for_timeout(500)
    names = "()=>[...document.querySelectorAll('#logList>li')].filter(e=>e.offsetParent).length"
    t = page.locator('[data-nofish]').inner_text()
    page.locator('[data-nofish]').click(); page.wait_for_timeout(300)
    n = page.evaluate(names)
    check('C1 어종 안 적은 기록 건수를 알려 주고 그것만 보인다', '2건' in t and n == 2, [t, n])
    page.evaluate("()=>{const a=__QA.loadLog(); a.forEach(r=>r.fish=r.fish||'한치'); __QA.saveLog(a); __QA.renderLog();}"); page.wait_for_timeout(300)
    check('C2 다 적으면 저절로 모든 기록으로 돌아온다', page.evaluate(names) == 3 and page.locator('[data-nofish]').count() == 0)
    page.close()

    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
