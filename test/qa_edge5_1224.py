"""codex 5차 검토: 조석 방식 바꾸기의 늦은 답, 하루 안의 빈 구간, 위치가 흐린 바닥, 되돌리기, 공유 좌표, 사진 날짜, 전날 시작, 뒤로 가기, 좁은 폭."""
import sys
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_edge4_1224.py').read_text(encoding='utf-8').split("    page = opened()\n    # 1. 늦게 온 응답")[0] + r'''
    page = opened("AndroidBridge.takePickLost=()=>{const w=window.__lost||''; window.__lost=''; return w;};")
    # 1. 방식을 바꾸기 전 요청이 새 것보다 늦게 성공
    r = page.evaluate("""async()=>{__reset('auto'); __net.hold=true; const d=__QA.tideDay(), old=__QA.tideSeries('TB0.05:34.900,128.050',d,0); await __w(20); const late=__net.held; __net.held=[]; __net.hold=false;
      const c=document.querySelector('#tbChk'); c.checked=false; c.onchange(); c.checked=true; c.onchange(); const now=await __QA.tideSeries('TB0.05:34.900,128.050',d,0); late.forEach(f=>f()); await old; await __w(30);
      const again=await __QA.tideSeries('TB0.05:34.900,128.050',d,0); return [!!now,again===now];}""")
    check('1-1 방식을 바꾸기 전 요청이 늦게 성공해도 새로 받은 조석을 덮지 않는다', r == [True, True], r)
    r = page.evaluate("""async()=>{__reset('auto'); __QA.WEEK.cache.clear(); __net.hold=true; const p={lat:34.92,lng:128.07,name:'실안'}, w=__QA.weekLoad(p); await __w(30); const c=document.querySelector('#tbChk'); c.checked=false; c.onchange(); __net.free(); const a=await w, b=await __QA.weekLoad(p);
      const asked=__net.log.filter(u=>u.includes('tideFcstHghLw')).length>=21;   /* 3주 치를 관측소에서 받았나(지도 것은 나흘 치) */ c.checked=true; c.onchange(); return [a.st.c,a.st.bed||false,b.st.c,asked];}""")
    check('1-2 7일 예보를 받는 중에 방식을 바꾸면 새 방식의 값과 이름으로 보인다', r == ['DT_0061', False, 'DT_0061', True], r)

    # 2. 오늘 추천의 조석: 오후가 빠짐
    r = page.evaluate("""async()=>{const day=__QA.tideDay(), body=__net.body, H=36e5, fmt=t=>new Date(t+9*H).toISOString().slice(0,16).replace('T',' ');
      const run=async hours=>{__reset('hl'); __net.body=u=>{const rd=new URL(u).searchParams.get('reqDate'), d0=Date.UTC(+rd.slice(0,4),+rd.slice(4,6)-1,+rd.slice(6,8))-9*H; const list=d0>day?[]:d0<day?[1,7,13,19]:hours;
          return JSON.stringify({response:{header:{resultCode:list.length?'00':'03'},body:{items:{item:list.map((h,i)=>({obsvtrNm:'삼천포',lat:'34.92',lot:'128.07',predcDt:fmt(d0+h*H),predcTdlvVl:i%2?40:300,extrSe:i%2?'2':'1'}))}}}});};
        __QA.REC.ex=new Map(); const w=await __QA.recStationWins('DT_0061',day); __net.body=body; return w.ok;}; return [await run([1,7,13]),await run([1,7,13,19])];}""")
    check('2-1 오늘 오후 조석이 빠졌으면 온전하다고 하지 않고, 내일만 빠졌으면 그대로 쓴다', r == [False, True], r)

    # 3. 정밀 조위의 하루 안이 빔
    r = page.evaluate("""async()=>{__reset('auto'); const day=__QA.tideDay(), now=Date.now(), body=__net.body; let hole=true; __net.body=u=>{const j=JSON.parse(body(u)), it=j.response.body?.items?.item; if(hole&&it&&u.includes('/tidebed/'))j.response.body.items.item=it.filter(x=>Math.abs(Date.parse(x.slctdDt.replace(' ','T')+':00+09:00')-now)>50*6e4); return JSON.stringify(j);};
      const ages=[], real=AndroidBridge.httpGet; AndroidBridge.httpGet=function(u,id,m){if(u.includes('/tidebed/'))ages.push(m); return real.call(AndroidBridge,u,id,m);};
      const a=await __QA.tideGet(34.92,128.07,day,0,[now]); const first=ages.splice(0), part=[...__QA.TIDE.series.values()].filter(s=>s.bed).map(s=>s.part); hole=false; for(const s of __QA.TIDE.series.values())s.at-=11*6e4;
      const b=await __QA.tideGet(34.92,128.07,day,0,[now]); __net.body=body; AndroidBridge.httpGet=real; return [a.st.c,part,first.filter(m=>m===0).length,ages.filter(m=>m===0).length,b.st.c.slice(0,2)];}""")
    check('3-1 하루 안에 빈 구간이 있으면 10분 뒤 그날만 서버에 다시 물어 정밀 조위로 돌아온다', r == ['DT_0061', [True], 0, 1, 'TB'], r)

    # 4. 백업 되돌리기: 웹에서 새로 생긴 설정 (브라우저 저장소만 쓰는 화면)
    web = br.new_page(viewport={'width': 360, 'height': 800})
    web.on('pageerror', lambda e: errs.append(str(e)))
    web.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
    web.goto(APP_URL)
    web.wait_for_timeout(1200)
    r = web.evaluate("""()=>{const L='fishmap.log.v1', keep=JSON.stringify([{t:1,lat:34.9,lng:128,name:'가'.repeat(3000)}]); localStorage.setItem(L,keep); for(const k of ['nifsKey','alertLead','recSgg','theme'])localStorage.removeItem(k);
      const set=Storage.prototype.setItem, used=()=>Object.keys(localStorage).reduce((n,k)=>n+k.length+localStorage.getItem(k).length,0), cap=used()+5;
      Storage.prototype.setItem=function(k,v){const o=this.getItem(k); if(k!=='theme'&&used()-(o==null?0:k.length+o.length)+k.length+String(v).length>cap)throw new DOMException('full','QuotaExceededError'); if(k==='theme')throw new DOMException('full','QuotaExceededError'); return set.call(this,k,v);};
      let failed=false; try{__QA.bakApply({records:new Map([[L,[{t:2,lat:35,lng:128,name:'나'}]]]),prefs:{alertLead:'2',recSgg:'x'.repeat(200),theme:'light'}},'교체');}catch(e){failed=true;} Storage.prototype.setItem=set;
      const out=[failed,localStorage.getItem(L)===keep,localStorage.getItem('alertLead'),localStorage.getItem('recSgg')]; localStorage.removeItem(L); return out;}""") if web.evaluate("typeof AndroidBridge==='undefined'") else None
    check('4-1 되살리기가 실패하면 새로 생긴 설정은 지우고 앞 기록을 되찾는다', r == [True, True, None, None], r)
    web.close()

    # 5. 공유로 받은 좌표
    r = page.evaluate("""()=>['-35.1000,129.0500','135.1000,129.0500','35.1000,1129.0500','35.1000,129.0500.7','35.10000,-129.05000'].map(t=>__QA.coordsIn(t,true))""")
    check('5-1 부호나 앞자리가 붙은 숫자에서 국내 좌표만 떼어 읽지 않는다', r == [None] * 5, r)
    r = page.evaluate("""()=>[['35.1,129.05',true],['여기 (35.1000, 129.0500) 어때요',true],['129.05, 35.1',true],['35.1,129.05',false],['https://m.map.naver.com/?lat=35.10001&lng=129.05002',false],['https://map.kakao.com/link/map/a,35.10001,129.05002',false]].map(([t,k])=>{const p=__QA.coordsIn(t,k); return p&&[p.la.toFixed(2),p.lo.toFixed(2)].join();})""")
    check('5-2 사람이 적은 좌표는 소수 한 자리도 받고, 지도 링크의 좌표는 전처럼 읽는다', r == ['35.10,129.05'] * 3 + [None] + ['35.10,129.05'] * 2, r)

    # 6. 낚시 중 공유 둘
    r = page.evaluate("""async()=>{const S=__QA.SHARE; S.hold=()=>{}; document.body.dataset.main='fish'; const p=__QA.shareIn('35.1,129.05'); const cleared=S.hold===null; await p; const kept=typeof S.hold==='function'; S.hold=null; document.body.dataset.main='map'; return [cleared,kept];}""")
    check('6-1 낚시 중 새 위치를 받으면 앞서 받은 위치는 거두고 새것만 제안한다', r == [True, True], r)

    # 7. 사진 날짜
    r = page.evaluate("""()=>{const mk=d=>{const b=new Uint8Array(120), v=new DataView(b.buffer); v.setUint16(0,0xFFD8); v.setUint16(2,0xFFE1); v.setUint16(4,110); v.setUint32(6,0x45786966); v.setUint16(12,0x4D4D); v.setUint16(14,42); v.setUint32(16,8);
        v.setUint16(20,1); v.setUint16(22,0x8769); v.setUint16(24,4); v.setUint32(26,1); v.setUint32(30,26); v.setUint32(34,0); v.setUint16(38,1); v.setUint16(40,0x9003); v.setUint16(42,2); v.setUint32(44,20); v.setUint32(48,44); v.setUint32(52,0); for(let i=0;i<19;i++)v.setUint8(56+i,d.charCodeAt(i)); return b.buffer;};
      return ['2025:02:30 12:00:00','2025:13:01 12:00:00','2025:03:02 24:00:00','2024:02:29 12:34:56'].map(d=>{const r=__QA.exifRead(mk(d)); return r&&r.t&&new Date(r.t+9*36e5).toISOString().slice(0,19);});}""")
    check('7-1 사진에 없는 날짜(2월 30일)가 적혀 있으면 시각을 비워 두고, 윤일은 읽는다', r == [None, None, None, '2024-02-29T12:34:56'], r)
    r = page.evaluate("""()=>{__QA.photoOpen(); document.querySelector('#photoManual').click(); const t=document.querySelector('#photoTime'), p=document.querySelector('#photoPlace'), n=__QA.loadLog().length; p.value='map'; t.value='1969-05-01T10:00'; __QA.photoSave(); const a=document.querySelector('#photoErr'); const out=[a.hidden,a.textContent,__QA.loadLog().length-n]; document.querySelector('#photoClose')?.click(); return out;}""")
    check('7-2 백업이 받지 못하는 옛 날짜는 넣을 때 막는다', r == [False, '2000년 이후 날짜로 골라 주세요', 0], r)

    # 8. 되돌리기가 끝난 기록의 사진
    r = page.evaluate("""async()=>{const now=Date.now(), log=[...Array(200)].map((_,i)=>({t:now-(i+1)*6e4,lat:34.9,lng:128,name:'자리',fish:'',memo:''})), ph={}; for(const r of log)ph[String(r.t)]='data:x'; localStorage.setItem('fishmap.log.v1',JSON.stringify(log)); localStorage.setItem('fishmap.logph.v1',JSON.stringify(ph)); __QA.renderLog();
      const del=()=>{const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); li.querySelector('[data-del]').click();}; del(); const fresh={t:now,lat:34.9,lng:128}, during=__QA.phSet(fresh,'data:y'); document.querySelector('#toast').style.display='none'; const after=__QA.phSet(fresh,'data:y'); const n=Object.keys(__QA.phLoad()).length;
      localStorage.removeItem('fishmap.log.v1'); localStorage.removeItem('fishmap.logph.v1'); __QA.renderLog(); return [during,after,n];}""")
    check('8-1 되돌릴 수 있는 동안은 지운 사진을 지키고, 그 뒤에는 새 사진에 자리를 내준다', r == [False, True, 200], r)

    # 9. 전날 밤에 시작하는 승부시간
    r = page.evaluate("""()=>{const D=864e5, d0=__QA.tideDay(), d=d0+3*D, w={s:d-36e5,t:d+2*36e5}, z={s:d0-36e5,t:d0+2*36e5}; return [__QA.todayWinTime(w,d),__QA.todayWinTime(z,d0),__QA.mapDayOf(w.s)-__QA.mapDayOf(d),__QA.mapDayOf(d0-36e5)];}""")
    check('9-1 다른 날의 승부시간은 어제가 아니라 전날이라 적고, 지도는 그 전날 밤을 연다', r == ['전날 23:00–02:00', '어제 23:00–02:00', -1, 0], r)

    # 14. 쉬는 시간 중에 장소를 직접 고름
    r = page.evaluate("""async()=>{__reset('hl'); __net.obs=()=>'no'; await __QA.tideSeries('DT_0061',__QA.tideDay(),0); const n=__net.log.length; await __QA.tideSeries('DT_0061',__QA.tideDay(),0); const rest=__net.log.length-n; __net.obs=()=>'ok';
      document.querySelector('[data-main-tab=today]').click(); __QA.saveTodayPlace({lat:34.925,lng:128.07,name:'새 자리'}); const s=await __QA.tideSeries('DT_0061',__QA.tideDay(),0); return [rest,!!s];}""")
    check('14-1 방금 실패해 쉬는 중이라도 장소를 직접 고르면 조석을 바로 다시 받는다', r == [0, True], r)

    # 10. 뒤로 가기와 펼친 채비 목록
    r = page.evaluate("""async()=>{__QA.saveLog([{t:Date.now()-6e5,lat:34.9,lng:128,name:'자리',fish:'문어',memo:''}]); __QA.renderLog(); document.querySelector('[data-main-tab=record]').click(); await __w(300); const li=document.querySelector('#logList>li'); li.querySelector('[data-edit]').click(); await __w(50); li.querySelector('.cbBtn').click(); const list=li.querySelector('.cbList'), open=!list.hidden;
      const a=[__onBack(),list.hidden,li.classList.contains('editing'),document.body.dataset.main,document.activeElement===li.querySelector('.cbBtn')]; __onBack(); a.push(document.body.dataset.main); __QA.saveLog([]); __QA.renderLog(); return [open,...a];}""")
    check('10-1 뒤로 가기는 펼친 채비 목록만 먼저 닫고 고치던 기록은 그대로 둔다', r == [True, True, True, True, 'record', True, 'today'], r)

    # 11. 카메라를 연 사이 앱이 정리됨
    r = page.evaluate("""()=>{const t=document.querySelector('#toast'), out=[]; for(const w of ['cam','file','']){t.style.display='none'; t.textContent=''; window.__lost=w; window.__pickLost(); out.push(t.style.display!=='none'&&t.innerText.replace(/\\n/g,' '));} return out;}""")
    check('11-1 찍은 사진이나 고른 파일을 이어받지 못하면 알리고 기록 화면을 여는 단추를 준다', r and '갤러리에 있어요' in str(r[0]) and '다시 골라' in str(r[1]) and r[2] is False, r)
    page.close()

    # 12. 위치가 흐린 채로 옮긴 뒤 잰 바닥
    page = opened()
    page.locator('[data-main-tab=today]').click()
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.get_by_role('button', name='낚시 시작하기').click()
    page.wait_for_selector('#fishPage')
    page.wait_for_timeout(400)
    r = page.evaluate("""()=>{localStorage.removeItem('fishmap.floors.v1'); const F=__QA.FOLLOW_SET(), s=__QA.fishSession(), sel=document.querySelector('#fishTargetSel'), n=()=>JSON.parse(localStorage.getItem('fishmap.floors.v1')||'[]').length, src=document.querySelector('#depthSrc'), out=[]; sel.value='galchi'; sel.dispatchEvent(new Event('change',{bubbles:true}));
      F.last={lat:s.lat,lng:s.lng,ses:s.started}; F.fix={lat:s.lat+.006,lng:s.lng,ac:300}; __QA.floorSet(25,1); out.push(s.fl,s.flAt,n(),src.textContent.includes('이번 낚시에만'));
      F.fix={lat:s.lat+.001,lng:s.lng,ac:300}; __QA.floorSet(26,1); out.push(!!s.flAt,n(),src.textContent.includes('이번 낚시에만')); return out;}""")
    check('12-1 오차를 감안해도 자리를 옮겼으면 바닥을 앞 자리에 적지 않고 이번 낚시에만 쓴다', r == [25, None, 0, True, True, 1, False], r)
    page.close()

    # 13. 좁은 폭(320)·보통 글씨에서 가려지던 셋
    page = opened()
    page.locator('[data-main-tab=today]').click()
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.set_viewport_size({'width': 320, 'height': 640})
    page.locator('[data-main-tab=map]').click()
    page.evaluate("()=>{__QA.select(34.925,128.06,'시험 자리');}")
    page.wait_for_timeout(500)
    clip = "s=>{const e=document.querySelector(s), g=document.createRange(); g.selectNodeContents(e); const t=g.getBoundingClientRect(), b=e.getBoundingClientRect(); return [t.width>0,t.right<=b.right+.5,t.left>=b.left-.5];}"
    a = page.evaluate(clip, '#fcSetToday')
    page.evaluate("()=>{__QA.pointView('none'); document.querySelector('#planBtn').click();}")
    page.wait_for_timeout(400)
    b = page.evaluate("()=>[...document.querySelectorAll('#recBasis button')].every(e=>e.getBoundingClientRect().width>0&&e.scrollWidth<=e.clientWidth+1)")
    page.evaluate("()=>{__onBack(); document.querySelector('[data-main-tab=today]').click();}")
    page.wait_for_timeout(400)
    c = page.evaluate("()=>{const t=document.querySelector('#todayTitle'), g=document.createRange(); g.selectNodeContents(t); const r=g.getBoundingClientRect(); if(!r.width)return '안 보임'; return [...document.querySelectorAll('.todayTitleRow button')].every(b=>{const q=b.getBoundingClientRect(); return q.left>=r.right||q.top>=r.bottom||q.bottom<=r.top;});}")
    check('13-1 폭 320에서 자리 정하기 단추 · 추천 기준 단추 · 오늘 제목이 가려지거나 잘리지 않는다', a == [True, True, True] and b is True and c is True, [a, b, c])
    page.evaluate("()=>{__QA.setPref('fontScale','l'); document.querySelector('#fontSeg [data-fs=l]').click(); document.querySelector('[data-main-tab=map]').click(); __QA.select(34.925,128.06,'시험 자리');}")
    page.wait_for_timeout(500)
    a = [page.evaluate(clip, s) for s in ('#fcSetToday', '#fcGraph', '#fcNearRec')]
    page.evaluate("()=>{__QA.pointView('none'); document.querySelector('#planBtn').click();}")
    page.wait_for_timeout(400)
    b = page.evaluate("()=>[...document.querySelectorAll('.ptabs button')].map(e=>[e.getBoundingClientRect().width>0,e.scrollWidth<=e.clientWidth+1])")
    check('13-2 같은 폭에서 글자 크게를 골라도 카드 단추와 출조 도우미 탭 글자가 잘리지 않는다', all(all(x) for x in a + b) and len(b) == 3, [a, b])
    page.close()
    check('99 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
'''.rstrip())
