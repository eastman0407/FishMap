"""오늘 탭: 승부시간의 바람·파도 미리 알리기, 오늘 시간이 끝나면 내일 보기 (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 320, 'height': 760})
    page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()")
    MK = """const now=Date.now(), h0=Math.floor(now/36e5)*36e5, mk=(f,g)=>{const t=Array.from({length:30},(_,i)=>h0+(i-2)*36e5), n=t.map(()=>null); return {times:t,wsp:t.map((x,i)=>f(i-2)),wav:t.map((x,i)=>g(i-2)),pcp:n,sky:n,pty:n};}, W=(a,b)=>({s:h0+a*36e5,t:h0+b*36e5}), hm=k=>String(new Date(h0+k*36e5).getHours()).padStart(2,'0')+':00';"""
    r = page.evaluate("()=>{" + MK + """ const calm=()=>.5; return [__QA.winWx(W(3,6),mk(()=>4,calm),now), __QA.winWx(W(3,6),mk(i=>i>=5?12:4,calm),now), hm(5), __QA.winWx(W(3,6),mk(i=>i>=2?11:4,i=>i===4?1.8:.5),now), hm(4), __QA.winWx(W(3,6),mk(()=>12,calm),now), __QA.winWx(W(3,6),mk(i=>i>=8?15:4,calm),now), __QA.winWx(W(3,6),null,now)]; }""")
    check('A1 잔잔하면 아무 말도 하지 않는다', r[0] == '', r[0])
    check('A2 승부시간 중간부터 세지면 그 시각을 말한다', r[1] == f'{r[2]}부터 바람 12m/s 주의', r[1])
    check('A3 처음부터 세면 이 시간이라고 하고 파도는 따로 한 줄', r[3] == f'이 시간 바람 11m/s 주의\n{r[4]}부터 파도 1.8m 주의', r[3])
    check('A4 지금 이미 세면 위쪽 경고에 맡긴다', r[5] == '', r[5])
    check('A5 승부시간이 끝난 뒤의 바람이나 자료 없음은 말하지 않는다', r[6] == '' and r[7] == '', r[6:])
    r = page.evaluate("()=>{" + MK + """ const t=[-1,2,5,8].map(k=>h0+k*36e5), n=t.map(()=>null); return [__QA.winWx(W(3,6),{times:t,wsp:[4,4,12,12],wav:n,pcp:n,sky:n,pty:n},now),hm(5)];}""")
    check('A6 세 시간 간격 예보는 예보에 있는 시각으로 말한다', r[0] == f'{r[1]}부터 바람 12m/s 주의', r)
    page.clock.set_fixed_time(START.replace(hour=11, minute=0)); page.evaluate('()=>__QA.renderToday()'); page.wait_for_timeout(300)   # 07:30-10:30이 끝나고 다음 승부시간이 남은 때
    page.evaluate("()=>{" + MK + """ const d=mk(i=>i>=3?12:4,()=>.5), T=__QA.todayData, o=__QA.WX?.data; if(o)Object.assign(o,d); T.wx=T.wx?{...T.wx,...d}:d; __QA.renderToday();}""")
    page.wait_for_timeout(300)
    v = page.evaluate("()=>{const e=document.querySelector('#todayWinWx'); return [e.hidden,e.textContent,e.scrollWidth<=e.clientWidth];}")
    check('B1 화면에도 승부시간 아래에 나온다', not v[0] and '바람 12m/s 주의' in v[1] and v[2], v)
    if os.environ.get('SHOT'):
        page.evaluate("()=>document.querySelector('.todayHero').scrollIntoView()"); page.screenshot(path=os.environ['SHOT'] + 'wx.png')
    check('C1 남은 승부시간이 있으면 내일 단추는 없다', not visible(page, '#todayTomorrow'))
    last = page.evaluate("()=>new Date(new Date().setHours(23,50,0,0)).getTime()")
    for hour in (18, 20, 22, 23.8):
        page.clock.set_fixed_time(datetime.fromtimestamp(last / 1000 - 23.8333 * 3600 + hour * 3600)); page.evaluate("()=>__QA.renderToday()"); page.wait_for_timeout(200)
        if visible(page, '#todayTomorrow'): break
    shown = visible(page, '#todayTomorrow')
    check('C2 오늘 승부시간이 다 지나면 내일 시간 보기가 나온다', shown and '모두 지났어요' in page.locator('#todayWhy').inner_text(), [hour, page.locator('#todayWhy').inner_text()])
    if shown:
        if os.environ.get('SHOT'): page.screenshot(path=os.environ['SHOT'] + 'tm.png')
        page.locator('#todayTomorrow').click(); page.wait_for_timeout(1500)
        d = page.evaluate("()=>{const b=document.querySelector('#weekBody [data-wi][aria-pressed=true]'), n=new Date(); n.setDate(n.getDate()+1); return [b&&+b.querySelector('.dn').textContent,n.getDate()];}")
        check('C3 누르면 이번 주 보기가 내일로 열린다', d[0] == d[1], d)
        page.keyboard.press('Escape'); page.evaluate("()=>document.querySelector('#weekPanel').classList.remove('show')")
        page.locator('#todayWeek').click(); page.wait_for_timeout(800)
        d = page.evaluate("()=>{const b=document.querySelector('#weekBody [data-wi][aria-pressed=true]'); return [b&&+b.querySelector('.dn').textContent,new Date().getDate()];}")
        check('C4 이번 주 보기는 그대로 오늘부터 열린다', d[0] == d[1], d)
    page.evaluate("()=>document.querySelector('#weekPanel').classList.remove('show')")
    page.clock.set_fixed_time(START + timedelta(days=(5 - START.weekday()) % 7)); page.evaluate("()=>document.querySelector('#todayTomorrow').onclick()"); page.wait_for_timeout(1500)
    d = page.evaluate("()=>{const b=document.querySelector('#weekBody [data-wi][aria-pressed=true]'), n=new Date(); const g=n.getDay(); n.setDate(n.getDate()+1); return [g,b&&+b.querySelector('.dn').textContent,n.getDate()];}")
    check('C5 토요일의 내일은 다음 주 일요일로 열린다', d[0] == 6 and d[1] == d[2], d)
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
