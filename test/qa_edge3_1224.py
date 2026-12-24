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
  __QA.TIDE.cur={ser:{t,h,unit:1,at:now},st:st||{n:'삼천포',c:'X'},k:0}; window.__riseBuzz=0; __QA.RISE.ack=''; __QA.RISE.rung.clear();}"""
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
    # 신호가 끊김
    page.evaluate("__err(3)")
    page.evaluate("__tick()")
    check('1-6 GPS가 끊겨도 뜬 경고는 잠길 시각까지 남는다', warn(page) and page.evaluate("__QA.RISE.pos===null"))
    page.evaluate("__QA.RISE.ev.ms=Date.now()-1; __tick()")
    check('1-7 잠길 시각이 지나면 내려간다', not warn(page))
    page.close()

    page = opened('window.noTide=true;')
    page.evaluate(RISE_SET)
    page.evaluate(f"__QA.followStart(true); __fix({A[0]-.0001},{A[1]},15); __QA.ROCK.data=[[{A[0]},{A[1]},1,-1.0]]; __QA.RISE.at=Date.now()-11*60000; __tick()")
    check('1-8 10분 넘게 새 위치가 없으면 그 자리로 새 경고를 켜지 않는다', not warn(page) and page.evaluate("__QA.RISE.pos===null"))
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

    # 4. 위성 수온: 끄고 다시 켠 뒤 늦게 온 앞 응답
    page = opened()
    r = page.evaluate("""async()=>{const get=AndroidBridge.httpGet, hold=[]; AndroidBridge.httpGet=function(u,id,m){if(/sst/i.test(u)){hold.push(id);return;} return get.call(AndroidBridge,u,id,m);};
      const body=v=>JSON.stringify({table:{columnNames:['time','latitude','longitude','analysed_sst'],rows:[['2026-12-06T09:00:00Z',34.9,128.0,v],['2026-12-06T09:00:00Z',34.9,128.1,v+1],['2026-12-06T09:00:00Z',35.0,128.0,v],['2026-12-06T09:00:00Z',35.0,128.1,v+1]]}});
      const w=ms=>new Promise(r=>setTimeout(r,ms)); __QA.sstSet(true); await w(60); const first=hold.length; __QA.sstSet(false); __QA.sstSet(true); await w(60);
      window.__nativeCb(hold[0],200,body(5)); await w(120); const stale=!!__QA.SST.g; const second=hold.length;
      for(let k=0,i=1;k<40&&!__QA.SST.g;k++){while(i<hold.length)window.__nativeCb(hold[i++],200,body(15)); await w(60);} const g=__QA.SST.g?__QA.SST.g.mn:[__QA.SST.err,__QA.SST.on,__QA.SST.busy,hold.length]; __QA.sstSet(false); AndroidBridge.httpGet=get; return [first,stale,second>first,g];}""")
    check('4-1 껐다 켠 뒤 늦게 온 앞 응답은 버리고 새로 받은 것을 그린다', r == [1, False, True, 15], r)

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
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
