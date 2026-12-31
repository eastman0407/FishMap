"""1.94에서 고친 작은 동작 (2026-12-27): 재생 속도, 백업 파일 순서, 설정 시험 결과, 뒤로가기, 어종 탭 초점, 서버 우회."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.wait_for_timeout(1500)

    r = page.evaluate("""async()=>{__QA.showMain('map'); __QA.pointView('none'); const real=window.requestAnimationFrame, s=document.querySelector('#slider'), w=ms=>new Promise(r=>setTimeout(r,ms));
      const run=async gap=>{window.requestAnimationFrame=f=>setTimeout(()=>f(performance.now()),gap); s.value=String(+s.min+60); s.dispatchEvent(new Event('input')); await w(400); __QA.setPlaying(true); await w(100); const a=__QA.tMin(), t=performance.now(); await w(3500); const b=__QA.tMin(), d=performance.now()-t; __QA.setPlaying(false); return [(b-a)/(d/1000),b*2%1];};
      const slow=await run(120), fast=await run(4), crawl=await run(450); window.requestAnimationFrame=real; return [slow,fast,crawl];}""")
    check('S1 느린 휴대폰에서도 재생 속도가 같다(1초에 30분)', all(20 < v[0] < 40 and v[1] == 0 for v in r), r)

    # 2026-12-31: 백업 파일도 '파일 가져오기'(#logFile) 하나로 읽는다. 실제 파일을 넣고 읽기만 0.4초 늦춘다
    bak = page.evaluate("()=>{const real=FileReader.prototype.readAsArrayBuffer; window.__realRead=real; FileReader.prototype.readAsArrayBuffer=function(f){setTimeout(()=>real.call(this,f),400);}; document.querySelector('#dataMove').click(); document.querySelector('#bakIn').click(); return __QA.bakMake();}")
    put = lambda name: page.set_input_files('#logFile', files=[{'name': name, 'mimeType': 'application/json', 'buffer': bak.encode('utf-8')}])
    text = lambda: page.evaluate("[document.querySelector('#bakText').value, !document.querySelector('#bakChoices').hidden]")
    put('앞 파일.json'); page.locator('#bakText').fill('나중 글'); page.wait_for_timeout(900); a = text()
    put('새 파일.json'); page.wait_for_timeout(900); b = text()
    page.evaluate("()=>{FileReader.prototype.readAsArrayBuffer=window.__realRead; document.querySelector('#bakCancel').click(); document.querySelector('#bakText').value=''; document.querySelector('#moveClose').click();}")
    check('S2 늦게 읽힌 백업 파일이 나중에 붙여넣은 글을 덮지 않는다', a == ['나중 글', False] and b == [bak, True], [a, b[0][:30], b[1]])

    r = page.evaluate("""async()=>{const R=__QA.ROMS, was=R.test; let bad; R.test=()=>new Promise((_,x)=>bad=x); const o=document.querySelector('#testOut');
      document.querySelector('#setBtn').click(); document.querySelector('#keyTest').click(); document.querySelector('#setClose').click(); document.querySelector('#setBtn').click(); bad(new Error('늦은 답')); await new Promise(r=>setTimeout(r,50)); const a=o.textContent; R.test=was; document.querySelector('#setClose').click(); return a;}""")
    check('S3 닫았다 다시 연 설정에 앞 연결 시험 결과가 나타나지 않는다', r == '', r)

    r = page.evaluate("""async()=>{const w=()=>new Promise(r=>setTimeout(r,60)); localStorage.setItem('fishmap.favs.v1',JSON.stringify([{name:'시험',lat:34.9,lng:128.1,at:1}])); __QA.renderFavList();
      const p=document.querySelector('#favPanel'); p.classList.add('show'); await w(); const b=document.querySelector('#favList .favMore'); b.click(); window.__onBack(); await w(); const one=[p.classList.contains('show'),b.getAttribute('aria-expanded'),document.activeElement===b]; window.__onBack(); await w(); return [one,p.classList.contains('show')];}""")
    check('S4 저장한 자리에서 뒤로 가면 펼친 더 보기부터 닫는다', r == [[True, 'false', True], False], r)

    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)); const o=document.createElement('button'); o.dataset.fishpick='logFish'; document.body.append(o); o.click(); o.remove(); await w(200); const t=document.querySelector('#fpTabs [data-fptab="2"]'); t.click(); __QA.fishPickDraw(); const a=document.activeElement?.dataset?.fptab; window.__onBack(); return a;}""")
    check('S5 어종 목록을 다시 그려도 고른 탭에 초점이 남는다', r == '2', r)

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet, old=B.getPref('serverUrl'); let code=-1; B.httpGet=(u,id,m)=>{if(!u.startsWith('https://srv.test'))return get.call(B,u,id,m); setTimeout(()=>window.__nativeCb(id,code,'{}'),0);};
      B.setPref('serverUrl','https://srv.test'); const R=__QA.RELAY, out=[]; for(const c of [-1,503,200]){code=c; await R.get('https://srv.test/x',0); out.push(R.down());} B.httpGet=get; B.setPref('serverUrl',old); R.until=0; return out;}""")
    check('S6 서버가 실패로 답하면 우회를 그대로 두고, 자료를 주면 푼다', r == [True, True, False], r)
    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), T=Date.now()-36e5; localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:T,lat:34.92,lng:128.07,name:'시험',fish:'감성돔',memo:'',src:'manual'}])); __QA.showMain('record'); __QA.renderLog(); await w(200);
      const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); await w(50); const c=document.createElement('canvas'); c.width=c.height=80; c.getContext('2d').fillRect(0,0,80,80); const b=await new Promise(r=>c.toBlob(r,'image/png')), d=new DataTransfer(); d.items.add(new File([b],'a.png',{type:'image/png'}));
      const inp=li.querySelector('[data-phfile]'); inp.files=d.files; inp.dispatchEvent(new Event('change',{bubbles:true})); __QA.renderLogKeep(); await w(1500); const n=document.querySelector('#logList>li.editing'); const at=[n!==li,!!n?._ph]; n.querySelector('[data-esave]').click(); await w(200); return [...at,Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}')).length];}""")
    check('S8 사진을 읽는 사이 목록이 다시 그려져도 사진이 기록에 붙는다', r[:2] == [True, True] and r[2] == 1, r)

    r = page.evaluate("""()=>{const s=document.querySelector('#photoPlace'), n=document.querySelector('#photoName'), out=[]; document.querySelector('#photoAdd').click(); document.querySelector('#photoManual').click(); const p=[...s.options].find(o=>/^p\\d+$/.test(o.value)); if(!p)return [...s.options].map(o=>o.value);
      const pick=v=>{s.value=v; s.dispatchEvent(new Event('change',{bubbles:true})); out.push(n.value);}; pick(p.value); pick('map'); pick(p.value); n.value='직접 쓴 이름'; pick('map'); window.__onBack(); return out;}""")
    check('S9 자리를 지도 가운데로 바꾸면 앞 자리 이름은 지우고 직접 쓴 이름은 둔다', r[0] and r[1:] == ['', r[0], '직접 쓴 이름'], r)
    check('S7 화면 오류 없음', not errors, errors)
    browser.close()
