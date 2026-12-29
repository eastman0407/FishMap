"""오늘 조석 창의 물돌이 전후표를 정해진 예보 시각으로 확인한다."""
import ast
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR


# 오늘 탭의 기존 가짜 삼천포 예보를 그대로 사용한다(03·09·15·21시).
today_test = ast.parse(Path(__file__).with_name('qa_redesign_today.py').read_text(encoding='utf-8'))
bridge = next(ast.literal_eval(node.value) for node in today_test.body
              if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'BRIDGE' for t in node.targets))
results = []


def check(label, condition, detail=''):
    results.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def status_size(status):
    return status.evaluate('''el => {
      const range=document.createRange(); range.selectNodeContents(el);
      const rects=[...range.getClientRects()];
      const box=el.getBoundingClientRect();
      return [new Set(rects.map(r=>Math.round(r.top))).size,
              Math.max(0,...rects.map(r=>r.right-box.right))];
    }''')


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = browser.new_page(viewport={'width': 360, 'height': 844}, timezone_id='Asia/Seoul',
                            locale='ko-KR', is_mobile=True, has_touch=True, reduced_motion='reduce')
    page.set_default_timeout(10000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    now = datetime.fromisoformat('2026-12-08T10:00:00+09:00')
    page.clock.set_fixed_time(now)
    page.add_init_script(bridge.replace('KEYED', 'true'))
    page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.goto(APP_URL)

    opener = page.locator('#todayTide')
    close = page.locator('#tidePanel').get_by_role('button', name='닫기', exact=True)
    time = page.get_by_label('낚시할 날짜와 시간', exact=True)
    chart = page.locator('#tideCastSvg')
    curve = chart.locator('#tideCastCurve')
    marker = chart.locator('#tideCastLine')
    status = page.locator('#tideCastStatus')
    expect(page.locator('#todayNext')).to_have_text('삼천포 기준')
    opener.click()
    check('M1 오늘 조석 목록 바로 아래에서 실제 지금 시각으로 열림',
          page.locator('#tideList + .tideCast').is_visible() and time.input_value() == '2026-12-08T10:00')
    check('M2 삼천포 예보와 기준 시각의 차이', status.locator('p').all_inner_texts() ==
          ['12/8 10:00 물높이 0.5 m', '직전 간조 09:00 · 1시간 전', '다음 만조 15:00 · 5시간 남았어요'])

    path_before = curve.get_attribute('d') or ''
    chart_parts = chart.locator('#tideCastCurve,#tideCastLine').count()
    check('M3 조위 곡선 121점과 세로선 한 개', chart.is_visible() and chart_parts == 2
          and path_before.count(' L') == 120 and 'NaN' not in path_before
          and marker.get_attribute('x1') == marker.get_attribute('x2') == '60.8')
    time.fill('2026-12-08T14:30')
    check('M4 시각만 옮기면 같은 곡선 위에서 세로선과 남은 시간이 바뀜',
          curve.get_attribute('d') == path_before and marker.get_attribute('x1') == '181.6'
          and status.locator('p').last.inner_text() == '다음 만조 15:00 · 30분 남았어요')
    check('M5 알림 단추·입질 표식 없음', page.locator('.tideCast button,.tideCast .tgBite').count() == 0)

    time.fill('2026-12-08T15:00')
    check('M6 만조와 같은 분에는 그 만조를 지금으로 표시', status.locator('p').all_inner_texts() ==
          ['12/8 15:00 물높이 2.9 m', '직전 만조 15:00 · 지금', '다음 간조 21:00 · 6시간 남았어요'])
    time.fill('2026-12-08T23:30')
    check('M7 자정 너머 다음 만조에 날짜 표시', status.locator('p').last.inner_text() ==
          '다음 만조 12/9 03:00 · 3시간 30분 남았어요')
    check('M8 변경값을 저장', page.evaluate("AndroidBridge.getPref('tideCastTime')") == '2026-12-08T23:30')
    close.click()
    opener.click()
    check('M9 다시 열면 저장한 시각 복원', time.input_value() == '2026-12-08T23:30')
    close.click()
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-09T10:00:00+09:00'))
    opener.click()
    check('M10 지난 날짜에 저장한 값은 현재 시각으로 돌아옴', time.input_value() == '2026-12-09T10:00')
    close.click()
    page.clock.set_fixed_time(now)
    opener.click()

    # 문구의 실제 텍스트 범위를 재서 한 줄과 가로 넘침을 확인한다.
    for width, scale in [(360, 1), (390, 1), (411, 1), (360, 1.3), (360, 1.6), (390, 1.6), (411, 1.6)]:
        page.set_viewport_size({'width': width, 'height': 844})
        page.evaluate('(scale)=>document.documentElement.style.setProperty("--fs",scale)', scale)
        time.fill('2026-12-08T14:30')
        time.scroll_into_view_if_needed()
        box = time.bounding_box()
        overflow = page.locator('#tidePanel .pbox').evaluate('el=>el.scrollWidth-el.clientWidth')
        time.fill('2026-12-31T20:00')
        lines, clip = status_size(status)
        check(f'M11 {width}px · {scale:.0%} 터치 및 범위 밖 한 줄', box['height'] >= 44
              and box['width'] >= 44 and overflow == 0 and lines == 1 and clip == 0
              and status.inner_text() == '예보 범위 밖이에요' and not chart.is_visible(),
              f'{box["width"]}×{box["height"]}px, 넘침 {overflow}px, 안내 {lines}줄, 잘림 {clip}px')

    page.set_viewport_size({'width': 360, 'height': 844})
    page.evaluate('document.documentElement.style.setProperty("--fs",1.3)')
    time.fill('2026-12-08T14:30')
    for theme in ('light', 'dark'):
        page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
        contrasts = page.locator('.tideCast').evaluate(r'''el => {
          const luminance = rgb => rgb.match(/[\d.]+/g).slice(0,3).map(Number)
            .map(v=>v/255).map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4)
            .reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
          const bg=luminance(getComputedStyle(el.closest('.pbox')).backgroundColor);
          return [['input','color'],['label','color'],['h4','color'],['#tideCastStatus','color'],
                  ['path','stroke'],['line','stroke']].map(([selector,prop])=>{
            const fg=luminance(getComputedStyle(el.querySelector(selector))[prop]);
            return (Math.max(bg,fg)+0.05)/(Math.min(bg,fg)+0.05);
          });
        }''')
        check(f'M12 {theme} 글자 대비 4.5:1 · 곡선과 세로선 3:1',
              min(contrasts[:4]) >= 4.5 and min(contrasts[4:]) >= 3,
              f'글자 {min(contrasts[:4]):.2f}:1, 그래프 {min(contrasts[4:]):.2f}:1')
        page.locator('.tideCast').screenshot(path=QA_DIR / f'tide-cast-360-130-{theme}.png')
    time.fill('')
    check('M13 빈 시각 안내 한 줄', status.inner_text() == '날짜와 시간을 골라 주세요'
          and status_size(status) == [1, 0] and not chart.is_visible())
    page.evaluate("__QA.TIDE.cur.ser.t.length=0")
    time.fill('2026-12-08T14:30')
    check('M14 조위 자료가 없는 경우 안내 한 줄', status.inner_text() == '조석 자료가 없어요'
          and status_size(status) == [1, 0] and not chart.is_visible())
    check('M15 브라우저 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
