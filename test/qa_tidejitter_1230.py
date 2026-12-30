# 간조 바로 뒤의 몇 cm 출렁임(가짜 만조)은 버린다. 진짜 만조·간조는 남긴다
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
    run = """L=>__QA.tideNoJitter(L.map(([m,hi,h])=>({ms:m*60000,hi,h})),10).map(e=>e.ms/60000)"""
    r = page.evaluate(run, [[80,True,225],[430,False,55],[815,True,244],[1190,False,64],[1205,True,65],[1560,True,230]])
    check('실제 삼천포 사례: 20:05 가짜 만조를 버림', r == [80,430,815,1190,1560], r)
    r = page.evaluate(run, [[0,False,55],[360,True,240],[700,True,61],[715,False,60],[1080,True,230]])
    check('가짜가 앞에 오면 뒤의 진짜 간조를 남김', r == [0,360,715,1080], r)
    r = page.evaluate(run, [[0,True,200],[90,False,170],[180,True,205]])
    check('높이 차가 크면 가까워도 남김', r == [0,90,180], r)
    r = page.evaluate(run, [[800,True,240],[1170,False,105],[1180,True,108],[1220,False,100],[1560,True,230]])
    check('같은 종류가 겹치면 더 낮은 간조를 남김', r == [800,1220,1560], r)
    check('오류 없음', not errors, str(errors[:3]))
    print(f'{ok}/{ok+fail}')
    browser.close()
    if fail: raise SystemExit(1)
