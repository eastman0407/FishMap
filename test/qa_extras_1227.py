"""알림의 같은 자리·재생 중 날씨 경고·비교 날씨·어종 검색·낚시 중 공유·자정을 넘긴 승부시간·손전등 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    r = page.evaluate("""()=>{const n=Date.now(), a={lat:34.925,lng:128.07,name:'가',items:[{id:5,at:n+36e5,ms:n+72e5,kind:'hi',title:'t',text:'x'}]}; AndroidBridge.setPref('alertSet',JSON.stringify(a));
      const near=!!__QA.alertHere(34.925+15/111320,128.07), side=!!__QA.alertHere(34.925+60/111320,128.07); AndroidBridge.setPref('alertSet','null'); return [near,side];}""")
    check('E1 GPS 흔들림만큼은 같은 자리, 60m 옆은 다른 자리로 본다', r == [True, False], r)

    alarms = "JSON.parse(localStorage.getItem('qa:alarms')||'{}')"
    page.locator('#todayAlert').click()
    page.wait_for_timeout(600)
    one = page.evaluate(f'Object.keys({alarms})')
    page.evaluate("()=>{const p=__QA.todayLocation(); __QA.toggleAlert({lat:p.lat+60/111320,lng:p.lng,name:'옆 자리'},__QA.todayData.tide||__QA.TIDE.cur,()=>true)}")
    page.wait_for_timeout(600)
    two = page.evaluate(f"[Object.keys({alarms}),__QA.loadAlert()?.name]")
    check('E2 옆 자리에서 켜면 앞 자리 알림이 새 자리 것으로 바뀐다', len(one) > 0 and len(two[0]) > 0 and two[1] == '옆 자리' and not set(one) & set(two[0]) or two[1] == '옆 자리' and len(two[0]) == len(one), [one, two])

    r = page.evaluate("""async()=>{const g=(la,lo)=>__QA.kmaGrid(la,lo), A={lat:34.925,lng:128.07}, B={lat:34.925,lng:128.115}, a=g(A.lat,A.lng), b=g(B.lat,B.lng);
      const wx=(gr,wav)=>({grid:gr,times:[Date.now()],wav:[wav],pcp:[0],sky:[1],pty:[0],wsp:[2]}), W=__QA.WX; const was=W.data; W.data=wx(a,3.1); __QA.todayData.wx=null; __QA.RAIN.obs=0;
      const wa=await __QA.compareWx(A), wb=await __QA.compareWx(B); W.data=was; return [a.nx!==b.nx||a.ny!==b.ny,wa.wx?.wav[0],wb.wx?.grid?.nx===b.nx&&wb.wx?.wav?.[0]!==3.1||wb.wx===null];}""")
    check('E3 비교하는 자리마다 자기 예보 칸의 날씨를 쓴다', r[0] and r[1] == 3.1 and r[2], r)

    r = page.evaluate("""()=>{const n=Date.now(), x=(wav,wsp,obs)=>({wx:{times:[n,n+72e5*9],wav:[wav,9],wsp:[wsp,9],pcp:[0,0],sky:[1,1],pty:[0,0]},rain:{obs}}); const a=__QA.compareSame([x(2,9,3),x(4,null,null)],[n,n]); return a.map(y=>[y.wx.wav[0],y.wx.wsp[0],y.wx.pcp[0],y.rain.obs]);}""")
    check('E3b 한쪽에만 있는 날씨 항목은 둘 다 빼고 견준다', r == [[2, None, 0, None], [4, None, 0, None]], r)

    page.evaluate("()=>{__QA.showMain('record',true); __QA.fishPickOpen(null,'dex',document.querySelector('#recordPage button'))}")
    page.wait_for_selector('#fpGrid .fpCard')
    page.locator('#fpQ').fill('감성돔')
    page.wait_for_timeout(200)
    on = page.locator('#fpWB .on').count()
    found = page.locator('#fpGrid .fpCard').count()
    hid = not page.locator('#fpWB').is_visible() and not page.locator('#fpTabs').is_visible(); page.locator('#fpQ').fill(''); page.wait_for_timeout(200)
    page.locator('[data-fpwb=b]').click()
    r = [on, found, page.locator('#fpQ').input_value(), page.locator('[data-fpwb=b].on').count(), page.locator('#fpGrid .fpCard').count()]
    check('E4 검색 중에는 분류 줄을 감추고, 지우면 다시 나와 고를 수 있다', hid and r[0] == 0 and r[1] >= 1 and r[2] == '' and r[3] == 1 and r[4] > r[1], r)
    page.evaluate('()=>__onBack()')

    r = page.evaluate("""()=>{const n=Date.now()-864e5, rec=(k,o)=>({t:n-k*36e5,ms:n-k*36e5,fish:'감성돔',lat:34.92,lng:128.07,name:'가',...o}); __QA.saveLog([rec(1,{mul:'한물'}),rec(2,{}),rec(3,{ph0:1,mul:'한물'})]); __QA.renderLog();
      const sum=document.querySelector('#logSum').textContent, before=__QA.loadLog().length; __QA.logImportText('날짜,시각,위도,경도,메모\\n2026-12-01,10:00,34.9,128.0,"첫째\\n2026-12-02,10:00,34.9,128.0,둘째'); return [sum,before,__QA.loadLog().length,document.querySelector('#toast').textContent];}""")
    check('E10 물때를 안 적은 기록은 물때 순위에서 뺀다', '한물 2건' in r[0] and 'undefined' not in r[0], r[0])
    check('E11 따옴표가 덜 닫힌 표는 읽지 않고 기록을 그대로 둔다', r[1] == r[2] == 3 and '읽지 못했어요' in r[3], r[1:])
    r = page.evaluate("""()=>{const t=__QA.loadLog().at(-1).t, li=()=>document.querySelector(`#logList li[data-t="${t}"]`); let L=li(); L.querySelector('[data-edit]').click(); L=li(); const hint=!!L.querySelector('.phHint'); L._ph=null; L.querySelector('[data-esave]').click(); return [hint,__QA.loadLog().find(x=>x.t===t).ph0??null];}""")
    check('E12 사진을 지우고 저장하면 사진이 있었다는 표시도 사라진다', r == [True, None], r)
    r = page.evaluate("""()=>{const u=document.querySelector('#urlIn'), o=document.querySelector('#testOut'), c=document.querySelector('#divfChk'), s=document.querySelector('#sumMap'); o.textContent='성공'; u.dispatchEvent(new Event('input')); const a=o.textContent, b=s.textContent; c.click(); const d=s.textContent; c.click(); return [a,b!==d||d];}""")
    check('E13 요청 주소를 고치면 앞 시험 결과가 지워지고, 흐름 보정을 바꾸면 켜진 수가 바로 바뀐다', r[0] == '' and r[1] is True, r)

    r = page.evaluate("""()=>{const T=__QA.THEME; __QA.setNight(true); const b=document.querySelector('#torchBtn'), a=!b.hidden; window.__torchIs(true); __QA.fishSessionFake?.(); T.torch=true; T.night=false; __torchIs(true); const kept=!b.hidden; __torchIs(false); const gone=b.hidden; __QA.setNight(false); return [a,kept,gone];}""")
    check('E5 켜진 손전등 단추는 밤낚시를 꺼도 남고, 끄면 사라진다', r == [True, True, True], r)

    page.evaluate("()=>{__QA.showMain('today')}")
    start_fishing(page)
    page.evaluate("()=>{__QA.shareIn('34.90123, 128.05321')}")
    page.get_by_role('button', name='지도에서 열기').click()
    page.wait_for_timeout(400)
    r = page.evaluate("[document.body.dataset.main,[...document.querySelectorAll('#toast button')].map(b=>b.textContent),document.querySelector('#toast').style.display]")
    check("E6 낚시 중 받은 공유 위치도 '옮겨 찍기'를 할 수 있다", r[0] == 'map' and '옮겨 찍기' in r[1] and r[2] == 'block', r)
    page.close()

    page = open_page(browser, [], errors)
    r = page.evaluate("""()=>{const D=864e5, d=__QA.tideDay(), now=Date.now(), W=54e5, ms=now-36e5, mk=(a,w)=>({d:a,ex:[],wins:w}); const y=mk(d-D,[{s:ms-W,t:ms+W,x:{ms,hi:true}},{s:d-D,t:d-D+2*W,x:{ms:d-D+W}}]), t=mk(d,[{s:now+36e5,t:now+36e5+2*W,x:{ms:now+36e5+W}}]), days=[y,t];
      __QA.daySpill(days,t); const n=t.wins.length; __QA.daySpill(days,t); __QA.daySpill(days,y); return [n,t.wins.length,t.wins[0].x.ms===ms,y.wins.length];}""")
    check('E7 아직 끝나지 않은 어젯밤 승부시간이 오늘 칸에 한 번만 들어간다', r == [2, 2, True, 2], r)

    r = page.evaluate("""async()=>{__QA.showMain('map'); const W=__QA.WX, was=W.data, t0=__QA.t0(), T=[...Array(48)].map((_,i)=>t0+i*36e5); const g=__QA.kmaGrid(34.92,128.07); const from=Math.floor(__QA.tMin()/60);
      const D=W.data={grid:g,times:T,wav:T.map((_,i)=>i>from+1?2.6:.4),pcp:T.map(()=>0),sky:T.map(()=>1),pty:T.map(()=>0),wsp:T.map(()=>2)}; __QA.updateWxChip(); const b=document.querySelector('#mapWxWarning'), a=b.hidden; __QA.NOWF.on=false; __QA.setPlaying(true); const end=performance.now()+90000; while(b.hidden&&performance.now()<end){W.data=D; await new Promise(r=>setTimeout(r,100));} const m=__QA.tMin(); __QA.setPlaying(false); const out=[a,b.hidden,m>from*60+60]; W.data=was; return out;}""")
    check('E8 재생하다 파도가 높은 시각이 되면 경고가 나타난다', r == [True, False, True], r)
    check('E9 화면 오류 없음', not errors, errors)
    browser.close()
