"""흐름선+항내 추정 한 버튼, 막힌 안쪽 물의 0 표시 (2026-12-26 사용자 요청)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

# 기본 예보가 흐르는 한 점을 찾아, 계산값을 넣어 stuckMark의 판정을 본다
MARK = """([est,extra])=>{const th=__QA.tH(); for(let a=34.70;a<34.95;a+=0.01)for(let o=127.95;o<128.2;o+=0.01){const b=__QA.baseAt(a,o,th);
  if(b&&Math.hypot(b.vE,b.vN)>=0.3){const v=__QA.stuckMark(Object.assign({vE:est,vN:0,est:true},extra),a,o,th); return [!!v.stuck,v.ref||0,v.vE];}} return null;}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    state = lambda: page.evaluate("[document.querySelector('#flowBtn').getAttribute('aria-pressed'),!!document.querySelector('#simBtn'),__QA.SIMMODE.on]")
    check('K1 처음부터 흐름선과 항내 추정이 켜져 있고 따로 고르는 버튼이 없다', state() == ['true', False, True], state())
    page.evaluate("document.querySelector('#flowBtn').click()")
    check('K2 흐름선을 끄면 항내 추정도 꺼진다', state() == ['false', False, False], state())
    page.evaluate("document.querySelector('#flowBtn').click()")
    check('K3 다시 켜면 둘 다 켜진다', state() == ['true', False, True], state())
    r = page.evaluate(MARK, [0, {}])
    check('K4 예보는 흐르는데 계산이 0이면 계산 어려움으로 표시하고 값은 만들지 않는다', r and r[0] and r[1] >= 0.3 and r[2] == 0, r)
    r = page.evaluate(MARK, [0.1, {}])
    check('K5 계산값이 있으면 그대로', r and not r[0], r)
    r = page.evaluate(MARK, [0, {'pend': True}])
    check('K6 계산 중인 값은 건드리지 않는다', r and not r[0], r)
    check('K7 화면 오류 없음', not errors, errors)
    browser.close()
