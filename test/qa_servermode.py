"""중계 서버로 바뀐 뒤의 동작 (2026-12-27): 내 키 대체 경로, 관측소 위치 묶음, 늦게 받은 관측값, 옛 저장본, 설정·처음 안내."""
import os
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
STATIONS = (Path(__file__).resolve().parents[1] / 'app/src/main/assets/stations.json').read_text(encoding='utf-8')

NGET = """async ([key,code,http])=>{const B=window.AndroidBridge, get=B.httpGet, seen=[];
  B.httpGet=(u,id,m)=>{if(!u.includes('/x/y')){if(!u.startsWith('https://srv.test'))return get.call(B,u,id,m); setTimeout(()=>window.__nativeCb(id,500,''),1); return;} seen.push(u.startsWith('https://srv.test')?'서버':'직접'); setTimeout(()=>window.__nativeCb(id,u.startsWith('https://srv.test')?http:200,JSON.stringify({response:{header:{resultCode:u.startsWith('https://srv.test')?code:'00'}}})),1);};
  const old=B.getPref('serverUrl'); B.setPref('serverUrl','https://srv.test');
  const r=await __QA.nget('https://apis.data.go.kr/x/y?serviceKey='+key+'&type=json',0); B.httpGet=get; B.setPref('serverUrl',old); window.__stale=r.stale; return [seen,r.status];}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.wait_for_timeout(1500)
    ask = lambda *a: page.evaluate(NGET, list(a))
    check('V1 서버가 정상이면 서버만 부른다', ask('mine', '00', 200) == [['서버'], 200])
    check('V2 자료 없음(03)은 정상 답이라 다시 묻지 않는다', ask('mine', '03', 200)[0] == ['서버'])
    r = [ask('mine', '22', 200), ask('mine', '00', 502)]
    check('V3 서버가 원본 오류를 전하거나 실패하면 내 키로 직접 받는다', all(x == [['서버', '직접'], 200] for x in r), r)
    r = [ask('server', '22', 200), ask('server', '00', 502)]
    check('V4 내 키가 없으면 원본을 부르지 않는다', all(x[0] == ['서버'] for x in r), r)

    r = [ask('mine', '00', -1), ask('mine', '00', 200), ask('server', '00', 200), ask('mine', '00', 200)]
    check('V4k 서버에 연결이 안 되면 1분 동안 내 키로 먼저 묻고, 서버가 답하면 바로 서버로 돌아간다',
          [x[0] for x in r] == [['서버', '직접'], ['직접'], ['서버'], ['서버']], r)

    page.evaluate('__QA.NET.staleMin=0')
    r = [ask('mine', '00', 1500), page.evaluate('__stale'), ask('server', '00', 1500), page.evaluate('__stale')]
    check('V4b 서버가 원본 장애로 옛 저장본을 주면 내 키가 있을 때만 직접 받아 본다', r == [[['서버', '직접'], 200], 0, [['서버'], 200], 500], r)

    check('V4c 바람·조석의 옛 저장본은 조류 예보의 나이로 세지 않는다', page.evaluate('__QA.NET.staleMin') == 0)
    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet, R=__QA.ROMS, out=[], b={w:120.1,e:120.15,s:30.1,n:30.15}; let mode='busy', n=0;
      const rows=(d,c)=>Array.from({length:c},(_,j)=>j+(c<300?300:0)).map(i=>({lat:'30.11',lot:'120.11',predcDt:new Date(Date.UTC(2026,11,d,i%178)).toISOString().slice(0,19).replace('T',' '),crsp:'10',crdir:'90'}));
      B.httpGet=(u,id,m)=>{if(!u.includes('GetRomsApiService'))return get.call(B,u,id,m); n++; const p=+/pageNo=(\\d+)/.exec(u)[1];
        const ok=(d,c)=>JSON.stringify({header:{resultCode:'00'},body:{totalCount:356,items:{item:rows(d,c)}}});
        const a=mode==='busy'?[429,'{"error":"한도"}']:mode==='old'?[1500,ok(27,p===1?300:56)]:[200,p===1?ok(mode==='mix'&&n===1?26:27,300):ok(27,56)]; setTimeout(()=>window.__nativeCb(id,a[0],a[1]),0);};
      const run=async(k)=>{n=0; R.mem.delete(k); try{const a=await R.loadCell(k,b,20); return [a.length,n,!!R.stat[k]?.retried];}catch(e){return String(e.message);}};
      const was=R.run; R.run=0; __QA.NET.staleMin=0; out.push(await run('t1'),R.mem.has('t1')); mode='mix'; out.push(await run('t2')); mode='ok'; out.push(await run('t3'),__QA.NET.staleMin); mode='old'; out.push(await run('t4'),__QA.NET.staleMin);
      for(const k of ['t1','t2','t3','t4'])R.mem.delete(k); R.run=was; __QA.NET.staleMin=0; B.httpGet=get; return out;}""")
    check('V4d 한도·혼잡 답을 자료 없음으로 기억하지 않는다', '429' in str(r[0]) and r[1] is False, r[:2])
    check('V4e 쪽마다 예보 회차가 다르면 한 번 새로 받고, 같으면 그대로 쓴다', r[2] == [356, 4, True] and r[3] == [356, 2, False], r[2:4])
    check('V4f 조류 예보가 옛 저장본이면 그 나이를 센다', r[4] == 0 and r[6] == 500, r[4:])

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet, R=__QA.ROMS, old=B.getPref('serverUrl'), key=B.getPref('dataKey'), b={w:120.1,e:120.15,s:30.1,n:30.15}, run0=R.run; let mode='ok', seen=[];
      const rows=(a,c)=>Array.from({length:c},(_,j)=>j+a).map(i=>({lat:'30.11',lot:'120.11',predcDt:new Date(Date.UTC(2026,11,27,i%178)).toISOString().slice(0,19).replace('T',' '),crsp:'10',crdir:'90'}));
      const pg=p=>({header:{resultCode:'00'},body:{totalCount:356,items:{item:p===1?rows(0,300):rows(300,56)}}});
      B.httpGet=(u,id,m)=>{if(!u.includes('30.15'))return get.call(B,u,id,m); const z=u.includes('/bundle/'), srv=u.startsWith('https://srv.test'); seen.push(z?'묶음':srv?'쪽':'직접');
        const a=z?{ok:[200,{pages:[pg(1),pg(2)]}],none:[404,{error:'x'}],busy:[503,{error:'x'}],off:[-1,'x'],old:[1500,{pages:[pg(1),pg(2)]}],land:[200,{pages:[{header:{resultCode:'03'}}]}]}[mode]:[200,pg(+/pageNo=(\\d+)/.exec(u)[1])];
        setTimeout(()=>window.__nativeCb(id,a[0],JSON.stringify(a[1])),0);};
      const go=async(m,k='')=>{mode=m; seen=[]; R.run=0; R.noBundle=''; R.bundleAt=0; __QA.RELAY.until=0; __QA.NET.staleMin=0; B.setPref('dataKey',k); B.setPref('serverUrl','https://srv.test'); R.mem.delete('z'); let n; try{n=(await R.loadCell('z',b,20)).length;}catch(e){n=String(e.message);} return [n,seen.join('·'),__QA.NET.staleMin];};
      const out={ok:await go('ok'),none:await go('none'),busy:await go('busy'),off:await go('off'),old:await go('old'),oldMine:await go('old','mine'),land:await go('land')};
      mode='none'; R.noBundle=''; R.bundleAt=0; seen=[]; for(const k of ['z1','z2']){await R.loadCell(k,b,20); R.mem.delete(k);} out.once=seen.filter(x=>x==='묶음').length;
      R.mem.delete('z'); R.run=run0; R.noBundle=''; R.bundleAt=0; __QA.RELAY.until=0; __QA.NET.staleMin=0; B.httpGet=get; B.setPref('serverUrl',old); B.setPref('dataKey',key); return out;}""")
    check('V4g 서버에는 한 칸을 한 번만 묻는다', r['ok'] == [356, '묶음', 0], r['ok'])
    check('V4h 묶음이 없는 서버·연결 실패면 쪽마다 묻고, 없는 서버에는 다시 묶음을 묻지 않는다', r['none'] == r['off'] == [356, '묶음·쪽·쪽', 0] and r['once'] == 1, r)
    check('V4i 묶음이 바쁘다고 해도 쪽마다 받아 둔 것을 쓰고, 육지 칸은 빈 칸으로 다룬다', r['busy'] == [356, '묶음·쪽·쪽', 0] and r['land'][0] == 0, [r['busy'], r['land']])
    check('V4j 옛 저장본이면 그 나이를 세고, 내 키가 있으면 새것을 받아 본다', r['old'] == [356, '묶음', 500] and r['oldMine'][0] == 356 and '쪽' in r['oldMine'][1], [r['old'], r['oldMine']])

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet; let now=0, peak=0, n=0;
      B.httpGet=(u,id,m)=>{if(!u.includes('ZZ_0001'))return get.call(B,u,id,m); n++; now++; peak=Math.max(peak,now); const d=/reqDate=(\\d{8})/.exec(u)[1], day=d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6), wait=80-n*15;
        const items=u.includes('crntFcst')?[0,6,12,18].map(h=>({lat:'34.9',predcDt:day+' '+String(h).padStart(2,'0')+':00',crdir:'90',crsp:String(h+1)})):[[1,3,300],[2,9,50],[3,15,310],[4,21,60]].map(([s,h,v])=>({lat:'34.9',predcDt:day+' '+String(h).padStart(2,'0')+':00',predcTdlvVl:v,extrSe:s}));
        setTimeout(()=>{now--; window.__nativeCb(id,200,JSON.stringify({header:{resultCode:'00'},body:{items:{item:items}}}));},wait);};
      const c=await __QA.cfSeries('ZZ_0001'), p1=peak, n1=n; if(!c){B.httpGet=get; return ['null',p1,n1,__QA.CF?.last,String(__QA.cfSeries)];} now=peak=n=0; const t=await __QA.tideSeries('ZZ_0001'); B.httpGet=get;
      const up=a=>a.every((x,i)=>!i||x>a[i-1]); return [p1,n1,c.t.length,up(c.t),peak,n,t.ex.length,up(t.t)];}""")
    check('V4k 여러 날의 조류·조석은 함께 묻고, 답이 뒤섞여 와도 시간 순서대로 쓴다', r[0] != 'null' and r[:4] == [4, 4, 16, True] and r[4] == r[5] >= 4 and r[6] == 4 * r[5] and r[7], r)

    page.route('**/stations.json', lambda rt: rt.fulfill(status=200, content_type='application/json', body=STATIONS))
    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet; let n=0; __QA.stationReset(); for(const k of ['dtSt1','tideSt2','cfSt1'])B.setPref(k,'');
      __QA.DTO.st=__QA.TIDE.st=__QA.CF.st=null; B.httpGet=(u,id,m)=>{if(/numOfRows=1&/.test(u))n++; return get.call(B,u,id,m);};
      const a=[await __QA.dtStations(),await __QA.tideStations(true),await __QA.loadStations()].map(x=>x?x.length:0); B.httpGet=get; return [a,n];}""")
    check('V5 새로 깐 앱도 관측소를 하나씩 묻지 않고 위치를 안다', r[0][0] >= 40 and r[0][1] >= 150 and r[0][2] >= 200 and r[1] == 0, r)
    r = page.evaluate("()=>{const t=__QA.TIDE.st, f=t.find(s=>s.c==='DT_0061'); return [f&&f.la,f&&f.lo,t.every(s=>s.la>32&&s.la<39.5&&s.lo>123&&s.lo<132.5&&s.n)]}")
    check('V6 삼천포 위치가 맞고 모두 우리 바다 안', r[0] and abs(r[0]-34.92) < .05 and abs(r[1]-128.07) < .05 and r[2], r)

    OBS = """async hours=>{const B=window.AndroidBridge, get=B.httpGet, s=__QA.DTO.st.find(x=>x.c==='DT_0061')||__QA.DTO.st[0], p=n=>String(n).padStart(2,'0');
      const now=Date.now(), rows=[...Array(30)].map((_,i)=>{const d=new Date(now-(i*60+10)*60e3+9*3600e3); return {obsvtrNm:s.n,lat:s.la,lot:s.lo,obsrvnDt:`${d.getUTCFullYear()}-${p(d.getUTCMonth()+1)}-${p(d.getUTCDate())} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}`,wtem:String(10+i*.1),atmpr:String(1000+i)};});
      B.httpGet=(u,id)=>setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:rows},totalCount:30}}})),2);
      const t=now-hours*3600e3; __QA.saveLog([{t,lat:s.la,lng:s.lo,name:'시험',sp:0.2}]); await __QA.obsResume(); B.httpGet=get; const r=__QA.loadLog()[0]; __QA.saveLog([]); return [r.obsWt??null,r.pa??null,r.dpa??null];}"""
    r = page.evaluate(OBS, 5.17)
    check('V7 관측값을 못 받은 히트는 나중에 그 시각의 수온·기압으로 채운다', r == [10.5, 1005, -3], r)
    r = page.evaluate(OBS, 26)
    check('V8 하루가 지난 히트는 지금 값으로 채우지 않는다', r == [None, None, None], r)

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, get=B.httpGet; const b={s:34.9,n:34.95,w:128.0,e:128.05}, out=[];
      for(const [k,code] of [['tnew',2000060],['told',1500]]){B.httpGet=(u,id)=>setTimeout(()=>window.__nativeCb(id,code,JSON.stringify({response:{header:{resultCode:'03'}}})),1);
        const f=__QA.ROMS.fetchCell; __QA.ROMS.fetchCell=async()=>({all:[{lat:34.9,lon:128,x:1}],total:1,pages:1,cached:true,ageMin:code===1500?500:60,urls:[]}); const rev=__QA.ROMS.memRev, got=await __QA.ROMS.loadCell(k,b,1); __QA.ROMS.fetchCell=f; if(!got||got.length!==1||__QA.ROMS.memRev===rev)out.push('받은 칸을 돌려주지 않음');
        const c=__QA.ROMS.mem.get(k); out.push([Math.round(c.ttl/60000),!!c.old]);}
      B.httpGet=get; window.dispatchEvent(new Event('online')); out.push([__QA.ROMS.mem.get('tnew').at>0,__QA.ROMS.mem.get('told').at===0]); for(const k of ['tnew','told'])__QA.ROMS.mem.delete(k); return out;}""")
    check('V9 저장본은 받은 때부터 6시간만 쓰고, 끊긴 동안의 옛 저장본은 연결되면 다시 받는다', r == [[300, False], [10, True], [True, True]], r)

    r = page.evaluate('''()=>{const B=window.AndroidBridge, d=new Date(); d.setHours(0,0,0,0); const a=d.getTime(), H=3600e3, now=Date.now(), g={nx:80,ny:71}; B.setPref('rainMem','{}');
      const hrs=[...Array(24)].map((_,i)=>a+i*H), past=hrs.filter(t=>t<=now).length;
      __QA.rainKeep({grid:g,times:hrs,pcp:hrs.map(()=>2)});
      const later={grid:g,times:hrs.filter(t=>t>now),pcp:hrs.filter(t=>t>now).map(()=>2)};
      return [__QA.rainToday(later),past*2,__QA.rainToday({grid:g,times:hrs,pcp:hrs.map(()=>2)}),__QA.rainToday({grid:{nx:1,ny:1},times:[],pcp:[]})];}''')
    check('V9b 새 예보에서 빠진 오늘 앞 시각의 비도 세고, 두 번 세거나 다른 칸 것을 쓰지 않는다', r[0] == r[1] == r[2] and r[3] == 0, r)
    r = page.evaluate('''async()=>{const B=window.AndroidBridge, get=B.httpGet, RD=Date, day=new RD(); day.setHours(0,0,0,0); const a=day.getTime(), H=3600e3, D=24*H, p=n=>String(n).padStart(2,'0');
      const [la,lo]=[34.92,128.07], out=[], ds=t=>{const x=new RD(t); return `${x.getFullYear()}-${p(x.getMonth()+1)}-${p(x.getDate())}`;};
      const at=ms=>{window.Date=class extends RD{constructor(...v){v.length?super(...v):super(ms);} static now(){return ms;}};};
      B.httpGet=(u,id)=>setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:[{tm:ds(a-3*D)+' 05:00',rn:'7'},{tm:ds(a-2*D)+' 05:00',rn:'5'}]}}}})),1);
      for(const mem of [false,true]){B.setPref('rainMem','{}'); if(mem){at(a-D+10*H); __QA.rainKeep({grid:__QA.kmaGrid(la,lo),times:[a-D+9*H,a-D+15*H],pcp:[3,1]});}
        at(a+1*H); const s={obs:null}; await __QA.rainEnsure(la,lo,s); out.push([s.obs,s.days]); if(mem){at(a-D+10*H); __QA.rainKeep({grid:__QA.kmaGrid(la,lo+.1),times:[a-D+9*H],pcp:[8]}); at(a+1*H); await __QA.rainEnsure(la,lo+.1,s); out.push([s.obs,s.days]);} window.Date=RD;}
      B.httpGet=get; B.setPref('rainMem','{}'); return out;}''')
    check('V9c 자정부터 11시까지는 어제 받아 둔 예보 비와 그제 관측을 더한다', r == [[12, '그제·그끄제'], [9, '어제(예보)·그제'], [13, '어제(예보)·그제']], r)

    r = page.evaluate('''async()=>{const B=window.AndroidBridge, get=B.httpGet, Q=__QA, p=n=>String(n).padStart(2,'0'); const mode=B.getPref('tideMode'); B.setPref('tideMode','auto'); Q.TB.bad=0; Q.TB.none.clear(); let land=0;
      B.httpGet=(u,id,m)=>{const q=new URL(u).searchParams, day=q.get('reqDate'); let it=null, code='00';
        if(/tidebed/i.test(u)){ if(+q.get('lat')>35.4){code='10';land++;} else it=[...Array(144)].map((_,i)=>({slctdDt:`${day.slice(0,4)}-${day.slice(4,6)}-${day.slice(6)} ${p(i/6|0)}:${p(i%6*10)}`,slctdHgt:String(150+100*Math.sin(i/12)),lat:'34.92',lot:'128.07',obsvtrNm:'삼천포'})); }
        else if(/tideFcstHghLw/.test(u))it=[['05:00',250,1],['11:00',50,2],['17:00',250,3],['23:00',50,4]].map(([h,v,s])=>({lat:'35.0',lot:'127.7',obsvtrNm:'시험',predcDt:`${day.slice(0,4)}-${day.slice(4,6)}-${day.slice(6)} ${h}`,predcTdlvVl:String(v),extrSe:String(s)}));
        else return get.call(B,u,id,m);
        setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({response:{header:{resultCode:code},body:it?{items:{item:it},totalCount:it.length}:{}}})),1);};
      const d=new Date(); d.setHours(0,0,0,0); const d0=d.getTime(), now=[Date.now()];
      const a=await Q.tideGet(35.5,127.6,d0,0,now), n1=land, b=await Q.tideGet(34.92,128.07,d0,0,now), c=await Q.tideGet(35.5,127.6,d0,0,now);
      if(!a||!b||!c)return ['빔',!!a,!!b,!!c,Q.TIDE.st&&Q.TIDE.st.length,[...Q.TIDE.fail.entries()].slice(0,3),[...Q.TB.none.keys()],land,Q.TB.last]; const out=[!!a&&!a.st.bed,Q.tbUse(),!!b&&!!b.st.bed,!!c&&!c.st.bed,n1>0,land===n1,Q.nearestStation(35.5,127.6).c===a.st.c]; const st=Q.TIDE.st; Q.TIDE.st=null; Q.stationReset(); const f=window.fetch; window.fetch=()=>Promise.reject(new Error('x')); const w=await Promise.race([Q.tideStations(),new Promise(r=>setTimeout(()=>r('늦음'),1500))]); out.push(Array.isArray(w)&&!!Q.nearestStation(34.92,128.07).bed&&!!Q.nearestStation(35.5,127.6)); window.fetch=f; Q.stationReset(); Q.TIDE.st=st; B.httpGet=get; B.setPref('tideMode',mode); Q.TB.none.clear(); return out;}''')
    check('V9d 정밀 조위가 없는 자리를 봐도 그 자리만 관측소로 바꾸고 다른 바다의 정밀 조위는 그대로 쓴다', r == [True]*8, r)

    r = page.evaluate('''()=>{const R=__QA.RD, m=__QA.map||_map, k={empty:R.empty,failed:R.failed,loading:R.loading,staleMin:R.staleMin,pts:R.pts}, t=()=>{__QA.updateBadge(); return document.querySelector('.samplebadge').textContent;}, out=[];
      R.loading=false; R.staleMin=0; R.failed=[]; R.empty=true; out.push(__QA.viewFlow(),t()); R.failed=['x']; out.push(t());
      const cp=m.containerPointToLatLng; m.containerPointToLatLng=()=>({lat:36.4,lng:128.4});   // 예보가 없는 뭍 한가운데를 보는 셈
      R.loading=false; R.staleMin=0; R.empty=true; R.failed=[]; out.push(__QA.viewFlow(),t()); R.loading=false; R.failed=['x']; out.push(t());
      m.containerPointToLatLng=cp; Object.assign(R,k); return out;}''')
    check('V9e 흐름선이 보이는 화면을 예보 없음이라 하지 않고, 못 받은 것과 없는 것을 구분한다', r[0] is True and '예보 없음' != r[1] and '1칸 못 받음' in r[2] and r[3:] == [False, '예보 없음', '예보 못 받음'], r)

    page.evaluate("document.querySelector('#setBtn').click()")
    page.evaluate("document.querySelector('#grpKey').open=true")
    page.wait_for_timeout(300)
    if os.environ.get('SHOT'): (page.evaluate("document.querySelector('#onbAgain').scrollIntoView()"), page.wait_for_timeout(300), page.screenshot(path=os.environ['SHOT']))
    r = page.evaluate("[document.querySelector('.keyFree').innerText,document.querySelector('#sumKey').textContent,document.querySelector('#xfKey').checked,document.querySelector('#xfFav').checked]")
    check('V10 설정이 키 없이 쓸 수 있다고 알리고, 옮기기 링크에 키를 저절로 넣지 않는다', '키 없이' in r[0] and r[1] == '내 키 있음' and r[2:] == [False, True], r)
    box = page.locator('#onbAgain').bounding_box()
    page.locator('#onbAgain').click()
    page.wait_for_timeout(400)
    r = page.evaluate("[document.body.dataset.main,document.querySelector('#onb').hidden,document.querySelector('#setPanel').classList.contains('show'),document.querySelector('#onb').innerText]")
    check('V11 처음 안내를 설정에서 다시 볼 수 있다', r[:3] == ['map', False, False] and '설정에 키' not in r[3] and box['height'] >= 44, [r, box])
    page.locator('#onbX').click()
    check('V12 안내를 닫으면 다시 저절로 뜨지 않게 적는다', page.evaluate("[document.querySelector('#onb').hidden,window.AndroidBridge.getPref('onbSeen')]") == [True, '1'])
    check('V13 화면 오류 없음', not errors, errors)
    browser.close()
