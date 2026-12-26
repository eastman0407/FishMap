"""물 차오름 경고(위치·조석·진동), 추천 조건, 7일 예보, 위성 수온, 재생, 단위 바꾸기의 예외 상황."""
import json
import sys
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])

results = []


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


HOOK = r"""
(()=>{const si=window.setInterval; window.__iv=[]; window.setInterval=(f,d,...a)=>{if(d===30000)window.__iv.push(f); return si(f,d,...a);};
 const each=f=>{for(const a of gps.active.values())f(a);}; window.__err=c=>each(a=>a.bad({code:c}));
 window.__fix=(la,lo,ac)=>each(a=>a.ok({coords:{latitude:la,longitude:lo,accuracy:ac},timestamp:Date.now()}));
 window.__tick=()=>window.__iv.forEach(f=>f());})();
"""
RISE_SET = r"""(st)=>{const now=Date.now(),t=[],h=[]; for(let k=-18;k<=40;k++){t.push(now+k*600000);h.push(.8+.5*k/6);}
  __QA.TIDE.cur={ser:{t,h,unit:1,at:now},st:st||{n:'삼천포',c:'X'},k:0}; window.__riseBuzz=0; __QA.RISE.done.clear(); __QA.RISE.later.clear(); __QA.RISE.rung.clear();}"""
