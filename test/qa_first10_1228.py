"""처음 설치한 사람이 막히던 곳 (2026-12-28): 위치 거부 뒤 돌아갈 길, 권한을 나중에 켬, 못 받은 유속 말, 끝낸 뒤 기록 보기, 시각이 없는 안내."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    page = open_page(browser, [], errors)
    page.evaluate("()=>{navigator.geolocation.getCurrentPosition=(ok,bad)=>setTimeout(()=>bad({code:1}),50);}")
    page.evaluate("()=>document.querySelector('#todayChoose').click()"); page.wait_for_timeout(300)
    page.get_by_role('button', name='내 위치로').first.click(); page.wait_for_timeout(700)
    r = page.evaluate("()=>[document.body.dataset.main,!![...document.querySelectorAll('button')].find(b=>b.textContent==='지도에서 고르기'&&b.offsetParent)]")
    t = page.evaluate(TOAST)
    check('A1 위치를 거부하면 장소 목록으로 돌아오고 위치 없이도 고를 수 있다고 말한다', r == ['today', True] and '위치 없이도' in t, [r, t])
    page.close()

    page = open_page(browser, [], errors)
    start_fishing(page)
    page.evaluate("()=>{window.granted='no'; AndroidBridge.locationGranted=()=>window.granted; for(const w of [...gps.active.values()])w.bad({code:1});}"); page.wait_for_timeout(300)
    off = page.evaluate("()=>{document.dispatchEvent(new Event('visibilitychange')); return gps.active.size;}")
    on = page.evaluate("()=>{window.granted='yes'; document.dispatchEvent(new Event('visibilitychange')); return gps.active.size;}")
    check('A2 폰 설정에서 위치를 허용하고 돌아오면 따라가기를 다시 켠다', off == 0 and on == 1, [off, on])
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("()=>{localStorage.setItem('fishmap.log.v1','[]'); AndroidBridge.setPref('fishWayFlt','b');}")
    page.locator('#todayWay [data-way=w]').click()
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(300)
    page.locator('#fishBite').click(); page.wait_for_timeout(500)
    page.locator('#fishEnd').click(); page.wait_for_timeout(400)
    b = page.locator('#toast [data-endrec]'); n = b.count(); w = page.evaluate("()=>{const r=document.querySelector('#toast').getBoundingClientRect(); return r.left>=0&&r.right<=innerWidth;}")
    has = page.locator('#toast .undo').count()
    if n: b.click(); page.wait_for_timeout(300)
    check('B1 히트를 남기고 끝내면 기록 보기와 되돌리기가 함께 뜨고, 누르면 기록 탭이다', n == 1 and has == 2 and w and page.evaluate("()=>document.body.dataset.main") == 'record', [n, has, w])
    r = page.evaluate("()=>{const li=document.querySelector('#logList li.open'); return [!!li&&li.getClientRects().length>0, document.querySelectorAll('#toast .undo').length];}")
    check('B2 걸러 보던 중이어도 방금 기록이 펼쳐져 보이고 되돌리기도 남는다', r == [True, 1], r)
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("()=>{navigator.geolocation.getCurrentPosition=(ok,bad)=>{window.no=()=>bad({code:1});}; document.querySelector('#todayChoose').click();}"); page.wait_for_timeout(300)
    page.get_by_role('button', name='내 위치로').first.click(); page.wait_for_timeout(300)
    page.locator('#q').click(); page.locator('#q').fill('통영'); page.evaluate("()=>window.no()"); page.wait_for_timeout(300)
    r = page.evaluate("()=>[document.body.dataset.main,document.querySelector('#q').value]")
    check('A3 기다리다 검색을 시작했으면 늦게 온 거부가 화면을 바꾸지 않는다', r == ['map', '통영'], r)
    page.close()

    page = open_page(browser, [], errors)
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(300)
    r = page.evaluate("""()=>{const {RD,map}=__QA, was=RD.failed, b=document.querySelector('#dataModeBadge'), said=()=>document.querySelector('#toast').innerText; RD.loading=false; map.setZoom(13,{animate:false}); RD.failed=[{}]; b.click(); const a=said(); RD.failed=was; map.setZoom(6,{animate:false}); b.click(); return [a,said()];}""")
    check('C1 유속을 못 받았을 때 상태를 누르면 다시 받기가 나온다', '못 받았어요' in r[0] and '다시 받기' in r[0], r)
    check('C2 너무 멀리서 보면 확대하라고 말한다', '확대하면' in r[1], r)
    page.close()

    page = open_page(browser, [], errors)
    r = page.evaluate("""async()=>{document.querySelector('#onbAgain').click(); const T=()=>[document.querySelector('#onbTitle').textContent,document.querySelector('#onbText').textContent]; for(let i=0;i<3&&!/시각/.test(T()[0]);i++)document.querySelector('#onbNext').click(); const h=document.querySelector('#todayRockTitle'), was=h.textContent, a=T(); document.querySelector('#onbNext').click(); h.textContent='나올 시각 몰라요'; document.querySelector('#onbPrev').click(); const b=T(); h.textContent='11:25 만조'; await new Promise(f=>setTimeout(f,900)); const c=T(); h.textContent=was; document.querySelector('#onbX').click(); return [a,b,c];}""")
    check('D1 시각을 모를 때 안내가 이 시각 전에 나오라고 하지 않는다', '시각' in r[0][0] and r[1][0]=='나올 시각' and '받으면' in r[1][1] and '알림' not in r[1][1], r)
    check('D2 안내를 보는 사이 시각이 나오면 글도 바뀐다', r[2][0] == '만조 시각' and '받으면' not in r[2][1], r[2])
    page.close()

    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
