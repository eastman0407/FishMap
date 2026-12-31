"""지도만 보기(2026-12-31): 한 번 누르면 단추가 비키고, 길게 누르면 자리를 찍는다."""
from pathlib import Path
import os
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
res = []
def ok(n, c, x=''):
    res.append(bool(c)); print('✅' if c else '❌', n, '' if c else x)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = browser.new_context(viewport=dict(width=390, height=800), device_scale_factor=2, has_touch=True).new_page(); page.on('pageerror', lambda e: errors.append(str(e)))
    open_page(page); page.wait_for_timeout(900)
    page.evaluate("document.querySelector('[data-main-tab=map]')?.click(); __QA.pointView('none')"); page.wait_for_timeout(1500)
    st = lambda: page.evaluate("""()=>{const v=s=>{const e=document.querySelector(s); if(!e||e.hidden)return false; const c=getComputedStyle(e); return c.visibility!=='hidden'&&+c.opacity>0.5&&e.getBoundingClientRect().height>0};
      const m=__QA.map.getCenter(); return {only:document.body.classList.contains('mapOnly'), top:v('.mapbox>.top'), side:v('.mapbox>.side'), legend:v('.legend'), bite:v('#biteFab'), time:v('#mapTime'), tabs:v('[data-main-tab=today]'), card:document.querySelector('#fCard').classList.contains('show'), h:document.querySelector('.mapbox').offsetHeight, c:(p=>[Math.round(p.x),Math.round(p.y+document.querySelector('#map').getBoundingClientRect().top)])(__QA.map.latLngToContainerPoint([34.92,128.07]))}}""")
    a = st(); ok('M1 처음에는 단추와 시간 칸이 보임', a['top'] and a['side'] and a['time'] and not a['only'], a)
    page.mouse.click(180, 300); page.wait_for_timeout(700); b = st()
    ok('M2 한 번 누르면 단추·범례·시간 칸이 비키고 자리는 안 찍힘', b['only'] and not any(b[k] for k in ('top','side','legend','bite','time','card')), b)
    ok('M3 아래 탭은 남고 지도가 아래로 넓어지며 같은 지점은 같은 자리', b['tabs'] and b['h'] > a['h'] + 60 and abs(b['c'][0]-a['c'][0])<=1 and abs(b['c'][1]-a['c'][1])<=1, [a, b])
    page.screenshot(path=os.environ.get('SHOT', 'maponly') + '_on.png')
    page.mouse.click(180, 300); page.wait_for_timeout(700); c = st()
    ok('M4 다시 누르면 돌아옴(높이·지점 그대로)', not c['only'] and c['top'] and c['side'] and c['time'] and c['h'] == a['h'] and abs(c['c'][0]-a['c'][0])<=1 and abs(c['c'][1]-a['c'][1])<=1, [a, c])
    page.mouse.click(180, 300, button='right'); page.wait_for_timeout(900); d = st()
    ok('M5 길게 누르면 자리 카드', d['card'] and not d['only'], d)
    page.mouse.click(60, 200); page.wait_for_timeout(700); e = st()
    ok('M6 카드가 떠 있을 때 누르면 카드만 닫힘', not e['card'] and not e['only'], e)
    page.mouse.click(180, 300); page.wait_for_timeout(500); page.mouse.click(180, 300, button='right'); page.wait_for_timeout(900); f = st()
    ok('M7 지도만 볼 때도 길게 누르면 카드와 단추가 나옴', f['card'] and not f['only'] and f['side'], f)
    page.evaluate("__QA.pointView('none')"); page.wait_for_timeout(300)
    page.mouse.click(180, 300); page.wait_for_timeout(500); back = page.evaluate("window.__onBack()"); page.wait_for_timeout(600); g = st()
    ok('M8 뒤로 가기는 단추를 되돌림', back and not g['only'] and g['side'], [back, g])
    page.mouse.click(180, 300); page.wait_for_timeout(500); page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(700); page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(900); h = st()
    ok('M9 다른 탭에 다녀오면 단추가 보임', not h['only'] and h['side'] and h['time'], h)
    ok('M10 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(res)}/{len(res)}')