A, B = (34.9204, 128.0703), (34.9202, 128.0703)
with sync_playwright() as pw:
    br = launch_chromium(pw)
    errs = []

    def opened(prefs='', now=START):
        page = br.new_page(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, timezone_id='Asia/Seoul', locale='ko-KR')
        page.set_default_timeout(8000)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.set_fixed_time(now)
        page.add_init_script(HOOK + BRIDGE.replace('__MOCK__', MOCK_URL) + "delete AndroidBridge.vibrate;" + prefs)
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
        page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
        page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
        page.goto(APP_URL)
        page.wait_for_timeout(700)
        page.locator('[data-main-tab=map]').click()
        return page

    warn = lambda p: p.locator('#riseWarn').is_visible() or p.locator('#riseBand').is_visible() or p.locator('#risePill').is_visible()

    # 1. 물 차오름 경고 (물높이는 아래 RISE_SET의 값만 쓴다: 진짜 예보가 늦게 와서 바꾸지 않게 막는다)
    page = opened('window.noTide=true;')
    page.evaluate(RISE_SET)
    page.evaluate(f"__QA.ROCK.data=[[{A[0]},{A[1]},1,-1.0]]; __QA.followStart(true)")
    page.evaluate(f"__fix({A[0]-.0001},{A[1]},400)")
    check('1-1 오차 400m 위치로는 50m 안 바위를 판단하지 않는다', not warn(page) and page.evaluate("__QA.RISE.pos===null"))
    page.evaluate(f"__fix({A[0]-.0001},{A[1]},15)")
    buzz = page.evaluate("window.__riseBuzz")
    check('1-2 정확한 위치가 오면 경고와 진동', page.locator('#riseWarn').is_visible() and buzz == 1, buzz)
    shore = page.locator('#riseShore').inner_text()
    check('1-3 들어온 길로 나오라는 말이 늘 먼저 보인다', '들어온 길로 바로 나오세요' in shore.split('\n')[0], shore)
    page.evaluate(f"__fix({A[0]-.0001},{A[1]},600)")
    check('1-4 뒤이어 부정확한 위치가 와도 경고를 지우지 않는다', page.locator('#riseWarn').is_visible())
    # 확인하기 전에 더 일찍 잠기는 다른 바위로 바뀜
    page.evaluate(f"__QA.ROCK.data=[[{A[0]},{A[1]},1,-1.0],[{B[0]},{B[1]},1,-0.9]]")
    page.evaluate(f"__QA.riseCheck({A[0]-.0001},{A[1]},true)")
    b2, key = page.evaluate("[window.__riseBuzz,__QA.RISE.ev.key]")
    page.evaluate(f"__QA.riseCheck({A[0]-.0001},{A[1]},true)")
    b3 = page.evaluate("window.__riseBuzz")
    check('1-5 다른 바위로 바뀌면 다시 울리고, 같은 바위로는 또 울리지 않는다', b2 == 2 and b3 == 2 and key.startswith(f'{B[0]:.5f}'), [b2, b3, key])
    # 잠김 추정이 몇 분 흔들려도 확인한 경고가 다시 울리지 않는다 (예전에는 3시간 단위 반올림 경계에서 다시 울렸다)
    r = page.evaluate(f"""(()=>{{const T=__QA.TIDE.cur.ser, keep=Date.now, base=Math.ceil(keep()/(108e5))*108e5+54e5, out=[]; __QA.RISE.seen.clear();
      for(const off of [-70,-10,50]){{const now=base-20*60000+off*1000; Date.now=()=>now; T.t=[];T.h=[]; for(let k=-18;k<=40;k++){{T.t.push(base+k*600000);T.h.push(1.0+k*.1);}} T.at=now;
        const e=__QA.riseFind({A[0]-.0001},{A[1]},now); out.push(e&&e.key);}} Date.now=keep; return out;}})()""")
    check('1-5b 같은 바위의 잠김 추정이 조금 흔들려도 같은 경고로 본다', r[0] and r[0] == r[1] == r[2], r)
    page.evaluate(RISE_SET); page.evaluate(f"__QA.riseCheck({A[0]-.0001},{A[1]},true)")
    # 길 안내 선택창이 떠 있어도 경고가 맨 위에 보이고 단추가 눌린다
    page.evaluate(f"document.querySelector('#navDlg').showModal(); __QA.riseCheck({A[0]-.0001},{A[1]},true)")
    top = page.evaluate("(()=>{const b=document.querySelector('#riseOk').getBoundingClientRect(), e=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2); return [!document.querySelector('#navDlg').open,!!e&&e.id==='riseOk',document.activeElement.id];})()")
    check('1-5c 길 안내 선택창이 떠 있어도 경고가 맨 위에 뜨고 확인 단추를 누를 수 있다', top[0] and top[1], top)
    # 신호가 끊김
    page.evaluate("__QA.RISE.ev.shore={m:120,dir:'북'}; __err(3)")
    page.evaluate("__tick()")
    check('1-6b 위치를 잃으면 뭍의 방향은 지우고 들어온 길만 안내한다', page.locator('#riseShore').inner_text().strip().endswith('들어온 길로 바로 나오세요'), page.locator('#riseShore').inner_text())
    check('1-6 GPS가 끊겨도 뜬 경고는 잠길 시각까지 남는다', warn(page) and page.evaluate("__QA.RISE.pos===null"))
    page.evaluate("__QA.RISE.ev.ms=Date.now()-1; __tick()")
    check('1-7 잠길 시각이 지나면 내려간다', not warn(page))
    page.close()

    page = opened('window.noTide=true;')
    page.evaluate(RISE_SET)
    page.evaluate(f"__QA.followStart(true); __fix({A[0]-.0001},{A[1]},15); __QA.ROCK.data=[[{A[0]},{A[1]},1,-1.0]]; __QA.RISE.at=Date.now()-11*60000; __tick()")
    check('1-8 10분 넘게 새 위치가 없으면 그 자리로 새 경고를 켜지 않는다', not warn(page) and page.evaluate("__QA.RISE.pos===null"))
    page.evaluate(f"__fix({A[0]-.0001},{A[1]},15); __fix({A[0]+.01},{A[1]},150)")
    check('1-8b 부정확해도 자리를 옮긴 것이 확실하면 앞 자리로 판단하지 않는다', page.evaluate("__QA.RISE.pos===null"))
    page.evaluate("__err(1)")
    check('1-9 권한이 거절되면 따라가기가 꺼진다', page.evaluate("__QA.FOLLOW_SET().on") is False)
    page.close()

    page = opened('window.noTide=true;')
    page.evaluate(RISE_SET)
    far, close = page.evaluate(f"""[[37.45,126.6],[{A[0]}+.02,{A[1]}]].map(([la,lo])=>{{const t=__QA.TIDE.cur; t.la=la; t.lo=lo; return __QA.riseTide({A[0]},{A[1]},Date.now())===t;}})""")
    check('1-10 멀리 있는 바다의 조석으로는 판단하지 않고, 10km 안이면 쓴다', close and not far, [far, close])
    # 받아 둔 조석이 6시간을 넘겨도 경고는 뜨고, 오래된 예보라고 적는다
    page.evaluate(RISE_SET)
    page.evaluate(f"__QA.TIDE.cur.ser.at=Date.now()-8*36e5; __QA.ROCK.data=[[{A[0]},{A[1]},1,-1.0]]; __QA.followStart(true); __fix({A[0]-.0001},{A[1]},15)")
    est = page.locator('#riseEst').inner_text()
    check('1-11 신호가 없어 8시간 전에 받은 예보로도 경고하고, 언제 받았는지 적는다', page.locator('#riseWarn').is_visible() and '8시간 전에 받은' in est, est)
    page.close()

    # 받는 방식이 바뀌는 사이: 정밀 조위 ↔ 관측소
    page = opened()
    page.wait_for_timeout(1500)
    r = page.evaluate("""()=>{const la=34.92,lo=128.07,now=Date.now(),t=[],h=[]; for(let k=-18;k<=40;k++){t.push(now+k*600000);h.push(1);}
      __QA.setPref('tideMode','auto'); const mk=(st,at)=>({st,ser:{t,h,unit:1,at},k:0}), T=__QA.TIDE, out=[]; const keep=T.cur;
      __QA.TB.bad=now; const obs=mk(__QA.nearestStation(la,lo),now-6e5); __QA.TB.bad=0; const bed=mk(__QA.nearestStation(la,lo),now-12e5);
      const put=(m,d)=>{T.cur=m; __QA.fishData.tide=d; __QA.fishData.gpsTide=null;}, p={lat:la,lng:lo};
      out.push(!obs.st.bed&&bed.st.bed===true);
      put(obs,null); __QA.TB.bad=0;   out.push(__QA.fishTideAt(p,now)===obs, __QA.tideWanted(obs,la,lo,now)===true);
      put(bed,null); __QA.TB.bad=now; out.push(__QA.fishTideAt(p,now)===bed, __QA.tideWanted(bed,la,lo,now)===true);
      put(obs,bed);  __QA.TB.bad=0;   out.push(__QA.fishTideAt(p,now)===bed);
      put(obs,bed);  __QA.TB.bad=now; out.push(__QA.fishTideAt(p,now)===obs);
      put(bed,null); out.push(__QA.fishTideAt({lat:35.1,lng:129.03},now)===null);
      put(keep,null); __QA.TB.bad=0; return out;}""")
    check('1-12 받는 방식이 바뀌어도 이 자리 조석은 계속 쓰고, 다른 바다의 것은 쓰지 않는다', all(r) and len(r) == 8, r)
    # 멀리 옮긴 뒤 못 받으면 앞 바다의 조석을 지운다
    r = page.evaluate("""async()=>{const T=__QA.TIDE, w=ms=>new Promise(r=>setTimeout(r,ms)), get=AndroidBridge.httpGet; for(let k=0;k<40&&!T.cur;k++)await w(100);
      if(!T.cur)return 'no tide'; const first=T.cur; AndroidBridge.httpGet=(u,id)=>setTimeout(()=>window.__nativeCb(id,-1,'x'),2); T.series.clear();
      first.la+=.05; first.st={...first.st,c:'다른 칸'}; await __QA.tideEnsure(); const near=T.cur===first; first.la+=2; await __QA.tideEnsure(); const out=[near,T.cur,T.err]; AndroidBridge.httpGet=get; return out;}""")
    check('1-13 가까이 옮기면 받아 둔 조석을 두고, 20km 넘게 옮겨 못 받으면 지우고 알린다', r[0] is True and r[1] is None and '못했어요' in r[2], r)
    page.close()
    page = opened()

    # 2. 7일 예보: 먼저 연 뒤 늦게 온 날씨
    r = page.evaluate("""async()=>{const p={lat:34.92,lng:128.07,name:'실안'}, keep=__QA.WX.data; __QA.WX.data=null;
      const a=await __QA.weekLoad(p); if(!a)return 'no tide'; const first=a.c.wx; const wx={grid:__QA.kmaGrid(p.lat,p.lng),times:[Date.now()],wav:[1.2]}; __QA.WX.data=wx;
      const b=await __QA.weekLoad(p); __QA.WX.data=keep; return [first===null||first!==wx, b===a, b.c.wx===wx];}""")
    check('2-1 7일 예보를 다시 열면 그사이 받은 날씨가 나온다', r == [True, True, True], r)
    # 3. 추천: 조석을 못 받은 것은 기억하지 않는다
    r = page.evaluate("""async()=>{const code='DT_0061', day=__QA.tideDay()+3*864e5, get=AndroidBridge.httpGet; let n=0;
      __QA.TB.bad=Date.now(); __QA.TIDE.series.clear(); __QA.REC.ex=new Map();
      AndroidBridge.httpGet=(u,id,m)=>{n++; setTimeout(()=>window.__nativeCb(id,-1,'x'),2);};
      const a=await __QA.recStationWins(code,day), n1=n; AndroidBridge.httpGet=get; const saved=__QA.REC.ex.size;
      let m=0; AndroidBridge.httpGet=function(...x){m++; return get.apply(AndroidBridge,x);}; __QA.TIDE.series.clear(); await __QA.recStationWins(code,day); AndroidBridge.httpGet=get; return [a.length,n1>0,saved,m>0];}""")
    check('3-1 인터넷이 끊겨 못 받은 조석은 기억하지 않고 다시 받는다', r == [0, True, 0, True], r)
    r = page.evaluate("""async()=>{const day=__QA.tideDay(), now=Date.now(); __QA.REC.ex=new Map([['T|'+day,[{ms:now-3*36e5,s:now-4.5*36e5,t:now-1.5*36e5},{ms:now+36e5,s:now-.5*36e5,t:now+2.5*36e5}]]]);
      return (await __QA.recStationWins('T',day)).length;}""")
    check('3-2 기억해 둔 오늘 승부 시간도 지난 것은 뺀다', r == 1, r)
    a = page.evaluate("__QA.recCond()")
    page.evaluate("__QA.setPref('recKm','10')")
    check('3-3 계산 중 조건이 바뀐 것을 알아챈다', a != page.evaluate("__QA.recCond()"))
    page.close()

    # 하루를 못 받은 조석: 앞뒤 날을 이어 거짓 물높이를 만들지 않는다
    page = opened()
    r = page.evaluate("""async()=>{const get=AndroidBridge.httpGet, d0=__QA.tideDay(), D=864e5; __QA.TIDE.series.clear();
      const ymd=ms=>new Date(ms+9*36e5).toISOString().slice(0,10).replaceAll('-',''), miss=ymd(d0+D);
      AndroidBridge.httpGet=function(u,id,m){if(u.includes('tideFcstHghLw')&&u.includes('reqDate='+miss)){setTimeout(()=>window.__nativeCb(id,-1,'x'),2);return;} return get.call(AndroidBridge,u,id,m);};
      const s=await __QA.tideSeries('DT_0061',d0,0), noon=D/2; const a=[!!s.part,__QA.tideAtMs(s,d0+noon)!=null,__QA.tideAtMs(s,d0+D+noon)===null];
      __QA.REC.ex=new Map(); await __QA.recStationWins('DT_0061',d0+D); a.push(__QA.REC.ex.size===0);
      AndroidBridge.httpGet=get; await __QA.recStationWins('DT_0061',d0+D); a.push(__QA.REC.ex.size===1); return a;}""")
    check('3-4 못 받은 날의 물높이는 비우고, 일부만 받은 승부 시간은 기억하지 않는다', r == [True] * 5, r)
    # 금지 구역 경계와 시행일
    r = page.evaluate("""()=>{const keep=__QA.BAN.data, z={k:'해상',n:'시험',p:[[35,129],[35.01,129],[35.01,129.01],[35,129.01]]}; __QA.BAN.data={zones:[z]};
      const n=(a,b)=>__QA.banMatches(a,b).length, out=[n(35,129),n(35.01,129.01),n(35.005,129),n(35.005,129.005),n(35.005,128.9998),n(35.0102,129.005)]; __QA.BAN.data=keep; return out;}""")
    check('3-5 금지 구역의 꼭짓점·변 위도 구역으로 알리고 20m 밖은 아니다', r == [1, 1, 1, 1, 0, 0], r)
    # 주소: 실패를 기억하지 않는다
    r = page.evaluate("""async()=>{const get=AndroidBridge.httpGet; let n=0, ok=false; __QA.setPref('vworldKey','시험');
      AndroidBridge.httpGet=(u,id)=>{if(u.includes('vworld'))n++; setTimeout(()=>window.__nativeCb(id,ok?200:-1,ok?JSON.stringify({response:{status:'OK',result:[{type:'parcel',text:'실안동 1'}]}}):'x'),2);};
      const a=await __QA.addrOf(34.9,128.1); ok=true; const b=await __QA.addrOf(34.9,128.1), c=await __QA.addrOf(34.9,128.1); AndroidBridge.httpGet=get; __QA.setPref('vworldKey',''); return [a,b&&b.parcel,n];}""")
    check('3-6 주소를 못 받았으면 다시 열 때 또 묻고, 받은 것은 기억한다', r == [None, '실안동 1', 2], r)
    # 물때 방식을 바꾸면 이미 연 7일 예보의 이름도 바뀐다
    r = page.evaluate("""async()=>{const p={lat:34.92,lng:128.07,name:'실안'}, a=await __QA.weekLoad(p), nm=()=>a.days.map(d=>d.md.name).join(); const x=nm();
      document.querySelector('#mulSeg [data-m="7"]').click(); const y=nm(); document.querySelector('#mulSeg [data-m="8"]').click(); return [x!==y,nm()===x];}""")
    check('3-7 물때 방식을 바꾸면 이미 연 7일 예보의 물때 이름도 바뀐다', r == [True, True], r)
    page.close()

    # 4. 위성 수온: 끄고 다시 켠 뒤 늦게 온 앞 응답
    page = opened()
    r = page.evaluate("""async()=>{const get=AndroidBridge.httpGet, hold=[]; AndroidBridge.httpGet=function(u,id,m){if(/sst/i.test(u)){hold.push(id);return;} return get.call(AndroidBridge,u,id,m);};
      const body=v=>JSON.stringify({table:{columnNames:['time','latitude','longitude','analysed_sst'],rows:[['2026-12-06T09:00:00Z',34.9,128.0,v],['2026-12-06T09:00:00Z',34.9,128.1,v+1],['2026-12-06T09:00:00Z',35.0,128.0,v],['2026-12-06T09:00:00Z',35.0,128.1,v+1]]}});
      const w=ms=>new Promise(r=>setTimeout(r,ms)); __QA.sstSet(true); await w(60); const first=hold.length; __QA.sstSet(false); __QA.sstSet(true); await w(60);
      window.__nativeCb(hold[0],200,body(5)); await w(120); const stale=!!__QA.SST.g; const second=hold.length;
      for(let k=0,i=1;k<40&&!__QA.SST.g;k++){while(i<hold.length)window.__nativeCb(hold[i++],200,body(15)); await w(60);} const g=__QA.SST.g?__QA.SST.g.mn:[__QA.SST.err,__QA.SST.on,__QA.SST.busy,hold.length]; __QA.sstSet(false); for(let k=0;k<40&&__QA.SST.busy;k++){hold.forEach(i=>window.__nativeCb(i,200,body(15))); await w(60);} AndroidBridge.httpGet=get; return [first,stale,second>first,g];}""")
    check('4-1 껐다 켠 뒤 늦게 온 앞 응답은 버리고 새로 받은 것을 그린다', r == [1, False, True, 15], r)

    page.wait_for_timeout(1500)   # 켜고 1.2초 뒤 수온을 되살리는 동작과 겹치지 않게
    r = page.evaluate("""async()=>{const get=AndroidBridge.httpGet, hold=[]; AndroidBridge.httpGet=function(u,id,m){if(/sst/i.test(u)){hold.push(id);return;} return get.call(AndroidBridge,u,id,m);};
      const body=v=>JSON.stringify({table:{columnNames:['time','latitude','longitude','analysed_sst'],rows:[['2026-12-06T09:00:00Z',34.9,128.0,v],['2026-12-06T09:00:00Z',34.9,128.1,v+1],['2026-12-06T09:00:00Z',35.0,128.0,v],['2026-12-06T09:00:00Z',35.0,128.1,v+1]]}});
      const w=ms=>new Promise(r=>setTimeout(r,ms)), m=__QA.map, gb=m.getBounds; for(let k=0;k<100&&__QA.SST.busy;k++)await w(60); __QA.sstSet(true); await w(60); m.fire('moveend'); const still=!!__QA.SST.again;
      const B=gb.call(m), s=B.getSouth()+2, n=B.getNorth()+2, e=B.getEast(), x=B.getWest(); m.getBounds=()=>({getSouth:()=>s,getNorth:()=>n,getEast:()=>e,getWest:()=>x,pad(){return this;},contains:()=>true});
      __QA.SST.again=false; m.dispatchMoved?.(); m.fire('moveend'); window.__nativeCb(hold[0],200,body(5)); await w(150); const stale=!!__QA.SST.g, asked=hold.length; m.getBounds=gb; __QA.sstSet(false); AndroidBridge.httpGet=get; return [still,stale,asked>1];}""")
    check('4-2 지도를 옮기자마자 온 앞 화면의 수온은 버리고 새 화면 것을 묻는다', r == [False, False, True], r)

    # 5. 재생이 끝에 닿으면 막대도 끝에 닿는다
    end = page.evaluate("__QA.TR()[1]")
    bad = []
    for k in range(4):
        page.evaluate(f"__QA.setT({end}-{2+k*.5})")
        page.evaluate("document.querySelector('#play').click()")
        page.wait_for_timeout(450)
        v = page.evaluate("[+document.querySelector('#slider').value,__QA.tMin()]")
        if v[0] != end or v[1] != end:
            bad.append([k, v])
    check('5-1 재생이 끝나면 시간 막대가 마지막 칸에 닿는다', not bad, [end, bad])

    # 6. 추천 카드가 열린 채 유속 단위를 바꿈
    page.evaluate("""()=>{const c=__QA.map.getCenter(), n=Date.now(); __QA.pinPop({la:c.lat,lo:c.lng,dong:'삼천포',score:.7,best:{sp:1,f:1,w:{s:n,t:n+5400000,ms:n+2700000,hi:true}}},0,{n:'삼천포'});}""")
    n0 = len(errs)
    page.evaluate("()=>{const s=document.querySelector('#currentDisplayUnit'); s.value='km/h'; s.dispatchEvent(new Event('change'))}")
    page.wait_for_timeout(100)
    t = page.locator('#pinPop [data-spd]').inner_text()
    check('6-1 열린 추천 카드도 새 단위로 바뀌고 오류가 없다', 'km/h' in t and len(errs) == n0, [t, errs[n0:]])
    page.close()
    check('7 스크립트 오류 없음', not errs, errs[:3])
    # 8. 320폭·큰 글씨에서도 설정의 '키 보기' 단추가 화면 안에 있어 누를 수 있다
    page = opened()
    page.set_viewport_size({'width': 320, 'height': 640})
    page.evaluate("()=>{document.documentElement.style.setProperty('--fs','1.3'); document.querySelector('#todaySettings').click(); document.querySelectorAll('#setPanel details').forEach(d=>d.open=true)}")
    page.wait_for_timeout(600)
    eyes = page.evaluate("()=>[...document.querySelectorAll('#setPanel [data-eye]')].map(e=>{const r=e.getBoundingClientRect(); return [e.dataset.eye,Math.round(r.right),Math.round(r.width)]})")
    check('8 작은 폰·큰 글씨에서 키 보기 단추 3개가 화면 안', len(eyes) == 3 and all(r <= 320 and w >= 44 for _, r, w in eyes), eyes)
    page.close()
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
