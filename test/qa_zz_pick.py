"""자리 고르기: 한 번 누르기·길게 누르기의 안내와 동작 (실제 Leaflet)"""
from pathlib import Path
import inspect, os
exec((Path(__file__).parent / 'qa_zz_ny.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
LF = Path('D:/Android/fishmap-night/jk/www/lib'); SHOT = os.environ.get('SHOT', '')
def real(browser, errors, first=False, rocks=[]):
    p = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', is_mobile=True, device_scale_factor=1, has_touch=True)
    p.on('pageerror', lambda e: errors.append(str(e))); p.set_default_timeout(8000); p.clock.set_fixed_time(when(2026,12,31,10,0))
    p.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL))
    p.route('**/leaflet.min.js', lambda r: r.fulfill(path=LF/'leaflet.min.js', content_type='text/javascript')); p.route('**/lib/leaflet.min.css', lambda r: r.fulfill(path=LF/'leaflet.min.css', content_type='text/css'))
    p.route('**/tile.openstreetmap.org/**', lambda r: r.abort()); p.route('**/rocks.json', lambda r: r.fulfill(json=rocks)); p.goto(APP_URL); p.wait_for_timeout(1200)
    if not first:
        p.locator('#todayPlace, #todayChoose').filter(visible=True).first.click(); p.get_by_text('주요 항구 20곳', exact=True).click(); p.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click(); p.wait_for_selector('#todayCurve polyline')
    return p
PLACE = "()=>JSON.parse(__QA.pref('todayPlaceV1','null'))"
TOAST = "()=>{const t=document.querySelector('#toast'); return getComputedStyle(t).display==='none'?'':t.innerText;}"
ONLY = "()=>document.body.classList.contains('mapOnly')"
def CLR(p): p.evaluate("()=>__QA.pointView('none')"); p.wait_for_timeout(500)
def tomap(p): p.locator('.mainNav [data-main-tab=map]').click(); p.wait_for_timeout(700)
FREE = "()=>{const m=document.querySelector('#map'); for(let y=130;y<560;y+=30)for(let x=40;x<300;x+=40){const e=document.elementFromPoint(x,y); if(e===m)return [x,y];} return null;}"
def pick(p):
    p.locator('.mainNav [data-main-tab=today]').click(); p.wait_for_timeout(300); p.locator('#todayPlace, #todayChoose').filter(visible=True).first.click(); p.get_by_role('button', name='지도에서 고르기').first.click(); p.wait_for_timeout(700)
