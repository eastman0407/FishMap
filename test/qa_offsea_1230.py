# 해안에서 15km 넘는 바다(선상)는 쓸 수 있고, 뭍은 그대로 거른다
from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(1500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra)
    far = page.evaluate("""()=>{const o=[];for(let la=33.6;la<37.6;la+=0.1)for(let lo=124.6;lo<130.4;lo+=0.1){const n=__QA.placeName(la,lo); if(n&&n.endsWith('먼바다'))o.push([+la.toFixed(2),+lo.toFixed(2),n]);} return o}""")
    check('먼바다 자리가 있음', len(far) > 20, f'{len(far)} {far[:3]}')
    for n, la, lo, want in (('내륙', 36.30, 127.90, False), ('연안', 34.90, 128.10, True), ('일본 쪽 먼 곳', 33.0, 130.5, False), ('대마도', 34.20316, 129.28960, False)):
        name = page.evaluate(f"()=>__QA.placeName({la},{lo})")
        check(n, bool(name) == want, name)
    la, lo, nm = far[len(far)//2]
    page.evaluate(f"()=>__QA.select({la},{lo},__QA.placeName({la},{lo}))"); page.wait_for_timeout(800)
    page.evaluate("()=>document.querySelector('#fcSetToday').click()"); page.wait_for_timeout(2000)
    t = page.evaluate("()=>document.body.dataset.main+'|'+document.querySelector('#todayPlace').textContent")
    check('먼바다를 오늘 자리로', t.startswith('today') and '먼바다' in t, t)
    check('오류 없음', not errors, str(errors[:3]))
    print(f'{ok}/{ok+fail}')
    browser.close()
    if fail: raise SystemExit(1)
