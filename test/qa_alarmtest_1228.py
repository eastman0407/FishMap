"""설정의 시험 알림과 '알림이 늦을 수 있어요' (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 320, 'height': 700})
    page.evaluate("()=>{window.exact='no'; window.opened=0; AndroidBridge.exactAlarmOk=()=>window.exact; AndroidBridge.openExactAlarmSettings=()=>{window.opened++;}; document.querySelector('#fontSeg [data-fs=l]').click(); document.querySelector('#setBtn').click();}")
    page.wait_for_timeout(400)
    TOAST = "()=>document.querySelector('#toast').innerText"
    ID = "()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-9']||null"
    check('A1 정확한 알림이 꺼져 있으면 늦을 수 있다고 계속 보인다', visible(page, '#alertLateRow'))
    over = page.evaluate("()=>[...document.querySelectorAll('.alertRow,.alertRow *')].filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth).map(e=>e.innerText)")
    small = page.evaluate("()=>[...document.querySelectorAll('.alertRow .btn')].map(b=>b.getBoundingClientRect().height).filter(h=>h<44)")
    check('A2 320px 큰 글씨에서 넘치지 않고 단추는 44px 이상', not over and not small, [over, small])
    lines = page.evaluate("()=>[...document.querySelectorAll('.alertRow small')].map(e=>Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).fontSize)))")
    check('A2b 설명이 한 줄이다', max(lines) <= 1.9, lines)
    page.evaluate("()=>{document.querySelector('#toast').style.display='none';}")
    if os.environ.get('SHOT'): page.screenshot(path=os.environ['SHOT'])
    page.locator('#alertExact').click()
    page.evaluate("()=>{window.exact='yes'; document.dispatchEvent(new Event('visibilitychange'));}"); page.wait_for_timeout(200)
    check('A3 허용하고 돌아오면 그 줄이 사라진다', page.evaluate("window.opened") == 1 and not visible(page, '#alertLateRow'))
    page.locator('#alertTest').click(); page.wait_for_timeout(200)
    a = page.evaluate(ID); check('B1 시험 알림을 10초쯤 뒤로 예약한다', bool(a) and '뒤에 울려요' in page.evaluate(TOAST), [a, page.evaluate(TOAST)])
    page.evaluate("()=>{localStorage.removeItem('qa:alarms'); window.notificationPermission='off';}")
    page.locator('#alertTest').click(); page.wait_for_timeout(200)
    check('B2 알림이 꺼져 있으면 예약하지 않고 켜는 길을 알린다', page.evaluate(ID) is None and '알림이 꺼져 있어요' in page.evaluate(TOAST), page.evaluate(TOAST))
    page.evaluate("()=>{window.notificationPermission='ask';}")
    page.locator('#alertTest').click(); page.wait_for_timeout(200)
    check('B3 권한을 묻는 중이면 다시 누르라고 한다', page.evaluate(ID) is None and '다시 눌러' in page.evaluate(TOAST), page.evaluate(TOAST))
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
