"""끝내기 되돌리기, 오차가 큰 위치의 히트, 화면이 꺼진 동안의 일 (2026-12-27, Codex 33차)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page)
    page.evaluate('([lat,lng])=>gps.move(lat,lng)', SPOT)
    page.wait_for_function("JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]", timeout=20000)
    AL = "JSON.parse(localStorage.getItem('qa:alarms')||'{}')[-2]?.at||0"
    page.evaluate("()=>{const s=document.querySelector('#alertLead'); s.value='30'; s.dispatchEvent(new Event('change'));}")   # 30분 전(10:55) 알림이라 12분 뒤에도 아직 울리지 않았다
    page.wait_for_function(f"{AL}==={int(START.timestamp() * 1000) + 25 * 60000}", timeout=20000)
    was = page.evaluate(AL)
    page.clock.set_fixed_time(START + timedelta(minutes=12))
    page.locator('#fishEnd').click()
    page.locator('#restSkip').click()
    page.wait_for_timeout(300)
    off = [page.evaluate(AL), page.evaluate("document.body.dataset.main")]
    page.locator('#toast .undo').click()
    page.wait_for_timeout(500)
    back = page.evaluate(AL)
    r = [was > 0, off, back == was, page.evaluate("document.body.dataset.main")]
    check('N1 남기지 않고 끝낸 낚시도 되돌리면 안전 알림까지 돌아온다', r == [True, [0, 'today'], True, 'fish'], [r, was, back])

    r = page.evaluate("""async()=>{const F=__QA.FOLLOW, w=ms=>new Promise(r=>setTimeout(r,ms)), ask=()=>document.querySelector('#biteAsk').style.display==='flex', s=JSON.parse(localStorage.getItem('qa:fishingSession')), n=()=>__QA.loadLog().length, out=[];
      for(const ac of [900,20]){F.fix={lat:s.lat+.004,lng:s.lng,ac,at:Date.now()}; const a=n(); __QA.fishBiteHere(); await w(200); out.push([ask(),n()-a]);} const x=__QA.loadLog()[0]; window.__onBack(); return [out,Math.abs(x.lat-s.lat)<1e-4];}""")
    check('N2 위치 오차가 떨어진 거리보다 크면 낚시 자리에 적고, 정확하면 어디에 적을지 묻는다', r == [[[False, 1], [True, 0]], True], r)

    r = page.evaluate("""()=>{const N=__QA.NOWF, on=N.on; __QA.showMain('map'); N.on=true; const old=Object.getOwnPropertyDescriptor(Document.prototype,'hidden'); __QA.setT(5); Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); __QA.nowFollow(); const a=__QA.tMin(); delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); const b=__QA.tMin(); N.on=on; return [a,b===__QA.nowMin()];}""")
    check('N3 화면이 꺼진 동안에는 지금 시각을 따라 그리지 않고, 다시 보면 바로 맞춘다', r == [5, True], r)

    r = page.evaluate("()=>['35°99′00″ 129°13′40″','35°13′75″ 129°13′40″'].map(t=>__QA.typedCoords(t))")
    check('N4 60을 넘는 분·초는 좌표로 보지 않는다', r == [None, None], r)
    check('N5 화면 오류 없음', not errors, errors)
    browser.close()
