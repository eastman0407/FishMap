"""현장 안전의 끊긴 고리 (2026-12-28): 시작한 자리와 먼 곳, 통신 없이 자리 바꾸기, GPS 없는 히트, 끝낼 때 꺼지는 알림, 알람 허용 설정에 다녀오기."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_redesign_fishing.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
FAR = [34.93, 128.20]   # 삼천포항에서 약 12km
ALARMS = "()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')"
TOAST = "()=>{const t=document.querySelector('#toast'); return getComputedStyle(t).display==='none'?'':t.innerText;}"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page)
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    t = page.evaluate(TOAST)
    check('A1 위치를 못 잡은 채 히트를 누르면 시작한 자리에 적었다고 말한다', '시작한 자리로 기록했어요' in t, t)
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(500)
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    t = page.evaluate(TOAST)
    check('A2 위치를 알면 평소 문구 그대로', '기록했어요' in t and '시작한 자리로' not in t, t)
    page.wait_for_function("()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-2']")
    before = page.evaluate(ALARMS)
    check('B1 바위 가까이에서는 자리 바꾸기 단추가 없다', not visible(page, '#fishMove'))
    page.evaluate('([a,b])=>gps.move(a,b)', FAR); page.wait_for_timeout(300)
    t = read(page, '#fishLocation')
    check('B2 1km 넘게 떨어지면 나올 시각이 다르다고 알리고 단추를 보인다', '삼천포항에서' in t and 'km 떨어져' in t and '나올 시각은 삼천포항 기준' in t and visible(page, '#fishMove'), t)
    box = page.evaluate("()=>{const b=document.querySelector('#fishMove').getBoundingClientRect(); return [b.height>=44,document.querySelector('#fishPage').scrollWidth<=document.querySelector('#fishPage').clientWidth];}")
    check('B3 단추는 44px 이상이고 옆으로 넘치지 않는다', box == [True, True], box)
    page.evaluate("window.noTide=true")
    page.locator('#fishMove').click()
    r = page.evaluate("()=>[document.querySelector('#fishPlace').innerText,__QA.loadLog().length]"); now = page.evaluate(ALARMS)
    check('B4 바꾸면 자리 이름이 그곳 지명이 되고 기록은 그대로', r[0].endswith('앞바다') and r[1] == 2, r)
    page.wait_for_timeout(500); now = page.evaluate(ALARMS)
    check('B5 같은 관측소 안이면 새 자리로 바로 다시 계산한다(바위가 없으면 바위 알림도 없다)', '-2' not in now, now)
    check('B6 바꾼 뒤에는 안내와 단추가 사라진다', not visible(page, '#fishMove') and '떨어져' not in page.locator('#fishLocation').inner_text())
    page.locator('#toast .undo').click(); page.wait_for_timeout(600); now = page.evaluate(ALARMS)
    check('B6b 되돌리면 걷었던 앞 자리 바위 알림이 같은 시각으로 돌아온다', now.get('-2', {}).get('at') == before['-2']['at'] and page.locator('#fishPlace').inner_text() == '삼천포항' and visible(page, '#fishSafety'), [before.get('-2'), now.get('-2'), read(page, '#fishSafety')])
    page.close()

    # 예약 시각은 지났지만 아직 안 울린 알림(정확한 알림이 꺼진 폰)도 되돌리면 살아 있어야 한다
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_function("()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-2']")
    at = page.evaluate(ALARMS)['-2']['at']; page.evaluate("()=>{AndroidBridge.alarmPending=id=>!!JSON.parse(localStorage.getItem('qa:alarms')||'{}')[id];}")
    page.clock.set_fixed_time(at / 1000 + 60); page.evaluate("window.noTide=true"); page.evaluate('([a,b])=>gps.move(a,b)', FAR); page.wait_for_timeout(300)
    page.locator('#fishMove').click(); page.wait_for_timeout(500); page.locator('#toast .undo').click(); page.wait_for_timeout(600); now = page.evaluate(ALARMS)
    check('B6c 늦게 울릴 알림도 되돌리면 다시 걸린다', '-2' in now, now)
    page.locator('#fishEnd').click(); page.wait_for_timeout(300); gone = page.evaluate(ALARMS); page.locator('#toast .undo').last.click(); page.wait_for_timeout(600); now = page.evaluate(ALARMS)
    check('B6d 낚시 끝내기를 되돌려도 같다', '-2' not in gone and '-2' in now, [gone, now])
    page.close()

    # 낮은 바위(-0.8m)는 시작한 뒤 1시간쯤이면 잠긴다. 두 시간 뒤 그 자리로 옮기면 '지난 잠김'이 아니라 다음에 드러난 뒤의 잠김이나 '잠긴 바위'로 보여야 한다
    page = open_page(browser, [[*FAR, 1, -0.8], [*SPOT, 1, -9]], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(300)
    page.clock.set_fixed_time(START + timedelta(hours=2)); page.evaluate('([a,b])=>gps.move(a,b)', FAR); page.wait_for_timeout(300)
    page.locator('#fishMove').click(); page.wait_for_timeout(900)
    r = [read(page, '#fishTimingTitle'), read(page, '#fishTime'), read(page, '#fishTimeInfo')]
    check('B8 옮긴 자리에서 이미 지난 잠김 시각을 새 예보처럼 보이지 않는다', '예상 시각 지남' not in r[1] and '잠김 예상이었어요' not in r[2], r)
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_function("()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-2']"); before = page.evaluate(ALARMS)
    page.evaluate("window.noTide=true"); page.evaluate('([a,b])=>gps.move(a,b)', [35.10, 129.03]); page.wait_for_timeout(300)
    page.locator('#fishMove').click(); page.wait_for_timeout(1500); now = page.evaluate(ALARMS)
    check('B7 새 자리의 조석을 못 받으면 앞서 건 바위 알림을 남겨 둔다', now.get('-2', {}).get('at') == before['-2']['at'], [before.get('-2'), now.get('-2'), read(page, '#fishTimeInfo')])
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_function("()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-2']")
    page.locator('#fishEnd').click(); page.wait_for_timeout(300)
    t = page.evaluate(TOAST)
    check('C1 끝내면 바위 잠김 알림도 꺼졌다고 알린다', '바위 잠김 알림도 꺼졌어요' in t and '-2' not in page.evaluate(ALARMS), t)
    page.locator('#toast .undo').click(); page.wait_for_timeout(500)
    check('C2 되돌리면 알림이 다시 걸린다', '-2' in page.evaluate(ALARMS) and visible(page, '#fishPage'))
    page.close()

    page = open_page(browser, [], errors)
    start_fishing(page); page.wait_for_timeout(600); page.locator('#fishEnd').click(); page.wait_for_timeout(300)
    t = page.evaluate(TOAST)
    check('C3 걸린 바위 알림이 없으면 그 말을 하지 않는다', '끝냈어요' in t and '알림도' not in t, t)
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.evaluate("()=>{window.exact='no'; window.opened=0; AndroidBridge.exactAlarmOk=()=>window.exact; AndroidBridge.openExactAlarmSettings=()=>{window.opened++;};}")
    page.locator('#todayPage').get_by_role('button', name='알림 켜기').first.click(); page.wait_for_timeout(300)
    t = page.evaluate(TOAST)
    check('D1 알람 허용이 필요하면 돌아온 뒤 이어서 예약한다고 말한다', '이어서 예약' in t and '다시 눌러' not in t, t)
    page.wait_for_function("()=>window.opened===1", timeout=6000)
    n0 = len(page.evaluate(ALARMS))
    page.evaluate("()=>{const T=__QA.TIDE; if(T.cur)T.cur={...T.cur};}")   # 설정에 다녀온 사이 조석을 새로 받은 경우
    page.evaluate("()=>{window.exact='yes'; document.dispatchEvent(new Event('visibilitychange'));}"); page.wait_for_timeout(900)
    n1 = len(page.evaluate(ALARMS))
    check('D2 허용하고 돌아오면 다시 누르지 않아도 예약된다', n0 == 0 and n1 >= 1, [n0, n1, page.evaluate(TOAST)])
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', [SPOT[0] + .0032, SPOT[1]]); page.wait_for_timeout(400)
    near = visible(page, '#fishMove')
    page.evaluate('([a,b])=>gps.move(a,b)', [SPOT[0] + .0056, SPOT[1]]); page.wait_for_timeout(400)
    check('E1 바위 자리에서는 600m만 떨어져도 나올 시각의 기준이 다르다고 알린다(350m는 아니다)', not near and visible(page, '#fishMove') and '나올 시각은' in read(page, '#fishLocation'), [near, read(page, '#fishLocation')])
    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
