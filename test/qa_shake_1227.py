"""핀을 찍어 자리 카드가 열리고 닫힐 때 유속 그림이 흔들리지 않는가 (2026-12-27 사용자 지적). 실제 Leaflet으로 잰다."""
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, real_leaflet

res = []


def check(n, c, d=''):
    res.append(bool(c)); print('✅' if c else '❌', n, d)


lib = real_leaflet()
with sync_playwright() as p:
    b = launch_chromium(p); errs = []
    pg = b.new_page(viewport={'width': 390, 'height': 844}, has_touch=True, timezone_id='Asia/Seoul'); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/leaflet.min.js', lambda r: r.fulfill(path=lib / 'leaflet.min.js', content_type='text/javascript'))
    pg.route('**/leaflet.min.css', lambda r: r.fulfill(path=lib / 'leaflet.min.css', content_type='text/css'))
    for u in ('**/tile.openstreetmap.org/**', '**/server.arcgisonline.com/**'): pg.route(u, lambda r: r.abort())
    pg.add_init_script("localStorage.setItem('fishmap.todayPlaceV1','')")
    pg.goto(APP_URL, wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    pg.locator('[data-main-tab=map]').click(); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('#onbX')?.click()")
    pg.evaluate("__QA.map.setView([34.90,128.05],14,{animate:false})")
    pg.wait_for_function("__QA.maskReady()&&__QA.parts().length>100", timeout=20000); pg.wait_for_timeout(500)
    size = pg.evaluate("[__QA.map.getSize().y,Math.round(document.querySelector('#map').clientHeight),__QA.H()]")
    check('S1 지도와 유속 그림판의 높이가 화면의 지도 상자와 같다', size[0] == size[1] == size[2], size)
    pg.evaluate("""()=>{window.F=[];const c=document.querySelector('#flow');const f=()=>{const r=c.getBoundingClientRect(),o=document.querySelector('#map').getBoundingClientRect(),g=__QA.map.latLngToContainerPoint([34.90,128.05]);
      F.push([r.height/__QA.H(),r.width/__QA.W(),r.top-o.top,Math.round(o.height),Math.round(o.top+g.y),__QA.maskReady(),__QA.parts().slice(0,40).reduce((s,q)=>s+q.age,0)]);requestAnimationFrame(f);};f();}""")
    box = pg.locator('#map').bounding_box(); h = []
    for name, act in (('열기', lambda: pg.mouse.click(box['x'] + 190, box['y'] + 300)), ('닫기', lambda: pg.evaluate('window.__onBack()'))):
        n = pg.evaluate('F.length'); act(); pg.wait_for_timeout(1200); a = pg.evaluate(f'F.slice({n})'); h.append(a[-1][3])
        bad = [x[:3] for x in a if abs(x[0] - 1) > .004 or abs(x[1] - 1) > .004 or abs(x[2]) > .5]
        check(f'S2 카드 {name}: 유속 그림이 늘어나거나 밀리지 않는다', len(a) > 20 and not bad, [len(a), len(bad), bad[:2]])
        check(f'S3 카드 {name}: 지도 지점이 제자리에 있다', len({x[4] for x in a}) == 1, sorted({x[4] for x in a}))
        still = run = 0
        for x, y in zip(a, a[1:]): run = run + 1 if x[6] == y[6] else 0; still = max(still, run)
        check(f'S4 카드 {name}: 흐름이 멈추지 않는다', all(x[5] for x in a) and still <= 3, [all(x[5] for x in a), still])
    check('S0 카드가 실제로 열리고 닫혀 지도 높이가 바뀌었다', h[0] > h[1] + 60, h)
    check('Z 화면 오류 없음', not errs, errs); b.close()
print(f'결과 {sum(res)}/{len(res)}')
