"""잘 잡힌 때·통계: 몇 건 기준인지, 짐작한 물 흐름의 같은 기준, 이번 주 예보로 잇기 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 320, 'height': 760})
    page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()")
    # 14건: 유속은 5건에만, 감성돔 4건 중 3건의 날물은 짐작한 값
    page.evaluate("""()=>{const a=[]; for(let i=0;i<14;i++){const r={t:Date.now()-(i+1)*864e5,lat:34.92,lng:128.07,name:'자리',fish:i<4?'감성돔':'볼락',mul:'아홉물',phase:i<4?'중날물':'중들물'}; if(i<3)r.ep=1; if(i>=9)r.sp=1; a.push(r);} localStorage.setItem('fishmap.log.v1',JSON.stringify(a)); __QA.renderLog();}""")
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(300)
    row = "()=>[...document.querySelectorAll('#catchStats .fsRow')].map(e=>e.querySelector('b').textContent+'|'+e.querySelector('small').textContent)"
    a = page.evaluate(row)
    check('A1 어종별 물때는 많음 대신 건수로 말한다', '볼락|아홉물 10건 · 들물 10건' in a and not any('많음' in x for x in a), a)
    check('A2 짐작한 날물은 끈 동안 통계에서도 세지 않는다', '감성돔|아홉물 4건' in a, a)
    t = page.locator('#logPat').inner_text() if False else page.evaluate("()=>document.querySelector('#logPat').textContent")
    check('A3 유속은 몇 건 기준인지 밝히고 물 흐름을 뺐다고 말한다', '유속 5건 기준' in t and '들물·날물을 짐작한 3건은 뺐어요' in t, t[:200])
    page.evaluate("()=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1')); a[0].sp=0.05; localStorage.setItem('fishmap.log.v1',JSON.stringify(a)); __QA.renderLog();}")
    t = page.evaluate("()=>document.querySelector('#logPat').textContent")
    check('A3b 유속으로 잰 물 멈춤은 짐작한 물때를 꺼도 센다', '물 멈춤1번' in t.replace(' ', '').replace('물멈춤', '물 멈춤') and '짐작한 2건은 뺐어요' in t, t[:260])
    page.evaluate("()=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1')); delete a[0].sp; localStorage.setItem('fishmap.log.v1',JSON.stringify(a));}")
    page.evaluate("()=>{AndroidBridge.setPref('patEst','1'); __QA.renderLog();}")
    a = page.evaluate(row); t = page.evaluate("()=>document.querySelector('#logPat').textContent")
    check('A4 켜면 두 탭이 함께 센다', '감성돔|아홉물 4건 · 날물 4건' in a and '들물·날물을 짐작한 3건도 셌어요' in t, [a, t[:200]])
    page.locator('#insTabPat').click(); page.wait_for_timeout(700)
    b = page.locator('.patWeek'); ok = b.evaluate("e=>e.scrollWidth<=e.clientWidth+1&&e.getBoundingClientRect().height>=44")
    b.click(); page.wait_for_timeout(1200)
    check('B1 이번 주 예보 보기를 누르면 주간 창이 열린다', ok and visible(page, '#weekPanel'))
    page.locator('#weekPanel h3 .x').click(); page.wait_for_timeout(300)
    check('B2 닫으면 보던 잘 잡힌 때로 돌아온다', page.evaluate("document.body.dataset.main") == 'record' and visible(page, '.patWeek'))
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