def at(p, la, lo): return p.evaluate("([a,b])=>{const q=__QA.map.latLngToContainerPoint([a,b]), r=document.querySelector('#map').getBoundingClientRect(); return [q.x+r.left,q.y+r.top];}", [la, lo])
from datetime import timedelta
NOW = [when(2026,12,31,10,0)]
def tick(p, sec=2): NOW[0] += timedelta(seconds=sec); p.clock.set_fixed_time(NOW[0])
def tap(p, xy, ms=500): tick(p); p.touchscreen.tap(*xy); p.wait_for_timeout(ms)
def shot(p, n):
    if SHOT: p.screenshot(path=f'{SHOT}/{n}.png')
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    p = real(browser, errors, first=True)
    print('첫 화면', p.evaluate("()=>[document.body.dataset.main,[...document.querySelectorAll('.panel.show')].map(e=>e.id),document.querySelector('#todayFindTitle')?.innerText]"), p.evaluate(TOAST)); shot(p, 'p1')
    if not p.locator('#todayPlacePanel.show').count(): p.locator('#todayChoose').click()
    p.get_by_role('button', name='지도에서 고르기').first.click(); p.wait_for_timeout(800); print('고르기 안내', p.evaluate(TOAST), p.evaluate("()=>[__QA.map.getZoom(),__QA.map.getCenter()]")); shot(p, 'p1b')
    p.evaluate("()=>__QA.map.setView([34.92,128.07],14,{animate:false})"); p.wait_for_timeout(500); tap(p, at(p, 34.921, 128.075), 1500)
    pl = p.evaluate(PLACE); check('P1 처음 쓰는 사람이 지도를 한 번 눌러 오늘 자리를 정한다', pl and abs(pl['lat']-34.921)<.001 and p.evaluate("document.body.dataset.main")=='today', [pl, p.evaluate(TOAST), p.evaluate("()=>[...document.querySelectorAll('.panel.show')].map(e=>e.id)")]); shot(p,'p1c'); p.close()

    p = real(browser, errors); p.evaluate("()=>{__QA.setPref('onbSeen','1'); __QA.saveFavs([{lat:34.921,lng:128.075,name:'시험 자리'}]);}")
    p.evaluate("()=>{__QA.map.setView([34.92,128.07],14,{animate:false});}"); pick(p); tap(p, at(p, 34.921, 128.075), 1200); pl = p.evaluate(PLACE)
    check('P2 고르는 중에 ☆ 표시를 누르면 그 자리가 오늘 자리', pl['name']=='시험 자리', [pl, p.evaluate("document.body.dataset.main"), p.evaluate(TOAST)]); shot(p, 'p2'); p.close()

    p = real(browser, errors, rocks=[[34.921,128.075,1,-1.2]]); p.evaluate("()=>{__QA.setPref('onbSeen','1'); __QA.setPref('rockOn','1');}"); p.reload(); p.wait_for_timeout(2500); p.evaluate("()=>{__QA.map.setView([34.92,128.07],15,{animate:false});}"); pick(p); p.wait_for_timeout(800); tap(p, at(p, 34.921, 128.075), 1200); pl = p.evaluate(PLACE)
    check('P3 고르는 중에 바위를 눌러도 그 자리가 잡힌다', abs(pl['lat']-34.921)<.0005, [pl['lat'], pl['lng'], p.evaluate(TOAST)]); p.close()

    p = real(browser, errors); p.evaluate("()=>{__QA.setPref('onbSeen','1');}"); tomap(p); p.evaluate("()=>{__QA.map.setView([34.92,128.07],14,{animate:false});}")
    p.locator('#mapFavBtn').click(); p.wait_for_timeout(500); print('저장 목록', p.locator('#favList').inner_text()[:80])
    go = p.locator('[data-favgo]'); go.click(); p.wait_for_timeout(500); check('P4 빈 저장 목록의 지도에서 고르기를 누르면 어떻게 고르는지 말한다', '길게' in p.evaluate(TOAST), p.evaluate(TOAST))
    CLR(p); p.evaluate("()=>{document.querySelector('#toast').style.display='none'}"); tap(p, [150, 420], 700); check('P5a 한 번 누르면 지도만 보이고 길게 누르기를 알려 준다', p.evaluate(ONLY) and '길게' in p.evaluate(TOAST), p.evaluate(TOAST)); shot(p, 'p5')
    tap(p, [150, 420], 700); check('P5b 다시 누르면 단추가 돌아온다', not p.evaluate(ONLY))
    tick(p); p.mouse.click(150, 420, button='right'); mid = '길게 누르기 대신 오른쪽 누르기(같은 contextmenu)'; p.wait_for_timeout(700)
    check('P5c 길게 누르면 자리가 찍히고 손을 떼도 남는다', p.evaluate("()=>!!__QA.sel()") and not p.evaluate(ONLY), [mid, p.evaluate(TOAST)]); shot(p, 'p5c')
    tap(p, [150, 300], 700); check('P5d 카드가 열려 있을 때 누르면 카드만 닫힌다', not p.evaluate("()=>!!__QA.sel()") and not p.evaluate(ONLY))
    # 두 번 눌러 확대
    log = p.evaluate("()=>{window._n=[]; new MutationObserver(()=>_n.push(document.body.classList.contains('mapOnly'))).observe(document.body,{attributes:true,attributeFilter:['class']}); return __QA.map.getZoom();}")
    tick(p); p.touchscreen.tap(150, 420); p.wait_for_timeout(90); p.touchscreen.tap(150, 420); p.wait_for_timeout(900); print('두 번 누르기: 확대', log, '→', p.evaluate("()=>__QA.map.getZoom()"), '지도만 보기 바뀐 기록', p.evaluate("()=>_n"), p.evaluate(ONLY)); p.close()

    p = real(browser, errors); p.evaluate("()=>{__QA.setPref('onbSeen','1'); __QA.setPref('logPins','1'); __QA.saveLog([{t:Date.now()-864e5,lat:34.921,lng:128.075,name:'가',fish:'문어'}]);}"); tomap(p); p.evaluate("()=>{__QA.map.setView([34.92,128.07],14,{animate:false}); __QA.drawLogPins?.();}"); p.wait_for_timeout(500)
    if not p.locator('#map .logpin').count(): p.reload(); p.wait_for_timeout(2500); tomap(p); p.evaluate("()=>{__QA.map.setView([34.92,128.07],14,{animate:false});}"); p.wait_for_timeout(500)
    CLR(p); tap(p, at(p, 34.921, 128.075), 600); op = p.locator('#recCard').is_visible(); fr = p.evaluate(FREE); tap(p, fr, 700)
    check('P6 기록 카드는 지도를 누르면 닫히기만 하고 단추는 그대로', op and not p.locator('#recCard').is_visible() and not p.evaluate(ONLY), [op, fr, p.evaluate(ONLY), p.evaluate(TOAST), p.evaluate('document.body.dataset.main')]); shot(p, 'p6')
    if p.evaluate(ONLY): tap(p, fr, 700)
    tick(p); p.touchscreen.tap(*fr); p.wait_for_timeout(60); p.locator('.mainNav [data-main-tab=today]').click(); p.wait_for_timeout(700); check('P7 지도를 누르고 바로 오늘 탭으로 가면 지도만 보기가 켜지지 않는다', not p.evaluate(ONLY)); p.close()
    check('오류 없음', not errors, errors); browser.close()
