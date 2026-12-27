"""기록 목록을 다시 그려도 보던 자리·펼친 카드가 그대로인지 본다."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
exec(Path(__file__).with_name('qa_redesign_map.py').read_text(encoding='utf-8').split('def map_geometry')[0])

results = []


def verdict(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


# 카드 높이가 제각각이 되게 채비와 메모를 섞는다
LOG = [{'t': 1765000000000 - i * 7200000, 'lat': 34.92, 'lng': 128.07, 'name': '삼천포', 'mul': '8물', 'fish': ['감성돔', '한치', '참돔'][i % 3], 'sp': .4, 'phase': '들물', 'rg': 2.1,
        **({'gear': '막대찌', 'memo': '긴 메모 ' * (i % 9 * 4)} if i % 2 else {})} for i in range(320)]
ROW = "t=>{const l=document.querySelector(`#logList>li[data-t=\"${t}\"]`), r=l.getBoundingClientRect(); return [Math.round(r.top),l.classList.contains('open')]}"
with sync_playwright() as p:
    br = launch_chromium(p)
    page = br.new_page(viewport={'width': 360, 'height': 740})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:160]))
    open_page(page, today_point=True)
    page.evaluate("o=>localStorage.setItem('fishmap.log.v1',JSON.stringify(o))", LOG)
    page.evaluate("document.querySelector('[data-main-tab=record]').click()")
    page.wait_for_timeout(200); page.evaluate("()=>{document.querySelectorAll('#logList .mHead button[aria-expanded=false]').forEach(b=>b.click())}")   # 많은 기록은 달로 접혀 있다
    page.wait_for_timeout(900)
    for n in (10, 260):
        t = LOG[n]['t']
        page.evaluate("t=>document.querySelector(`#logList>li[data-t=\"${t}\"]`).scrollIntoView({block:'start'})", t)
        page.wait_for_timeout(500)
        page.evaluate("t=>document.querySelector(`#logList>li[data-t=\"${t}\"]`).scrollIntoView({block:'start'})", t)
        page.wait_for_timeout(300)
        row = page.locator(f'#logList>li[data-t="{t}"]')
        row.locator('[data-more]').click(); page.wait_for_timeout(200)   # 2026-12-28: 편집은 펼친 기록 안에 있다
        row.locator('[data-edit]').click()
        page.wait_for_timeout(400)
        row.locator('[data-e=memo]').fill('고친 메모')
        before = page.evaluate(ROW, t)
        page.evaluate("t=>document.querySelector(`#logList>li[data-t=\"${t}\"] [data-esave]`).click()", t)
        page.wait_for_timeout(700)
        after = page.evaluate(ROW, t)
        saved = page.evaluate("t=>JSON.parse(localStorage.getItem('fishmap.log.v1')).find(r=>r.t===t).memo", t)
        focus = page.evaluate("document.activeElement?.closest('#logList>li')?.dataset.t")
        verdict(f'{n + 1}번째 기록을 고쳐 저장해도 보던 자리에 있고 초점도 그 기록에 있다', abs(after[0] - before[0]) <= 2 and saved == '고친 메모' and focus == str(t), [before, after, saved, focus])
    # 어종 자료가 늦게 와서 목록을 다시 그리는 경우
    page.close()
    page = br.new_page(viewport={'width': 360, 'height': 740})
    page.on('pageerror', lambda e: errors.append(str(e)[:160]))
    open_page(page, today_point=True)
    held = []
    page.route('**/species.json', lambda r: held.append(r))
    page.evaluate("o=>localStorage.setItem('fishmap.log.v1',JSON.stringify(o))", LOG[:12])
    page.evaluate("document.querySelector('[data-main-tab=record]').click()")
    page.wait_for_timeout(200); page.evaluate("()=>{document.querySelectorAll('#logList .mHead button[aria-expanded=false]').forEach(b=>b.click())}")   # 많은 기록은 달로 접혀 있다
    page.wait_for_timeout(500)
    t = LOG[1]['t']
    page.evaluate("t=>document.querySelector(`#logList>li[data-t=\"${t}\"] [data-more]`).click()", t)
    page.wait_for_timeout(300)
    was = page.evaluate(ROW, t)
    late = len(held)
    for r in held:
        r.continue_()
    page.wait_for_timeout(900)
    now = page.evaluate(ROW, t)
    page.evaluate("()=>{document.querySelector('[data-main-tab=today]').click();document.querySelector('[data-main-tab=record]').click()}")
    page.wait_for_timeout(400)
    verdict('다른 탭에 다녀오면 펼친 기록이 접힌다(2026-12-28 사용자 요청)', not page.evaluate(ROW, t)[1])
    verdict('어종 자료가 늦게 와도 펼친 기록이 닫히거나 튀지 않는다', late and was[1] and now[1] and abs(now[0] - was[0]) <= 2, [late, was, now])
    # 직접 적은 긴 어종 이름과 긴 자리 이름: 좁은 폰·큰 글씨에서도 카드 밖으로 넘치지 않는다
    page.set_viewport_size({'width': 320, 'height': 740})
    page.evaluate("o=>localStorage.setItem('fishmap.log.v1',JSON.stringify(o))",
                  [dict(r, fish=['아주긴이름으로직접적은어종입니다', '감성돔', '긴꼬리벵에돔'][i % 3], name=['삼천포', '삼천포신항동방파제끝등대앞자리입니다'][i % 2]) for i, r in enumerate(LOG[:6])])
    page.evaluate("()=>{document.documentElement.style.setProperty('--fs','1.3');document.querySelector('[data-main-tab=today]').click();document.querySelector('[data-main-tab=record]').click()}")
    page.wait_for_timeout(600)
    over = page.evaluate("()=>[document.querySelectorAll('#logList .rcTx>b').length,[...document.querySelectorAll('#logList .l1>*')].filter(e=>e.getBoundingClientRect().right>e.closest('li').getBoundingClientRect().right-4||e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),document.querySelector('#recordPage').scrollWidth-innerWidth]")
    verdict('긴 어종·자리 이름이 320px·큰 글씨에서 카드 밖으로 넘치지 않는다', over[0] == 6 and not over[1] and over[2] <= 0, over)
    verdict('스크립트 오류 없음', not errors, errors)
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
