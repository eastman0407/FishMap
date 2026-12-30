from pathlib import Path
exec((Path(__file__).parent / 'qa_review_nightlib_1231.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
WEEKT = "()=>document.querySelector('#weekBody').innerText.replace(/\\n+/g,' | ')"
T = [['00:10',300,1],['06:20',30,2],['12:30',290,3],['18:50',40,4]]
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = opent(browser, [], errors, when(2026,12,31,23,10), T); page.wait_for_timeout(1200)
    r = page.evaluate(TODAY); check('1a 밤 23:10 진행 중 승부', '지금 승부' in r[0] and '22:40–내일 01:40' in r[1] and '지났어요' not in r[2], r[:3]); print(r[-1])
    check('1b 물높이 곡선에 띠', page.locator('#todayCurve svg rect.bandHatch').count() == 1)
    page.locator('#todayWeek').click(); page.wait_for_function("()=>document.querySelector('#weekBody [data-wi]')"); page.wait_for_timeout(900)
    w = page.evaluate(WEEKT); check('1c 이번 주 보기도 같은 시간', '22:40–내일 01:40' in w and '모두 지났어요' not in w, w[150:700]); check('1d 점수 높은 날에 같은 구간이 두 번 없음', '1/1(금) | 전날 22:40' not in w, w.split('점수 높은 날')[-1][:120])
    page.locator('#weekClose').click(); page.evaluate("t=>0", 0)
    page.clock.set_fixed_time(when(2026,12,31,20,30)); page.evaluate("()=>__QA.renderToday()"); r = page.evaluate(TODAY); check('1e 20:30 오늘 것이 막 끝나면 밤 것을 다음으로', '다음 승부' in r[0] and '22:40–내일 01:40' in r[1], r[:3])
    page.clock.set_fixed_time(when(2026,12,31,19,0)); page.evaluate("()=>__QA.renderToday()"); r = page.evaluate(TODAY); check('1f 오늘 것이 남아 있으면 전과 같음', '17:20–20:20' in r[1] and '내일' not in r[-1], r); page.close()
    page = opent(browser, [], errors, when(2026,12,31,23,10)); page.wait_for_timeout(1000); r = page.evaluate(TODAY); check('1g 자정 직후 만조·간조가 없는 날은 전과 같음', '모두 지났어요' in r[2] and page.locator('#todayTomorrow').is_visible(), r[:3]); page.close()
    page = opent(browser, [], errors, when(2027,1,1,1,0)); page.wait_for_timeout(800); page.locator('#todayAlert').click(); page.wait_for_timeout(600); start_fishing(page); page.wait_for_timeout(1000)
    page.evaluate("()=>{localStorage.setItem('qa:alarms','{}');}"); page.clock.set_fixed_time(when(2027,1,1,2,20)); page.reload(); page.wait_for_timeout(2500)
    check('2a 이미 울린 만조를 또 걸지 않음', page.evaluate(ALARMS) == {}, kst(page.evaluate(ALARMS)))
    page.clock.set_fixed_time(when(2027,1,1,3,5)); page.wait_for_timeout(5700); a = kst(page.evaluate(ALARMS)); check('2b 그 만조가 지나면 다음 만조(15시)는 건다', a.get('-1', [''])[0].startswith('01/01 14:00'), a); page.close()
    check('오류 없음', not errors, errors); browser.close()
