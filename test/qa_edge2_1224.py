"""저장한 자리·비교·알림·시간 막대·공유·검색의 예외 상황."""
import json
import sys
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])

results = []


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


FK = 'fishmap.favs.v1'
with sync_playwright() as pw:
    br = launch_chromium(pw)
    errs = []

    def opened(prefs='', now=START, ls=None):
        page = br.new_page(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, timezone_id='Asia/Seoul', locale='ko-KR')
        page.set_default_timeout(8000)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.set_fixed_time(now)
        page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL) + prefs)
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
        page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
        page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
        page.goto(APP_URL)
        if ls:
            page.evaluate("o=>{for(const k in o)localStorage.setItem(k,o[k])}", ls)
            page.reload()
        page.wait_for_timeout(700)
        return page

    toast = lambda p: p.locator('#toast').inner_text()
    favs = lambda p: p.evaluate("k=>JSON.parse(localStorage.getItem(k)||'[]')", FK)

    # 1. 저장한 자리
    n0 = len(errs)
    for bad in ('null', '{"a":1}', '[null,{"name":"좌표 없음"},{"name":"정상","lat":34.92,"lng":128.07}]', '깨짐'):
        page = opened(ls={FK: bad})
        page.evaluate("document.querySelector('#mapFavBtn')?.click()")
        page.wait_for_timeout(200)
        ok = page.evaluate("document.body.dataset.main") == 'today' and len(errs) == n0
        if bad.startswith('['):
            ok = ok and page.locator('#favList .fav').count() == 1
        check(f'F1 저장한 자리 자료가 {bad[:14]}…여도 앱이 켜지고 목록이 열림', ok, errs[n0:])
        page.close()
    page = opened()
    page.evaluate("()=>{__QA.showMain?.('map');__QA.select(34.92,128.07,'가')}")
    page.locator('[data-main-tab=map]').click()
    page.wait_for_timeout(300)
    # 2026-12-31: ☆은 창 없이 바로 저장·빼기, 이름·메모는 저장 목록의 '이름·메모 고치기'에서
    n = []
    for _ in range(3):
        page.evaluate("document.querySelector('#starBtn').click()")
        n.append([len(favs(page)), page.locator('#starBtn').get_attribute('aria-pressed'), page.evaluate("document.querySelector('#pointDlg').open")])
    check('F2a ☆을 거듭 누르면 창 없이 저장·빼기·저장', n == [[1, 'true', False], [0, 'false', False], [1, 'true', False]], n)

    def edit():
        page.evaluate("""()=>{const p=document.querySelector('#favPanel'); if(!p.classList.contains('show'))document.querySelector('#mapFavBtn').click();
          document.querySelector('#favList [data-i="0"] [data-fav-edit]').click();}""")

    for _ in range(2):
        edit()
        page.locator('#favName').fill('   ')
        page.evaluate("()=>{const f=document.querySelector('#pointDlg form');f.requestSubmit();f.requestSubmit();}")
        page.wait_for_timeout(150)
    check('F2 같은 자리를 두 번 저장해도 한 곳이고, 이름을 비우면 원래 이름', len(favs(page)) == 1 and favs(page)[0]['name'] == '가', favs(page))
    edit()
    page.locator('#favName').evaluate("e=>{e.value='긴'.repeat(500);e.dispatchEvent(new Event('input'))}")
    page.evaluate("document.querySelector('#pointDlg form').requestSubmit()")
    page.wait_for_timeout(150)
    check('F3 아주 긴 이름은 한도까지만', len(favs(page)[0]['name']) == page.evaluate("document.querySelector('#favName').maxLength"), len(favs(page)[0]['name']))
    keep = favs(page)
    page.evaluate("()=>{document.querySelector('#favClose').click();__QA.select(34.80,128.20,'긴'.repeat(500));document.querySelector('#starBtn').click();}")
    long = favs(page)[0]
    check('F3a 아주 긴 이름의 자리는 ☆으로 저장해도 한도까지만', len(favs(page)) == 2 and long['lat'] == 34.8 and len(long['name']) == page.evaluate("document.querySelector('#favName').maxLength"), long)
    page.evaluate("a=>__QA.saveFavs(a)", keep)

    # 2. 비교: 같은 자리 두 번, 세 번째 자리
    page.evaluate("()=>{__QA.select(34.92,128.07,'가');document.querySelector('#compareAdd').click();document.querySelector('#compareAdd').click();}")
    check('F4 같은 자리를 두 번 담으면 하나로 두고 알림', '담음 1/2' in page.locator('#compareAdd').inner_text() and '이미 담은' in toast(page), toast(page))
    page.evaluate("()=>{__QA.select(34.95,128.10,'나');document.querySelector('#compareAdd').click();}")
    page.wait_for_timeout(900)
    first = page.locator('#compareResults').inner_text()
    page.locator('#compareClose').click()
    page.evaluate("()=>{__QA.select(35.4,129.4,'다');document.querySelector('#compareAdd').click();}")
    page.wait_for_timeout(900)
    second = page.locator('#compareResults').inner_text()
    check('F5 세 번째를 담으면 가장 먼저 담은 자리가 바뀜', '가' in first and '나' in first and '나' in second and '다' in second and '확인 중' not in second, [first[:80], second[:80]])
    page.locator('#compareClose').click()

    # 3. 시간 막대·재생
    page.evaluate("()=>{const s=document.querySelector('#slider');s.value=s.max;s.dispatchEvent(new Event('input'));document.querySelector('#play').click();}")
    v = int(page.locator('#slider').input_value())
    check('F6 끝에서 재생하면 처음부터', page.locator('#play').get_attribute('aria-pressed') == 'true' and v < 60, v)
    page.evaluate("__QA.vdaySet(5)")
    check('F7 재생 중 날짜를 바꾸면 재생이 멈춤', page.locator('#play').get_attribute('aria-pressed') == 'false')
    page.evaluate("__QA.vdaySet(0)")
    page.evaluate("document.querySelector('#play').click()")
    page.locator('[data-main-tab=today]').click()
    page.wait_for_timeout(300)
    t1 = page.evaluate('__QA.tMin()')
    page.wait_for_timeout(700)
    check('F8 재생 중 다른 탭으로 가면 안 보이는 곳에서 시간이 계속 가지 않음', page.evaluate('__QA.tMin()') == t1, [t1, page.evaluate('__QA.tMin()')])
    page.close()

    # 4. 안전 알림: 연달아 누르기
    page = opened()
    page.locator('#todayChoose').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.wait_for_timeout(700)
    page.evaluate("()=>{const b=document.querySelector('#todayAlert');b.click();b.click();}")
    page.wait_for_timeout(700)
    st = page.evaluate("[JSON.parse(localStorage.getItem('qa:alertSet')||'null'),JSON.parse(localStorage.getItem('qa:alarms')||'{}')]")
    ids = sorted(str(x['id']) for x in (st[0] or {'items': []})['items'])
    check('F9 알림을 연달아 눌러도 휴대폰 예약과 화면 상태가 같음', ids == sorted(st[1]), [ids, list(st[1])])
    page.evaluate("()=>{const b=document.querySelector('#todayAlert');b.click();}")
    page.wait_for_timeout(700)
    st = page.evaluate("[JSON.parse(localStorage.getItem('qa:alertSet')||'null'),JSON.parse(localStorage.getItem('qa:alarms')||'{}')]")
    check('F10 끄면 남는 예약이 없음', not (st[0] or {}).get('items') and not st[1] or ids == [], st)

    # 5. 검색: 빈 글자·빠르게 두 번, 공유 연달아 두 번
    page.locator('[data-main-tab=map]').click()
    page.evaluate("()=>{const q=document.querySelector('#q');q.value='   ';q.dispatchEvent(new Event('input'));q.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));}")
    page.wait_for_timeout(200)
    check('F11 빈 글자를 찾아도 멈추지 않음', page.evaluate('1') == 1)
    page.evaluate("()=>{__QA.shareIn('첫째 https://maps.google.com/?q=34.9000,128.0000');__QA.shareIn('둘째 https://maps.google.com/?q=35.1000,129.0000');}")
    page.wait_for_timeout(900)
    s = page.evaluate("(()=>{const s=__QA.sel();return s&&[s.lat,s.lng]})()")
    check('F12 공유를 연달아 두 번 받으면 나중 것만 염', s is None or abs(s[0] - 35.10) < 1e-3, [s, toast(page)])
    page.close()

    # 5-1. 다시 검토에서 찾은 것
    page = opened()
    page.locator('[data-main-tab=map]').click()
    page.evaluate("()=>{const q=document.querySelector('#q');q.value='삼천포';}")
    page.evaluate("()=>{const r=document.querySelector('#res,#results,.results');window.__res=r&&r.id;}")
    page.evaluate("()=>{const b=document.querySelector('#biteFab');b.click();__QA.placeMe(34.93,128.06,20);b.click();}")
    page.wait_for_timeout(200)
    n = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]').length")
    check('F15 안내만 뜬 누름은 바로 다음 입질을 막지 않음', n == 1, [n, toast(page)])
    page.evaluate("()=>{__QA.select(34.92,128.07,'가');document.querySelector('#compareAdd').click();__QA.select(34.92004,128.07004,'가 옆');document.querySelector('#compareAdd').click();}")
    check('F16 몇 m 옆의 같은 자리는 비교 양쪽에 들어가지 않음', '담음 1/2' in page.locator('#compareAdd').inner_text(), page.locator('#compareAdd').inner_text())
    page.evaluate("()=>{const q=document.querySelector('#q');q.focus();q.value='35.1, 129.0 x';document.querySelector('#sform').requestSubmit();}")
    page.wait_for_timeout(300)
    page.evaluate("()=>{const q=document.querySelector('#q');q.value='';q.dispatchEvent(new Event('input'));document.querySelector('#sform').requestSubmit();}")
    page.wait_for_timeout(600)
    check('F17 검색어를 비우면 앞 검색 결과가 남지 않음', page.locator('div[data-lat]:visible').count() == 0, page.locator('div[data-lat]:visible').count())
    page.close()

    page = opened()
    page.locator('#todayChoose').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(500)
    page.evaluate("()=>{__QA.shareIn('여기 https://maps.google.com/?q=35.1000,129.0000')}")
    page.wait_for_timeout(500)
    held = page.evaluate('document.body.dataset.main')
    page.locator('#toast button').first.click()
    page.wait_for_timeout(500)
    check('F18 낚시 중에 위치를 받으면 화면을 바꾸지 않고, 누르면 지도에서 열림', held == 'fish' and page.evaluate('document.body.dataset.main') == 'map' and abs(page.evaluate('__QA.sel().lat') - 35.1) < 1e-3, [held, toast(page)])
    page.evaluate("()=>{document.querySelector('#fishResume').click();__QA.shareIn('여기 https://maps.google.com/?q=35.2000,129.1000')}")
    page.wait_for_timeout(400)
    page.locator('#fishBite').click()
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('[data-main-tab=today]').click()")
    page.wait_for_timeout(700)
    again = toast(page)
    page.locator('#toast button').first.click()
    page.wait_for_timeout(500)
    check('F22 낚시 중 받은 위치 알림이 덮여도 화면을 나갈 때 다시 물음', '받은 위치' in again and abs(page.evaluate('__QA.sel().lat') - 35.2) < 1e-3, again)
    page.close()

    # 6. 앞날을 보던 중 자정
    late = START.replace(hour=23, minute=58)
    page = opened(now=late)
    page.locator('[data-main-tab=map]').click()
    page.evaluate("()=>{__QA.select(34.92,128.07,'보던 자리');__QA.vdaySet(6)}")
    tag = page.locator('#vdayTag').text_content()
    page.evaluate('window.__mark=1')
    page.clock.set_fixed_time(late + timedelta(minutes=5))
    page.evaluate("()=>{document.activeElement?.blur();document.dispatchEvent(new Event('visibilitychange'));}")
    page.wait_for_timeout(1500)
    check('F13 앞날을 보던 중 자정이 지나도 고른 날짜와 보던 자리 그대로', page.evaluate('window.__mark') is None and '보는 중' in tag and page.evaluate("document.querySelector('#vdayTag').hidden") is False and page.locator('#vdayTag').text_content() == tag
          and page.evaluate("__QA.sel()?.name") == '보던 자리', [tag, page.locator('#vdayTag').text_content(), page.evaluate('window.__mark'), page.evaluate("__QA.sel()?.name")])
    page.close()

    # 이미 지나간 시각을 보던 중이었다면 지금으로
    page = opened(now=late)
    page.locator('[data-main-tab=map]').click()
    page.evaluate("()=>{const s=document.querySelector('#slider');s.value=1500;s.dispatchEvent(new Event('input'));document.activeElement?.blur()}")
    page.clock.set_fixed_time(late + timedelta(hours=8))
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(1500)
    check('F21 다음 날 01시를 보다가 08시에 돌아오면 지금 시각으로', abs(int(page.locator('#slider').input_value()) - 478) < 12, page.locator('#slider').input_value())
    page.close()

    # 7. 밤낚시 중 자정
    page = opened(prefs="localStorage.getItem('qa:fishTarget')||localStorage.setItem('qa:fishTarget','galchi');", now=late - timedelta(minutes=30))
    page.locator('#todayChoose').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(500)
    page.evaluate('gps.move(34.925,128.07)')
    page.locator('#fishBite').click()
    page.locator('#depthSonar').fill('25')
    page.locator('#depthSonar').press('Enter')
    page.wait_for_timeout(300)
    before = page.evaluate("JSON.parse(localStorage.getItem('qa:fishingSession'))")
    page.evaluate('window.__mark=1')
    page.clock.set_fixed_time(late + timedelta(minutes=10))
    page.evaluate("()=>{document.activeElement?.blur();document.dispatchEvent(new Event('visibilitychange'));}")
    page.wait_for_timeout(1500)
    after = page.evaluate("JSON.parse(localStorage.getItem('qa:fishingSession')||'null')")
    page.evaluate('gps.move(34.925,128.07)')
    page.wait_for_timeout(300)
    check('F19 밤낚시 중 자정이 지나도 낚시·바닥 값·입질 수가 이어짐', page.evaluate('window.__mark') is None and after and {k: after.get(k) for k in ('at', 'startedAt', 'lat', 'lng')} == {k: before.get(k) for k in ('at', 'startedAt', 'lat', 'lng')} and after.get('fl') == 25
          and page.evaluate('document.body.dataset.main') == 'fish' and '1건' in page.locator('#fishSummary').inner_text(), [page.evaluate('window.__mark'), after, page.evaluate('document.body.dataset.main'), page.locator('#fishSummary').text_content()])
    page.locator('#fishBite').click()
    page.wait_for_timeout(300)
    check('F20 자정 뒤 입질도 같은 낚시로 셈', '2건' in page.locator('#fishSummary').inner_text(), page.locator('#fishSummary').text_content())
    check('F14 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
