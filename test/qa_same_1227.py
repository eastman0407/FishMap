"""화면끼리 같은 값이 나오는지와 사진 이어 넣기 (2026-12-27, Codex 31차)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.wait_for_timeout(1500)

    r = page.evaluate("""()=>{const D=864e5, d=__QA.tideDay(), now=Date.now(), W=54e5, ms=now-36e5, prev={d:d-D,wins:[{s:ms-W,t:ms+W,x:{ms,hi:true}}]}, t={d,ex:[],wins:[]}, days=[t];
      __QA.daySpill(days,t); const none=t.wins.length; __QA.daySpill(days,t,prev); __QA.daySpill(days,t,prev); return [none,t.wins.length,t.wins[0]?.x.ms===ms];}""")
    check('W1 오늘이 달력 첫 칸(일요일)이어도 어젯밤 승부시간이 한 번 들어간다', r == [0, 1, True], r)

    r = page.evaluate("""()=>{const W=__QA.WX, was=W.data, p={lat:34.92,lng:128.07}, a={grid:__QA.kmaGrid(p.lat,p.lng),times:[]}, res={c:{wx:null,rain:{obs:null},wind:null},days:[{rankedKey:'x'}]};
      W.data=a; const one=__QA.weekWeather(res,p), key=res.days[0].rankedKey, two=__QA.weekWeather(res,p); W.data=was; return [one,res.c.wx===a,key,two];}""")
    check('W2 이번 주를 열어 둔 채 날씨가 오면 점수를 다시 내고, 같은 날씨면 다시 내지 않는다', r == [True, True, None, False], r)

    r = page.evaluate("""()=>{const t=__QA.t0(), T=[0,1,2,3].map(i=>t+i*36e5), wx={times:T,wav:[3,3,3,3],wsp:[12,12,12,12],pcp:[0,0,0,0],sky:[1,1,1,1],pty:[0,0,0,0]}, ms=[t+36e5,t+36e5], o=__QA.compareSame([{wx,rain:{obs:20}},{wx:null,rain:{obs:15}}],ms); return [o[0].rain.obs,o[1].rain.obs,o[0].wx.wav[1],o[0].wx.wsp[1],o[1].wx];}""")
    check('W3 한쪽 예보가 없어도 두 자리에 다 있는 관측 비는 견준다', r == [20, 15, None, None, None], r)

    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), T=Date.now()-36e5; localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:T,lat:34.92,lng:128.07,name:'시험',fish:'감성돔',memo:'',src:'manual'}])); __QA.showMain('record'); __QA.renderLog(); await w(200);
      const file=async()=>{const c=document.createElement('canvas'); c.width=c.height=80; c.getContext('2d').fillRect(0,0,80,80); const b=await new Promise(r=>c.toBlob(r,'image/png')), d=new DataTransfer(); d.items.add(new File([b],'a.png',{type:'image/png'})); return d.files;}, li=()=>document.querySelector('#logList>li'), n=()=>Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}')).length;
      const put=async()=>{li().querySelector('[data-edit]').click(); await w(50); const i=li().querySelector('[data-phfile]'); i.files=await file(); i.dispatchEvent(new Event('change',{bubbles:true}));};
      await put(); await w(1200); li().querySelector('[data-esave]').click(); await w(200); const one=n(); await put(); const s=li().querySelector('[data-esave]'); li().querySelector('[data-phdel]').click(); const ready=!s.disabled; await w(1200); li().querySelector('[data-esave]').click(); await w(200); return [one,ready,n()];}""")
    check('W4 새 사진을 읽는 사이 사진 지우기를 누르면 지운 대로 저장된다', r == [1, True, 0], r)

    r = page.evaluate("""()=>{const s=document.querySelector('#photoPlace'), n=document.querySelector('#photoName'); document.querySelector('#photoAdd').click(); document.querySelector('#photoManual').click(); const p=[...s.options].find(o=>o.value==='p0'), pick=v=>{s.value=v; s.dispatchEvent(new Event('change',{bubbles:true}));}; pick('p0'); const nm=n.value;
      document.querySelector('#photoManual').click(); n.value=nm; pick('map'); const kept=n.value===nm&&!!nm; window.__onBack(); return kept;}""")
    check('W5 앞 사진에서 따라온 이름이 다음 사진에 직접 쓴 이름을 지우지 않는다', r is True, r)
    r = page.evaluate("""async()=>{const f=window.fetch; let asked=0; const B=window.AndroidBridge, g=B.httpGet; B.httpGet=(u,...x)=>{if(/vworld|nominatim/.test(u))asked++; return g.call(B,u,...x);}; const out=[]; for(const t of ['34.9300,128.0800','우리 갯바위 (34.93, 128.08)','감성돔 자리 34.9300,128.0800 경남 사천시 서금동 101-1']){const R=await __QA.shareLocate(t); out.push([R.la,R.lo,R.name,R.src]);} B.httpGet=g; return [out,asked,__QA.shareParse('0800').name,__QA.shareParse('삼천포항').name];}""")
    check('W7 글에 적힌 좌표를 그대로 쓰고, 숫자 조각을 장소 이름으로 찾지 않는다', [x[:2] for x in r[0]] == [[34.93, 128.08]] * 3 and r[0][0][2] == '' and r[0][1][2] == '우리 갯바위' and r[1:] == [0, '', '삼천포항'], r)
    r = page.evaluate("""()=>['북위 35°13′30″ 동경 129°13′40.8″','북위 35.225 동경 129.228','129.228 35.225','35.225, 129.228','N35.225° E129.228°','35도 13분 30초, 129도 13분 40.8초','우럭 35.225 129.228','35.225','139.2 35.2'].map(t=>{const x=__QA.typedCoords(t); return x&&[+x.la.toFixed(3),+x.lo.toFixed(3)];})""")
    check('W8 여러 모양으로 적은 좌표를 읽고, 다른 글이나 나라 밖은 좌표로 보지 않는다', r == [[35.225, 129.228]] * 6 + [None] * 3, r)

    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), q=document.querySelector('#q'), go=async t=>{q.value=t; document.querySelector('#sform').dispatchEvent(new Event('submit',{cancelable:true,bubbles:true})); await w(300);};
      localStorage.setItem('fishmap.favs.v1',JSON.stringify([{name:'내방파제27',lat:34.9,lng:128.1,at:1}])); __QA.showMain('map'); await go('방파제27'); const hit=document.querySelector('#results').innerText.includes('★ 내방파제27');
      __QA.setPref('serverUrl',''); await go(__QA.xferMake({fav:true})); const box=document.querySelector('#xferAsk').style.display; document.querySelector('#xferNo').click(); return [hit,box];}""")
    check('W9 저장한 자리를 이름으로 찾고, 옮기기 링크를 받으면 가져오기를 묻는다', r == [True, 'flex'], r)

    r = page.evaluate("""()=>{const now=Date.now(), H=36e5, T=(...a)=>({ex:a.map(([h,hi])=>({ms:now+h*H,h:1,hi})),unit:1}), mk=skip=>{const t=[],h=[]; for(let m=-120;m<=1200;m+=10){if(skip&&m>60&&m<600)continue; t.push(now+m*6e4); h.push(Math.cos((m-180)/372.5*Math.PI));} return {t,h,unit:1};};
      const n=s=>{const x=__QA.tideNext(s,now); return x&&+((x.ms-now)/H).toFixed(1);}, p=a=>__QA.tidePhaseFrom(a.map(([h,hi])=>({ms:now+h*H,h:1,hi})),now)?.name||null;
      return [n(T([-2,true],[4,false],[10,true])),n(T([-2,true],[10.4,true])),n(mk(false)),n(mk(true)),p([[-3,true],[3,false]]),p([[-6,true],[6.3,true]]),p([[-.2,true],[12,true]])];}""")
    check('W10 만조나 간조를 못 받았으면 그다음 것을 다음 물돌이라 하거나 들물·날물을 말하지 않는다', r == [4, None, 3, None, '중날물', None, '만조 무렵'], r)

    r = page.evaluate("""async()=>{const R=await __QA.shareLocate('포구 https://x.test/?center=35.1,129.1'); return [R.src||'',R.la||0];}""")
    check('W11 링크에 붙은 지도 가운데 좌표는 이름·주소로 못 찾을 때만 쓴다', r in (['글 속 좌표', 35.1], ['장소 이름', r[1]]), r)
    check('W6 화면 오류 없음', not errors, errors)
    browser.close()
