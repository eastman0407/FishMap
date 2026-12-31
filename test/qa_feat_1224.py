"""승인 기능의 뒷부분 — 지금 물 줄, 어종 카드에서 노리기, 전후표 목록, 바닥 값 출처·지난 바닥, 쉬어간 날 비교."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR

# 낚시 화면 시험의 가짜 앱(만조·간조 03·09·15·21시)을 그대로 쓴다
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])
results = []


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else detail}", flush=True)


NOW = START
LS = "k=>JSON.parse(localStorage.getItem(k)||'[]')"
WRAP = '''()=>[...document.querySelectorAll('#fishPage button,#fishPage p,#fishPage span,#fishPage dd,#tidePanel li,#tidePanel p,#restList li *')]
  .filter(e=>e.checkVisibility()&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>(e.id||e.className||e.tagName)+':'+e.textContent.slice(0,20))'''

with sync_playwright() as pw:
    br = launch_chromium(pw)
    for width, scale in ((360, None), (320, '1.3')):
        ctx = br.new_context(viewport={'width': width, 'height': 800}, timezone_id='Asia/Seoul', locale='ko-KR',
                             is_mobile=True, has_touch=True, reduced_motion='reduce')
        page = ctx.new_page()
        page.set_default_timeout(10000)
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.set_fixed_time(NOW)
        page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL))
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
        page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
        page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
        page.goto(APP_URL)
        page.wait_for_timeout(1500)
        if scale:
            page.evaluate("s=>document.documentElement.style.setProperty('--fs',s)", scale)
        T = f'[{width}]'
        page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
        page.get_by_text('주요 항구 20곳', exact=True).click()
        page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
        page.wait_for_selector('#todayCurve polyline')
        page.locator('#fishStart').click()
        page.wait_for_timeout(1500)
        page.locator('#fishTargetSel').select_option('gamseongdom')
        now_text = page.locator('#fishTargetNow').inner_text() if page.locator('#fishTargetNow').is_visible() else ''
        check(T + 'F1 지금 물때와 다음 물돌이', '만조까지 4시간 30분' in now_text and '들물' in now_text, now_text)
        lines = page.locator('#fishTargetLines').inner_text()
        check(T + 'F2 자리 문장도 보임', '수중여' in lines and '자리' in lines, lines)
        page.screenshot(path=str(QA_DIR / f'feat_target_{width}.png'), full_page=True)
        page.locator('#fishTargetCard').click()
        check(T + 'F3 이미 노리는 어종이면 단추가 꺼짐', page.locator('#speciesAim').is_disabled() and page.locator('#speciesAim').inner_text() == '노리는 어종이에요'
              and page.evaluate("getComputedStyle(document.querySelector('#speciesAim')).opacity") == '1')
        page.locator('#speciesClose').click()

        page.locator('#fishTargetSel').select_option('galchi')
        check(T + 'F4 바닥 값이 없으면 출처·지우기 숨김', not page.locator('#depthSrc').is_visible() and not page.locator('#depthClear').is_visible())
        page.locator('#depthSonar').fill('999')
        page.locator('#depthSonar').press('Enter')
        check(T + 'F5 범위 밖 어군탐지기 값은 안 받음', not page.locator('#depthSrc').is_visible() and page.locator('#depthSonar').input_value() == '')
        page.locator('#depthSonar').fill('70')
        page.locator('#depthSonar').press('Enter')
        check(T + 'F6 어군탐지기 수심', page.locator('#depthSrc').inner_text() == '바닥 70 m · 어군탐지기 값', page.locator('#depthSrc').inner_text())
        for _ in range(4):
            page.locator('[data-step="5"]').click()
        page.locator('#depthBite').click()
        page.wait_for_timeout(300)
        log = page.evaluate(LS, 'fishmap.log.v1')
        check(T + 'F7 잰 바닥은 입질에 붙음', log[0]['dz'] == 20 and log[0]['fl'] == 70, log[:1])
        check(T + 'F8 이번 낚시 입질 층', page.locator('#depthLayers').inner_text() == '이번 낚시 잡은 층 20 m 1번', page.locator('#depthLayers').inner_text())
        page.locator('[data-step="1"]').click()
        page.locator('#depthBottom').click()
        check(T + 'F9 줄이 닿은 값이 앞섬', page.locator('#depthSrc').inner_text() == '바닥 21 m · 줄이 닿은 값' and page.locator('#depthSonar').input_value() == '')
        fl = page.evaluate(LS, 'fishmap.floors.v1')
        check(T + 'F10 같은 낚시의 바닥은 하나로', len(fl) == 1 and fl[0]['fl'] == 21, fl)
        page.locator('#depthBox').scroll_into_view_if_needed()
        page.screenshot(path=str(QA_DIR / f'feat_depth_{width}.png'), full_page=True)
        check(T + 'F11 글자 넘침 없음(낚시 화면)', not page.evaluate(WRAP), page.evaluate(WRAP))
        page.locator('#fishEnd').click()
        page.wait_for_timeout(500)

        # 다음 낚시: 지난 바닥
        page.clock.set_fixed_time(NOW + timedelta(hours=1))
        page.locator('[data-main-tab=today]').click()
        page.locator('#fishStart').click()
        page.wait_for_timeout(1200)
        check(T + 'F12 지난번 바닥을 알림', page.locator('#depthNear').is_visible() and '지난번 바닥 21 m' in page.locator('#depthNearText').inner_text(), page.locator('#depthNear').inner_text())
        page.locator('#depthNearUse').click()
        check(T + 'F13 골라야 쓰고 출처를 밝힘', page.locator('#depthSrc').inner_text() == '바닥 21 m · 지난번 값')
        page.locator('[data-step="5"]').click()
        page.locator('#depthBite').click()
        page.wait_for_timeout(300)
        log = page.evaluate(LS, 'fishmap.log.v1')
        check(T + 'F14 지난번 값은 입질 기록에 안 붙음', log[0]['dz'] == 5 and 'fl' not in log[0], log[:1])
        page.locator('#depthClear').click()
        check(T + 'F15 바닥 값 지우기', not page.locator('#depthSrc').is_visible() and page.locator('#depthNear').is_visible())
        page.locator('#fishEnd').click()
        page.wait_for_timeout(500)

        # 물돌이 전후표
        page.clock.set_fixed_time(NOW)
        page.evaluate("AndroidBridge.setPref('fishTarget','ureok')")
        page.locator('[data-main-tab=today]').click()
        page.locator('#todayTide').click()
        rows = page.locator('#tideCastRows li').all_inner_texts()
        flat = [r.replace('\n', ' ') for r in rows]
        check(T + 'F16 고른 시간부터 이어지는 물돌이 목록', len(flat) >= 3 and '10:30' in flat[0] and '고른 시간' in flat[0] and '15:00' in flat[1] and '만조' in flat[1] and '21:00' in flat[2] and '간조' in flat[2], flat)
        check(T + 'F17 노리는 어종의 입질 문장', '우럭 입질' in page.locator('#tideCastFish').inner_text() and '간조·만조 직전과 직후' in page.locator('#tideCastFish').inner_text())
        check(T + 'F18 글자 넘침 없음(전후표)', not page.evaluate(WRAP), page.evaluate(WRAP))
        page.locator('#tideCastFish').scroll_into_view_if_needed()
        page.screenshot(path=str(QA_DIR / f'feat_tide_{width}.png'))
        page.locator('#tideCastTime').fill('')
        check(T + 'F19 시각을 비우면 목록도 숨김', not page.locator('#tideCastRows').is_visible() and not page.locator('#tideCastFish').is_visible())
        page.locator('#tidePanel').get_by_role('button', name='닫기', exact=True).click()

        # 쉬어간 날 비교
        ms = int(NOW.timestamp() * 1000)
        base = dict(lat=34.92, lng=128.07, name='삼천포', mul='5물', phase='들물')
        page.evaluate("([l,r])=>{localStorage.setItem('fishmap.log.v1',l);localStorage.setItem('fishmap.rest.v1',r);}", [
            json.dumps([dict(base, t=ms - 864e5 * 9, sp=.8, wt=15.1, pa=1015), dict(base, t=ms - 864e5 * 20, sp=1.2, wt=16)]),
            json.dumps([dict(base, t=ms, sp=.2, wt=13.1, pa=1018, rest=1, why=[], fish='')])])
        page.locator('[data-main-tab=record]').click()
        page.wait_for_timeout(500)
        t = page.locator('#restList li').inner_text()
        check(T + 'F20 기압 줄과 수치 차이', '1018 hPa' in t and '수온이 2.0℃ 낮았어요.' in t and '느렸어요.' in t and '기압이 3 hPa 높았어요.' in t, t)
        check(T + 'F21 3번 미만이면 횟수를 알림', '이 자리 유속 기록은 2번뿐이에요.' in t, t)
        page.locator('#restList').scroll_into_view_if_needed()
        page.screenshot(path=str(QA_DIR / f'feat_rest_{width}.png'))
        page.evaluate("l=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1'));a.push(JSON.parse(l));localStorage.setItem('fishmap.log.v1',JSON.stringify(a));}", json.dumps(dict(base, t=ms - 864e5 * 30, sp=.5)))
        page.locator('[data-main-tab=today]').click()
        page.locator('[data-main-tab=record]').click()
        page.wait_for_timeout(400)
        t = page.locator('#restList li').inner_text()
        check(T + 'F22 3번부터는 입질 난 유속 범위', '여기서 잡은 기록 3건의 유속은' in t and '참고만' not in t, t)
        check(T + 'F23 글자 넘침 없음(쉬어간 날)', not page.evaluate(WRAP), page.evaluate(WRAP))
        bak = page.evaluate("(()=>{window.__backup=null;document.querySelector('#bakOut').click();const mv=document.querySelector('#movePanel');if(!mv.classList.contains('show'))return '';document.querySelector('#moveAll').click();document.querySelector('#moveClose').click();return window.__backup})()")
        check(T + 'F24 백업에 바닥 수심', 'fishmap.floors.v1' in (bak or ''))

        # 낚시 중에 넣은 기록은 이번 낚시의 입질
        page.evaluate("localStorage.setItem('fishmap.log.v1','[]')")
        page.locator('[data-main-tab=today]').click()
        page.locator('#fishStart').click()
        page.wait_for_timeout(500)
        page.clock.set_fixed_time(NOW + timedelta(minutes=40))
        page.locator('#fishEnd').click()
        page.wait_for_timeout(400)
        page.locator('#restBite').click()
        check(T + 'F25 입질이 있었어요 → 기록 창', page.locator('#photoPanel .pbox').is_visible() and not page.locator('#restPanel .pbox').is_visible())
        page.locator('#photoClose').click()
        check(T + 'F26 닫으면 낚시가 이어짐', page.evaluate("document.body.dataset.main") == 'fish')
        check(T + 'F27 스크립트 오류 없음', not errs, errs[:3])
        ctx.close()
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
