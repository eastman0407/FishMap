"""화면 가운데가 물가에 걸렸을 때 아래 칸과 지도가 서로를 밀며 흔들리지 않는가 (2026-12-27 사용자 영상: 1.97에서 1초에 네 번 흔들림).
가운데 점이 몇 픽셀만 옮겨져도 아래 글이 한 줄↔두 줄로 바뀌는 자리를 만들어 잰다."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, real_leaflet

res = []


def check(n, c, d=''):
    res.append(bool(c)); print('✅' if c else '❌', n, d)


lib = real_leaflet()
with sync_playwright() as p:
    b = launch_chromium(p); errs = []
    for width, big in ((411, False), (360, True)):
        pg = b.new_page(viewport={'width': width, 'height': 844}, has_touch=True, timezone_id='Asia/Seoul'); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route('**/leaflet.min.js', lambda r: r.fulfill(path=lib / 'leaflet.min.js', content_type='text/javascript'))
        pg.route('**/leaflet.min.css', lambda r: r.fulfill(path=lib / 'leaflet.min.css', content_type='text/css'))
        for u in ('**/tile.openstreetmap.org/**', '**/server.arcgisonline.com/**'): pg.route(u, lambda r: r.abort())
        pg.add_init_script("localStorage.setItem('fishmap.todayPlaceV1','')")
        pg.goto(APP_URL, wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
        if big: pg.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()')
        pg.locator('[data-main-tab=map]').click(); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('#onbX')?.click()")
        pg.evaluate("__QA.map.setView([34.90,128.05],14,{animate:false})"); pg.wait_for_timeout(800)
        # 기준 위도보다 남쪽이면 긴 글(바깥 바다 예보), 북쪽이면 짧은 글. 지도가 짧아지면 가운데가 북쪽으로 옮겨진다
        out = pg.evaluate("""async()=>{const M=__QA.map,box=document.querySelector('#map'),st=document.querySelector('#mnState'),w=ms=>new Promise(r=>setTimeout(r,ms));
          const lat0=M.getCenter().lat, edge=lat0+(M.containerPointToLatLng([0,0]).lat-M.containerPointToLatLng([0,2]).lat);
          const put=()=>{st.hidden=false;st.textContent=M.getCenter().lat<edge?'거의 정조 · 바깥 바다 예보 · 아주 긴 안내 글이 두 줄로 접히는 자리':'약함';};
          window.__put=setInterval(put,40); const h=[],top=[],t=performance.now(); while(performance.now()-t<2500){await new Promise(requestAnimationFrame);h.push(box.clientHeight);}
          let n=0;for(let i=1;i<h.length;i++)n+=h[i]!==h[i-1]; return {n,set:[...new Set(h)],same:M.getSize().y===box.clientHeight,frames:h.length};}""")
        check(f'{width} 글이 길어져 지도 높이가 실제로 바뀌었다', len(out['set']) > 1, out)
        check(f'{width} 지도 높이가 한 번만 바뀌고 멈춘다', out['n'] <= 1, out['n'])
        check(f'{width} 지도와 지도 상자의 크기가 같다', out['same'])
        tall = pg.evaluate("document.querySelector('.mapTimeHead').offsetHeight")
        # 손으로 지도를 옮긴 뒤 글이 짧아지면 칸도 다시 줄어 지도가 넓어진다
        pg.evaluate("clearInterval(__put);document.querySelector('#mnState').textContent='약함'")
        box = pg.locator('#map').bounding_box(); x, y = box['x'] + 150, box['y'] + 330
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 60, y + 20, steps=6); pg.mouse.up(); pg.wait_for_timeout(1200)
        low = pg.evaluate("[document.querySelector('.mapTimeHead').offsetHeight,__QA.map.getSize().y===document.querySelector('#map').clientHeight]")
        check(f'{width} 지도를 옮기면 칸이 제 높이로 돌아온다', low[0] < tall and low[1], [tall, low])
        pg.close()
    check('Z 화면 오류 없음', not errs, errs); b.close()
print(f'결과 {sum(res)}/{len(res)}')
