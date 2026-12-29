"""지도 누르기·시간 막대·탭 밀기·날짜 넘김·다시 연결·핀 이름 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    r = page.evaluate("""()=>{const m=__QA.map; __QA.showMain('map'); const ev={latlng:{lat:34.9,lng:128.05}}, was=m._animatingZoom;
      const mv=__QA.SHARE.move; __QA.SHARE.move='가'; m._animatingZoom=true; m.fire('click',ev); const a=__QA.SHARE.move; m._animatingZoom=false; m.fire('click',ev); const b=__QA.SHARE.move; m._animatingZoom=was; __QA.SHARE.move=mv; return [a,b];}""")
    check('L1 지도가 확대되는 동안 누른 것은 자리로 잡지 않는다', r == ['가', None], r)

    r = page.evaluate("""async()=>{const s=document.querySelector('#slider'), p=document.querySelector('#play'); __QA.setPlaying(true); const a=p.getAttribute('aria-pressed'); s.value=String(+s.min+300); s.dispatchEvent(new Event('input')); const v=__QA.tMin(); await new Promise(r=>setTimeout(r,700)); return [a,p.getAttribute('aria-pressed'),v===__QA.tMin()];}""")
    check('L2 재생 중에 시간 막대를 끌면 고른 시각에 멈춘다', r == ['true', 'false', True], r)

    page.evaluate("()=>{__QA.saveFavs([{name:'우리 방파제',lat:34.92,lng:128.07,at:1}])}")
    r = page.evaluate("[...document.querySelectorAll('.favpin')].map(x=>x.closest('[aria-label]')?.getAttribute('aria-label')||'').concat(String(/aria-label','저장한 자리: '/.test(__QA.drawFavPins)))")
    check('L3 지도 위 저장한 자리 핀에 이름이 있다', r[-1] == 'true' and all(x == '저장한 자리: 우리 방파제' for x in r[:-1]), r)

    r = page.evaluate("""()=>{const F=__QA.FISHING, b=document.createElement('button'); document.body.append(b); F.returnFocus=b; document.querySelector('#fishingPanel').classList.add('show'); __QA.fishingClose(); const a=document.activeElement===b;
      F.returnFocus=b; b.remove(); const m=document.querySelector('#map'); if(!m.hasAttribute('tabindex'))m.tabIndex=0; __QA.fishingClose(); return [a,document.activeElement===m];}""")
    check('L4 낚시 자리 창을 닫으면 핀으로, 핀이 새로 그려졌으면 지도로 초점이 간다', r == [True, True], r)

    page.evaluate("()=>{__QA.showMain('today')}")
    page.locator('#todayWeek').click()
    page.wait_for_selector('#weekBody [data-wi]')
    r = page.evaluate("""async()=>{const W=__QA.WEEK, n0=W.req; __QA.weekRetry(); const same=W.req===n0; W.day-=864e5; W.off=1; W.sel=9; __QA.weekRetry(); const asked=W.req>n0; const end=performance.now()+8000; while((W.busy||W.day!==__QA.tideDay())&&performance.now()<end)await new Promise(r=>setTimeout(r,50)); return [same,asked,W.off,W.day===__QA.tideDay()];}""")
    check('L5 이번 주 창을 열어 둔 채 날이 바뀌면 오늘부터 다시 그린다', r == [True, True, 0, True], r)
    r = page.evaluate("""()=>{const W=__QA.WEEK, err=W.err, at=W.errAt; W.err=3; W.errAt=Date.now(); const n0=W.req; __QA.weekRetry(); const wait=W.req===n0; W.err=err; W.errAt=at; return wait;}""")
    check('L5b 날이 바뀐 뒤 실패가 이어져도 쉬는 시간을 지킨다', r is True, r)
    r = page.evaluate("""()=>[...document.querySelectorAll('.todayPlot')].filter(f=>f.offsetWidth).map(f=>{const s=f.querySelector('svg').getBoundingClientRect(), t=[...f.querySelectorAll('.todayAxis span')].map(x=>x.getBoundingClientRect()), top=t[0].top; return [...[1,2,3].map(i=>Math.abs((t[i].left+t[i].right)/2-(s.left+s.width*(32+69.5*i)/320))), Math.max(0,s.left-t[0].left), Math.max(0,t[4].right-s.right), Math.max(...t.map(x=>Math.abs(x.top-top)))];})""")
    check('L5c 물높이 곡선의 시각 눈금이 곡선과 같은 자리에 있다', len(r) >= 1 and all(max(x) <= 1 for x in r), r)
    page.locator('#weekClose').click()
    r = page.evaluate("""()=>{const D={grid:__QA.kmaGrid(34.92,128.07)}; return [__QA.wxNear(D,34.92,128.07),__QA.wxNear(D,34.95,128.10),__QA.wxNear(D,35.1,129.04),__QA.wxNear(null,34.9,128)];}""")
    check('L5d 멀리 떨어진 자리에는 앞 바다의 바람·날씨를 쓰지 않는다', r == [True, True, False, False], r)

    r = page.evaluate("""()=>{const S=__QA.SST, on=S.on, busy=S.busy; S.on=true; S.busy=true; S.again=false; S.err=''; dispatchEvent(new Event('online')); const a=S.again; S.err='x'; dispatchEvent(new Event('online')); const b=S.again; S.on=on; S.busy=busy; S.again=false; S.err=''; return [!!a,!!b];}""")
    check('L6 실패한 위성 수온은 인터넷이 돌아오면 다시 받는다', r == [False, True], r)

    r = page.evaluate("""async()=>{const T=__QA.TIDE, B=window.AndroidBridge, get=B.httpGet; for(let i=0;i<60;i++)T.series.set('X'+i,{at:Date.now()});
      B.httpGet=(u,id,m)=>{if(!u.includes('ZZ_0002'))return get.call(B,u,id,m); const d=/reqDate=(\\d{8})/.exec(u)[1], day=d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6); setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({header:{resultCode:'00'},body:{items:{item:[[1,'03',300],[2,'09',50],[3,'15',310],[4,'21',60]].map(([s,h,v])=>({lat:'34.9',predcDt:day+' '+h+':00',predcTdlvVl:v,extrSe:s}))}}})),0);};
      const t=await __QA.tideSeries('ZZ_0002'); B.httpGet=get; const n=T.series.size, kept=T.series.has('ZZ_0002'); for(let i=0;i<60;i++)T.series.delete('X'+i); T.series.delete('ZZ_0002'); return [!!t,n<=60||n,kept];}""")
    check('L7 조석을 여러 곳에서 받아도 기억이 끝없이 쌓이지 않는다', r[0] and r[1] is True and r[2], r)

    start_fishing(page)
    page.locator('#fishRecentAll').evaluate('b=>b.click()')
    r = page.evaluate("""()=>{const src=__QA.swipeSettle.toString(); return /recFromFish=false/.test(src);}""")
    page.evaluate('()=>__onBack()')
    back = page.evaluate('document.body.dataset.main')
    check('L8 낚시 중에 연 전체 기록은 뒤로 가기가 낚시로, 탭을 밀어 떠나면 그 길을 잊는다', r and back == 'fish', [r, back])
    check('L9 화면 오류 없음', not errors, errors)
    browser.close()
