"""지도 층: 꺼 둔 유속선·골라보기에서 빠진 기록 카드·재생 중 예보 지점·다시 연결 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.emulate_media(reduced_motion='reduce')
    page.evaluate("()=>__QA.showMain('map')")

    r = page.evaluate("""()=>{const c=document.querySelector('#flow')||document.querySelector('canvas'), P=CanvasRenderingContext2D.prototype, cl=P.clearRect; let n=0; const b=document.querySelector('#flowBtn');
      const on=b.getAttribute('aria-pressed')==='true'||b.getAttribute('aria-checked')==='true'||b.classList.contains('on'); if(!on)b.click(); const run=()=>{n=0; P.clearRect=function(){n++; return cl.apply(this,arguments);}; try{__QA.flowColorsApply();}finally{P.clearRect=cl;} return n;};
      const shown=run(); b.click(); const hidden=run(); b.click(); return [shown,hidden];}""")
    check('M1 유속선을 꺼 두었으면 화면 모드를 바꿔도 다시 그리지 않는다', r[1] < r[0], r)

    r = page.evaluate("""()=>{const t=Date.now()-6e5; localStorage.setItem('fishmap.log.v1',JSON.stringify([{t,lat:34.92,lng:128.07,fish:'감성돔',name:'시험'}])); const was=AndroidBridge.getPref('logPins'); __QA.setPref('logPins','1'); __QA.fltSet([]); __QA.recCardOpen(t); const c=document.querySelector('#recCard'), a=!c.hidden;
      __QA.fltSet(['감성돔']); const b=!c.hidden; __QA.fltSet(['볼락']); const d=!c.hidden; __QA.fltSet([]); __QA.setPref('logPins',was||'0'); localStorage.removeItem('fishmap.log.v1'); __QA.drawLogPins(); return [a,b,d];}""")
    check('M2 골라보기에서 빠진 기록은 카드도 닫고, 남아 있으면 그대로 둔다', r == [True, True, False], r)

    r = page.evaluate("""async()=>{const C=__QA.CF, L=C.layer, w=ms=>new Promise(r=>setTimeout(r,ms)); await w(400); let n=0; C.layer={clearLayers(){n++;},addLayer(){},addTo(){return this;},removeLayer(){}}; __QA.setPlaying(true); await w(2500); const k=n; __QA.setPlaying(false); await w(300); C.layer=L; return k;}""")
    check('M3 재생하는 동안 조류예보 지점도 보는 시각을 따라간다', r >= 1, r)

    r = page.evaluate("""()=>{const C=__QA.CF, S=C.ser, was=new Map(S), busy=C.busy; S.clear(); S.set('빔',{at:Date.now(),t:[]}); S.set('있음',{at:Date.now(),t:[1,2],vE:[0,0],vN:[0,0]}); C.busy=false; dispatchEvent(new Event('online')); const a=[S.has('빔'),S.has('있음')];
      C.busy=true; C.again=false; dispatchEvent(new Event('online')); const b=C.again; C.again=false; C.busy=busy; S.clear(); was.forEach((v,k)=>S.set(k,v)); return [...a,b];}""")
    check('M4 연결이 돌아오면 못 받은 예보 지점을 바로 다시 묻고, 받는 중이면 끝난 뒤 묻는다', r == [False, True, True], r)
    check('M5 화면 오류 없음', not errors, errors)
    browser.close()
