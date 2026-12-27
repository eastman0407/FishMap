"""갈치 수심 탐색 — 줄 길이, 바닥, 층 입질, 표 왕복."""
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium

exec(open('test/qa_redesign_map.py', encoding='utf-8').read().split('def map_geometry')[0])
LOG = "JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')"

with sync_playwright() as p:
    br = launch_chromium(p)
    page = br.new_page(viewport={'width': 360, 'height': 780})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    open_page(page, today_point=True)
    page.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")
    page.locator('[data-main-tab=today]').click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(800)
    page.locator('#fishTargetSel').select_option('gamseongdom')
    check('D1 다른 어종에서는 안 보임', not page.locator('#depthBox').is_visible())
    page.locator('#fishTargetSel').select_option('galchi')
    check('D2 갈치를 고르면 보임', page.locator('#depthBox').is_visible())
    page.locator('#depthBite').click()
    check('D3 줄이 0이면 저장 안 함', len(page.evaluate(LOG)) == 0)
    for step in ('5', '5', '5', '5', '1', '1'):
        page.locator(f'[data-step="{step}"]').click()
    page.locator('#depthBottom').click()
    page.locator('[data-step="-5"]').click()
    check('D4 바닥에서 5 m 위', page.locator('#depthFloor').inner_text() == '바닥에서 약 5 m 위' and page.locator('#depthNow').inner_text() == '17 m',
          [page.locator('#depthNow').inner_text(), page.locator('#depthFloor').inner_text()])
    page.locator('#depthBite').scroll_into_view_if_needed()
    page.screenshot(path=os.environ['QA_DIR'] + '/depth.png')
    page.locator('#depthBite').click()
    r = page.evaluate(LOG)
    check('D5 층·바닥 저장, 어종은 비움', len(r) == 1 and r[0]['dz'] == 17 and r[0]['fl'] == 22 and not r[0].get('fish') and 'flAt' not in r[0], r[:1])
    page.wait_for_timeout(1200)
    page.locator('#fishBite').click()
    r = page.evaluate(LOG)
    check('D6 일반 입질에는 수심값 없음', len(r) == 2 and 'dz' not in r[0], list(r[0])[:4])
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(600)
    cards = page.locator('#logList').inner_text()
    csv = page.evaluate("(()=>{document.querySelector('#logCsv').click(); return window.__shared||''})()")
    check('D7 표에 줄 길이 칸', '줄 길이(m)' in csv and '"17","22"' in csv, csv[-80:])
    page.evaluate("document.querySelector('[data-main-tab=today]').click(); const v=__QA.fishSession(); v.flAt=[v.flAt[0]+0.01,v.flAt[1]]; document.querySelector('#depthBite').click()")
    page.wait_for_timeout(300)
    r = page.evaluate(LOG)
    check('D9 1 km 옮기면 옛 바닥값을 붙이지 않음', r[0]['dz'] == 17 and 'fl' not in r[0], r[0].get('fl'))
    page.evaluate("document.querySelector('#riseWarn').hidden=false; document.querySelector('#fishEnd').focus()")
    page.keyboard.press('Enter')
    check('D10 큰 경고 중 글쇠는 뒤 단추를 누르지 않음', page.evaluate("document.querySelector('#riseWarn').contains(document.activeElement)&&!!__QA.fishSession()"))
    page.evaluate("document.querySelector('#riseWarn').hidden=true")
    check('D8 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
