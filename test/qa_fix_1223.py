"""2026-12-23 QA에서 찾은 결함의 회귀 시험."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
BRIDGE = 'window.alarms={};' + BRIDGE.replace(
    "scheduleAlarm(id,at,title) { (window.alarms ??= {})[id]={at,title}; return 'exact'; },",
    "scheduleAlarm(id,at,title,text,until) { if(window.failAlarm)return 'err'; (window.alarms ??= {})[id]={at,title,until}; return 'exact'; },\n  notifyStatus() { return 'ok'; },")


def open_app(browser, rocks=True):
    page = page_for(browser, True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:200]))
    if not rocks:
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.reload()
    page.wait_for_timeout(1800)
    return page, errors


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)

    page, errors = open_app(browser)
    got = page.evaluate("""()=>{ const c=__QA.map.getCenter(); return __QA.riseShoreNoMask(c.lat,c.lng); }""")
    check('S1 바다 판별 자료가 없으면 뭍 방향을 말하지 않는다', got is None, got)

    page.click('#fishStart'); page.wait_for_timeout(800)
    page.click('#fishBite'); page.wait_for_timeout(900)
    page.locator('#toast button').click(); page.wait_for_timeout(900)
    got = page.evaluate("""()=>[document.body.dataset.main, document.querySelector('#planPanel').classList.contains('show'),
        !!document.querySelector('#logList li.open'), document.activeElement.matches('[data-edit]'), document.querySelector('#toast').innerText]""")
    check('F1 기록 보기 → 기록 탭에서 방금 기록을 펼친다', got[:4] == ['record', False, True, True] and '저장 공간' not in got[4], got)
    check('F1 스크립트 오류 없음', not errors, errors[:2])
    page.close()

    page, errors = open_app(browser)
    page.click('#todayAlert'); page.wait_for_timeout(1500)
    first = page.evaluate("Object.keys(window.alarms)")
    until = page.evaluate("Object.values(window.alarms).every(a=>+a.until>=+a.at)")
    check('S5 휴대폰에 위험 시각도 함께 넘긴다', bool(first) and until, first)
    page.evaluate("window.failAlarm=true")
    moved = page.evaluate("""()=>{const a=JSON.parse(AndroidBridge.getPref('alertSet')); a.lat+=0.05; AndroidBridge.setPref('alertSet',JSON.stringify(a)); return 1}""")
    page.evaluate("__QA.renderToday()"); page.click('#todayAlert'); page.wait_for_timeout(1500)
    kept = page.evaluate("Object.keys(window.alarms)")
    check('S4 새 예약이 실패하면 옛 알림이 남는다', kept == first, [first, kept])
    page.close()

    page, errors = open_app(browser, rocks=False)
    visible = page.locator('#todayAlert').is_visible()
    title = page.locator('#todayRockTitle').inner_text()
    check('F2 바위 자료가 없어도 만조 알림 단추가 보인다', visible and '만조' in title, [visible, title])
    if visible:
        page.click('#todayAlert'); page.wait_for_timeout(1500)
    check('F2 누르면 만조 알림이 예약된다', page.evaluate("Object.values(window.alarms).some(a=>a.title.includes('만조'))"))
    page.close()

    print(f'결과: {sum(results)}/{len(results)}')
    raise SystemExit(0 if all(results) else 1)
