"""오늘 탭 '이번 주 보기': 출조 도우미 달력과 같은 날짜 칸, 날짜별 승부시간·물높이 곡선, 주 넘기기, 화면 폭·배율 시험."""
import os
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR


BRIDGE = r"""
window.AndroidBridge = {
  prefs: {onbSeen:'1', theme:'light', tideMode:'hl'},
  getPref(k) { return localStorage.getItem('qa:'+k) ?? this.prefs[k] ?? ''; },
  setPref(k,v) { localStorage.setItem('qa:'+k,v); },
  notifyPrep() { return 'ok'; },
  exactAlarmOk() { return 'yes'; },
  scheduleAlarm(id,at,title) { (window.alarms ??= {})[id]={at,title}; return 'exact'; },
  cancelAlarm(id) { delete window.alarms[id]; },
  cacheGet() { return ''; },
  cachePut() {},
  clearCache() {},
  dropCache() {},
  httpGet(url,id) {
    const q = new URL(url).searchParams, items = [];
    if (url.includes('tideFcstHghLw') && q.get('obsCode')==='DT_0061') {
      const d=q.get('reqDate').replace(/^(....)(..)(..)$/, '$1-$2-$3');
      for(const [time,h,code] of [['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]])
        items.push({obsvtrNm:'삼천포', lat:'34.92', lot:'128.07', predcDt:d+' '+time, predcTdlvVl:h, extrSe:code});
    }
    if (url.includes('getVilageFcst') && !window.noWeather) {
      for(const [category,fcstValue] of [['UUU','4'],['VVV','-3'],['WAV','0.7'],['SKY','1'],['PTY','0']])
        items.push({category,fcstValue,fcstDate:'20261208',fcstTime:'1000'});
    }
    const body=JSON.stringify({response:{header:{resultCode:items.length?'00':'03'},body:{items:{item:items},totalCount:items.length}}});
    const delay=url.includes('tideFcstHghLw')||url.includes('getVilageFcst')?window.forecastDelay:0;
    setTimeout(()=>window.__nativeCb(id,200,body),delay||10);
  }
};
if (KEYED) {
  AndroidBridge.prefs.todayPlaceV1=JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'});
  AndroidBridge.prefs.dataKey='test';
  AndroidBridge.prefs.tideSt2=JSON.stringify([
    {c:'DT_0061',n:'삼천포',la:34.92,lo:128.07},
    {c:'DT_0005',n:'부산',la:35.10,lo:129.03}
  ]);
}
"""

results = []


