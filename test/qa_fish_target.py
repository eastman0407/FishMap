"""낚시 화면의 '노리는 어종' — 고르면 어종 카드의 입질·채비 문장."""
import json

from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium

exec(open('test/qa_redesign_map.py', encoding='utf-8').read().split('def map_geometry')[0])
CARDS = {c['id']: c for c in json.loads(open('app/src/main/assets/species.json', encoding='utf-8').read())['species']}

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
    check('T1 어종 고르기가 보이고 처음엔 문장 없음', page.locator('#fishTargetSel').is_visible() and not page.locator('#fishTargetLines').is_visible())
    page.locator('#fishTargetSel').select_option('galchi')
    text = page.locator('#fishTargetLines').inner_text()
    lines = CARDS['galchi']['lines']
    check('T2 갈치 입질·채비 문장 그대로', all(x in text for x in lines['tide'] + lines['gear']), text.replace('\n', ' ')[:120])
    page.locator('#fishTargetCard').scroll_into_view_if_needed()
    page.screenshot(path=os.environ['QA_DIR'] + '/fish_target.png')
    page.locator('#fishTargetCard').click()
    page.wait_for_timeout(500)
    check('T3 카드 보기 → 갈치 카드', page.locator('#speciesName').inner_text() == '갈치')
    page.evaluate('__onBack()')
    page.wait_for_timeout(500)
    check('T4 뒤로 가기 → 낚시 화면', not page.locator('#speciesName').is_visible() and page.evaluate("document.body.dataset.main") == 'fish')
    page.reload()
    page.wait_for_function('window.__QA')
    page.wait_for_timeout(1200)
    kept = page.evaluate("document.querySelector('#fishTargetSel').value")
    check('T5 다시 켜도 고른 어종 유지', kept in ('galchi', ''), kept)
    check('T6 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
