"""낚시 화면 유속: 계산이 어려운 자리에서 분마다 '계산 어려움'과 숫자가 오가지 않게 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
SHOW = "v=>{__QA.fishFlowTest(v); return document.querySelector('#fishFlow').innerText;}"
STUCK = {'vE': 0, 'vN': 0, 'est': True, 'stuck': True}
WAIT = {'vE': .2, 'vN': .1, 'wait': True}

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors); start_fishing(page); page.wait_for_timeout(400)
    r = [page.evaluate(SHOW, v) for v in (WAIT, STUCK, WAIT, {'pend': True}, {'vE': .3, 'vN': 0, 'est': True}, WAIT)]
    check('A1 처음 계산하는 동안에는 예보 값을 보인다', 'm/s' in r[0], r)
    check('A2 계산이 어려운 자리는 다시 계산하는 동안에도 그대로 보인다', r[1:4] == ['계산 어려움'] * 3, r)
    check('A3 값이 나오면 숫자로 돌아오고 그 뒤에는 다시 예보 값도 보인다', 'm/s' in r[4] and 'm/s' in r[5], r)
    page.evaluate(SHOW, STUCK); now = page.evaluate('Date.now()'); page.clock.set_fixed_time(datetime.fromtimestamp(now / 1000 + 60)); t = page.evaluate(SHOW, WAIT)
    check('A4 새 결과가 오래 없으면 이전 표시를 붙들지 않는다', 'm/s' in t, t)
    t = page.evaluate(SHOW, None); b = page.evaluate("()=>{const s=JSON.parse(localStorage.getItem('qa:fishingSession')); const v=__QA.baseAt(s.lat,s.lng,__QA.tH()); return !!v;}")
    check('A5 정밀 계산이 없어도 받아 둔 예보가 있으면 보인다', b and 'm/s' in t, [b, t])
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
