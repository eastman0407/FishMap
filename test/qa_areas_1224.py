"""2026-12-24 QA: 좌표 검색, 잇단 삭제 되돌리기, 저장한 자리 닫기."""
import json, time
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
    page.locator('[data-main-tab=map]').click()
    page.fill('#q', '34.91234, 128.05678')
    page.press('#q', 'Enter')
    page.wait_for_timeout(2500)
    c = page.evaluate("__QA.map.getCenter()")
    check('A1 좌표를 넣으면 그 자리로', abs(c['lat'] - 34.91234) < 0.01 and abs(c['lng'] - 128.05678) < 0.01, c)
    page.fill('#q', '35.225, 129.228')
    page.press('#q', 'Enter')
    page.wait_for_timeout(800)
    c = page.evaluate("__QA.map.getCenter()")
    check('A6 소수 세 자리 좌표도 바로', abs(c['lat'] - 35.225) < 0.03 and abs(c['lng'] - 129.228) < 0.03, c)
    now = int(time.time() * 1000)
    rows = [dict(t=now - i * 3600000, name=f'자리{i}', lat=34.92, lng=128.07, fish='', memo='', mul='7물', phase='중들물') for i in range(3)]
    page.evaluate("r=>localStorage.setItem('fishmap.log.v1',JSON.stringify(r))", rows)
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(600)
    for _ in range(2):
        page.evaluate("(()=>{const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); document.querySelector('#logList>li [data-del]').click();})()")
        page.wait_for_timeout(300)
    page.locator('#toast .undo').click()
    page.wait_for_timeout(400)
    names = [r['name'] for r in page.evaluate(LOG)]
    check('A2 두 건을 지우고 되돌리면 둘 다 원래 순서로', names == ['자리0', '자리1', '자리2'], names)
    page.locator('[data-main-tab=map]').click()
    page.evaluate("document.querySelector('#planPanel').classList.add('show'); document.querySelector('#favBtn').click()")
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#favClose').click()")
    page.wait_for_timeout(300)
    check('A3 추천 창에서 연 저장한 자리를 닫으면 추천 창', page.evaluate("document.querySelector('#planPanel').classList.contains('show')"))
    page.evaluate("document.querySelector('#planPanel').classList.remove('show'); document.querySelector('#mapFavBtn').click()")
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#favClose').click()")
    page.wait_for_timeout(300)
    check('A4 지도에서 연 것은 그냥 닫힘', page.evaluate("!document.querySelector('#planPanel').classList.contains('show')"))
    check('A5 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
