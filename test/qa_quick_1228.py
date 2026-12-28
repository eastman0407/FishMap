"""낚시 중: 다음 정조, 어종 바로 적기, 자리 바꾸기 되돌리기 (2026-12-28)."""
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
    page.evaluate("()=>localStorage.setItem('fishmap.log.v1',JSON.stringify([['감성돔',3],['',4],['갑오징어',2],['감성돔',1],['볼락',9],['문어',12]].map(([fish,d])=>({t:Date.now()-d*864e5,lat:34.92,lng:128.07,name:'앞 자리',fish}))))")
    start_fishing(page); page.wait_for_timeout(800)
    LOG = "()=>__QA.loadLog().sort((a,b)=>b.t-a.t).map(r=>r.fish||'')"
    check('A1 히트를 남기기 전에는 어종 단추가 없다', not visible(page, '#fishQuick'))
    s = page.locator('#fishSlack').inner_text() if visible(page, '#fishSlack') else ''
    want = page.evaluate("()=>{const p=__QA.fishSession(); __QA.select(p.lat,p.lng,p.name); const n=__QA.nowMin(), x=__QA.EV().slack.find(x=>x>n); const d=new Date(__QA.t0()+x*6e4); return x==null?'':String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');}")
    check('A2 다음 정조가 지도와 같은 시각으로 나온다', bool(want) and s == '다음 정조 ' + want, [s, want])
    page.locator('#fishBite').click(); page.wait_for_timeout(500)
    names = page.locator('#fishQuick button').all_inner_texts()
    check('B1 히트 뒤 최근 어종 셋이 겹치지 않게 나온다', names == ['갑오징어', '감성돔', '볼락'] or names == ['감성돔', '갑오징어', '볼락'], names)
    box = page.evaluate("()=>[...document.querySelectorAll('#fishQuick button')].map(b=>{const r=b.getBoundingClientRect(); return [r.left>=0&&r.right<=innerWidth,r.height>=44,b.scrollWidth<=b.clientWidth+1];}).flat().every(Boolean)")
    gap = page.evaluate("()=>{const t=document.querySelector('#fishTorch'); if(t.hidden)return 99; return t.getBoundingClientRect().left-document.querySelector('#fishBite').getBoundingClientRect().right;}")
    check('B2 큰 글씨 320px에서 단추가 화면 안이고 히트!와 손전등은 떨어져 있다', box and gap >= 15, [box, gap])
    if os.environ.get('SHOT'):
        page.evaluate("()=>{document.querySelector('#toast').style.display='none'; document.querySelector('.fishConditions').scrollIntoView();}"); page.screenshot(path=os.environ['SHOT'])
    n = page.evaluate(LOG)
    page.locator('#fishQuick button').nth(1).click(); page.wait_for_timeout(300)
    r = page.evaluate(LOG)
    check('B3 누르면 그 히트에만 어종이 적히고 단추가 사라진다', n[0] == '' and r[0] == names[1] and r[1:] == n[1:] and not visible(page, '#fishQuick') and not visible(page, '#fishNote'), [n, r])
    page.locator('#toast .undo').click(); page.wait_for_timeout(300)
    check('B4 되돌리면 어종만 비고 단추가 다시 나온다', page.evaluate(LOG) == n and visible(page, '#fishQuick'), page.evaluate(LOG))
    page.locator('#fishNote').click(); page.wait_for_timeout(500)
    page.locator('#logList li.editing [data-e=memo]').first.fill('쓰던 메모')
    page.evaluate("()=>document.querySelector('#fishResume').click()"); page.wait_for_timeout(400)
    page.locator('#fishQuick button').first.click(); page.wait_for_timeout(300)
    v = page.evaluate("()=>{const t=Math.max(...__QA.loadLog().map(r=>r.t)), li=[...document.querySelectorAll('#logList li')].find(e=>+e.dataset.t===t); return [li.querySelector('[data-e=fish]')?.value,li.querySelector('[data-e=memo]')?.value];}")
    check('B5 메모를 쓰던 기록에 바로 적으면 고치는 칸에도 어종이 들어가고 메모는 남는다', v == [names[0], '쓰던 메모'], v)
    r = page.evaluate("()=>{const T=__QA.RD.times, k=T.length; const n=__QA.nowMin(), a=__QA.fishNextSlack(__QA.fishSession().lat,__QA.fishSession().lng); const cut=T.filter(x=>x<=__QA.t0()+(n+60)*6e4); __QA.RD.times=cut; const b=__QA.fishNextSlack(__QA.fishSession().lat,__QA.fishSession().lng); __QA.RD.times=T; return [a,b,n];}")
    check('A3 예보가 끝나는 시각을 정조라고 하지 않는다', r[1] is None or r[1] <= r[2] + 50, r)
    P = "()=>{const f=__QA.fishSession(); return [f.name,f.lat,f.lng,f.started];}"
    before = page.evaluate(P)
    page.evaluate("()=>{const f=__QA.fishSession(), F=__QA.FOLLOW; F.on=true; F.error=''; F.fix={lat:f.lat+0.014,lng:f.lng,ac:10,at:Date.now()}; __QA.renderFishLocation();}")
    if visible(page, '#fishMove'):
        page.locator('#fishMove').click(); page.wait_for_timeout(500); moved = page.evaluate(P)
        page.locator('#toast .undo').click(); page.wait_for_timeout(500)
        check('C1 자리를 바꾼 뒤 되돌리면 앞 자리로 돌아온다', moved[0].endswith('앞바다') and moved[1] != before[1] and page.evaluate(P) == before, [before, moved, page.evaluate(P)])
        al = page.evaluate("()=>(__QA.fishSession().alarms||[]).map(x=>x.from||'')")
        check('C2 앞 자리 알림에 다른 자리 이름이 붙지 않는다', all(x != before[0] for x in al), al)
    else:
        check('C0 자리 바꾸기 단추가 보인다', False, page.evaluate(P))
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
