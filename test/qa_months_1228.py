"""기록이 많을 때 달 제목으로 접고 펴기 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
FILL = """([n,step])=>{const now=Date.now(), F=['쭈꾸미','참문어','갑오징어','']; __QA.saveLog(Array.from({length:n},(_,i)=>({t:now-i*step*3600e3,lat:34.92,lng:128.07,name:'자리'+i,fish:F[i%4],way:i%2?'w':'b'}))); document.querySelector('[data-main-tab=record]').click();}"""
SEE = "()=>[...document.querySelectorAll('#logList>li[data-t]')].filter(x=>x.offsetParent).length"
HEADS = "()=>[...document.querySelectorAll('#logList .mHead button')].map(b=>[b.innerText.trim(),b.getAttribute('aria-expanded')])"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.evaluate(FILL, [19, 72]); page.wait_for_timeout(500)
    check('A1 19건이면 달 제목 없이 그대로', page.evaluate(HEADS) == [] and page.evaluate(SEE) == 19)
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate(FILL, [60, 48]); page.wait_for_timeout(500)
    h = page.evaluate(HEADS); see = page.evaluate(SEE)
    count = lambda t: int(t.split('·')[1].strip().rstrip('건'))
    check('A2 많으면 달 제목이 있고 최근 달만 펼친다', len(h) >= 3 and [x[1] for x in h] == ['true'] + ['false'] * (len(h) - 1) and see == count(h[0][0]) and sum(count(x[0]) for x in h) == 60, [h, see])
    page.locator('#logList .mHead button').nth(1).click(); page.wait_for_timeout(200)
    check('A3 제목을 누르면 그 달이 펼쳐진다', page.evaluate(SEE) == count(h[0][0]) + count(h[1][0]))
    page.locator('#logList .mHead button').nth(0).click(); page.wait_for_timeout(200)
    check('A4 최근 달도 접을 수 있다', page.evaluate(SEE) == count(h[1][0]))
    li = page.locator('#logList>li[data-t]:not(.mOff)').first; t = li.get_attribute('data-t')
    li.locator('[data-more]').click(); li.locator('[data-edit]').click(); page.wait_for_timeout(200)
    li.locator('.edt input[type=text]').first.fill('고치던 글')
    page.locator('#logList .mHead button').nth(1).click(); page.wait_for_timeout(200)
    page.locator('#logList .mHead button').nth(1).click(); page.wait_for_timeout(200)
    v = page.evaluate("(t)=>document.querySelector(`#logList>li[data-t='${t}'] .edt input[type=text]`)?.value", t)
    check('B1 달을 접었다 펴도 고치던 글이 남는다', v == '고치던 글', v)
    page.evaluate("()=>{for(const l of document.querySelectorAll('#logList>li.editing'))l.querySelector('[data-ecancel]').click();}")
    page.locator('#recordPage').get_by_role('button', name='선상', exact=True).first.click(); page.wait_for_timeout(400)
    h2 = page.evaluate(HEADS); n = page.evaluate("()=>document.querySelectorAll('#logList>li[data-t]').length")
    check('B2 걸러 보면 달별 건수가 보이는 기록 수와 맞는다', n == 30 and sum(count(x[0]) for x in h2) == 30, [n, h2])
    last = page.evaluate("()=>{const a=__QA.loadLog(), r=a[a.length-1]; __QA.logReveal(r.t); const li=document.querySelector('#logList li.open'), b=li?.getBoundingClientRect(); return [li&&+li.dataset.t===r.t, !!b&&b.height>0&&b.top<innerHeight&&b.bottom>0];}")
    check('B3 접힌 달의 기록으로 바로 가면 그 달이 열린다', last == [True, True], last)
    import os
    if os.environ.get('SHOT'): page.evaluate("()=>{document.querySelector('#logList li.open [data-more]').click();document.querySelector('#logList .mHead').scrollIntoView();}"); page.screenshot(path=os.environ.get('SHOT') or 'NUL')
    page.set_viewport_size({'width': 320, 'height': 640}); page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()"); page.wait_for_timeout(300)
    r = page.evaluate("()=>[...document.querySelectorAll('#logList .mHead button')].every(b=>b.offsetHeight>=48&&b.offsetHeight<70&&b.scrollWidth<=b.clientWidth)")
    check('C1 320px 큰 글씨에서도 한 줄이고 48px 이상', r is True, r)
    page.close()
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
