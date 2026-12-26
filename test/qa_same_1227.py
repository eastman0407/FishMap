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
    check('W6 화면 오류 없음', not errors, errors)
    browser.close()
