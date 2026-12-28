"""하루 흐름: 워킹 히트 자리는 한 번만 묻기, 나올 시각을 히트 옆에도, 알림이 울릴 시각 (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
LOG = "()=>__QA.loadLog().map(r=>[r.lat,r.t])"
MS = START.timestamp() * 1000
LEAD = "()=>{const s=document.querySelector('#alertLead'); s.value='30'; s.dispatchEvent(new Event('change'));}"
LEAVE = "()=>{const e=document.querySelector('#fishLeave'); return [e.hidden,e.textContent,document.querySelector('#fishSafety').textContent];}"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors); page.evaluate(LEAD); page.locator('#todayWay [data-way=w]').click()
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', [SPOT[0] + .003, SPOT[1]]); page.wait_for_timeout(300)
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    check('A1 처음에는 어디에 적을지 묻는다', visible(page, '#biteAsk'))
    page.clock.set_fixed_time(START + timedelta(seconds=40)); page.locator('#biteMe').click(); page.wait_for_timeout(300)
    r = page.evaluate(LOG); check('A2 고르는 데 걸린 시간만큼 히트 시각이 밀리지 않는다', len(r) == 1 and abs(r[0][1] - MS) < 1500, [r, MS])
    page.clock.set_fixed_time(START + timedelta(seconds=50)); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    r = page.evaluate(LOG); check('A3 다음부터는 묻지 않고 같은 곳에 적는다', len(r) == 2 and not visible(page, '#biteAsk') and r[0][0] == r[1][0] and '지금 위치로' in page.evaluate(TOAST), [r, page.evaluate(TOAST)])
    page.close()

    page = open_page(browser, [], errors); page.locator('#todayWay [data-way=w]').click(); start_fishing(page)
    page.evaluate('([a,b])=>gps.move(a,b)', [SPOT[0], SPOT[1] + .003]); page.wait_for_timeout(300); page.locator('#fishBite').click(); page.wait_for_timeout(200)
    page.locator('#biteP').click(); page.wait_for_timeout(300); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    r = page.evaluate("()=>__QA.loadLog().map(r=>r.lng)"); check('A4 위도가 같아도 고른 자리에 적고, 그 자리에서는 다시 묻지 않는다', r == [SPOT[1], SPOT[1]], r)
    page.evaluate('([a,b])=>gps.move(a,b)', [SPOT[0], SPOT[1] + .009]); page.wait_for_timeout(300); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    check('A5 시작한 자리를 고른 뒤 또 옮기면 다시 묻는다', visible(page, '#biteAsk'))
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors); page.evaluate(LEAD); start_fishing(page); page.locator('#fishBite').click(); page.wait_for_timeout(500)
    a = page.evaluate(LEAVE); page.evaluate("()=>{const p=document.querySelector('#fishPage'); p.scrollTop=330;}"); page.wait_for_timeout(500); b = page.evaluate(LEAVE)
    page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'leave.png'))
    page.evaluate("()=>{document.querySelector('#fishPage').scrollTop=0;}"); page.wait_for_timeout(400); c = page.evaluate(LEAVE)
    check('B1 위의 나올 시각이 보이면 겹쳐 적지 않는다', a[0] and c[0], [a, c])
    check('B2 내려서 안 보일 때만 히트 위에 같은 말을 보인다', not b[0] and b[1] == b[2] and '나오세요' in b[1], b)
    page.close()

    page = open_page(browser, [], errors); page.evaluate(LEAD); page.wait_for_timeout(300)
    page.locator('#todayAlert').click(); page.wait_for_timeout(600)
    r = page.evaluate("()=>[document.querySelector('#todayRockInfo').textContent,document.querySelector('#todayAlert').textContent]")
    check('C1 알림을 켜면 울릴 시각을 적는다', bool(__import__('re').search(r'\d\d:\d\d.*에 알려 드려요', r[0])) and r[1] == '알림 끄기', r)
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
