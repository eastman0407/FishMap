"""재생 막대는 고른 날짜 하루(2026-12-31 요청): 오늘·내일이 각각 하루이고 ▶은 그날 끝에서 멈춘다."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
res = []
def ok(n, c, x=''):
    res.append(bool(c)); print('✅' if c else '❌', n, '' if c else x)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = browser.new_context(viewport=dict(width=390, height=800), device_scale_factor=2, has_touch=True).new_page(); page.on('pageerror', lambda e: errors.append(str(e)))
    open_page(page); page.wait_for_timeout(900)
    page.evaluate("document.querySelector('[data-main-tab=map]')?.click(); __QA.pointView('none')"); page.wait_for_timeout(1200)
    st = lambda: page.evaluate("""()=>{const s=document.querySelector('#slider'); return {min:+s.min,max:+s.max,v:+s.value,a:document.querySelector('#slDayA').textContent,b:document.querySelector('#slDayB').textContent,
      on:[...document.querySelectorAll('#weekRow .wday')].findIndex(x=>x.getAttribute('aria-pressed')==='true'), now:getComputedStyle(document.querySelector('#slNow')).display, btn:document.querySelector('#nowBtn').hidden}}""")
    a = st(); ok('D1 오늘은 오늘 하루만', a['min']==0 and a['max']==1430 and a['on']==0 and a['a']=='0시', a)
    page.locator('#weekRow .wday').nth(1).click(); page.wait_for_timeout(600); b = st()
    ok('D2 내일을 누르면 내일 하루, 지금 점선 없음', b['min']==1440 and b['max']==2870 and b['on']==1 and b['now']=='none' and not b['btn'] and b['v']%1440==a['v']%1440, [a,b])
    page.evaluate("()=>{const s=document.querySelector('#slider'); s.value=2850; s.dispatchEvent(new Event('input',{bubbles:true})); document.querySelector('#play').click();}"); page.wait_for_timeout(3500); c = st()
    ok('D3 재생은 그날 끝에서 멈춤', c['v']==2870 and c['on']==1 and page.evaluate("document.querySelector('#play').getAttribute('aria-pressed')")=='false', c)
    page.locator('#nowBtn').click(); page.wait_for_timeout(600); d = st()
    ok('D4 지금으로는 오늘 지금', d['min']==0 and d['on']==0 and d['btn'], d)
    ok('D5 오류 없음', not errors, errors[:3])
    page.screenshot(path='oneday.png')
    browser.close()
print(f'결과: {sum(res)}/{len(res)}')
