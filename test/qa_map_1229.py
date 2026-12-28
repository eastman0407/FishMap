"""지도 화면 (2026-12-29): 낚시 중 줄이 있어도 가리지 않기, 낚시 자리 창에서 저장, 표시 창 순서, 검색 순서, 유속 표시 뜻."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
BOX = "()=>{const b=s=>document.querySelector(s).getBoundingClientRect(); return [b('#map').bottom, b('.app').bottom, b('.legend').bottom, b('#biteFab').bottom];}"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 390, 'height': 772}); page.wait_for_selector('#todayCurve polyline')
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(1200)
    page.evaluate("()=>__QA.select(34.92,128.07,'삼천포 대방')"); page.wait_for_timeout(900)
    page.locator('[data-main-tab=today]').click(); start_fishing(page); page.wait_for_timeout(600)
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(900)
    if not page.locator('#fCard').is_visible(): page.evaluate("()=>__QA.select(34.92,128.07,'삼천포 대방')")
    page.wait_for_timeout(1200); r = page.evaluate(BOX)
    check('A1 낚시 중 카드를 띄워도 지도·범례·히트가 화면 칸 안에 있다', r[0] <= r[1] + 1 and r[2] <= r[1] and r[3] <= r[1], r)
    page.locator('#fcClose').click(); page.wait_for_timeout(600); page.locator('#layersBtn').click(); page.wait_for_timeout(300)
    t = page.locator('#layerPanel').inner_text()
    check('B1 지도 표시 창에서 낚시 자리가 금지·위험보다 위', 0 <= t.find('낚시 자리') < t.find('금지·위험'), t[:80])
    page.locator('#layerClose').click(); page.wait_for_timeout(300)
    page.locator('#q').fill('삼천포'); page.wait_for_selector('#results .hd', timeout=15000); page.wait_for_timeout(600)
    h = page.locator('#results .hd').all_inner_texts()
    check('C1 이름이 맞는 항구가 검색 맨 위', h and h[0] == '주요 항구', h)
    page.locator('#q').fill('방파제'); page.wait_for_timeout(1200); page.locator('#results [data-spot]').first.click(); page.wait_for_timeout(800)
    b = page.locator('#fishingSave')
    check('D1 낚시 자리 창에 저장 단추가 있다', b.is_visible() and b.inner_text() == '이 자리 저장' and b.bounding_box()['height'] >= 44, b.inner_text())
    b.click(); page.wait_for_timeout(900)
    r = page.evaluate("()=>[document.querySelector('#pointDlgName').textContent, document.querySelector('#pointDlgName').closest('dialog').open]")
    check('D2 누르면 자리 저장 창이 바로 열린다', r == ['자리 저장', True], r)
    page.keyboard.press('Escape'); page.wait_for_timeout(400)
    page.evaluate("()=>document.querySelector('#dataModeBadge').click()"); page.wait_for_timeout(400)
    r = page.evaluate("()=>[document.querySelector('#helpPanel').classList.contains('show'),document.querySelector('#helpPanel').innerText,document.querySelector('#toast').innerText]")
    check('E1 유속 표시를 누르면 뜻을 알려 주거나 이유를 말한다', r[0] and '항내 추정' in r[1] or r[2] != '', r)
    page.evaluate("()=>document.querySelector('#helpPanel').classList.remove('show')")
    page.evaluate("()=>{const R=__QA.REC, m=L.marker([34.92,128.07]); R.layer.getLayers=()=>[m,m,m]; R.pinSource='rec'; R.pinsVisible=false; const b=document.querySelector('#recClear'); b.disabled=false; b.click();}")
    page.wait_for_timeout(400); chip = page.locator('#recChip')
    check('F1 추천 번호가 있으면 지도에 목록·지우기가 있다', chip.is_visible() and chip.inner_text().replace('\n', ' ') == '추천 3곳 › 지우기', chip.inner_text() if chip.is_visible() else '')
    page.locator('#recChipHide').click(); page.wait_for_timeout(400)
    r = [chip.is_visible(), page.evaluate("()=>__QA.REC.pinsVisible")]
    check('F2 지우기를 누르면 번호와 단추가 사라진다', r == [False, False], r)
    page.locator('#toast .undo').click(); page.wait_for_timeout(400)
    check('F3 되돌리면 다시 보인다', chip.is_visible())
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
