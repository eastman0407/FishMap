"""지도 7일 띠: 날짜 글 → 띠 → 재생줄, 토·일 색, 좁은 폭·큰 글씨에서도 칸이 눌린다 (2026-12-31)."""
from pathlib import Path
exec((Path(__file__).parent / 'qa_zz_pick.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
M = """()=>{const r=s=>document.querySelector(s).getBoundingClientRect(), b=[...document.querySelectorAll('#weekRow .wday')];
 return {order:r('#timeGo').bottom<=r('#weekRow').top+1 && r('#weekRow').bottom<=r('#mapTime .slw').top+1, strip:Math.round(r('#weekRow').height), panel:Math.round(r('#mapTime').height),
 n:b.length, w:Math.min(...b.map(e=>e.getBoundingClientRect().width)), h:Math.min(...b.map(e=>e.getBoundingClientRect().height)), cut:b.filter(e=>[...e.children].some(c=>{const a=c.getBoundingClientRect(),o=e.getBoundingClientRect(); return a.left<o.left-1||a.right>o.right+1||a.top<o.top-1||a.bottom>o.bottom+1})).length,
 over:document.documentElement.scrollWidth>innerWidth, txt:b.map(e=>e.innerText.replace(/\\s+/g,' ')), we:b.filter(e=>e.matches('.sat,.sun')).map(e=>e.innerText.replace(/\\s+/g,' '))}}"""
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    p = real(browser, errors); p.evaluate("()=>__QA.setPref('onbSeen','1')"); tomap(p)
    for w, h, fs, th in ((390, 800, 'm', 'dark'), (320, 640, 'l', 'light'), (360, 740, 'm', 'light'), (411, 890, 'm', 'night')):
        p.set_viewport_size({'width': w, 'height': h})
        p.evaluate(f"()=>{{__QA.setPref('theme','{th}'); document.documentElement.dataset.theme='{th}'; document.documentElement.dataset.fs='{fs}'; document.documentElement.style.setProperty('--fs','{1.25 if fs=='l' else 1}')}}")
        p.wait_for_timeout(500); p.evaluate("()=>{if(getComputedStyle(document.querySelector('#mapTime')).visibility==='hidden')window.__onBack()}"); p.wait_for_timeout(900); r = p.evaluate(M); print(w, fs, th, r)
        check(f'{w} {fs} 날짜 글 → 띠 → 재생줄', r['order'], r); check(f'{w} {fs} 칸 7개·높이 44 이상·글 안 잘림', r['n'] == 7 and r['h'] >= 44 and r['cut'] == 0 and r['w'] >= (44 if w >= 360 else 38), r)
        check(f'{w} {fs} 가로로 안 넘침·토일 두 칸', not r['over'] and len(r['we']) == 2, r)
    p.evaluate("()=>document.querySelector('#weekRow .wday:nth-child(4)').click()"); p.wait_for_timeout(500)
    check('고른 날만 눌림', p.evaluate("()=>[...document.querySelectorAll('#weekRow .wday')].map(e=>e.getAttribute('aria-pressed')).join()") == 'false,false,false,true,false,false,false')
    errors = [e for e in errors if e != 'Failed to fetch']
    check('오류 없음', not errors, errors); browser.close()
