"""히트 뒤 사진을 바로 찍어 그 기록에 붙이기 (2026-12-28)."""
import base64, os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
PH = "()=>Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}')).length"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    for w, big in ((390, False), (320, True)):
        page = open_page(browser, [], errors); page.set_viewport_size({'width': w, 'height': 800})
        if big: page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()")
        start_fishing(page)
        check(f'A1[{w}] 히트 전에는 사진 단추가 없다', not visible(page, '#fishShot'))
        page.locator('#fishBite').click(); page.wait_for_timeout(400)
        r = page.evaluate("()=>{const p=document.querySelector('#fishPage'); return [document.querySelector('#fishShot').textContent,document.querySelector('#fishShot').getBoundingClientRect().height>=44,p.scrollWidth<=p.clientWidth];}")
        check(f'A2[{w}] 히트 뒤에 사진 찍기가 나오고 넘치지 않는다', r == ['사진 찍기', True, True], r)
        if not big: page.locator('#fishShot').scroll_into_view_if_needed(); page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'shot.png'))
        with page.expect_file_chooser() as fc: page.locator('#fishShot').click()
        page.clock.set_fixed_time(START + timedelta(minutes=3)); page.locator('#fishBite').click(); page.wait_for_timeout(300)   # 찍는 사이 한 마리 더
        fc.value.set_files({'name': 'a.png', 'mimeType': 'image/png', 'buffer': PNG}); page.wait_for_timeout(700)
        k = page.evaluate("()=>{const l=__QA.loadLog(), m=__QA.phLoad(); return [l.length,Object.keys(m).length,Object.keys(m)[0]?.includes(String(l[1].t))];}")
        check(f'B1[{w}] 카메라를 연 때의 기록에 붙는다', k == [2, 1, True], k)
        check(f'B2[{w}] 어느 히트에 넣었는지 말한다', '10:30 히트에 사진을 넣었어요' in page.evaluate(TOAST), page.evaluate(TOAST))
        page.locator('#toast .undo').click(); page.wait_for_timeout(300)
        check(f'B3[{w}] 되돌리면 사진만 빠진다', page.evaluate(PH) == 0 and page.evaluate("()=>__QA.loadLog().length") == 2)
        page.close()
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
