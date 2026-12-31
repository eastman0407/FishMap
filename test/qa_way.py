"""워킹 / 선상 구분과 지도 기록 카드 (2026-12-26 사용자 요청)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

LOG = "()=>JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')"


def pressed(page, box):
    return page.evaluate("b=>[...document.querySelectorAll(b+' [data-way][aria-pressed=true]')].map(x=>x.textContent)", box)


def edit(li):
    """펼친 카드의 [편집]을 누른다(접혀 있으면 먼저 펼친다)"""
    b = li.locator('[data-edit]')
    if not b.is_visible():
        li.locator('[data-more]').click()
    b.click()


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    check('W1 고르기 전에는 아무것도 눌려 있지 않다', visible(page, '#todayWay') and pressed(page, '#todayWay') == [], pressed(page, '#todayWay'))
    page.locator('#todayWay [data-way=b]').click()
    h = page.evaluate("[...document.querySelectorAll('#todayWay button')].map(b=>b.getBoundingClientRect().height)")
    check('W2 선상을 고르면 표시되고 누르는 높이 44px 이상', pressed(page, '#todayWay') == ['선상'] and min(h) >= 44, h)
    start_fishing(page)
    check('W3 낚시 화면에도 같은 값', pressed(page, '#fishWayPick') == ['선상'])
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.locator('#fishBite').click(); page.wait_for_timeout(500)
    check('W4 히트 기록에 선상이 붙는다', page.evaluate(LOG)[0].get('way') == 'b', page.evaluate(LOG)[0].get('way'))
    page.locator('#fishWayPick [data-way=w]').click(); page.wait_for_timeout(500)
    page.locator('#fishBite').click(); page.wait_for_timeout(500)
    check('W5 낚시 중에 워킹으로 바꾸면 다음 기록부터', [r.get('way') for r in page.evaluate(LOG)] == ['w', 'b'])

    # 옛 기록(안 적음) 하나를 더해 목록·거르기
    page.evaluate("""()=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1')); const o={...a[1],t:a[1].t-86400000}; delete o.way; delete o.ses;
      localStorage.setItem('fishmap.log.v1',JSON.stringify([...a,o]))}""")
    page.goto(APP_URL); page.wait_for_timeout(900)
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(400)
    page.locator('#wayFlt [data-way=""]').click(); page.wait_for_timeout(300)   # 기록은 고른 방법을 따라 열린다
    count = lambda: page.locator('#logList>li').count()
    check('W6 전체에는 세 건', count() == 3, count())
    page.locator('#logPins').check(); page.wait_for_timeout(200)
    page.locator('#wayFlt [data-way=b]').click(); page.wait_for_timeout(300)
    check('W7 선상만 골라 보고, 빠진 안 적음 건수를 알린다', count() == 1 and '선상' in read(page, '#logCount') and '안 적은 기록 1건 보기' in read(page, '#wayFlt'), [count(), read(page, '#wayFlt')])
    page.locator('#wayFlt [data-way=""]').click(); page.wait_for_timeout(300)

    # 편집에서 채우기·지우기
    last = page.locator('#logList>li').nth(2)
    edit(last)
    last.locator('.edt [data-way=w]').click()
    last.locator('[data-esave]').click(); page.wait_for_timeout(400)
    check('W8 편집에서 워킹을 채운다', page.evaluate(LOG)[2].get('way') == 'w' and '워킹' in page.locator('#logList>li').nth(2).inner_text())
    last = page.locator('#logList>li').nth(2)
    edit(last)
    last.locator('.edt [data-way=b]').click()
    page.evaluate('__QA.renderLog()'); page.wait_for_timeout(200)
    check('W9 다시 그려도 고르던 값이 남는다', pressed(page, '#logList>li.editing .edt') == ['선상'], pressed(page, '#logList>li.editing .edt'))
    page.locator('#logList>li.editing [data-ecancel]').click()

    # 표 내보내기·읽기
    got = page.evaluate("""()=>{let csv=''; const was=AndroidBridge.shareText; AndroidBridge.shareText=x=>{csv=x}; document.querySelector('#logCsv').click(); AndroidBridge.shareText=was;
      csv=csv||window.__shared||''; return __QA.logParse(csv).map(r=>r.way||'')}""")
    check('W10 표를 내보냈다 읽어도 값이 같다', got == ['w', 'b', 'w'], got)

    # 지도: 배 표지, 거르기, 카드
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(700)
    check('W11 지도에도 낚시 방법 거르기가 있다', visible(page, '#mapFishFlt .wayPick'))
    # 가짜 지도는 표시를 그리지 않으므로 표시의 속 글을 가로채 본다
    page.evaluate("()=>{window.__pins=[]; const d=L.divIcon; L.divIcon=o=>{if(o.html&&o.html.includes('logpin'))__pins.push(o.html); return d.call(L,o)}; __pins.length=0; __QA.drawLogPins()}")
    check('W12 선상 기록에만 배 표지', page.evaluate("__pins.map(h=>h.includes('pinBoat'))") == [False, True, False], page.evaluate("__pins.length"))
    page.evaluate('__pins.length=0')
    page.locator('#mapFishFlt [data-way=b]').click(); page.wait_for_timeout(300)
    check('W13 지도에서 선상만 본다', page.evaluate('__pins.length') == 1)
    page.evaluate('t=>__QA.recCardOpen(t)', page.evaluate(LOG)[1]['t'])
    page.wait_for_timeout(5000)
    card = read(page, '#recCard')
    check('W14 카드는 5초 뒤에도 남고 방법·값을 보여 준다', visible(page, '#recCard') and '선상' in card and '물때' in card, card)
    bg = page.evaluate("getComputedStyle(document.querySelector('#recCard')).backgroundColor")
    sizes = page.evaluate("[...document.querySelectorAll('#recCard button')].map(b=>{const r=b.getBoundingClientRect();return Math.min(r.width,r.height)})")
    box = page.locator('#recCard').bounding_box()
    top = page.evaluate("([x,y])=>!!document.elementFromPoint(x,y)?.closest('#recCard')", [box['x'] + box['width'] / 2, box['y'] + box['height'] / 2])
    check('W15 불투명하고 맨 위에 있으며 단추 44px 이상', 'rgba' not in bg and min(sizes) >= 44 and top and box['y'] >= 0, [bg, sizes, top, box])
    page.screenshot(path=str(QA_DIR / 'way_card.png'))
    # 표시 자리를 덮지 않는다: 아래쪽 표시는 위에, 위쪽 표시는 아래에
    mb = page.locator('#map').bounding_box()
    for frac, label in ((0.8, '아래'), (0.3, '위')):
        y = mb['height'] * frac
        page.evaluate('([t,y])=>__QA.recCardOpen(t,{containerPoint:{x:190,y}})', [page.evaluate(LOG)[1]['t'], y])
        b = page.locator('#recCard').bounding_box(); py = mb['y'] + y
        check(f'W19 {label}쪽 표시를 눌러도 카드가 그 자리를 덮지 않는다', b['y'] > py + 22 or b['y'] + b['height'] < py - 22, [b, py])
        page.screenshot(path=str(QA_DIR / f'way_card_{int(frac*10)}.png'))
    page.locator('#recCard .rcClose').click()
    check('W16 ×로 닫는다', not visible(page, '#recCard'))
    page.evaluate('t=>__QA.recCardOpen(t)', page.evaluate(LOG)[1]['t'])
    page.locator('#recCard .rcGo').click(); page.wait_for_timeout(500)
    check('W17 기록에서 보기', not visible(page, '#recCard') and visible(page, '#logList>li') and page.locator('#logList>li.open').count() == 1)
    check('W18 화면 오류 없음', not errors, errors)
    browser.close()
