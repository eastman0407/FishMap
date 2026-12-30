# 바람 지도를 진짜 지도(Leaflet)에 그려 본다: 먼 곳으로 바로 옮겨도 새 자리 바람, 숫자에 단위, 끄면 사라짐
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = browser.new_context(viewport=dict(width=390, height=844)).new_page(); page.on('pageerror', lambda e: errors.append(str(e)))
    open_page(page); page.wait_for_timeout(800)
    r = page.evaluate("""async()=>{const m=__QA.map, W=__QA.WINDMAP, wait=ms=>new Promise(r=>setTimeout(r,ms)), said=[];
      const C=CanvasRenderingContext2D.prototype, real=C.fillText; C.fillText=function(t,...a){if(this.canvas===W.cv)said.push(t); return real.call(this,t,...a);};
      // 서쪽은 5m/s, 동쪽은 15m/s인 가짜 예보
      const row=()=>Array.from({length:80},(_,i)=>i%10<5?-50:-150), g={cycle:new Date(Date.now()-36e5).toISOString().slice(0,16)+'Z',hours:[0,3,6,9,12,15,18,21,24],source:'t',scale:10,
        grid:{lat0:32,lon0:123,dlat:1,dlon:1,ny:8,nx:10},u:Array.from({length:9},()=>Array(80).fill(0)),v:Array.from({length:9},row)};
      W.data=g; W.at=Date.now(); m.setView([34.5,125],14,{animate:false}); __QA.windMapSet(true); await wait(500); const west=[...new Set(said)]; said.length=0;
      m.setView([34.5,131],14,{animate:false}); await wait(500); const east=[...new Set(said)]; said.length=0;
      m.panBy([60,0],{animate:false}); await wait(400); const pan=said.length; said.length=0; __QA.windMapDraw?.(); await wait(200); const again=said.length;
      __QA.windMapSet(false); await wait(300); const off=!document.querySelector('.leaflet-windmap-pane canvas'); C.fillText=real; return {west,east,pan,again,off};}""")
    check('W1 켜면 그 자리 바람과 단위', r['west'] == ['바람 5m/s'], r['west'])
    check('W2 같은 배율로 먼 곳에 바로 가도 새 자리 바람', r['east'] == ['바람 15m/s'], r['east'])
    check('W3 조금 밀어도 다시 그림', r['pan'] > 0, r['pan'])
    for w, fs in ((360, 1), (360, 1.3)):
        page.set_viewport_size(dict(width=w, height=740)); page.evaluate("f=>{document.documentElement.style.setProperty('--fs',f);__QA.windMapSet(true);}", fs); page.wait_for_timeout(500)
        g = page.evaluate("""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(), L=q('.legend'), W=q('#windLeg'), F=q('#biteFab'), T=q('#mapTime'), S=q('.mapTools,#layersBtn');
          const cut=[...document.querySelectorAll('.legend span')].filter(e=>e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!=='inline').map(e=>e.id||e.className);
          return {show:W.height>10, text:document.querySelector('#windLeg').innerText.replace(/\\s+/g,' ').trim(), n:document.querySelectorAll('#windBar span').length, fab:L.right<=F.left, time:L.bottom<=T.top+1, h:Math.round(L.height), top:L.top, tools:S.bottom, cut};}""")
        check(f'W6 {w}px 글자 {fs}배: 바람 색 설명이 보이고 다른 것과 안 겹침', g['show'] and g['text'].startswith('바람 m/s') and g['n'] == 5 and g['fab'] and g['time'] and not g['cut'], g)
    page.evaluate("()=>{document.documentElement.style.removeProperty('--fs');__QA.windMapSet(false);}"); page.wait_for_timeout(200)
    check('W7 끄면 바람 색 설명도 사라짐', page.evaluate("()=>document.querySelector('#windLeg').getBoundingClientRect().height") == 0)
    check('W4 끄면 그림이 사라짐', r['off'] is True, r)
    check('W5 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
