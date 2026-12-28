"""배터리와 화면 읽기: 작은 지도 물살 쉬기, 켜짐·꺼짐 읽기, 경고·기록의 초점 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
RAF = "()=>[!!__QA.FM.raf,!!__QA.FM.grid]"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    p = page.evaluate("()=>['#fontSeg','#themeSeg','#mulSeg'].map(q=>[...document.querySelectorAll(q+' button')].map(b=>b.getAttribute('aria-pressed')+(b.classList.contains('on')?'+':'-')))")
    check('A1 설정의 고르는 단추는 켜짐·꺼짐이 읽히고 화면 강조와 같다', all(sum(x == 'true+' for x in g) == 1 and all(x in ('true+', 'false-') for x in g) for g in p), p)
    start_fishing(page); page.evaluate("()=>{const F=__QA.FM; F.cx||0; F.maskState='ok'; F.grid=[...Array(5)].map(()=>[...Array(5)].map(()=>[.3,.1])); F.fallback=[.3,.1];}")
    page.mouse.click(5, 300); page.wait_for_timeout(300)
    page.evaluate("()=>document.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
    a = page.evaluate(RAF)
    page.clock.set_fixed_time(START + timedelta(seconds=70)); page.wait_for_timeout(500); b = page.evaluate(RAF)
    check('B1 1분 동안 손대지 않으면 물살이 쉰다', b == [False, True], [a, b])
    page.evaluate("()=>document.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))"); page.wait_for_timeout(200)
    c = page.evaluate(RAF); check('B2 건드리면 다시 움직인다', c == [True, True], c)
    page.evaluate("()=>{cancelAnimationFrame(__QA.FM.raf); __QA.FM.raf=0; document.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));}")
    c = page.evaluate(RAF); check('B3 잠깐 내렸다 돌아와 멈춰 있어도 건드리면 움직인다', c == [True, True], c)
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    page.evaluate("()=>document.querySelector('#fishRecentList .frDel').focus()"); page.clock.set_fixed_time(START + timedelta(minutes=5)); page.wait_for_timeout(5600)
    r = page.evaluate("()=>[document.querySelector('#fishRecentList small').textContent,document.activeElement.dataset.frdel||'']")
    check('C1 몇 분 전이 바뀌어도 초점이 남는다', '분 전' in r[0] and r[1] != '', r)
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
