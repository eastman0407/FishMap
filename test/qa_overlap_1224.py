"""겹침·닫기 순서 (2026-12-24 QA): 큰 경고, 경고 띠와 검색줄, 설정 가져오기 확인창, 뒤로 가기."""
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium

exec(open('test/qa_redesign_map.py', encoding='utf-8').read().split('def map_geometry')[0])

TOPMOST = "s=>{const e=document.querySelector(s),r=e.getBoundingClientRect();return r.width>0&&e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}"

with sync_playwright() as p:
    br = launch_chromium(p)
    page = br.new_page(viewport={'width': 360, 'height': 640})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    open_page(page, today_point=True)
    page.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")
    page.evaluate("document.querySelector('#setBtn').click()")
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#riseWarn').hidden=false")
    check('O1 큰 경고가 설정 창 위에 보임', page.evaluate(TOPMOST, '#riseOk'))
    page.evaluate("document.querySelector('#riseWarn').hidden=true; document.querySelector('#setClose').click()")
    page.wait_for_timeout(400)

    for el in ('#riseBand', '#risePill'):
        page.evaluate("s=>{document.querySelector(s).hidden=false; dispatchEvent(new Event('resize'))}", el)
        page.locator('[data-main-tab=today]').click()
        page.locator('[data-main-tab=map]').click()
        page.wait_for_timeout(500)
        gap = page.evaluate("s=>document.querySelector('.mapbox>.top').getBoundingClientRect().top-document.querySelector(s).getBoundingClientRect().bottom", el)
        check(f'O2 {el} 아래로 검색줄이 내려감', gap >= 0, round(gap))
        page.evaluate("s=>document.querySelector(s).hidden=true", el)

    page.locator('[data-main-tab=today]').click()
    page.evaluate("document.querySelector('#todaySettings').click()")
    page.wait_for_timeout(400)
    page.evaluate("""(()=>{const u='x#cfg-'+__QA.b64u.enc(JSON.stringify({v:1,exp:Date.now()+864e5,p:{dataKey:'ZZ'}}));
      const t=document.querySelector('#bakText'); t.value=u; document.querySelector('#bakPreview').previousElementSibling;
      document.querySelectorAll('#setPanel details').forEach(d=>d.open=true); document.querySelector('#bakBox').style.display='block';
      const b=[...document.querySelectorAll('#bakBox button')].find(b=>b.textContent.includes('확인')); b.click();})()""")
    page.wait_for_timeout(400)
    check('O3 오늘 탭에서 연 설정 가져오기 확인창이 맨 위에 보임', page.evaluate(TOPMOST, '#xferNo'))
    page.evaluate("__onBack()")
    page.wait_for_timeout(300)
    check('O4 뒤로 가기는 확인창부터 닫고 설정은 남음', page.evaluate("document.querySelector('#xferAsk').style.display!=='flex'&&document.querySelector('#setPanel').classList.contains('show')"))
    page.evaluate("__onBack()")
    page.wait_for_timeout(300)

    page.locator('[data-main-tab=map]').click()
    page.evaluate("document.querySelector('#pinPop').classList.add('show'); document.querySelector('#layersBtn').click()")
    page.wait_for_timeout(400)
    page.evaluate("__onBack()")
    page.wait_for_timeout(300)
    check('O5 뒤로 가기는 앞의 지도 보기 창부터 닫음', page.evaluate("!document.querySelector('#layerPanel').classList.contains('show')&&document.querySelector('#pinPop').classList.contains('show')"))
    for h in (640, 560):
        low = br.new_page(viewport={'width': 360, 'height': h})
        open_page(low, today_point=True)
        low.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click(); const c=document.querySelector('#zoomButtonsChk'); if(!c.checked)c.click(); document.querySelector('#nightBtn').click(); document.querySelector('#torchBtn').hidden=false;})()")
        low.wait_for_timeout(900)
        hit = low.evaluate("['.zoomb','#torchBtn'].filter(s=>{const a=document.querySelector(s).getBoundingClientRect(),b=document.querySelector('.side').getBoundingClientRect();return a.width&&a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top})")
        check(f'O7 낮은 화면 {h}: 확대·축소·손전등이 도구줄을 안 덮음', not hit, hit)
        low.close()
    page.evaluate("document.querySelector('#layersBtn').click(); __QA.toast('시험 알림')")
    page.wait_for_timeout(200)
    page.evaluate("__onBack()")
    page.wait_for_timeout(300)
    check('O8 창을 닫으면 알림이 창 위 자리에서 내려옴', page.evaluate("!document.querySelector('#toast').hasAttribute('data-over-panel')&&document.querySelector('#toast').parentElement!==document.body"))
    check('O6 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
