from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
S = """()=>{const b=[...document.querySelectorAll('.wday')], on=b.filter(x=>x.getAttribute('aria-pressed')==='true').map(x=>[...x.children].map(c=>c.textContent).join('/')); return {on:on.join(), row:b.map(x=>[...x.children].map(c=>c.textContent).join('/')).join(' '), label:document.querySelector('#timeLabel').innerText, k:__QA.VDAY.k, t:__QA.tMin(), follow:__QA.NOWF.on};}"""
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []; ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra, flush=True)
    page = open_page(browser, [[34.925, 128.07, 1, -1.2]], errors); page.wait_for_timeout(1500)
    page.evaluate("()=>document.querySelector('[data-main-tab=map]').click()"); page.wait_for_timeout(1200); page.evaluate("()=>document.querySelector('#fcClose').click()"); page.wait_for_timeout(400)
    day = page.evaluate("()=>new Date(Date.now()).setHours(0,0,0,0)")
    def at(h): page.clock.set_fixed_time((day + h * 3600e3) / 1000)
    r = page.evaluate(S); check('처음은 오늘', r['on'].startswith('오늘'), r)
    # 누른 뒤에도 그 단추에 초점이 남나(화면 읽기·키보드)
    page.locator('.wday').nth(3).focus(); page.keyboard.press('Enter'); page.wait_for_timeout(300)
    f = page.evaluate("()=>document.activeElement.className+'|'+(document.activeElement.dataset.i||'')"); check('날짜를 고른 뒤 초점이 그 칸에 남음', 'wday' in f and f.endswith('|3'), f)
    r = page.evaluate(S); check('사흘 뒤 같은 시각', r['k'] == 3 and r['on'].startswith('3/') and '10:30' in r['label'], r)
    page.evaluate("()=>document.querySelector('.wday[data-i=\"1\"]').click()"); r = page.evaluate(S); check('내일 같은 시각', r['on'].startswith('내일') and '1/1' in r['label'] and '10:30' in r['label'], r)
    # 재생으로 다음 날
    page.evaluate("()=>{__QA.vdaySet(0,1438);}"); page.evaluate("()=>document.querySelector('#play').click()")
    try: page.wait_for_function("()=>__QA.tMin()>1450", timeout=9000)
    except Exception: pass
    page.evaluate("()=>document.querySelector('#play').click()"); page.wait_for_timeout(200); r = page.evaluate(S); check('재생이 자정을 넘으면 내일 칸', r['on'].startswith('내일'), r)
    # 7일 밖
    page.evaluate("()=>__QA.vdaySet(10)"); r = page.evaluate(S); check('열흘 뒤는 고른 칸 없음', r['on'] == '', r)
    # 밤 11시 57분에 날 고르기
    page.evaluate("()=>document.querySelector('#nowBtn').click()"); at(23 + 57 / 60); page.evaluate("()=>{document.querySelector('#nowBtn').click();}"); r0 = page.evaluate(S)
    page.evaluate("()=>document.querySelector('.wday[data-i=\"3\"]').click()"); r = page.evaluate(S); check('밤 11시 57분에 사흘 뒤를 고르면 밤 시각 그대로', '23:5' in r['label'], [r0['label'], r])
    # 앱을 열어 둔 채 자정: 막대를 만져 둔 상태(따라가기 끔)
    page.evaluate("()=>{__QA.vdaySet(0,1400); window.__mark=1;}"); at(24.1); page.wait_for_timeout(16500); r = page.evaluate(S); print('자정 6분 뒤(15초 확인 뒤)', page.evaluate("()=>window.__mark"), r)
    check('막대 아래 오늘·내일 글도 날짜로', page.evaluate("()=>document.querySelector('#slDayA').textContent") == '12/31'); check('자정 뒤 첫 칸이 새 오늘(1일 금)', r['row'].startswith('오늘/금') and (r['on'] == '' or '1/1' in r['label']), r)
    page.evaluate("()=>document.querySelector('.wday[data-i=\"2\"]').click()"); page.wait_for_timeout(300); r = page.evaluate(S); check('자정 뒤 셋째 칸은 1/3', '1/3' in r['label'] and r['on'].startswith('3/'), r)
    page.evaluate("()=>document.querySelector('.wday[data-i=\"0\"]').click()"); page.wait_for_timeout(2500); r = page.evaluate(S); check('자정 뒤 오늘 칸은 1/1 지금', '1/1' in r['label'] and r['on'].startswith('오늘'), r)
    # 자정 직후, 화면이 다시 그려지기 전에 '3/일' 칸을 누름
    page.evaluate("()=>document.querySelector('#nowBtn').click()"); at(47.95); page.evaluate("()=>{document.querySelector('#nowBtn').click();}"); page.wait_for_timeout(300); r0 = page.evaluate(S); at(48.01)
    page.evaluate("()=>[...document.querySelectorAll('.wday')].find(b=>b.innerText.startsWith('3')).click()"); r = page.evaluate(S); check('자정 직후 3일 칸을 누르면 3일', '1/3' in r['label'], [r0['row'], r])
    print('오류', errors[:3]); print(f'결과 {ok}/{ok + fail}'); browser.close()
