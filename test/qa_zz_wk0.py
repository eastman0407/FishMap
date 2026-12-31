from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
M = """()=>{const q=s=>{const e=document.querySelector(s); if(!e)return null; const c=getComputedStyle(e), r=e.getBoundingClientRect(); return c.display==='none'||c.visibility==='hidden'||!r.width?null:[r.left,r.top,r.right,r.bottom].map(Math.round);}, on=document.querySelector('.wday[aria-pressed=true]');
 return {map:q('.mapbox'),strip:q('#mapTime'),row:q('#weekRow'),trow:q('#timeControls'),slw:q('.slw'),vday:q('#vdayTag'),now:q('#nowBtn'),legend:q('.legend'),bite:q('#biteFab'),side:q('.side'),label:document.querySelector('#timeLabel').innerText,on:on&&on.innerText.replace('\\n','/'),wd:[...document.querySelectorAll('.wday')].map(e=>{const r=document.createRange(); r.selectNodeContents(e); const a=r.getBoundingClientRect(), b=e.getBoundingClientRect(); return [Math.round(b.width),Math.round(b.height),Math.round(Math.min(a.left-b.left,b.right-a.right))];}),clip:[...document.querySelectorAll('.wday b,.wday small,#legendToggle span')].filter(e=>e.getClientRects().length&&e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>e.innerText)};}"""
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [[34.925, 128.07, 1, -1.2]], errors); page.wait_for_timeout(1500)
    page.evaluate("()=>document.querySelector('[data-main-tab=map]').click()"); page.wait_for_timeout(1500); page.evaluate("()=>document.querySelector('#fcClose').click()"); page.wait_for_timeout(500)
    for w, h, fs, th in ((360, 640, 'l', 'dark'), (360, 640, 'm', 'light'), (360, 740, 'l', 'night'), (320, 568, 'l', 'dark'), (320, 693, 'l', 'light'), (740, 360, 'l', 'light')):
        page.set_viewport_size({'width': w, 'height': h})
        page.evaluate("([fs,th])=>{__QA.setPref('fontScale',fs); document.documentElement.style.setProperty('--fs',fs==='l'?1.3:1); document.documentElement.dataset.fs=fs; __QA.setPref('theme',th); document.documentElement.dataset.theme=th; __QA.vdaySet(0); __QA.updateUI();}", [fs, th]); page.wait_for_timeout(700)
        print(w, h, fs, th, '오늘', page.evaluate(M)); page.screenshot(path=str(QA_DIR / f'wk_{w}x{h}_{fs}_{th}_0.png'))
        page.evaluate("()=>{__QA.vdaySet(3,3*1440+600); if(document.querySelector('#legendDetail').hidden)document.querySelector('#legendToggle').click();}"); page.wait_for_timeout(700)
        print('   사흘 뒤·범례 펼침', page.evaluate(M)); page.screenshot(path=str(QA_DIR / f'wk_{w}x{h}_{fs}_{th}_3.png'))
        page.evaluate("()=>{document.querySelector('#legendToggle').click();}")
        s = page.evaluate("()=>{const e=document.querySelector('.wday[aria-pressed=true]'), n=document.querySelector('.wday[aria-pressed=false]'), c=x=>{const s=getComputedStyle(x); return [s.color,s.backgroundColor,s.borderColor]}; return [e&&c(e),n&&c(n),getComputedStyle(document.querySelector('#mapTime')).filter];}"); print('   색', s, flush=True)
    print('오류', errors[:3]); browser.close()
