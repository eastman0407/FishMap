"""조석을 받는 길(늦은 응답·일부 실패·저장본·동시 요청), 달력 날씨, 작은 지도, 바닥 수심, 표·백업 되살리기의 예외 상황."""
import sys
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])

results = []


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:500]}", flush=True)


# 조석 두 방식의 가짜 서버. __net.bed/obs(날짜)=>'ok'|'no', code=돌려줄 상태(1000+분 = 인터넷이 없어 읽은 저장본), hold=붙잡아 두기
HOOK = r"""
(()=>{const si=window.setInterval; window.__iv60=[]; window.setInterval=(f,d,...a)=>{if(d===60000)window.__iv60.push(f); return si(f,d,...a);};
 const p2=v=>String(v).padStart(2,'0'), P=12.42*3600e3, H=t=>150+100*Math.cos(2*Math.PI*t/P), fmt=t=>{const d=new Date(t+9*3600e3);return `${d.getUTCFullYear()}-${p2(d.getUTCMonth()+1)}-${p2(d.getUTCDate())} ${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`;};
 const N=window.__net={on:false,log:[],held:[],hold:false,code:200,bed:()=>'ok',obs:()=>'ok',real:null};
 const no=JSON.stringify({response:{header:{resultCode:'03'}}}), ok=items=>JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:items},totalCount:items.length}}});
 N.body=u=>{const q=new URL(u).searchParams, rd=q.get('reqDate'), d0=Date.UTC(+rd.slice(0,4),+rd.slice(4,6)-1,+rd.slice(6,8))-9*3600e3;
   if(u.includes('/tidebed/')){if(N.bed(d0)!=='ok')return no; const it=[]; for(let m=0;m<1440;m+=10)it.push({slctdDt:fmt(d0+m*60000),slctdHgt:H(d0+m*60000).toFixed(1),obsvtrNm:'시험기준항',lat:'34.92',lot:'128.07'}); return ok(it);}
   if(q.get('obsCode')!=='DT_0061'||N.obs(d0)!=='ok')return no; const it=[]; for(let k=Math.floor(d0/P*2)-1;k*P/2<d0+864e5;k++){const t=k*P/2; if(t>=d0)it.push({obsvtrNm:'삼천포',lat:'34.9250',lot:'128.0700',predcDt:fmt(t),predcTdlvVl:H(t).toFixed(1),extrSe:k%2?'2':'1'});} return ok(it);};
 N.free=()=>{const h=N.held; N.held=[]; N.hold=false; h.forEach(f=>f());};
 N.install=()=>{N.real=AndroidBridge.httpGet; AndroidBridge.httpGet=function(u,id,m){if(!/tidebed|tideFcstHghLw/i.test(u))return N.real.call(AndroidBridge,u,id,m);
   N.log.push(u); const go=()=>{const b=N.body(u); setTimeout(()=>window.__nativeCb(id,N.code<0?-1:N.code,N.code<0?'x':b),1);}; N.hold?N.held.push(go):go();};};
 window.__reset=mode=>{const T=__QA.TIDE; T.series.clear(); T.fail.clear(); T.fly.clear(); T.cur=null; T.st=[{c:'DT_0061',la:34.925,lo:128.07,n:'삼천포'}]; T.gen++; __QA.TB.bad=0; __QA.TB.meta.clear(); __QA.setPref('tideMode',mode);
   Object.assign(N,{log:[],held:[],hold:false,code:200,bed:()=>'ok',obs:()=>'ok'});};
 window.__w=ms=>new Promise(r=>setTimeout(r,ms));
})();
"""
SAMCHEONPO = '34.92,128.07'
with sync_playwright() as pw:
    br = launch_chromium(pw)
    errs = []

    def opened(prefs='', now=START, real=False):
        page = br.new_page(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, timezone_id='Asia/Seoul', locale='ko-KR')
        page.set_default_timeout(8000)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.set_fixed_time(now)
        page.add_init_script(HOOK + BRIDGE.replace('__MOCK__', MOCK_URL) + "delete AndroidBridge.vibrate;" + prefs)
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        if not real:   # 작은 지도는 진짜 지도 부품으로 잰다(시험용 모형에는 표시를 바꾸는 기능이 없다)
            page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
        page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
        page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
        page.goto(APP_URL)
        page.wait_for_timeout(1500)
        page.evaluate("__net.install()")
        page.locator('[data-main-tab=map]').click()
        return page

    page = opened()
    # 1. 늦게 온 응답
    r = page.evaluate("""async()=>{__reset('auto'); __net.hold=true; const p=__QA.tideGet(34.92,128.07,__QA.tideDay(),0,[Date.now()]); await __w(30); __QA.setPref('tideMode','hl'); __net.free(); const t=await p;
      return [t.st.c.startsWith('TB'),!!t.st.bed,!!t.ser.bed,t.st.n];}""")
    check('1-1 받는 사이 방식을 바꿔도 정밀 조위에 관측소 이름을 붙이지 않는다', r == [True, True, True, '시험기준항'], r)
    r = page.evaluate("""async()=>{__reset('auto'); __net.hold=true; __QA.tideEnsure(); await __w(30); const c=document.querySelector('#tbChk'); c.checked=false; c.onchange(); __net.free();
      for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); await __w(200); const a=__QA.TIDE.cur; c.checked=true; c.onchange(); for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); const b=__QA.TIDE.cur; return [a&&a.st.c,b&&b.st.c.slice(0,2)];}""")
    check('1-2 받는 중에 설정에서 방식을 바꾸면 늦은 답은 버리고 새 방식으로 다시 받는다', r == ['DT_0061', 'TB'], r)

    r = page.evaluate("""async()=>{__reset('auto'); const m=__QA.map, was=m.getCenter(), seen=[]; __net.hold=true; m._c={lat:34.92,lng:128.07}; __QA.tideEnsure(); await __w(30); m._c={lat:36.5,lng:126.3}; __net.free();
      for(let k=0;k<80;k++){if(__QA.TIDE.cur)seen.push(__QA.TIDE.cur.la); await __w(15);} const c=__QA.TIDE.cur; m._c=was; return [seen.includes(34.92),c&&c.la];}""")
    check('1-3 받는 중에 먼 바다로 옮기면 앞 바다의 물높이를 새 바다에 쓰지 않고 새로 받는다', r == [False, 36.5], r)

    # 2. 정밀 조위에서 오늘만 못 받음
    r = page.evaluate("""async()=>{__reset('auto'); const day=__QA.tideDay(), now=Date.now(); __net.bed=d=>d===day?'no':'ok'; const t=await __QA.tideGet(34.92,128.07,day,0,[now,now+18e5]);
      __net.obs=()=>'no'; __QA.TIDE.series.delete('DT_0061'); for(const k of [...__QA.TIDE.series.keys()])if(k.startsWith('DT'))__QA.TIDE.series.delete(k); const u=await __QA.tideGet(34.92,128.07,day,0,[now,now+18e5]);
      return [t.st.c,__QA.tideAtMs(t.ser,now)!=null,t.want===u.st.c,u.st.c.slice(0,2),!!u.ser.part];}""")
    check('2-1 정밀 조위에 오늘이 비면 관측소 것을 쓰고, 그것도 없으면 받은 날만이라도 쓴다', r == ['DT_0061', True, True, 'TB', True], r)
    r = page.evaluate("""async()=>{__reset('auto'); const day=__QA.tideDay(); __net.bed=d=>d===day?'no':'ok'; __QA.tideEnsure(); for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); await __w(60); const n=__net.log.length, a=__QA.TIDE.cur;
      for(let k=0;k<5;k++){await __QA.tideEnsure(); await __w(10);} return [a.st.c,__net.log.length-n,__QA.TIDE.cur===a];}""")
    check('2-2 관측소 것으로 대신한 뒤 지도를 움직여도 되풀이해 묻지 않는다', r == ['DT_0061', 0, True], r)

    # 3. 인터넷이 없어 읽은 저장본
    r = page.evaluate("""async()=>{const out=[]; for(const mode of ['hl','auto']){__reset(mode); __net.code=1000+480; const t=await __QA.tideGet(34.92,128.07,__QA.tideDay(),0,[Date.now()]), h=(Date.now()-__QA.serGot(t.ser))/36e5;
      out.push(Math.round(h*10)/10,Date.now()-t.ser.at<1000,__QA.tideDue(t.ser),__QA.tideDue(t.ser,Date.now()+11*6e4));} return out;}""")
    check('3-1 저장본으로 읽은 조석은 처음 받은 때를 기억하고, 10분 뒤부터 다시 받아 본다', r == [8, True, False, True] * 2, r)
    r = page.evaluate("""async()=>{__reset('hl'); const t=await __QA.tideGet(34.92,128.07,__QA.tideDay(),0,[Date.now()]), n=Date.now(); return [0,299,301].map(m=>__QA.tideDue(t.ser,n+m*6e4));}""")
    check('3-2 새로 받은 조석은 5시간이 지나야 다시 받는다', r == [False, False, True], r)

    # 4. 확인한 바위로 돌아옴 (물높이는 만든 값)
    page.evaluate("""()=>{__reset('hl'); __net.obs=()=>'no'; const now=Date.now(),t=[],h=[]; for(let k=-18;k<=40;k++){t.push(now+k*6e5);h.push(.8+.5*k/6);}
      __QA.TIDE.cur={ser:{t,h,unit:1,at:now},st:{n:'삼천포',c:'DT_0061'},k:0}; window.__riseBuzz=0; __QA.ROCK.data=[[34.9204,128.0703,1,-1.0],[34.9304,128.0703,1,-1.05]]; __QA.followStart(true);}""")
    fix = lambda la: page.evaluate(f"()=>{{for(const a of gps.active.values())a.ok({{coords:{{latitude:{la},longitude:128.0703,accuracy:10}},timestamp:Date.now()}});}}")
    seen = []
    for la in (34.9204, 34.9304, 34.9204, 34.9304):
        fix(la)
        seen.append([page.evaluate('window.__riseBuzz'), page.locator('#riseWarn').is_visible()])
        if seen[-1][1]:
            page.locator('#riseOk').click()
    check('4-1 두 바위를 차례로 확인한 뒤 돌아와도 큰 경고와 진동이 되풀이되지 않는다', seen == [[1, True], [2, True], [2, False], [2, False]], seen)
    check('4-2 돌아온 바위의 작은 경고 띠는 계속 보인다', page.locator('#riseBand').is_visible() or page.locator('#risePill').is_visible())
    page.evaluate("()=>{__QA.ROCK.data=[]; __QA.riseCheck(34.92,128.07,true);}")

    # 5. 금지 구역 경계 (앱에 든 자료 그대로)
    r = page.evaluate("""async()=>{const j=await fetch('banzones.json').then(r=>r.json()), keep=__QA.BAN.data; __QA.BAN.data=j; const bad=[]; let n=0; const M=111320;
      for(const z of j.zones){if(!z.p?.length||z.k==='어항점')continue; const w=z.p.reduce((a,b)=>b[1]<a[1]?b:a), e=z.p.reduce((a,b)=>b[1]>a[1]?b:a), kx=M*Math.cos(w[0]*Math.PI/180);
        for(const [q,s] of [[w,-1],[e,1]]){n++; if(!__QA.banMatches(q[0],q[1]+s*.95/kx).includes(z))bad.push(z.n);} } __QA.BAN.data=keep; return [n,bad.slice(0,5),bad.length];}""")
    check('5-1 모든 금지 구역의 동·서 끝 0.95m 밖에서도 구역으로 알린다', r[0] > 40 and r[2] == 0, r)

    # 6. 가운데 날이 빠진 조석
    r = page.evaluate("""async()=>{__reset('hl'); const D=864e5, day=__QA.tideDay(); __net.obs=d=>d===day+D?'no':'ok'; const t=await __QA.tideGet(34.92,128.07,day,0,[Date.now()]), ex=t.ser.ex, k=ex.findIndex((e,i)=>i&&e.ms-ex[i-1].ms>16*36e5), a=ex[k-1], b=ex[k];
      const near=(x,y)=>x!=null&&Math.abs(x-y)<.011, mid=__QA.tideAtMs(t.ser,(a.ms+b.ms)/2);
      const days=__QA.planDays(ex.map(e=>({...e,h:e.h/100})),day,3,34.92,128.07);
      const s={t:[],h:[],unit:1}; for(let m=0;m<=1440;m+=10)if(m<=360||m>=720){s.t.push(day+m*6e4);s.h.push(Math.sin(m/200));}
      const svg=__QA.todayPlot(s,day,[],null,null), g=__QA.logGraphSvg({ser:s,d0:day},{t:day+36e5});
      const xs=(svg.match(/points="([^"]+)"/g)||[]).map(p=>p.match(/[\\d.]+,/g).map(parseFloat));
      return [near(__QA.tideAtMs(t.ser,a.ms),a.h/100),near(__QA.tideAtMs(t.ser,b.ms),b.h/100),mid===null,days[1].rg==null,xs.length,xs.every(l=>l.every((x,i)=>!i||x-l[i-1]<15)),(g.match(/class="ln" d="([^"]+)"/)[1].match(/M/g)||[]).length];}""")
    check('6-1 빠진 날 바로 앞뒤 만조·간조 값은 살리고, 사이는 비우며, 그날 조차를 지어내지 않고, 곡선도 두 토막으로 그린다', r == [True, True, True, True, 2, True, 2], r)

    # 7. 동시 요청과 되풀이 실패
    r = page.evaluate("""async()=>{__reset('hl'); const d=__QA.tideDay(), a=await Promise.all([1,2,3].map(()=>__QA.tideSeries('DT_0061',d,0))); return [__net.log.length,new Set(__net.log).size,a[0]===a[1]&&a[1]===a[2]];}""")
    check('7-1 같은 조석을 셋이 함께 물어도 날짜마다 한 번만 받는다', r == [4, 4, True], r)
    r = page.evaluate("""async()=>{__reset('hl'); __net.code=-1; const out=[]; for(let k=0;k<6;k++){__QA.map._c={lat:34.92+k*.001,lng:128.07}; await __QA.tideEnsure(); await __w(20);} out.push(__net.log.length);
      __net.code=200; for(const f of __iv60)f(); await __w(120); out.push(__net.log.length,!!__QA.TIDE.cur); window.dispatchEvent(new Event('online')); for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); out.push(!!__QA.TIDE.cur); return out;}""")
    check('7-2 받지 못하는 동안 지도를 움직여도 1분 안에는 되풀이하지 않고, 인터넷이 돌아오면 바로 받는다', r == [4, 4, False, True], r)
    page.evaluate("async()=>{__reset('hl'); __net.code=-1; __QA.tideEnsure(); await __w(150); __net.code=200;}")
    page.clock.set_fixed_time(START + timedelta(minutes=2))
    r = page.evaluate("""async()=>{const a=!!__QA.TIDE.cur; for(const f of __iv60)f(); for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); const n=__net.log.length; for(const f of __iv60)f(); await __w(100); return [a,!!__QA.TIDE.cur,__net.log.length-n];}""")
    check('7-3 화면을 가만히 두어도 잠시 뒤 다시 받고, 받은 뒤에는 더 묻지 않는다', r == [False, True, 0], r)
    page.clock.set_fixed_time(START)

    # 8. 출조 달력의 바람은 달력 기준 자리의 것
    r = page.evaluate("""async()=>{const now=Date.now(), T=[...Array(60)].map((_,k)=>now+(k-3)*36e5), mk=(la,lo,w)=>({grid:__QA.kmaGrid(la,lo),times:T,u:T.map(()=>w),v:T.map(()=>0)}), keep=__QA.WIND.data, key=__QA.WIND.key; __QA.WIND.key='';
      __QA.WIND.data=mk(37.45,126.6,19); const c=__QA.planWx({la:34.92,lo:128.07}); const a=c.wind==null||c.wind!==__QA.WIND.data; __QA.WIND.data=mk(34.92,128.07,7); const b=__QA.planWx({la:34.92,lo:128.07}).wind===__QA.WIND.data; __QA.WIND.data=keep; __QA.WIND.key=key; return [a,b];}""")
    check('8-1 다른 지역에서 받은 바람을 달력 자리의 바람으로 쓰지 않는다', r == [True, True], r)

    # 10. 7일 예보를 처음 여는데 정밀 조위만 실패
    r = page.evaluate("""async()=>{__reset('auto'); __net.bed=()=>'no'; __QA.WEEK.cache.clear(); const w=await __QA.weekLoad({lat:34.92,lng:128.07,name:'실안'}); return [w&&w.st.c,w&&w.days.length];}""")
    check('10-1 정밀 조위가 안 되면 7일 예보도 처음부터 관측소 방식으로 보여 준다', r == ['DT_0061', 21], r)

    # 13. 표(CSV) 되살리기
    r = page.evaluate("""()=>{const H='날짜,시각,위도,경도,장소\\n', row=(d,t,a,o)=>`${d},${t},${a},${o},실안\\n`, good=row('2026-12-01','06:30','34.9','128.0');
      const one=x=>{const o=__QA.logParse(H+good+x); return [o.length,o.skipped];}; const all=(()=>{try{__QA.logParse(H+row('2100-02-31','25:00','999','127'));return '받음';}catch(e){return e.message;}})();
      return [one(row('2026-02-31','06:00','34.9','128')),one(row('2026-12-01','25:00','34.9','128')),one(row('2026-12-01','06:61','34.9','128')),one(row('2026-12-01','06:00','999','128')),one(row('2026-12-01','06:00','34.9','-999')),one(row('2150-12-01','06:00','34.9','128')),one(row('2024-02-29','23:59','34.9','128')),all,new Date(__QA.logParse(H+good)[0].t).toISOString()];}""")
    check('13-1 없는 날짜·시각과 지도 밖 좌표는 건너뛴 줄로 세고, 윤일은 받는다', r == [[1, 1]] * 6 + [[2, 0], '읽을 기록이 없음', '2026-11-30T21:30:00.000Z'], r)

    # 14. 백업을 되살리다 설정 저장이 실패
    r = page.evaluate("""()=>{const L='fishmap.log.v1', was=JSON.stringify([{t:1,lat:34.9,lng:128,name:'앞'}]); localStorage.setItem(L,was); __QA.setPref('fontScale','m'); __QA.setPref('theme','dark'); const sp=AndroidBridge.setPref; let msg='';
      AndroidBridge.setPref=function(k,v){if(k==='fontScale'&&v==='l')throw new Error('QuotaExceeded'); return sp.call(AndroidBridge,k,v);};
      try{__QA.bakApply({records:new Map([[L,[{t:2,lat:34.9,lng:128,name:'뒤'}]]]),prefs:{theme:'light',fontScale:'l'}},'교체');}catch(e){msg=e.message;} AndroidBridge.setPref=sp;
      const out=[msg.includes('저장'),localStorage.getItem(L)===was,AndroidBridge.getPref('theme'),AndroidBridge.getPref('fontScale')]; localStorage.removeItem(L); return out;}""")
    check('14-1 설정 하나라도 못 쓰면 되살리기를 실패로 알리고 기록과 설정을 앞 상태로 되돌린다', r == [True, True, 'dark', 'm'], r)
    page.close()

    # 11·12. 낚시 중 작은 지도와 바닥 수심
    page = opened(real=True)
    page.evaluate("__reset('hl')")
    page.locator('[data-main-tab=today]').click()
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.get_by_role('button', name='낚시 시작하기').click()
    page.wait_for_selector('#fishPage')
    page.wait_for_timeout(500)
    r = page.evaluate("""()=>{const F=__QA.FM, ink=()=>{const d=F.cx.getImageData(0,0,F.cv.width,F.cv.height).data; let n=0; for(let i=3;i<d.length;i+=4)if(d[i])n++; return n;}, v={vE:1,vN:0}, at=(la)=>__QA.fishMiniUpdate({lat:la,lng:128.07},v,10);
      at(34.92); const paint=()=>{F.cx.setTransform(1,0,0,1,0,0); F.cx.globalCompositeOperation='source-over'; F.cx.fillStyle='#fff'; F.cx.fillRect(5,5,20,20);};
      paint(); const a=ink()>0; at(34.92012); const b=ink()>0; at(34.925); return [a,b,ink()];}""")
    check('11-1 작은 지도는 자리를 옮기는 즉시 앞 자리의 흐름선을 지운다(13m 흔들림에는 그대로)', r == [True, True, 0], r)
    r = page.evaluate("""()=>{const F=__QA.FOLLOW_SET(), s=__QA.fishSession(), out=[], M=()=>__QA.floorMoved(); s.fl=20; s.fs=1; s.flAt=[s.lat,s.lng]; s.flFar=false; const near={lat:s.lat,lng:s.lng,ac:10}, far={lat:s.lat+.003,lng:s.lng,ac:10};
      F.fix=near; out.push(M()); F.fix={...far,ac:900}; out.push(M()); F.fix=far; out.push(M()); F.fix=null; out.push(M()); F.fix=near; out.push(M()); F.fix=null; out.push(M()); return out;}""")
    check('12-1 옮긴 뒤 GPS가 끊겨도 앞 자리 바닥이 다시 나타나지 않고, 부정확한 위치로는 옮겼다고 하지 않는다', r == [False, False, True, True, False, False], r)
    page.close()

    # 15. 위치 권한을 거절
    page = opened()
    page.evaluate("()=>{navigator.geolocation.getCurrentPosition=(ok,bad)=>bad({code:1}); document.querySelector('#locBtn').click();}")
    page.wait_for_timeout(150)
    t = page.locator('#toast').inner_text()
    check('15-1 앱에서는 브라우저가 아니라 휴대폰 설정의 앱 권한을 안내한다', '휴대폰 설정' in t and '브라우저' not in t, t)
    page.close()
    # ── codex 4차 검토 ──
    page = opened()
    # 16. 백업 되돌리기: 저장 공간이 꽉 찬 채로도 앞 기록을 모두 살린다
    r = page.evaluate("""()=>{const L='fishmap.log.v1', V='fishmap.favs.v1', big=n=>[{t:1,lat:34.9,lng:128,name:'가'.repeat(n)}], keep=[JSON.stringify(big(3000)),JSON.stringify([{lat:34.9,lng:128,name:'나'}])];
      localStorage.setItem(L,keep[0]); localStorage.setItem(V,keep[1]); const set=Storage.prototype.setItem, cap=3400, sp=AndroidBridge.setPref, was=AndroidBridge.getPref('theme');
      Storage.prototype.setItem=function(k,v){if(k===L||k===V){const o=k===L?V:L; if((this.getItem(o)||'').length+v.length>cap)throw new DOMException('full','QuotaExceededError');} return set.call(this,k,v);};
      AndroidBridge.setPref=function(k,v){if(k==='theme'&&v==='light')throw new Error('x'); return sp.call(AndroidBridge,k,v);}; let failed=false;
      try{__QA.bakApply({records:new Map([[L,big(10)],[V,[{lat:35,lng:128,name:'다'.repeat(3000)}]]]),prefs:{theme:'light'}},'교체');}catch(e){failed=true;}
      Storage.prototype.setItem=set; AndroidBridge.setPref=sp; const out=[failed,localStorage.getItem(L)===keep[0],localStorage.getItem(V)===keep[1]]; localStorage.removeItem(L); localStorage.removeItem(V); return out;}""")
    check('16-1 저장 공간이 꽉 차도 되돌리기가 중간에 멈추지 않고 기록과 저장한 자리를 모두 살린다', r == [True, True, True], r)

    # 17. 자정을 넘겨 울리는 알림
    page.clock.set_fixed_time(START.replace(hour=23, minute=0))
    r = page.evaluate("""()=>{const d=new Date(), at=new Date(d.getFullYear(),d.getMonth(),d.getDate()+1,1,30).getTime(); let text=''; const real=AndroidBridge.scheduleAlarm; AndroidBridge.scheduleAlarm=(id,a,t,x)=>{text=x; return 'exact';};
      __QA.scheduleSafetyAlarm({kind:'rock',ms:at,title:'t',text:'본문'},7,Date.now()); AndroidBridge.scheduleAlarm=real; return [text,__QA.rockLeaveText({ms:at},Date.now())];}""")
    check('17-1 밤에 예약한 알림 글에는 내일이라는 말이 없고, 화면에는 그대로 내일이라고 적는다', '내일' not in r[0] and '까지 나오세요' in r[0] and '내일' in r[1], r)
    page.clock.set_fixed_time(START)

    # 18. 응답이 끝나지 않는 서버 (웹판)
    r = page.evaluate("""async()=>{const f=window.fetch, st=window.setTimeout; let sig=null; window.fetch=(u,o)=>{sig=o.signal; return new Promise((_,j)=>sig.addEventListener('abort',()=>j(new DOMException('a','AbortError'))));};
      window.setTimeout=(g,ms,...a)=>st(g,ms===45000?20:ms,...a); const r=await Promise.race([__QA.webGet('https://example.invalid/x',0),new Promise(r=>st(()=>r('멈춤'),3000))]); window.fetch=f; window.setTimeout=st; return [r.status,sig.aborted];}""")
    check('18-1 응답이 끝나지 않으면 45초 뒤 포기해 다음 화면까지 멈추지 않는다', r == [-1, True], r)

    # 19. 정밀 조위 대신 관측소를 쓰는 중
    r = page.evaluate("""()=>{const now=Date.now(), t={want:'TB',retry:now+18e5}; return [__QA.tideStand(t,'TB',now),__QA.tideStand(t,'TB',now+18e5+1),__QA.tideStand(t,'DT',now),__QA.tideStand({want:null,retry:now+1},'TB',now)];}""")
    check('19-1 관측소로 대신한 지 30분이 지나면 정밀 조위를 다시 물어본다', r == [True, False, False, False], r)
    r = page.evaluate("""async()=>{__reset('auto'); __net.hold=true; __QA.tideEnsure(); await __w(30); const c=document.querySelector('#tbChk'); c.checked=false; c.onchange(); c.checked=true; c.onchange(); let n=0; __net.bed=()=>++n<=4?'no':'ok'; __net.free();   /* 앞 방식이 물은 나흘 치만 모두 실패 */
      for(let k=0;k<60&&!__QA.TIDE.cur;k++)await __w(30); return [__QA.TB.bad,__QA.TIDE.cur&&__QA.TIDE.cur.st.c.slice(0,2)];}""")
    check('19-2 방식을 바꾸기 전 요청이 뒤늦게 실패해도 새로 켠 정밀 조위를 끄지 않는다', r == [0, 'TB'], r)

    # 20. 7일 예보와 방식 바꾸기
    r = page.evaluate("""async()=>{__reset('auto'); __QA.WEEK.cache.clear(); const p={lat:34.92,lng:128.07,name:'실안'}, a=await __QA.weekLoad(p); const c=document.querySelector('#tbChk'); c.checked=false; c.onchange(); const b=await __QA.weekLoad(p); c.checked=true; c.onchange(); return [a.st.c.slice(0,2),b.st.c];}""")
    check('20-1 조석 방식을 바꾸면 이미 연 7일 예보도 새 방식으로 다시 만든다', r == ['TB', 'DT_0061'], r)

    # 21. 내일 자료만 비는 관측소의 오늘 추천
    r = page.evaluate("""async()=>{__reset('hl'); __QA.REC.ex=new Map(); const D=864e5, day=__QA.tideDay(); __net.obs=d=>d>day?'no':'ok'; const a=await __QA.recStationWins('DT_0061',day); __net.obs=d=>d===day?'no':'ok'; __QA.TIDE.series.clear(); __QA.REC.ex=new Map(); const b=await __QA.recStationWins('DT_0061',day); return [a.length>0,a.ok,!!b.ok];}""")
    check('21-1 내일 자료만 비면 오늘 추천을 되풀이해 만들지 않고, 오늘이 비면 다시 만든다', r == [True, True, False], r)

    # 22. 알림 권한이 막힌 폰
    r = page.evaluate("""()=>{const P=AndroidBridge.notifyPrep, out=[]; window.__opened=0; AndroidBridge.openNotifySettings=()=>{window.__opened++;}; AndroidBridge.notifyPrep=()=>'asked'; const now=Date.now(), tide={ser:{t:[now,now+36e5],h:[1,2],unit:1,at:now},st:{n:'삼천포',c:'X'}};
      __QA.toggleAlert({lat:34.92,lng:128.07,name:'실안'},tide,()=>true); window.__safetyPermissionResult(false); const t=document.querySelector('#toast'); out.push(t.innerText.includes('알림이 꺼져'),t.querySelector('.undo')?.textContent); t.querySelector('.undo')?.click(); out.push(window.__opened); AndroidBridge.notifyPrep=P; return out;}""")
    check('22-1 권한을 거절하면(권한 창이 더 뜨지 않는 폰 포함) 알림 설정을 여는 단추를 준다', r == [True, '설정 열기', 1], r)

    # 23. 저장한 자리 잇달아 지우기
    page.evaluate("()=>{const t=document.querySelector('#toast'); t.style.display='none'; t.removeAttribute('data-fav-undo'); __QA.saveFavs(['가','나','다','라'].map((n,i)=>({lat:34.9+i*.01,lng:128,name:n}))); document.querySelector('#mapFavBtn').click();}")
    page.wait_for_timeout(300)
    names = "__QA.loadFavs().map(f=>f.name).join('')"
    for name in ('나', '다'):
        page.evaluate(f"()=>{{const i=__QA.loadFavs().findIndex(f=>f.name==='{name}'), row=document.querySelector('#favList .fav[data-i=\"'+i+'\"]'); row.querySelector('.favMore').click(); row.querySelector('[data-del]').click();}}")
    left, msg = page.evaluate(names), page.locator('#toast').inner_text()
    page.locator('#toast .undo').click()
    check('23-1 저장한 자리 둘을 잇달아 지워도 되돌리기 한 번에 둘 다 제자리로 돌아온다', left == '가라' and '2곳' in msg and page.evaluate(names) == '가나다라', [left, msg, page.evaluate(names)])
    page.evaluate("()=>{__QA.saveFavs([]);}")
    page.close()
    check('99 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
