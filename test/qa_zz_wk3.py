"""날짜별 물때 보기(출조 도우미 → 이번 주 보기): 어느 자리 값인지, 제목, 지도 보기·자리 추천·뒤로, 자정 (2026-12-31)."""
from pathlib import Path
import json, os
exec((Path(__file__).parent / 'qa_zz_pick.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
A = [34.75, 127.98]
ST = "()=>({show:document.querySelector('#weekPanel').classList.contains('show'),plan:document.querySelector('#planPanel').classList.contains('show'),name:document.querySelector('#weekSpotName').hidden?'(숨김)':document.querySelector('#weekSpotName').innerText,title:document.querySelector('#weekTitle').innerText,day:document.querySelector('#weekBody .weekSec')?.innerText,cur:__QA.WEEK.cur&&__QA.WEEK.cur.place,main:document.body.dataset.main,sel:__QA.sel()&&[__QA.sel().name,+__QA.sel().lat.toFixed(3),+__QA.sel().lng.toFixed(3)],center:document.querySelector('#recCenter').innerText,recDay:document.querySelector('#recDay').value})"
SEL = "([a,b,n])=>{__QA.map.setView([a,b],12,{animate:false}); __QA.select(a,b,n);}"
def week(p): p.locator('#planBtn').click(); p.wait_for_timeout(500); p.locator('#recWeek').click(); p.wait_for_timeout(1500); return p.evaluate(ST)
def back(p): p.evaluate("()=>window.__onBack()"); p.wait_for_timeout(300)
OC = "()=>{const e=document.querySelector('#weekBody .ocBox'); return e?e.innerText.replace(/\\n/g,' ').slice(0,60):null;}"
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    p = real(browser, errors); p.evaluate("()=>__QA.setPref('onbSeen','1')")
    calls = []
    hours = list(range(0, 241, 3)); cyc = p.evaluate("()=>new Date(__QA.tideDay()).toISOString().slice(0,16)+'Z'")
    def serve(r):
        calls.append(r.request.url); far = 'lat=34.75' in r.request.url; n = len(hours); w = 12 if far else 3
        r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(dict(cycle=cyc, made=cyc, hours=hours, source='t', wind=dict(km=1, u=[w]*n, v=[0]*n, gust=[w]*n), wave=dict(km=1, hs=[2.0 if far else .5]*n, swell=[.1]*n, swellT=[8]*n))))
    p.route('**/ocean/**', serve); p.evaluate("()=>{localStorage.setItem('qa:serverUrl','http://ocean.test');__QA.setPref('serverUrl','http://ocean.test');}")
    p.locator('#todayWeek').click(); p.wait_for_timeout(1500); s = p.evaluate(ST); print('오늘 탭', s, p.evaluate(OC)); shot(p, 'w0')
    last0 = p.evaluate("()=>JSON.parse(localStorage.getItem('oceanLast')||'{}').key"); back(p)
    tomap(p); p.evaluate(SEL, [*A, '먼 자리']); p.wait_for_timeout(600)
    s = week(p); print('고른 상태', s, p.evaluate(OC)); shot(p, 'w1')
    check('W1 자리를 고르면 그 자리 값과 이름', s['name'].find('먼 자리') >= 0 and abs(s['cur']['lat']-A[0]) < 1e-6, s)
    check('W2 다른 자리를 봐도 오늘 자리의 저장해 둔 바람·파도 표가 남는다', p.evaluate("()=>JSON.parse(localStorage.getItem('oceanLast')||'{}').key") == last0, [last0, p.evaluate("()=>JSON.parse(localStorage.getItem('oceanLast')||'{}').key")])
    # 새로 그릴 일이 생기면(유속 예보를 받음·승부시간이 지남) 어느 자리로 그리나
    o0 = p.evaluate(OC); r = p.evaluate("""()=>{const W=__QA.WEEK, T=__QA.todayData; T.place=__QA.todayLocation(); const mk=(w,h)=>{const t=Array.from({length:90},(_,i)=>Date.now()+(i-2)*36e5), f=v=>t.map(()=>v); return {times:t,wsp:f(w),wav:f(h),pcp:f(0),sky:f(1),pty:f(0),grid:__QA.kmaGrid(T.place.lat,T.place.lng),u:f(w),v:f(0)};};
      T.wx=mk(3,.4); T.wind=mk(3,.4); W.cur.c={wx:null,rain:{obs:null},wind:null}; W.flow='옛것'; __QA.weekRetry(); const g=__QA.kmaGrid(W.cur.place.lat,W.cur.place.lng), x=W.cur.c.wx; return [!!x&&(x.grid?.nx!==g.nx||x.grid?.ny!==g.ny), W.cur.place.name];}""")
    p.wait_for_timeout(500); o1 = p.evaluate(OC); shot(p, 'w2')
    check('W3 켜 둔 채 새로 그려도 그 자리 날씨다(오늘 자리 날씨가 섞이지 않는다)', r[0] is False and o0 == o1, [r, o0, o1])
    # 지도 보기
    p.evaluate("()=>document.querySelectorAll('#weekBody [data-wi]:not([disabled])')[1]?.click()"); p.wait_for_timeout(300)
    if not p.locator('[data-wmap]').count(): print('단추 없음')
    p.evaluate("()=>document.querySelector('[data-wmap]').click()"); p.wait_for_timeout(1500); s = p.evaluate(ST); print('지도 보기', s, p.evaluate("()=>__QA.VDAY.k"))
    check('W4 지도 보기는 그 자리로 간다', s['main'] == 'map' and not s['show'] and s['sel'][1:] == A, s)
    s = week(p); p.evaluate("()=>document.querySelector('[data-wrec]').click()"); p.wait_for_timeout(900); s = p.evaluate(ST); print('자리 추천', s)
    check('W5 자리 추천은 그 자리로 추천 창', s['plan'] and '먼 자리' in s['center'], s); back(p); back(p); print('뒤로 뒤', p.evaluate(ST))
    # 오늘 탭의 이번 주 → 자리 추천 → 날짜별
    p.wait_for_timeout(3000); p.evaluate(SEL, [*A, '먼 자리']); p.locator('.mainNav [data-main-tab=today]').click(); p.wait_for_timeout(500); p.locator('#todayWeek').click(); p.wait_for_timeout(1200)
    p.evaluate("()=>document.querySelector('[data-wrec]').click()"); p.wait_for_timeout(1500); s = p.evaluate(ST); c = s['center']; p.locator('#recWeek').click(); p.wait_for_timeout(1200); s = p.evaluate(ST); print('추천 기준', c, '→', s)
    check('W6 추천 창이 삼천포항 기준이면 날짜별도 삼천포항', abs(s['cur']['lat']-A[0]) > .01, [c, s['name'], s['cur']]); back(p)
    # 안 고른 상태
    tomap(p); CLR(p); s = week(p); print('안 고른 상태', s); shot(p, 'w3')
    check('W7 자리를 안 고르면 오늘 자리 값이고 이름을 보인다', s['name'] != '(숨김)' and '삼천포' in s['name'], s['name'])
    p.evaluate("()=>window.__onBack()"); p.wait_for_timeout(300); s = p.evaluate(ST); print('뒤로', s)
    # 자정
    p.evaluate(SEL, [*A, '먼 자리']); week(p); p.clock.set_fixed_time(when(2027,1,1,0,1)); p.evaluate("()=>__QA.weekRetry()"); p.wait_for_timeout(1500); s = p.evaluate(ST); print('자정', s, p.evaluate("()=>[...document.querySelectorAll('#weekBody [data-wi]')].map(b=>b.getAttribute('aria-label')+(b.disabled?'x':'')+(b.getAttribute('aria-pressed')=='true'?'*':''))"))
    check('W8 켜 둔 채 자정을 넘기면 같은 자리의 새 오늘', '1/1' in (s['day'] or '') and '먼 자리' in s['name'], s)
    p.evaluate("()=>document.querySelector('[data-wmap]').click()"); p.wait_for_timeout(1200); print('자정 뒤 지도', p.evaluate("()=>[new Date(__QA.t0()+__QA.tMin()*6e4).toString().slice(0,21),__QA.VDAY.k]") if p.evaluate("()=>typeof __QA.tMin==='function'") else p.evaluate("()=>[__QA.VDAY.k,document.querySelector('#weekRow [aria-pressed=true]')?.innerText]"))
    p.locator('#planBtn').click(); p.wait_for_timeout(400); print('추천 날짜', p.evaluate("()=>document.querySelector('#recDay').selectedOptions[0].textContent")); p.close()
    # 오늘 자리도 고른 자리도 없음
    p = real(browser, errors, first=True); p.evaluate("()=>{__QA.setPref('onbSeen','1'); document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show'));}"); tomap(p); print('가운데', p.evaluate("()=>[__QA.map.getZoom(),__QA.map.getCenter()]"))
    s = week(p); print('자리 없음(전국)', s, p.locator('#weekBody').inner_text()[:300]); shot(p, 'w4')
    back(p); p.evaluate("()=>__QA.map.setView([34.75,127.98],12,{animate:false})"); s = week(p); print('자리 없음(바다)', s, p.locator('#weekBody').inner_text()[:200])
    r = p.evaluate("()=>{const W=__QA.WEEK; W.flow='옛것'; const b=document.querySelector('#weekBody [data-wi]'); __QA.weekRetry(); return b===document.querySelector('#weekBody [data-wi]');}")
    check('W9 오늘 자리가 없어도 새 예보로 다시 그린다', r is False, r)
    p.evaluate("()=>document.querySelector('[data-wmap]').click()"); p.wait_for_timeout(1500); s = p.evaluate(ST); print('지도 보기', s)
    check("W10 지도 가운데를 연 뒤 찍힌 자리 이름이 '지도 가운데'로 남지 않는다", s['sel'][0] != '지도 가운데', s['sel']); p.close()
    p = real(browser, errors); p.evaluate("()=>__QA.setPref('onbSeen','1')"); tomap(p); p.evaluate("()=>document.querySelector('#weekRow .wday:nth-child(5)').click()"); p.wait_for_timeout(400); s = week(p)
    check('W11 지도에서 1/4를 보다가 열면 1/4가 골라져 있다', (s['day'] or '').startswith('1/4'), s['day']); shot(p, 'w5'); back(p); s = week(p); print('다시', s['day'], s['name']); p.close()
    errors = [e for e in errors if e != 'Failed to fetch']   # 시험 페이지에 없는 자료 파일
    check('오류 없음', not errors, errors); browser.close()
