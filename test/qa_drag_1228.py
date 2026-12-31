"""상세 그래프를 누르거나 밀어 시각 바꾸기, 다음 정조로 가기, 지금으로 돌아오기 (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(300)
    page.evaluate("([a,b])=>__QA.select(a,b,'시험 자리')", SPOT); page.wait_for_timeout(700)
    page.locator('#fcGraph').click(); page.wait_for_timeout(700)
    T = "()=>__QA.tMin()"
    start = page.evaluate(T)
    check('A1 처음에는 미는 법을 알려 주고 지금으로 단추는 없다', visible(page, '#tideDragTip') and not visible(page, '#tideNow'))
    page.locator('#tide').scroll_into_view_if_needed(); page.wait_for_timeout(200)
    b = page.locator('#tide').bounding_box(); X = lambda h: b['x'] + 30 + h / 24 * (b['width'] - 38); y = b['y'] + 60
    page.mouse.move(X(8), y); page.mouse.down(); page.mouse.move(X(12), y + 3, steps=6); page.mouse.move(X(18), y + 5, steps=6); page.wait_for_timeout(200)
    mid = page.evaluate(T); page.mouse.up(); page.wait_for_timeout(300)
    check('A2 옆으로 밀면 그 시각으로 바뀐다', abs(mid - 18 * 60) <= 10 and page.evaluate(T) == mid, mid)
    check('A3 밀고 나면 안내는 사라지고 지금으로가 나온다', not visible(page, '#tideDragTip') and visible(page, '#tideNow'))
    b = page.locator('#tide').bounding_box(); y = b['y'] + 60
    if os.environ.get('SHOT'): page.screenshot(path=os.environ['SHOT'])
    page.mouse.move(X(6), y); page.mouse.down(); page.mouse.move(X(6) + 3, y - 40, steps=6); page.mouse.up(); page.wait_for_timeout(300)
    check('A4 위아래로 밀면 시각이 그대로다', page.evaluate(T) == mid, page.evaluate(T))
    b = page.locator('#tide').bounding_box()
    page.mouse.click(X(6), b['y'] + 60); page.wait_for_timeout(300)
    check('A5 한 번 누르면 그 시각으로 간다', abs(page.evaluate(T) - 360) <= 10, page.evaluate(T))
    r = page.evaluate("()=>new Promise(ok=>{const c=document.querySelector('#tide'), b=c.getBoundingClientRect(), x=h=>b.left+30+h/24*(b.width-38), y=b.top+60, f=(t,h)=>c.dispatchEvent(new PointerEvent(t,{pointerId:9,clientX:x(h),clientY:y,button:0,bubbles:true})); f('pointerdown',6); f('pointermove',14); f('pointermove',6); f('pointerup',6); requestAnimationFrame(()=>requestAnimationFrame(()=>ok(__QA.tMin())));})")
    check('A5b 한 순간에 갔다가 돌아와 놓으면 손을 뗀 시각이다', abs(r - 360) <= 10, r)
    page.locator('#tideNow').click(); page.wait_for_timeout(300)
    check('A6 지금으로를 누르면 돌아온다', abs(page.evaluate(T) - start) <= 10 and not visible(page, '#tideNow'), [start, page.evaluate(T)])
    check('B0 정조 시각을 모르면 누를 수 없다', page.evaluate("()=>/\\d/.test(document.querySelector('#iSlack').textContent)!==document.querySelector('#slackGo').disabled"))
    b = page.locator('#tide').bounding_box(); page.mouse.click(X(18), b['y'] + 60); page.wait_for_timeout(300)
    want = page.locator('#detailSlack').inner_text(); page.locator('#slackGo').click(); page.wait_for_timeout(300)
    m = page.evaluate(T); check('B1 다음 정조를 누르면 그 시각으로 간다', m > 1080 and f'{int(m // 60) % 24:02d}:{int(m % 60):02d}' in want, [want, m])
    box = page.locator('#slackGo').bounding_box(); check('B2 다음 정조는 44px 이상', box['height'] >= 44, box)
    # 비교: 한 자리를 담으면 지도 한 번 누르기로 다음 자리를 고르고 카드에서 바로 견준다
    page.locator('#compareAdd').click(); page.wait_for_timeout(300)
    page.evaluate("([a,b])=>{const e=__QA.map; e.fire('contextmenu',{latlng:{lat:a,lng:b}});}", [SPOT[0] - .02, SPOT[1] + .02]); page.wait_for_timeout(700)
    t = page.locator('#fcNearRec').inner_text(); ov = page.evaluate("()=>[...document.querySelectorAll('#fcActions button')].some(b=>b.scrollWidth>b.clientWidth+1)")
    check('C1 한 자리를 담은 뒤 지도를 한 번 누르면 그 자리 카드에 이 자리와 비교가 있다', visible(page, '#fCard') and t == '이 자리와 비교' and not ov, [t, ov])
    page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()"); page.set_viewport_size({'width': 320, 'height': 700}); page.wait_for_timeout(400)
    ov = page.evaluate("()=>[...document.querySelectorAll('#fcActions button')].map(b=>[b.innerText,b.scrollWidth,b.clientWidth]).filter(x=>x[1]>x[2]+1)")
    check('C2 320px 큰 글씨에서도 단추 글이 넘치지 않는다', not ov, ov)
    page.locator('#fcNearRec').click(); page.wait_for_timeout(800)
    check('C3 누르면 비교 창이 바로 열린다', visible(page, '#comparePanel'))
    page.locator('#compareClose').click(); page.wait_for_timeout(300)
    check('C4 두 자리를 담으면 단추는 다시 주변 추천', page.locator('#fcNearRec').text_content() == '주변 추천')
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
