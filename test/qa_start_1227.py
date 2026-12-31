"""처음 켤 때 자리 자동으로 잡기 · 메신저를 거친 백업 가져오기 (2026-12-27 사용자 요청)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])


def fresh(browser, geo, errors, prefs=''):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul', is_mobile=True, has_touch=True)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(8000)
    page.clock.set_fixed_time(START)
    page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL) + """;window.__qaAutoPlace=true; window.asks=0;
      if(!sessionStorage.qaSet){sessionStorage.qaSet='1'; PREFS}
      navigator.geolocation.getCurrentPosition=(ok,bad)=>{window.asks++; const g=GEO; setTimeout(()=>g?ok({coords:{latitude:g[0],longitude:g[1],accuracy:30}}):bad({code:1}),50);};""".replace('GEO', geo).replace('PREFS', prefs))
    page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.goto(APP_URL)
    page.wait_for_function("document.readyState==='complete'&&window.asks>0||document.querySelector('#todayPlacePanel.show')", timeout=15000)
    page.wait_for_timeout(1500)
    return page


PLACE = "JSON.parse(localStorage.getItem('qa:todayPlaceV1')||'null')"
with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = fresh(browser, '[34.925,128.07]', errors)
    p = page.evaluate(PLACE)
    r = [p, page.locator('#todayFind').is_visible(), page.locator('#todayForecast').is_visible(), page.evaluate("document.body.dataset.main")]
    check('A1 처음 켜면 묻지 않고 가까운 바다를 오늘 자리로 잡는다', p and abs(p['lat'] - 34.925) < .05 and '앞바다' in p['name'] and r[1:] == [False, True, 'today'], r)
    page.reload()
    page.wait_for_timeout(1200)
    check('A2 다시 켜도 그 자리를 쓰고 위치를 다시 묻지 않는다', page.evaluate("window.asks") == 0 and page.evaluate(PLACE) == p, page.evaluate("window.asks"))
    page.close()

    page = fresh(browser, '[37.5665,126.978]', errors)
    p = page.evaluate(PLACE)
    check('A3 뭍 깊숙이 있으면 가장 가까운 해안이나 항구를 잡는다', p and p['lng'] < 126.8 and 36.9 < p['lat'] < 37.9, p)
    page.close()

    page = fresh(browser, 'null', errors)
    r = [page.locator('#todayPlacePanel').is_visible(), page.evaluate(PLACE), page.evaluate("window.asks")]
    check('A4 위치를 거절하면 장소 목록이 바로 열린다', r == [True, None, 1], r)
    page.evaluate("window.__onBack()")
    r = [page.get_by_role('heading', name='낚시할 곳을 골라 주세요').is_visible(), page.locator('#todayChoose').is_visible(), page.locator('#todayFind button').count()]
    check('A5 목록을 닫아도 자리 고르기로 다시 들어갈 수 있다', r == [True, True, 1], r)
    page.reload()
    page.wait_for_timeout(1500)
    r = [page.evaluate("window.asks"), page.locator('#todayPlacePanel').is_visible()]
    check('A6 거절한 사람에게는 켤 때마다 위치를 묻거나 창을 띄우지 않는다', r == [0, False], r)
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    r = page.evaluate(r"""async()=>{const V=(la,n)=>({lat:la,lng:128.1,name:n,memo:'“큰 놈” {두 마리}\n둘째 줄 😀'}); localStorage.setItem('fishmap.favs.v1',JSON.stringify([V(34.9,'가'),V(34.8,'나')]));
      const raw=__QA.bakMake(), z=await __QA.bakPack(raw), rd=async t=>{try{const d=__QA.bakRead(await __QA.bakUnpack(t)); return JSON.stringify(d.records.get('fishmap.favs.v1').map(f=>[f.name,f.memo]));}catch(e){return e.message;}}, want=JSON.stringify([V(1,'가'),V(1,'나')].map(f=>[f.name,f.memo]));
      const wrap=(t,n)=>t.replace(new RegExp('(.{'+n+'})','gu'),'$1\n'), out={};
      out.same=await rd(z)===want&&await rd(raw)===want; out.short=[z.length,raw.length,/^바다흐름지도-백업2:[A-Za-z0-9_-]+\.끝$/.test(z)];
      out.wrapped=[await rd(wrap(z,60))===want,await rd(wrap(raw,60))===want];
      out.around=[await rd('[나] [오전 8:40] '+z+'\n[나] [오전 8:41] ㅇㅇ')===want,await rd('[나] [오전 8:40] '+raw+'\n[나] [오전 8:41] ㅇㅇ {확인}')===want];
      out.hidden=[await rd([...z].join('\u200b'))===want,await rd('\ufeff'+raw.replaceAll('":','":\u200b'))===want];
      out.cut=[await rd(z.slice(0,-40)),await rd(raw.slice(0,-40))]; out.link=__QA.xferParse(wrap(__QA.xferMake({fav:true}),70))?.f?.length;
      const zw=V(34.9,'가'); zw.memo='바다흐름지도-백업2: 넓\u200b은\u00a0곳'; localStorage.setItem('fishmap.favs.v1',JSON.stringify([zw])); const r2=__QA.bakMake(), one=async t=>{try{return __QA.bakRead(await __QA.bakUnpack(t)).records.get('fishmap.favs.v1')[0].memo===zw.memo;}catch(e){return e.message;}}; out.exact=[await one(r2),await one(r2+'\n[나] ㅇㅇ')]; localStorage.setItem('fishmap.favs.v1',JSON.stringify([V(34.9,'가'),V(34.8,'나')]));
      out.bomb=await rd(await __QA.bakPack('{"v":1,"a":"'+'a'.repeat(9e6)+'"}'));
      out.isBak=[__QA.isBak(z),__QA.isBak('[나] '+raw),__QA.isBak('삼천포항 {메모} 34.9,128.0'),__QA.isBak('[네이버지도] 삼천포항')]; return out;}""")
    check('B1 백업 글을 눌러 담아 짧게 보내고 그대로 되살린다', r['same'] and r['short'][0] < r['short'][1] and r['short'][2], r)
    check('B2 메신저가 줄을 바꾸거나 앞뒤에 다른 글이 붙거나 안 보이는 글자가 끼어도 읽는다', r['wrapped'] == r['around'] == r['hidden'] == [True, True] and r['link'] == 2, r)
    check('B3 뒤가 잘린 글은 잘렸다고 말한다', all('뒤쪽이 잘렸어요' in x for x in r['cut']), r['cut'])
    check('B6 메모 속 표시·특수 공백을 바꾸지 않고, 부풀린 글은 풀지 않는다', r['exact'] == [True, True] and '깨졌어요' in r['bomb'], [r['exact'], r['bomb']])
    check('B4 지도 앱의 공유 글을 백업으로 보지 않는다', r['isBak'] == [True, True, False, False], r['isBak'])
    r = page.evaluate(r"""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), raw=__QA.bakMake(); localStorage.setItem('fishmap.favs.v1','[]'); await __QA.shareIn('\u0001file\n'+raw); await w(400);
      const a=[document.querySelector('#movePanel').classList.contains('show'),document.querySelector('#bakPreview').textContent.slice(0,10),document.querySelector('#bakChoices').hidden,localStorage.getItem('fishmap.favs.v1')]; window.__onBack(); await __QA.shareIn('\u0001file\n그냥 글'); a.push(document.querySelector('#toast').textContent); return a;}""")
    check('B5 백업 파일을 앱으로 공유하면 가져오기가 열리고, 고르기 전에는 저장하지 않는다', r[:4] == [True, '저장한 자리 2곳 ', False, '[]'] and '만든 파일이 아니에요' in r[4], r)
    r = page.evaluate(r"""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)); window.__onBack(); window.__onBack(); __QA.saveLog([]);
      await __QA.shareIn('\u0001file\n\ufeff"날짜","시각","장소","위도","경도","어종"\n"2026-12-20","07:30","삼천포","34.93","128.05","볼락"'); await w(500); return JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]').map(x=>x.fish);}""")
    check('B7 앱에서 내보낸 표 파일을 공유로 받으면 기록이 들어온다', r == ['볼락'], r)
    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
