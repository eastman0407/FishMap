"""태블릿·가로 화면 배치 (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
M = """()=>{const b=[...document.querySelectorAll('.mainNav button')].map(e=>e.getBoundingClientRect()), c=document.querySelector('#todayPage .mainPageInner').getBoundingClientRect();
 return {body:Math.round(c.width),nav:Math.round(b[2].right-b[0].left),mid:Math.round((b[0].left+b[2].right)/2),h:Math.min(...b.map(x=>x.height)),over:document.documentElement.scrollWidth-innerWidth};}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    for w, h, wide in ((800, 1200, True), (1200, 800, True), (390, 800, False), (844, 390, False)):
        page.set_viewport_size({'width': w, 'height': h}); page.locator('.mainNav [data-main-tab=today]').click(); page.wait_for_timeout(400)
        m = page.evaluate(M); name = f'{w}x{h}'
        if wide: check(f'A[{name}] 본문 720px, 탭은 가운데 720px 안', m['body'] == 720 and m['nav'] <= 720 and abs(m['mid'] - w / 2) <= 1, m)
        else: check(f'A[{name}] 폰은 전과 같다(본문 600px까지, 탭은 화면 폭)', m['body'] <= 600 and m['nav'] > w - 30, m)
        check(f'B[{name}] 탭 높이 44 이상, 옆으로 넘치지 않는다', m['h'] >= 44 and m['over'] <= 0, m)
        if w == 1200: page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'wide.png'))
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
