"""자리 상세의 구역 경고는 한 줄, 자세한 것은 눌렀을 때 (2026-12-28 사용자: 경고 문구가 너무 많다)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
SQ = "[[34.90,128.05],[34.94,128.05],[34.94,128.09],[34.90,128.09]]"
ZONES = [{'n': '삼천포항', 'k': '항만', 'p': eval(SQ), 'b': '항만법 항만구역'},
         {'n': '삼천포 구항 선착장', 'k': '위험', 'p': eval(SQ), 'b': '연안사고예방법 연안사고 위험구역'}]

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    for w, big in ((390, False), (320, True)):
        page = open_page(browser, [], errors); page.set_viewport_size({'width': w, 'height': 844})
        if big: page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()")
        page.route('**/banzones.json', lambda r: r.fulfill(json={'zones': ZONES})); page.reload(); page.wait_for_selector('#todayCurve polyline')
        page.locator('.mainNav [data-main-tab=map]').click()
        page.evaluate("()=>__QA.select(34.92,128.07,'시험 자리')"); page.wait_for_timeout(1500)
        page.evaluate("()=>document.querySelector('#fcGraph').click()"); page.wait_for_timeout(700)
        s = page.locator('#detailBan summary'); t = s.inner_text().strip()
        check(f'A1[{w}] 닫힌 채로는 구역 종류만 말한다', t == '낚시 제한 구역 · 사고 위험 구역', t)
        r = s.evaluate("e=>[e.getBoundingClientRect().height,e.scrollWidth<=e.clientWidth+1,e.querySelector('span').getClientRects().length,parseFloat(getComputedStyle(e).fontSize)]")
        check(f'A2[{w}] 누를 만하고 넘치지 않는다', r[0] >= 44 and r[1], r)
        if not big: page.screenshot(path=os.environ.get('BAN_SHOT', str(Path(os.environ.get('QA_DIR', '.')) / 'banline.png')))
        check(f'A3[{w}] 구역 이름은 숨어 있다', not page.locator('#detailBan ul').is_visible())
        s.click(); page.wait_for_timeout(200); u = page.locator('#detailBan ul').inner_text()
        check(f'B1[{w}] 누르면 이름과 할 일이 한 줄씩', u.split('\n') == ['삼천포항 · 항만청에 확인하세요', '삼천포 구항 선착장 · 사고 위험 구역'], u)
        if not big: page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'banline2.png'))
        page.evaluate("()=>__QA.select(34.92,128.07,'시험 자리',{sheet:true})"); page.wait_for_timeout(300)
        check(f'B2[{w}] 화면이 다시 그려져도 펼친 채로 둔다', page.locator('#detailBan ul').is_visible())
        page.close()
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
