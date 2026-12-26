"""시험판에서 정식판으로 옮기기·지운 것 되돌리기·자정 넘김·저장 공간 부족 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
PIC = 'data:image/jpeg;base64,/9j/4AAQSkZJRg=='

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.wait_for_timeout(800)
    SET = """([pic])=>{const n=Date.now(); __QA.saveLog([{t:n-3600e3,lat:34.92,lng:128.07,name:'가',fish:'감성돔',memo:'#cfg-test',sp:.2},{t:n-7200e3,lat:34.93,lng:128.08,name:'나',fish:'볼락',memo:'',sp:.3}]);
      __QA.phSet(__QA.loadLog()[0],pic); window.AndroidBridge.setPref('recKm','10'); return [__QA.bakMake(),__QA.loadLog()[0].t];}"""
    made, first = page.evaluate(SET, [PIC])
    check('M1 백업에 기록 사진과 추천 반경이 들어간다', PIC in made and '"recKm":"10"' in made)

    MOVE = """([txt,mode,photos])=>{localStorage.removeItem('fishmap.logph.v1'); if(mode==='교체')__QA.saveLog([]); const d=__QA.bakRead(txt); if(photos)Object.assign(d.photos,photos); const miss=__QA.bakApply(d,mode);
      const l=__QA.loadLog(), m=__QA.phLoad(); return [l.length,__QA.phGet(m,l[0])||null,Object.keys(m).length,miss];}"""
    r = page.evaluate(MOVE, [made, '교체', None])
    check('M2 새 앱에서 교체로 가져오면 기록과 사진이 함께 돌아온다', r == [2, PIC, 1, 0], r)
    r = page.evaluate(MOVE, [made, '합치기', None])
    check('M3 합치기는 기록을 겹쳐 넣지 않고 빠진 사진만 채운다', r == [2, PIC, 1, 0], r)
    bad = made.replace(PIC, 'x\\" onerror=\\"alert(1)')
    check('M4 사진 자리에 사진이 아닌 글이 있으면 버린다', page.evaluate("t=>Object.keys(__QA.bakRead(t).photos).length", bad) == 0)
    r = page.evaluate("""([txt,pic])=>{const d=__QA.bakRead(txt), k=Object.keys(d.photos)[0]; localStorage.removeItem('fishmap.logph.v1'); d.photos[k]='data:image/jpeg;base64,'+'A'.repeat(2100000); const miss=__QA.bakApply(d,'합치기'); return [miss,__QA.loadLog().length,Object.keys(__QA.phLoad()).length];}""", [made, PIC])
    check('M5 사진이 넘치면 기록은 다 옮기고 못 옮긴 장수를 알린다', r == [1, 2, 0], r)
    old = page.evaluate("t=>{const i=t.indexOf('{'), o=JSON.parse(t.slice(i)); delete o.ph; const d=__QA.bakRead(t.slice(0,i)+JSON.stringify(o)); return [__QA.bakApply(d,'교체'),__QA.loadLog().length];}", made)
    check('M6 사진이 없는 예전 백업도 그대로 가져온다', old == [0, 2], old)
    r = page.evaluate("""t=>{localStorage.setItem('fishmap.log.bak.v1','[]'); localStorage.setItem('fishmap.log.imp.v1','[]'); __QA.bakApply(__QA.bakRead(t),'교체'); return [localStorage.getItem('fishmap.log.bak.v1'),localStorage.getItem('fishmap.log.imp.v1')];}""", made)
    check('M7 백업으로 교체하면 예전 CSV 되돌리기가 남지 않는다', r == [None, None], r)
    page.evaluate("t=>{document.querySelector('#bakText').value=t; document.querySelector('#bakApply').onclick();}", made)
    r = page.evaluate("[document.querySelector('#bakPreview').textContent,document.querySelector('#bakChoices').hidden]")
    check('M8 메모에 #cfg- 가 있어도 백업으로 읽는다', '사진 1장' in r[0] and r[1] is False, r)

    r = page.evaluate("""async()=>{const n=Date.now(); __QA.saveRest([{t:n-1000,lat:34.92,lng:128.07,name:'쉼',why:[]}]); __QA.showMain('record',true); __QA.renderLog(); __QA.renderRest();
      {const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); li.querySelector('[data-del]').click();} document.querySelector('#restList [data-rest-del]').click(); const a=[__QA.loadLog().length,__QA.loadRest().length];
      document.querySelector('#toast .undo').click(); return [a,[__QA.loadLog().length,__QA.loadRest().length]];}""")
    check('M9 히트와 쉬어간 날을 연달아 지워도 둘 다 되돌린다', r == [[1, 0], [2, 1]], r)
    r = page.evaluate("""async()=>{const del=()=>{const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); li.querySelector('[data-del]').click();}; document.querySelector('#restList [data-rest-del]').click(); document.querySelector('#toast').style.display='none'; del(); document.querySelector('#toast .undo').click(); return [__QA.loadLog().length,__QA.loadRest().length];}""")
    check('M10 알림이 사라진 앞 삭제는 되살리지 않는다', r == [2, 0], r)

    r = page.evaluate("""()=>{const s=document.querySelector('#recDay'), D=864e5; __QA.recDayOpts(); const now=+s.options[0].dataset.d, out=[];
      for(const pick of [1,0,3]){__QA.recDayOpts(); for(const o of s.options)o.dataset.d=+o.dataset.d-D; s.value=String(pick); const want=+s.selectedOptions[0].dataset.d; __QA.recDaySync(); out.push(+s.selectedOptions[0].dataset.d===Math.max(want,now)&&+s.options[0].dataset.d===now);} return out;}""")
    check('M11 창을 연 채 자정을 넘겨도 고른 날짜를 지킨다(지난 날이면 오늘)', r == [True, True, True], r)
    r = page.evaluate('''([txt,pic])=>{const n=Date.now(), m={}; for(let i=0;i<200;i++)m[(n-i*6e4)+'|35.00000|128.00000']=pic; localStorage.setItem('fishmap.logph.v1',JSON.stringify(m)); const miss=__QA.bakApply(__QA.bakRead(txt),'교체'); return [miss,Object.keys(__QA.phLoad()).length,__QA.phGet(__QA.phLoad(),__QA.loadLog()[0])];}''', [made, PIC])
    check('M13 교체하면 옛 기록의 사진 200장이 새 사진 자리를 막지 않는다', r == [0, 1, PIC], r)
    r = page.evaluate('''([txt])=>{const l=__QA.loadLog(), mine='data:image/png;base64,AAAA'; localStorage.setItem('fishmap.logph.v1',JSON.stringify({[String(l[0].t)]:mine})); __QA.bakApply(__QA.bakRead(txt),'합치기'); return __QA.phGet(__QA.phLoad(),l[0])===mine;}''', [made])
    check('M14 합치기는 예전 방식으로 저장된 사진도 바꾸지 않는다', r)
    r = page.evaluate('''()=>{const n=Date.now(); __QA.saveRest([{t:n-1000,lat:34.92,lng:128.07,name:'쉼',why:[]}]); __QA.renderLog(); __QA.renderRest(); const c0=__QA.loadLog().length, li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); li.querySelector('[data-del]').click(); document.querySelector('#restList [data-rest-del]').click();
      const S=Storage.prototype, set=S.setItem; S.setItem=function(k,v){if(k==='fishmap.log.v1')throw new Error('QuotaExceededError'); return set.call(this,k,v);}; try{document.querySelector('#toast .undo').click();}finally{S.setItem=set;} return [c0-__QA.loadLog().length,__QA.loadRest().length,document.querySelector('#toast').textContent.includes('되돌리지 못했어요')];}''')
    check('M15 히트를 되돌리지 못해도 쉬어간 날은 되돌리고, 못 했다고 알린다', r == [1, 1, True], r)
    check('M12 화면 오류 없음', not errors, errors)
    browser.close()
