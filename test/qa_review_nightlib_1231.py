from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
import json, sys
def when(*a): return datetime(*a, tzinfo=KST)
BRIDGE = BRIDGE.replace("[['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]]", "(JSON.parse(localStorage.getItem('qa:times')||'null')||[['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]])")
def opent(browser, rocks, errors, at, times=None):
    global START, BRIDGE
    START = at; keep = BRIDGE
    if times: BRIDGE = BRIDGE + f"\nif(!localStorage.getItem('qa:times'))localStorage.setItem('qa:times',{json.dumps(json.dumps(times))});"
    p = open_page(browser, rocks, errors); BRIDGE = keep; return p
TODAY = "()=>['todayBestLabel','todayHours','todayWhy','todayRockTitle','todayRockInfo','todayRockLeave','todayWinLeave','todayAlert','todayOptions'].map(i=>{const e=document.getElementById(i); return i+': '+(e.hidden?'(숨김) ':'')+e.innerText;})"
FISH = "()=>['fishTimingTitle','fishTime','fishTimeInfo','fishSafety','fishSummary','fishAlertStatus','fishSlack','fishRecent'].map(i=>{const e=document.getElementById(i); return i+': '+(e.hidden?'(숨김) ':'')+e.innerText.replace(/\\n/g,' / ');}).concat([...document.querySelectorAll('#fishTideSvg text.ex')].map(e=>e.textContent))"
def show(t, v): print('--', t); print(v if isinstance(v, str) else '\n'.join(map(str, v)) if isinstance(v, list) else json.dumps(v, ensure_ascii=False), flush=True)
def kst(d): return {k: (datetime.fromtimestamp(v['at']/1000, KST).strftime('%m/%d %H:%M:%S'), v['title'], v['text'][:60]) for k, v in d.items()}
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    part = 'all'
    # T1: 자정 직후 만조 — 전날 밤 23:10
    T = [['00:10',300,1],['06:20',30,2],['12:30',290,3],['18:50',40,4]]
    page = opent(browser, [[*SPOT, 1, -1.2]], errors, when(2026,12,31,23,10), T); page.wait_for_timeout(1200)
    show('T1 12/31 23:10, 만조 1/1 00:10 (승부 22:40~01:40)', page.evaluate(TODAY))
    page.clock.set_fixed_time(when(2027,1,1,0,5)); page.wait_for_timeout(500); page.reload(); page.wait_for_timeout(2500)
    show('T1b 1/1 00:05', page.evaluate(TODAY)); page.close()
    # T2: 오늘 알림이 울린 뒤 같은 자리 낚시를 다시 열면
    page = opent(browser, [], errors, when(2027,1,1,1,0)); page.wait_for_timeout(800)
    page.locator('#todayAlert').click(); page.wait_for_timeout(600)
    show('T2 오늘 알림 켬(01:00, 만조 03:00)', kst(page.evaluate(ALARMS)))
    start_fishing(page); page.wait_for_timeout(1200); show('T2 낚시 시작 뒤 예약', kst(page.evaluate(ALARMS)))
    # 02:00에 울렸다고 치고 저장에서 뺀다
    page.evaluate("()=>{localStorage.setItem('qa:alarms','{}');}"); page.clock.set_fixed_time(when(2027,1,1,2,20)); page.reload(); page.wait_for_timeout(3000)
    show('T2 02:20 앱을 다시 엶: 새로 걸린 예약', kst(page.evaluate(ALARMS))); page.close()
    # T3: 밤샘 낚시
    page = opent(browser, [[*SPOT, 1, -1.2]], errors, when(2026,12,31,20,0)); start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(1200)
    show('T3 12/31 20:00', page.evaluate(FISH)); show('예약', kst(page.evaluate(ALARMS)))
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    for t in [when(2026,12,31,23,58), when(2027,1,1,0,3), when(2027,1,1,3,30), when(2027,1,1,6,0)]:
        page.clock.set_fixed_time(t); page.wait_for_timeout(5600)
        show(f'T3 {t:%m/%d %H:%M}', page.evaluate(FISH)); show('예약', kst(page.evaluate(ALARMS)))
    page.reload(); page.wait_for_timeout(2500); show('T3 06:00 다시 연 뒤', page.evaluate(FISH)); show('예약', kst(page.evaluate(ALARMS)))
    page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(500); show('T3 06:00 오늘 탭', page.evaluate(TODAY)); page.close()
    print('오류', errors); browser.close()
