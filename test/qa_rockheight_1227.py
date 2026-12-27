"""높이 자료가 없는 간출암을 누르면 잠기는 시각을 알 수 없다고 알리는가 (2026-12-27 사용자 결정). 실제 Leaflet으로 바위 자리를 누른다."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, real_leaflet

res = []


def check(n, c, d=''):
    res.append(bool(c)); print('✅' if c else '❌', n, d)


key = lambda r: (round(r[0], 5), round(r[1], 5))
rocks = json.loads((Path(__file__).parents[1] / 'app/src/main/assets/rocks.json').read_text(encoding='utf-8'))
dry = {key(r) for r in rocks if r[2] == 0}; covers = [r for r in rocks if r[2] == 1]
only = next(r for r in covers if len(r) < 4 and key(r) not in dry)
both = next(r for r in covers if len(r) < 4 and key(r) in dry)
known = next(r for r in covers if len(r) > 3 and r[3] < -1)
NO = '높이 자료가 없어 잠김 시각을 몰라요'
lib = real_leaflet()
with sync_playwright() as p:
    b = launch_chromium(p); errs = []
    for width, big in ((390, False), (360, True)):
        pg = b.new_page(viewport={'width': width, 'height': 844}, has_touch=True, timezone_id='Asia/Seoul'); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/leaflet.min.js', lambda r: r.fulfill(path=lib / 'leaflet.min.js', content_type='text/javascript'))
        pg.route('**/leaflet.min.css', lambda r: r.fulfill(path=lib / 'leaflet.min.css', content_type='text/css'))
        for u in ('**/tile.openstreetmap.org/**', '**/server.arcgisonline.com/**'): pg.route(u, lambda r: r.abort())
        pg.add_init_script("localStorage.setItem('fishmap.todayPlaceV1','');localStorage.setItem('qa:rockHintN','3')")
        pg.goto(APP_URL, wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
        if big: pg.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()')
        pg.locator('[data-main-tab=map]').click(); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('#onbX')?.click()")
        pg.evaluate("document.querySelector('#rockBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#rockBtn').click()")
        for name, r, want in (('높이 없는 간출암', only, True), ('노출암으로도 올라 있는 바위', both, True), ('높이를 아는 간출암', known, False)):
            pg.evaluate('r=>__QA.map.setView([r[0],r[1]],17,{animate:false})', r[:2]); pg.evaluate('__QA.drawRocks()'); pg.wait_for_timeout(700)
            pg.evaluate("document.querySelector('#toast').textContent=''")
            at = pg.evaluate("r=>{const o=document.querySelector('#map').getBoundingClientRect(),g=__QA.map.latLngToContainerPoint([r[0],r[1]]);return [o.left+g.x,o.top+g.y]}", r[:2])
            pg.mouse.click(*at); pg.wait_for_timeout(400)
            t = pg.evaluate("""()=>{const e=document.querySelector('#toast'),b=e.getBoundingClientRect(),s=getComputedStyle(e),n=e.innerText.split('\\n').length;
              return {txt:e.innerText,show:s.display!=='none',in:b.left>=0&&b.right<=innerWidth,lines:(()=>{const g=document.createRange();g.selectNodeContents(e);return new Set([...g.getClientRects()].filter(q=>q.width>1).map(q=>Math.round(q.top))).size})(),n}}""")
            check(f'{width} {name}: ' + ('잠기는 시각을 모른다고 알린다' if want else '드러나는 높이를 알린다'), t['show'] and '간출암' in t['txt'] and (NO in t['txt']) == want and (want or 'm 드러나요' in t['txt']), t)
            if want: check(f'{width} {name}: 문장이 중간에서 꺾이지 않고 화면 안에 있다', t['in'] and t['lines'] == t['n'] == 3, [t['lines'], t['n']])
        pg.close()
    check('Z 화면 오류 없음', not errs, errs); b.close()
print(f'결과 {sum(res)}/{len(res)}')
