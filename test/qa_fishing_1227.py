"""낚시 중 위치 끊김·앱 복귀·늦게 온 자료 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

ROCKS = [[*SPOT, 1, -1.2]]
HIDE = "h=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'))}"
WEAK = "()=>{for(const {bad} of gps.active.values())bad({code:2})}"
at = lambda **k: START + timedelta(**k)


def warned(browser, errors):
    """낚시를 시작하고 잠기기 20분 전 경고까지 띄운다."""
    page = open_page(browser, ROCKS, errors)
    start_fishing(page)
    page.clock.set_fixed_time(at(minutes=40))
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(400)
    page.evaluate('__QA.riseCheck(%s,%s,true)' % tuple(SPOT))
    return page


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    page = warned(browser, errors)
    shown = visible(page, '#riseWarn')
    page.locator('#riseLater').click()
    page.evaluate(WEAK)
    n = page.evaluate('(window.vibrations||[]).length')
    page.evaluate('__QA.riseKeep()')
    same = page.evaluate('(window.vibrations||[]).length')
    page.clock.set_fixed_time(at(minutes=51))
    page.evaluate('__QA.riseKeep()')
    after = page.evaluate('(window.vibrations||[]).length')
    page.evaluate('__QA.riseKeep()')
    again = page.evaluate('(window.vibrations||[]).length')
    check('F1 위치가 끊긴 채 미루기가 끝나면 경고창과 함께 한 번 진동한다', shown and same == n and visible(page, '#riseWarn') and after == n + 1 and again == after, [shown, n, same, after, again])

    end = page.evaluate('__QA.RISE.ev.ms')
    page.evaluate(HIDE, True)
    page.clock.set_fixed_time(end / 1000 - 60)   # 잠기기 1분 전
    page.evaluate(HIDE, False)
    check('F2 앱에 돌아왔을 때 아직 남은 경고는 그대로 있다', page.evaluate('Date.now()') < end and visible(page, '#riseWarn'))
    page.evaluate(HIDE, True)
    page.clock.set_fixed_time(at(minutes=90))
    page.evaluate(HIDE, False)
    check('F3 시각이 지난 경고는 앱에 돌아오면 바로 걷혀 뒤로가기를 막지 않는다', page.evaluate('Date.now()') > end and not visible(page, '#riseWarn') and page.evaluate('!__QA.RISE.ev'))
    page.close()

    # 옆 바위가 조금 더 높아 늦게 잠긴다: 앞 바위 시각이 지난 채 돌아와도 경고가 비지 않는다
    page = open_page(browser, [[*SPOT, 1, -1.2], [SPOT[0] + .0001, SPOT[1], 1, -1.3]], errors)
    start_fishing(page)
    page.clock.set_fixed_time(at(minutes=40))
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(400)
    page.evaluate('__QA.riseCheck(%s,%s,true)' % tuple(SPOT))
    one = page.evaluate('__QA.RISE.ev&&[__QA.RISE.ev.ms,__QA.RISE.ev.key]')
    page.clock.set_fixed_time(one[0] / 1000 - 20)
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.evaluate(HIDE, True)
    page.clock.set_fixed_time(one[0] / 1000 + 10)
    page.evaluate(HIDE, False)
    two = page.evaluate('__QA.RISE.ev&&[__QA.RISE.ev.ms,__QA.RISE.ev.key]')
    check('F3b 앞 바위가 잠긴 뒤 돌아오면 옆 바위 경고로 바로 이어진다', two and two[1] != one[1] and two[0] > one[0] and visible(page, '#riseWarn'), [one, two])
    page.close()

    page = open_page(browser, ROCKS, errors)
    start_fishing(page)
    dot = "document.querySelectorAll('#fishMini .leaflet-marker-icon span, #fishMini span[style*=\"2f8cff\"]').length"
    label = "document.querySelector('#fishMini').getAttribute('aria-label')"
    fix = "()=>{const F=__QA.FOLLOW, icons=[]; const p={lat:34.925,lng:128.07}, draw=()=>{const old=L.divIcon; let h=null; L.divIcon=o=>{h=o.html; return old.call(L,o);}; try{__QA.fishMiniUpdate(p,null,0);}finally{L.divIcon=old;} icons.push([!!h,document.querySelector('#fishMini').getAttribute('aria-label').startsWith('내 위치')]);}; const k=F.fix; F.fix={lat:p.lat,lng:p.lng,ac:6,at:Date.now()}; draw(); F.fix={...F.fix,ac:400}; draw(); F.fix=null; draw(); F.fix=k; return icons;}"
    r = page.evaluate(fix)
    check('F4 위치를 모르거나 오차가 크면 작은 지도에 내 위치 점을 그리지 않는다', r == [[True, True], [False, False], [False, False]], r)

    page.evaluate("()=>{__QA.select(34.90,128.10,'다른 자리')}")
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(300)
    check('F5 위치를 기다리는 사이 고른 자리를 첫 위치가 바꾸지 않는다', page.evaluate('__QA.sel()?.name') == '다른 자리', page.evaluate('__QA.sel()?.name'))
    page.close()

    page = open_page(browser, ROCKS, errors)
    start_fishing(page)
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(300)
    check('F6 아무것도 고르지 않았으면 첫 위치를 내 위치로 보인다', page.evaluate('__QA.sel()?.name') == '내 위치', page.evaluate('__QA.sel()?.name'))

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet, wait=[], day=new Date(Date.now()-864e5), s={obs:null};
      B.httpGet=(u,id,m)=>{if(!u.includes('AsosHourly'))return get.call(B,u,id,m); wait.push([u,id]);};
      const answer=(i,mm)=>window.__nativeCb(wait[i][1],200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:[{tm:'2026-01-01 05:00',rn:String(mm)}]}}}}));
      const a=__QA.rainEnsure(34.92,128.07,s); await new Promise(r=>setTimeout(r,20)); const b=__QA.rainEnsure(35.10,129.03,s); await new Promise(r=>setTimeout(r,20));
      const mid=s.obs; if(wait.length<2){B.httpGet=get; return ['요청',wait.length];} answer(1,3); await b; const got=s.obs; answer(0,40); await a; B.httpGet=get; return [mid,got,s.obs];}""")
    check('F7 자리를 바꾼 뒤 늦게 온 앞 자리의 비를 새 자리에 쓰지 않는다', r == [None, 3, 3], r)

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet, wait=[], s={obs:null}, w=()=>new Promise(r=>setTimeout(r,20));
      B.httpGet=(u,id,m)=>{if(!u.includes('AsosHourly'))return get.call(B,u,id,m); wait.push([u,id]);};
      const answer=(i,item)=>window.__nativeCb(wait[i][1],200,JSON.stringify({response:{header:{resultCode:item?'00':'03'},body:{items:{item:item||[]}}}}));
      const a=__QA.rainEnsure(37.47,126.62,s); await w(); const b=__QA.rainEnsure(37.47,126.62,s); await w();
      const n=wait.length; answer(0,null); await a; if(n>1)answer(1,[{tm:'2026-01-01 05:00',rn:'7'}]); await Promise.race([b,w()]); if(n<2){await __QA.rainEnsure.call(null,37.47,126.62,s).catch?.(()=>{});}
      B.httpGet=get; return [n,s.obs];}""")
    check('F7b 같은 자리를 겹쳐 물었을 때 앞 요청이 비어도 뒤 요청의 비를 쓴다', r == [2, 7], r)

    r = page.evaluate("""()=>{const n=Date.now(); __QA.saveLog([{t:n-3600e3,lat:34.92,lng:128.07,name:'가',fish:'감성돔',memo:'',sp:.2,way:'b'},{t:n-7200e3,lat:34.93,lng:128.08,name:'나',fish:'볼락',memo:'',sp:.3,way:'w'}]); __QA.showMain('record',true); __QA.renderLog();
      const li=document.querySelector(`#logList li[data-t="${n-3600e3}"]`); li.querySelector('[data-edit]').click(); const m=li.querySelector('.edt [data-e=fish]'); m.value='쓰던 어종'; m.dispatchEvent(new Event('input',{bubbles:true})); const B=window.AndroidBridge; B.setPref('fishWayFlt','w'); __QA.renderLog(); const gone=!document.querySelector(`#logList li[data-t="${n-3600e3}"]`); B.setPref('fishWayFlt',''); __QA.renderLog();
      const back=document.querySelector(`#logList li[data-t="${n-3600e3}"]`); return [gone,[...back.querySelectorAll('.edt textarea,.edt input')].some(e=>e.value==='쓰던 어종')];}""")
    check('F8 낚시 방법으로 걸러도 쓰던 편집 내용이 남는다', r == [True, True], r)
    check('F9 화면 오류 없음', not errors, errors)
    browser.close()
