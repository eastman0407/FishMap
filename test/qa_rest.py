"""쉬어간 날(입질 없이 끝낸 낚시) — 남기기·보기·지우기·백업."""
from datetime import timedelta

from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium

# qa_redesign_map의 화면 여는 함수만 가져온다(그 파일은 import하면 전체가 돈다)
exec(open('test/qa_redesign_map.py', encoding='utf-8').read().split('def map_geometry')[0])

LOG = "[{\"t\":%d,\"lat\":34.9201,\"lng\":128.0701,\"name\":\"삼천포\",\"mul\":\"5물\",\"phase\":\"들물\",\"sp\":0.42,\"wt\":14.1,\"fish\":\"감성돔\"}]"
count = "k=>JSON.parse(localStorage.getItem(k)||'[]').length"
shown = "s=>{const e=document.querySelector(s); return !!e&&e.checkVisibility()}"


def start(page):
    page.clock.set_fixed_time(FIXED_TIME)
    page.locator('[data-main-tab=today]').click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(300)


with sync_playwright() as p:
    br = launch_chromium(p)
    page = br.new_page(viewport={'width': 360, 'height': 780})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    open_page(page, today_point=True)
    page.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")

    start(page)
    page.locator('#fishEnd').click()
    check('R1 10분 전에 끝내면 묻지 않고 바로 끝남', not page.evaluate(shown, '#restPanel .pbox') and page.evaluate("document.body.dataset.main") == 'today')

    start(page)
    page.clock.set_fixed_time(FIXED_TIME + timedelta(minutes=30))
    page.locator('#fishEnd').click()
    page.wait_for_timeout(500)
    check('R2 입질 없이 30분 뒤 끝내면 창이 뜸', page.evaluate(shown, '#restPanel .pbox'))
    check('R2b 알림이 없으면 꺼진다는 말을 하지 않고, 저장 단추는 고르기 아래에 있다', not page.locator('#restAlarm').is_visible() and page.evaluate("document.querySelector('#restSave').getBoundingClientRect().top>document.querySelector('#restWhy').getBoundingClientRect().bottom"))
    check('R3 입질 기록이 없으면 다른 어종 찾기 단추만', page.locator('#restFish button').all_inner_texts() == ['다른 어종 찾기'])
    sizes = page.evaluate("[...document.querySelectorAll('#restPanel button')].map(b=>b.getBoundingClientRect()).map(r=>Math.min(r.width,r.height))")
    check('R4 누르는 곳 44px 이상', min(sizes) >= 43.5, round(min(sizes), 1))
    page.locator('#restClose').click()
    check('R5 닫으면 낚시가 이어짐', page.evaluate("document.body.dataset.main") == 'fish' and page.evaluate(count, 'fishmap.rest.v1') == 0)
    page.locator('#fishEnd').click()
    page.wait_for_timeout(300)
    page.locator('#restWhy button').first.click()
    page.locator('#restFish [data-fishrest]').click()
    page.locator('#fpQ').fill('ㅇㄹ')
    page.locator('#fpGrid .fpCard').first.click()
    check('R3-1 찾아 고른 어종이 눌린 칩으로 들어감', page.locator('#restFish [aria-pressed=true]').all_inner_texts() == ['우럭'])
    page.wait_for_timeout(600)
    page.screenshot(path=os.environ['QA_DIR'] + '/rest_sheet.png')
    page.locator('#restSave').click()
    r = page.evaluate("JSON.parse(localStorage.getItem('fishmap.rest.v1')||'[]')")
    check('R6 저장됨(이유·어종 포함)', len(r) == 1 and r[0]['why'] == ['물이 안 갔어요'] and r[0]['fish'] and r[0]['rest'] == 1, r[:1])
    check('R7 입질 기록은 늘지 않음', page.evaluate(count, 'fishmap.log.v1') == 0)
    check('R8 저장 뒤 오늘 화면', page.evaluate("document.body.dataset.main") == 'today')

    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(500)
    check('R9 입질이 없어도 쉬어간 날이 보임', page.evaluate(shown, '#restBox') and page.locator('#restList li').count() == 1)
    page.evaluate("t=>localStorage.setItem('fishmap.log.v1',t)", LOG % int((FIXED_TIME - timedelta(days=9)).timestamp() * 1000))
    page.locator('[data-main-tab=today]').click()
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(500)
    text = page.locator('#restList li').inner_text()
    check('R10 같은 자리 입질과 나란히', '잡은 날' in text and '5물' in text, text.replace('\n', ' ')[:160])
    page.screenshot(path=os.environ['QA_DIR'] + '/rest_log.png', full_page=True)

    bak = page.evaluate("window.__backup=null, (()=>{document.querySelector('#bakOut').click();const mv=document.querySelector('#movePanel');if(!mv.classList.contains('show'))return '';document.querySelector('#moveAll').click();document.querySelector('#moveClose').click();return window.__backup})()")
    check('R11 백업에 쉬어간 날이 들어감', bool(bak) and 'fishmap.rest.v1' in bak)
    page.locator('[data-rest-del="0"]').click()
    check('R12 지우기', page.evaluate(count, 'fishmap.rest.v1') == 0 and not page.evaluate(shown, '#restBox'))
    page.locator('#toast .undo').click()
    check('R13 되돌리기', page.evaluate(count, 'fishmap.rest.v1') == 1)
    check('R14 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
