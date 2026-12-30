# 바람·파도 10일 표와 바람 지도: 가짜 서버로 색 경계, 받지 못함, 지도 켜고 끄기
import json
import math
from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(1500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra)
    hours = list(range(0, 121, 3)) + list(range(126, 241, 6))
    base = page.evaluate("()=>__QA.tideDay()")          # 오늘 0시
    cycle = page.evaluate("ms=>new Date(ms).toISOString().slice(0,16)+'Z'", base)
    def row(fn): return [fn(h) for h in hours]
    wind = lambda h: 15 if 30 <= h <= 36 else 10 if 54 <= h <= 60 else 3   # 내일 오전 빨강, 모레 오전 노랑
    point = dict(cycle=cycle, made=cycle, hours=hours, source='t', wind=dict(km=1, u=row(wind), v=row(lambda h: 0), gust=row(lambda h: wind(h) + 5)),
                 wave=dict(km=1, hs=row(lambda h: 3.2 if 78 <= h <= 84 else 0.5), swell=row(lambda h: 0.4), swellT=row(lambda h: 8)))
    r = page.evaluate("""([d,t])=>{const e=document.createElement('div'); e.innerHTML=__QA.oceanHTML(d,t);
      return [...e.querySelectorAll('.ocR:not(.ocH)')].map(x=>[...x.querySelectorAll('.ocC')].map(c=>c.className.replace('ocC ','')+' '+c.textContent));}""", [point, base])
    check('열흘', len(r) == 10, len(r))
    check('오늘 잔잔', r[0][0].startswith('ok 3'), r[0])
    check('바람 15 빨강', r[1][0].startswith('bad 15'), r[1])
    check('바람 10 노랑', r[2][0].startswith('mid 10'), r[2])
    check('파도 3.2 빨강', r[3][0].startswith('bad') and '3.2m' in r[3][0], r[3])
    z = page.evaluate("""([d,t])=>{const e=document.createElement('div'); e.innerHTML=__QA.oceanHTML({...d,wave:{...d.wave,hs:d.wave.hs.map(()=>0.02)}},t); return e.querySelector('.ocC em').textContent;}""", [point, base])
    check('파도가 거의 없으면 0.0m 대신 잔잔', z == '잔잔', z)
    check('오전·오후·밤 세 칸', all(len(x) == 3 for x in r), [len(x) for x in r])
    n = page.evaluate("([d,t])=>[__QA.oceanSpan(d,t+864e5,12,18).wind,__QA.oceanSpan(d,t+864e5,18,24).wind]", [dict(point, wind=dict(point['wind'], u=[12 if h in (42, 48) else 3 for h in hours])), base])
    check('18시와 자정 값은 밤에만', n == [3, 12], n)
    r = page.evaluate("()=>[[13.6,.5],[13.4,.5],[8.6,.5],[3,2.96],[3,1.44]].map(([wind,hs])=>__QA.oceanLevel({wind,hs}))")
    check('색은 보이는 숫자대로', r == ['bad', 'mid', 'mid', 'bad', 'ok'], r)
    r = page.evaluate("([d,t])=>__QA.oceanSpan({...d,wave:null},t,6,12)", [point, base])
    check('파도 칸이 없어도 바람은 나옴', r['wind'] == 3 and r['hs'] is None, r)
    lv = page.evaluate("()=>[{wind:4,hs:null},{wind:null,hs:.3},{wind:15,hs:null},{wind:null,hs:2}].map(__QA.oceanLevel)")
    check('빠진 값은 초록이 아님', lv == ['part', 'part', 'bad', 'mid'], lv)
    noon = dict(point, wind=dict(point['wind'], u=[15 if h == 36 else 3 for h in hours]))
    r = page.evaluate("([d,t])=>[__QA.oceanSpan(d,t+864e5,6,12).wind,__QA.oceanSpan(d,t+864e5,12,18).wind]", [noon, base])
    check('정오 값은 오후에만', r == [3, 15], r)
    old = lambda h: page.evaluate("h=>new Date(Date.now()-h*36e5).toISOString()", h)
    check('하루 넘은 예보는 알림', '하루 넘게 지난' in page.evaluate("([d,t])=>__QA.oceanHTML(d,t)", [dict(point, cycle=old(30)), base]))
    # 받기: 서버 오류 → 못 받았다고 말함, 정상 → 표
    state = {'code': 503}
    grid = dict(cycle=cycle, made=cycle, hours=hours, source='t', scale=10, grid=dict(lat0=32, lon0=123, dlat=1, dlon=1, ny=8, nx=10),
                u=[[0] * 80 for _ in hours], v=[[-120] * 80 for _ in hours])
    calls = []
    def serve(route):
        calls.append(route.request.url)
        route.fulfill(status=state['code'], content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(grid if '/wind' in route.request.url else point))
    page.route('**/ocean/**', serve)
    page.evaluate("()=>localStorage.setItem('qa:serverUrl','http://ocean.test')")
    page.evaluate("()=>__QA.setPref('serverUrl','http://ocean.test')")
    place = {'lat': 34.927123, 'lng': 128.071234}
    got = lambda: page.evaluate("p=>new Promise(r=>{__QA.oceanLoad(p,()=>r(__QA.oceanSection(p,__QA.tideDay())));setTimeout(()=>r('늦음'),4000)})", place)
    check('서버 오류면 받지 못했다고', '받지 못했어요' in got())
    page.evaluate("()=>{__QA.OCEAN.at=0;}"); state['code'] = 200
    check('다시 받으면 표', 'ocR' in got())
    check('자리는 소수 둘째까지만 보냄', calls and 'lat=34.93&lon=128.07' in calls[-1], calls[-1:])
    page.evaluate("()=>{__QA.OCEAN.key='';__QA.OCEAN.data=null;}"); state['code'] = 503
    check('끊겨도 마지막으로 받은 표', 'ocR' in got())
    page.evaluate("()=>{__QA.OCEAN.key='';}"); place['lat'] = 35.5
    check('다른 자리의 옛 표는 쓰지 않음', '받지 못했어요' in got())
    place['lat'] = 34.1; state['code'] = 200; keep = point['cycle']; point['cycle'] = old(80)
    page.evaluate("()=>{__QA.OCEAN.key='';}"); check('사흘 넘은 예보는 숨김', '받지 못했어요' in got()); point['cycle'] = keep
    place['lat'] = 34.2
    r = page.evaluate("p=>new Promise(r=>{let n=0; __QA.oceanLoad(p,()=>n++); __QA.oceanLoad(p,()=>n++); setTimeout(()=>r(n),1500);})", place)
    check('겹쳐 물어도 둘 다 다시 그림', r == 2, r)
    hole = json.loads(json.dumps(grid)); hole['u'][0][2 * 10 + 5] = None
    check('빠진 바람은 0으로 섞지 않음', page.evaluate("d=>__QA.windMapAt(d,34.5,128.5,0,0)", hole) is None)
    w = page.evaluate("d=>__QA.windMapAt(d,34.5,128.5,0,0)", grid)
    check('격자 사이 바람', abs(w['v'] + 12) < 1e-6 and w['u'] == 0, w)
    check('격자 밖은 없음', page.evaluate("d=>__QA.windMapAt(d,20,100,0,0)", grid) is None)
    c = page.evaluate("()=>[3,9,14].map(v=>__QA.windColor(v))")
    check('센 바람은 붉게', c[2][0] > c[2][2] and c[0][2] > c[0][0], c)
    # 승부시간 동안의 앞바다 바람·파도: 그 시간 안의 값만(사이 값은 이어서) 보고, 점수 높은 날과 고른 날 카드에 나온다
    page.evaluate("()=>{__QA.OCEAN.key='';document.querySelector('[data-main-tab=today]').click();document.querySelector('#todayWeek').click();}")
    page.wait_for_function("()=>document.querySelectorAll('#weekBody [data-wi]').length>=7&&document.querySelectorAll('#weekBody .ocR').length>5", timeout=9000)
    r = page.evaluate("""()=>{const p=__QA.WEEK.cur.place, D=864e5, H=36e5, t=__QA.tideDay(), at=(k,a,b)=>__QA.oceanWin(p,{s:t+k*D+a*H,t:t+k*D+b*H});
      return [at(1,13,16), at(1,8,10), at(2,1,4), at(2,3,5), at(7,13,16)].map(x=>[x.wind,x.hs]).concat([[__QA.oceanWin(p,{s:t+30*D,t:t+30*D+H}).wind,null]]);}""")
    exp = page.evaluate("""()=>{const p=__QA.WEEK.cur.place, D=864e5, H=36e5, t=__QA.tideDay(), d=__QA.OCEAN.data, b=Date.parse(d.cycle), T=d.hours.map(h=>b+h*H), W=d.hours.map((_,i)=>Math.hypot(d.wind.u[i],d.wind.v[i]));
      const v=ms=>{const i=T.findIndex(x=>x>=ms); if(i<0||ms<T[0])return null; return T[i]===ms?W[i]:W[i-1]+(W[i]-W[i-1])*(ms-T[i-1])/(T[i]-T[i-1]);};
      return [[1,13,16],[1,8,10],[2,1,4],[2,3,5]].map(([k,a,c])=>{let m=0; for(let ms=t+k*D+a*H;ms<=t+k*D+c*H;ms+=60000)m=Math.max(m,v(ms)); return m;});}""")
    check('승부시간 안의 값만 봄', all(abs(r[i][0] - exp[i]) < 0.05 for i in range(4)), [r[:4], exp])
    check('예보 밖 승부시간은 값 없음', r[5][0] is None, r[5])
    r = page.evaluate("""()=>{const W=__QA.WEEK.cur, t=__QA.tideDay(), now=Date.now(), days=W.days.filter(d=>d.d>t&&d.wins.length).slice(0,3);
      const keep=days.map(d=>[d.ranked,d.rankedKey]); days.forEach((d,i)=>{d.ranked=d.wins.map(win=>({win,score:60+i})); d.rankedKey=__QA.flowKey();});
      const e=document.createElement('div'); e.innerHTML=__QA.weekTopHTML(W,days,t,now); days.forEach((d,i)=>{[d.ranked,d.rankedKey]=keep[i];});
      return [...e.querySelectorAll('.weekTop button')].map(b=>[b.querySelector('.sc').textContent,b.querySelector('.ocC')?.className,b.querySelector('.ocC')?.textContent]);}""")
    check('점수 높은 날에 바람·파도', len(r) == 2 and r[0][0] == '62점' and all(x[1] and x[2].startswith('앞바다 바람 ') and '파도 ' in x[2] for x in r), r)
    r = page.evaluate("""async()=>{const t=__QA.tideDay(), W=__QA.WEEK, out=[]; for(const b of [...document.querySelectorAll('#weekBody [data-wi]:not([disabled])')]){const i=+b.dataset.wi; document.querySelector(`#weekBody [data-wi="${i}"]`).click(); await new Promise(r=>setTimeout(r,120));
      out.push([...document.querySelectorAll('#weekBody .todayWeather dd')].slice(0,2).map(x=>x.textContent).concat(document.querySelector('#weekBody .weekDay>.wv')?.textContent||''));} return out;}""")
    check('기상청 값이 있는 날은 앞바다 값을 칩으로 함께, 없는 날은 한 번만', all(('앞바다' in x[0]) != x[2].startswith('앞바다 바람') for x in r) and any(x[2] for x in r) and any(not x[2] for x in r), r)
    check('예보 기간 밖이라고 하지 않고 앞바다 값', r and all(x and '기간 밖' not in x[0] and '못 받음' not in x[0] and '기간 밖' not in x[1] and '못 받음' not in x[1] for x in r), r)
    # 표 모양: 제목이 칸 가운데에 서고, 글자 크기 설정을 따라 커지며, 좁은 폭에서도 넘치지 않는다
    size = {}
    for w, fs in ((360, 1), (411, 1), (360, 1.3), (411, 1.3)):
        page.set_viewport_size(dict(width=w, height=800))
        page.evaluate("f=>{document.documentElement.style.setProperty('--fs',f);document.documentElement.dataset.fs=f>1?'l':'m';}", fs); page.wait_for_timeout(250)
        r = page.evaluate("""()=>{const mid=e=>{const q=document.createRange(); q.selectNodeContents(e); const b=q.getBoundingClientRect(); return b.left+b.width/2;}, box=e=>{const b=e.getBoundingClientRect(); return b.left+b.width/2;};
          const H=[...document.querySelectorAll('#weekBody .ocH span')].slice(1), C=[...document.querySelector('#weekBody .ocR:not(.ocH)').querySelectorAll('.ocC')];
          const over=[...document.querySelectorAll('#weekBody .ocC,#weekBody .ocD,#weekBody .weekTop button')].filter(e=>{const q=document.createRange(); q.selectNodeContents(e); const t=q.getBoundingClientRect(), b=e.getBoundingClientRect(); return t.right>b.right+.5||t.left<b.left-.5;}).map(e=>e.textContent);
          return {off:Math.max(...H.map((h,i)=>Math.abs(mid(h)-box(C[i])))), over, b:parseFloat(getComputedStyle(C[0].querySelector('b')).fontSize), page:document.documentElement.scrollWidth<=innerWidth};}""")
        size[(w, fs)] = r['b']; check(f'{w}px 글자 {fs}배: 제목이 칸 가운데, 넘침 없음', r['off'] <= 1.5 and not r['over'] and r['page'], r)
    check('글자 크기 설정을 따라 표도 커짐', size[(360, 1.3)] > size[(360, 1)] * 1.25, size)
    page.evaluate("()=>{document.documentElement.style.removeProperty('--fs');document.documentElement.dataset.fs='m';}"); page.set_viewport_size(dict(width=390, height=844))
    # 밤낚시 화면은 밝기만 남는다: 거칠수록 밝아야 하고 설명도 밝기로 말한다
    r = page.evaluate("""()=>{const keep=document.documentElement.dataset.theme||''; document.documentElement.dataset.theme='night'; const out={};
      const lin=v=>{v/=255; return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;}, L=c=>.2126*lin(c[0])+.7152*lin(c[1])+.0722*lin(c[2]), num=t=>t.match(/[\\d.]+/g).map(Number);
      const base=num(getComputedStyle(document.querySelector('#weekPanel')).backgroundColor);
      for(const k of ['ok','mid','bad']){const e=document.querySelector('#weekBody .ocR .ocC.'+k), b=num(getComputedStyle(e).backgroundColor), f=num(getComputedStyle(e).color), a=b[3]??1, bg=[0,1,2].map(i=>b[i]*a+base[i]*(1-a));
        const x=L(bg), y=L(f); out[k]=[x,(Math.max(x,y)+.05)/(Math.min(x,y)+.05)];}
      const n=[...document.querySelectorAll('#weekBody .ocBox .todayNote span')].filter(e=>getComputedStyle(e).display!=='none').map(e=>e.textContent); document.documentElement.dataset.theme=keep; return [out,n];}""")
    v = r[0]; check('밤 화면: 거칠수록 밝고 글자가 읽힘', (v['mid'][0]+.05) > (v['ok'][0]+.05)*1.4 and (v['bad'][0]+.05) > (v['mid'][0]+.05)*1.4 and min(x[1] for x in v.values()) >= 4.5, v)
    check('밤 화면 설명은 색 이름을 쓰지 않음', r[1] == ['칸이 밝을수록 거칠어요.'], r[1])
    r = page.evaluate("""()=>{const d=__QA.OCEAN.data, keep=d.wind.gust, out=[]; for(const v of [2,8]){d.wind.gust=keep.map(()=>v); document.querySelector('#weekBody [data-wi]:not([disabled])').click(); out.push([...document.querySelectorAll('#weekBody .weekDay .todayNote')].map(e=>e.textContent).filter(t=>/돌풍|너울/.test(t)).join('|'));} d.wind.gust=keep; return out;}""")
    check('바람보다 작은 돌풍은 적지 않음', '돌풍' not in r[0] and '너울' in r[0] and '돌풍 8m/s' in r[1], r)
    page.set_viewport_size(dict(width=360, height=800))
    # 출조 도우미의 날짜별 카드도 기상청 예보 밖이면 10일 예보로 바람·파도를 보인다
    page.evaluate("()=>{document.querySelector('[data-main-tab=map]').click(); __QA.map.setView([34.7,128.4],12,{animate:false}); document.querySelector('#planBtn').click();}")
    page.wait_for_function("()=>__QA.PLAN.res", timeout=9000); page.evaluate("()=>document.querySelector('.ptabs [data-tab=plan]').click()"); page.wait_for_timeout(300)
    last = page.evaluate("()=>JSON.parse(localStorage.getItem('oceanLast')||'{}').key")
    r = page.evaluate("""async()=>{const out={}, i0=[...document.querySelectorAll('#planCal .pc')].findIndex(e=>e.classList.contains('today'));
      for(const k of [1,4,8,13]){const e=document.querySelectorAll('#planCal .pc')[i0+k]; if(!e)continue; e.click(); await new Promise(r=>setTimeout(r,500)); out[k]=[...document.querySelectorAll('#planDay .chip')].map(c=>c.textContent.trim()).filter(t=>t.includes('바람')||t.includes('파도')).join('|');} return out;}""")
    check('출조 도우미: 열흘 안은 바람이 나옴', all('바람 최대' in r[k] and 'm/s' in r[k] for k in ('1', '4', '8') if k in r) and any('앞바다' in r[k] and '파도' in r[k] for k in ('4', '8') if k in r), r)
    f = page.evaluate("""async()=>{const h=document.documentElement, keep=h.dataset.fs, w=[...document.querySelectorAll('#planCal .pc')]; w[w.findIndex(e=>e.classList.contains('today'))+8].click(); h.style.setProperty('--fs',1.3); h.dataset.fs='l'; await new Promise(r=>setTimeout(r,300));
      const b=document.querySelector('#planDay .pday').getBoundingClientRect(), bad=[...document.querySelectorAll('#planDay .chip')].filter(c=>c.getBoundingClientRect().right>b.right+.5).map(c=>c.textContent); h.style.removeProperty('--fs'); h.dataset.fs=keep||'m'; return [innerWidth,bad];}""")
    check('출조 도우미: 큰 글씨에서도 칩이 카드 안', not f[1], f)
    check('출조 도우미: 열흘 뒤는 기간 밖', '기간 밖' in r['13'] or '아직 없음' in r['13'], r['13'])
    check('다른 자리를 봐도 마지막 표는 그대로', page.evaluate("()=>JSON.parse(localStorage.getItem('oceanLast')||'{}').key") == last, last)
    page.evaluate("()=>document.querySelector('#planPanel').classList.remove('show')")
    r = page.evaluate("""async()=>{const real=AndroidBridge.httpGet; AndroidBridge.httpGet=(u,id)=>setTimeout(()=>window.__nativeCb(id,500,'x'),5);
      __QA.WEEK.cache.clear(); __QA.TIDE?.fail?.clear?.(); document.querySelector('[data-main-tab=today]').click(); __QA.saveTodayPlace({lat:33.3,lng:126.9,name:'먼 자리'}); await new Promise(r=>setTimeout(r,100)); document.querySelector('#todayWeek').click();
      await new Promise(r=>setTimeout(r,6000)); const b=document.querySelector('#weekBody'); AndroidBridge.httpGet=real; return [!!b.querySelector('[data-wi]'),b.querySelectorAll('.ocBox').length,b.querySelectorAll('.ocR').length,b.innerText.slice(0,60)];}""")
    check('조석을 못 받아도 바람·파도 표', r[0] is False and r[1] == 1 and r[2] > 5, r)
    # 상의 162: 늦게 온 응답, 먼저 받은 표 남기기, 통신이 돌아왔을 때, 자정, 너울 간격
    r = page.evaluate("""async()=>{const real=window.fetch, q=[]; window.fetch=(u,o)=>String(u).includes('/ocean/point')?new Promise(r=>q.push({u:String(u),done:d=>r(new Response(JSON.stringify(d),{status:200}))})):real(u,o);
      const O=__QA.OCEAN, A={lat:35.1,lng:129.1}, B={lat:35.2,lng:129.2}, hours=[0,3,6], cyc=new Date(Date.now()-36e5).toISOString(), pt=v=>({cycle:cyc,hours,wind:{u:[v,v,v],v:[0,0,0],gust:[v,v,v]},wave:null}), w=()=>new Promise(r=>setTimeout(r,30)), out={}; let drawn=[];
      O.at=0; O.key=''; const n0=q.length; __QA.oceanLoad(A,()=>drawn.push('A1'),false); __QA.oceanLoad(B,()=>drawn.push('B')); __QA.oceanLoad(A,()=>drawn.push('A2'),false); await w();
      q[n0].done(pt(1)); await w(); out.early=[drawn.slice(),O.data&&O.data.wind.u[0]]; q[n0+2].done(pt(3)); await w(); q[n0+1].done(pt(2)); await w(); out.late=[drawn.slice(),O.data.wind.u[0]];
      localStorage.removeItem('oceanLast'); __QA.oceanLoad(A,()=>{},false); out.notKept=localStorage.getItem('oceanLast'); __QA.oceanLoad(A,()=>{}); out.kept=JSON.parse(localStorage.getItem('oceanLast')||'{}').key;
      localStorage.removeItem('oceanLast'); O.at=0; O.key=''; const n1=q.length; __QA.oceanLoad(A,()=>{},false); __QA.oceanLoad(A,()=>{}); await w(); q[n1].done(pt(4)); await w(); out.joined=JSON.parse(localStorage.getItem('oceanLast')||'{}').data?.wind.u[0];
      window.fetch=real; return out;}""")
    check('자리를 옮겼다 돌아오면 늦은 응답은 버림', r['early'] == [[], None] and r['late'] == [['A2'], 3], r)
    check('출조 도우미가 먼저 받은 표도 이번 주 보기에서 쓰면 남김', r['notKept'] is None and r['kept'] and r['joined'] == 4, r)
    r = page.evaluate("""async()=>{const real=window.fetch, O=__QA.OCEAN; let bad=true, n=0; window.fetch=(u,o)=>String(u).includes('/ocean/point')?(n++,bad?Promise.reject(new Error('끊김')):real(u,o)):real(u,o);
      localStorage.removeItem('oceanLast'); O.at=0; O.key=''; document.querySelector('#weekClose').click(); __QA.saveTodayPlace({lat:34.927,lng:128.071,name:'삼천포항'}); __QA.WEEK.cache.clear(); document.querySelector('#todayWeek').click(); await new Promise(r=>setTimeout(r,2500));
      const b=document.querySelector('#weekBody'), out=[b.querySelector('.ocBox')?.innerText||'']; __QA.oceanAgain(); out.push(n); bad=false; window.dispatchEvent(new Event('online')); await new Promise(r=>setTimeout(r,2500)); out.push(b.querySelectorAll('.ocR').length,n); __QA.oceanAgain(true); out.push(n); window.fetch=real; return out;}""")
    check('통신이 돌아오면 열린 화면의 표를 다시 받음', '받지 못했어요' in r[0] and r[1] == 1 and r[2] > 5 and r[3] == 2 and r[4] == 2, r)
    r = page.evaluate("""([d,p])=>{const O=__QA.OCEAN, k=[O.key,O.data], b=Date.parse(d.cycle); O.key=`${p.lat.toFixed(2)},${p.lng.toFixed(2)}`; const i=d.hours.indexOf(3); O.data={...d,wave:{...d.wave,swell:d.hours.map(h=>h>=3?2:1),swellT:d.hours.map(h=>h>=3?12:6)}};
      const x=__QA.oceanWin(p,{s:b,t:b+36e5}); [O.key,O.data]=k; return x&&[x.swell,x.swellT];}""", [point, place])
    check('너울 간격도 승부시간 안의 값', r and 1.2 < r[0] < 1.5 and 7 <= r[1] <= 9, r)
    r = page.evaluate("""async()=>{document.querySelector('#weekClose').click(); document.querySelector('[data-main-tab=map]').click(); document.querySelector('#planBtn').click(); await new Promise(r=>setTimeout(r,1500)); document.querySelector('.ptabs [data-tab=plan]').click(); await new Promise(r=>setTimeout(r,300));
      const cal=document.querySelector('#planCal'); cal.dataset.old='1'; cal.firstElementChild.dataset.old='1'; __QA.renderPlanDay(); const same=!!cal.querySelector('[data-old]'); __QA.PLAN.drawn-=864e5; __QA.renderPlanDay(); return [same,!!cal.querySelector('[data-old]'),!!document.querySelector('#planDay .pday')];}""")
    check('자정을 넘기면 날짜 카드와 달력을 함께 다시 그림', r == [True, False, True], r)
    check('오류 없음', not errors, str(errors[:3]))
    print(f'결과 {ok}/{ok+fail}')
    browser.close()
    if fail: raise SystemExit(1)