def check(label, condition, detail=''):
    results.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def page_for(browser, keyed, fresh=False):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul',
                            is_mobile=True, device_scale_factor=1, has_touch=True, reduced_motion='reduce')
    page.set_default_timeout(6000)
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-08T10:00:00+09:00'))
    page.add_init_script(BRIDGE.replace('KEYED', 'true' if keyed else 'false'))
    stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
    if fresh:
        stub = stub.replace('_z:16,_c:{lat:34.92,lng:128.07}', '_z:7,_c:{lat:35.5,lng:127.6}')
        page.add_init_script("""Object.defineProperty(navigator,'geolocation',{value:{
          getCurrentPosition(ok) { ok({coords:{latitude:34.925,longitude:128.07,accuracy:6}}); }
        }});""")
    page.route('**/leaflet.min.js', lambda r: r.fulfill(body=stub, content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.route('**/rocks.json', lambda r: r.fulfill(json=[[34.92, 128.07, 1, -1.2]]))
    page.goto(APP_URL)
    return page


def back(page):
    return page.evaluate('window.__onBack()')


def active(page):
    return page.locator('.mainNav [aria-current=page]').inner_text()



with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = page_for(browser, True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.wait_for_function("document.querySelector('#todayWeek')")
    check('W1 제목 옆 조석 예보 딱지는 없고 이번 주 보기 단추가 있음',
          page.locator('#todaySource').count() == 0 and page.locator('#todayWeek').is_visible()
          and page.locator('#todayWeek').inner_text().startswith('이번 주 보기')
          and page.locator('#todayWeek').bounding_box()['height'] >= 44)
    page.locator('#todayWeek').click()
    page.wait_for_function("document.querySelectorAll('#weekBody .pc').length===7")
    check('W2 열면 일주일 날짜 칸 7개, 출조 도우미 달력과 같은 칸(.pc) · 요일 줄 · 범례',
          page.locator('#weekPanel').is_visible() and page.locator('#weekBody .pwk span').count() == 7
          and page.locator('#weekBody .plg').count() == 1 and page.locator('#weekBody .pc .bar').count() >= 1
          and page.locator('#weekBody .pc.on .ml').inner_text() != '')
    SHOTS = os.environ.get('WEEK_SHOTS')  # 지정하면 화면 그림을 그 폴더에 저장(이름표 옮김표용)
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, 'week-panel.png'))
    check('W3 오늘이 골라져 있고 승부시간·물높이 곡선·간조 만조·바람 파도 수온 표시',
          page.locator('#weekBody .pc.on.today').count() == 1 and page.locator('#weekBody .todayHours').is_visible()
          and page.locator('#weekBody .todayPlot svg polyline').count() == 1
          and page.locator('#weekBody .todayExtremes li').count() >= 2
          and page.locator('#weekBody .todayWeather dd').count() == 3)
    first = page.locator('#weekBody .todayHours').inner_text()
    if SHOTS:
        page.locator('#weekPanel').evaluate('e=>e.classList.remove("show")')
        page.screenshot(path=os.path.join(SHOTS, 'today-week-button.png'))
        page.locator('#weekPanel').evaluate('e=>e.classList.add("show")')
    chips = page.locator('#weekBody .pc:not([disabled])')
    chips.nth(chips.count() - 1).click()
    check('W4 다른 날짜 칸을 누르면 그날로 바뀜(칸 눌림 표시·날짜 줄)',
          page.locator('#weekBody .pc.on').count() == 1 and page.locator('#weekBody .pc.on.today').count() == 0
          and page.locator('#weekBody .todayPlot svg').count() == 1,
          [first, page.locator('#weekBody .todayHours').inner_text()])
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, 'week-panel-other-day.png'))
    check('W5 이번 주에서는 이전 주 단추 꺼짐, 다음 주로 넘기면 칸 7개가 새로 그려짐',
          page.locator('#weekPrev').is_disabled())
    before = page.locator('#weekRange').inner_text()
    page.locator('#weekNext').click()
    page.wait_for_function("document.querySelectorAll('#weekBody .pc').length===7")
    check('W6 다음 주 · 첫 칸 자동 선택 · 범위 글자 바뀜',
          page.locator('#weekRange').inner_text() != before and page.locator('#weekBody .pc.on').count() == 1
          and not page.locator('#weekPrev').is_disabled())
    page.locator('#weekNext').click(); page.wait_for_function("document.querySelectorAll('#weekBody .pc').length===7")
    check('W7 3주째에서 다음 주 단추 꺼짐', page.locator('#weekNext').is_disabled())
    check('W8 뒤로가기로 닫힘', back(page) and not page.locator('#weekPanel').is_visible())
    page.locator('#todayWeek').click(); page.wait_for_function("document.querySelectorAll('#weekBody .pc').length===7")
    page.locator('#weekBody [data-wmap]').click()
    check('W9 이 날 지도로 → 지도 탭, 패널 닫힘', active(page) == '지도' and not page.locator('#weekPanel').is_visible())
    page.locator('[data-main-tab=today]').click()
    for scale in ('m', 'l'):
        for width in (360, 390, 411):
            page.set_viewport_size({'width': width, 'height': 844})
            page.locator('#todaySettings').click()
            page.locator(f'#fontSeg [data-fs={scale}]').evaluate('(button)=>button.click()')
            back(page)
            for theme in ('light', 'dark', 'night'):
                page.evaluate('(theme)=>__QA.setTheme(theme)', theme)
                page.locator('#todayWeek').click()
                page.wait_for_function("document.querySelectorAll('#weekBody .pc').length===7")
                sizes = page.evaluate("""() => {
                  const box=document.querySelector('#weekPanel .pbox');
                  const hit=[...box.querySelectorAll('button')].filter(e=>e.getClientRects().length&&!e.disabled);
                  return [box.scrollWidth-box.clientWidth, Math.min(...hit.map(e=>e.getBoundingClientRect().height)),
                          Math.max(...hit.map(e=>e.scrollWidth-e.clientWidth))];
                }""")
                check(f'W{width} {scale} {theme} 가로 넘침 0 · 누를 곳 높이 44↑',
                      sizes[0] == 0 and sizes[2] <= 0 and sizes[1] >= 44, sizes)
                back(page)
    check('W10 페이지 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
