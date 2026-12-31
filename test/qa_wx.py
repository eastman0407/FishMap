# 날씨 더하기 시험 (build-37, REQ-58): ROMS 수온·단기예보 파고/강수/하늘·ASOS 지난 비·조위관측소 수온/기압·점수 배율. 바탕은 섬 나누기 시험. 가짜 Overpass: 사천 육지에서 가장 가까운 섬 하나에만 다리. 바탕은 시·군·구 추천 시험(REQ-46). 가짜 응답은 출조 계획 시험과 같음. 조석 칩 시험의 가짜 응답을 3주로 늘리고 조차가 사리·조금으로 바뀌게 함
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
import re, sys, time, math, datetime
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
src=src.replace("dataKey:'K'", "dataKey:'K',todayPlaceV1:JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'})")
src=src.replace("""  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""",
"""  if(url.includes('tideFcstHghLw')){const q=new URL(url).searchParams; window.__tideCalls=(window.__tideCalls||0)+1;
    if(q.get('obsCode')!=='DT_0061')return reply(200,JSON.stringify({response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'}}}));
    const rd=q.get('reqDate'),y=+rd.slice(0,4),m=+rd.slice(4,6)-1,d=+rd.slice(6,8),day0=Date.UTC(y,m,d)-9*3600e3,P=12.42*3600e3,items=[],p2=v=>String(v).padStart(2,'0');
    for(let k=-6;k<=50;k++)for(const hi of [true,false]){const t=window.__HI0+k*P+(hi?0:P/2); if(t<day0||t>=day0+86400e3)continue;
      const dt=new Date(t+9*3600e3),pm=dt.getUTCHours()>=12;
      items.push({obsvtrNm:'삼천포',lot:'128.0700',lat:'34.9250',predcDt:`${dt.getUTCFullYear()}-${p2(dt.getUTCMonth()+1)}-${p2(dt.getUTCDate())} ${p2(dt.getUTCHours())}:${p2(dt.getUTCMinutes())}`,
        predcTdlvVl:(150+(hi?1:-1)*130*(0.6+0.4*Math.cos(2*Math.PI*(t-window.__HI0)/(14.77*86400e3)))).toFixed(1),extrSe:String(hi?(pm?3:1):(pm?4:2))});}
    items.sort((a,b)=>a.predcDt<b.predcDt?-1:1); const n=+q.get('numOfRows')||10;
    return reply(200,JSON.stringify({response:{header:{resultCode:'00',resultMsg:'NORMAL_SERVICE'},body:{items:{item:items.slice(0,n)},totalCount:items.length}}}));}
  if(url.includes('getVilageFcst')){window.__kmaCalls=(window.__kmaCalls||0)+1; const p2=v=>String(v).padStart(2,'0'), items=[];
    for(let h=-6;h<60;h++){const d=new Date(Date.now()+h*3600e3); const fd=`${d.getFullYear()}${p2(d.getMonth()+1)}${p2(d.getDate())}`, ft=p2(d.getHours())+'00';
      for(const [c,v] of [['UUU',String(window.__uuu||'2.0')],['VVV',String(window.__vvv||'-1.0')],['WAV',String(window.__wav||0.5)],['PCP',h<=0?(window.__pcp||'강수없음'):'강수없음'],['SKY','4'],['PTY','0']])items.push({category:c,fcstDate:fd,fcstTime:ft,fcstValue:v});}
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:items},totalCount:items.length}}}));}
  if(url.includes('AsosHourlyInfoService')){window.__asosCalls=(window.__asosCalls||0)+1; window.__asosUrl=url; const items=[];
    for(let h=0;h<48;h++)items.push({tm:'x',stnId:'295',stnNm:'남해',rn:h<6?String(window.__rn||0):'',pa:'1012.0'});
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:items},totalCount:48}}}));}
  if(url.includes('/dtRecent/')){window.__dtCalls=(window.__dtCalls||0)+1; const c=new URL(url).searchParams.get('obsCode'); const p2=v=>String(v).padStart(2,'0');
    if(c!=='DT_0061'&&c!=='DT_0014'){const la=36+(c.charCodeAt(6)%9)*0.1;return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:[{obsvtrNm:c,lat:String(la),lot:'126.5',obsrvnDt:'2026-11-20 00:00',atmpr:'1015.0',wtem:'14.0'}]}}}}));}
    const n=+new URL(url).searchParams.get('numOfRows')||10, rows=[]; for(let h=0;h<Math.min(n,8);h++){const d=new Date(Date.now()-(7-h)*3600e3);
      rows.push({obsvtrNm:c==='DT_0061'?'삼천포':'통영',lat:c==='DT_0061'?'34.9250':'34.8270',lot:c==='DT_0061'?'128.0700':'128.4340',obsrvnDt:`${d.getFullYear()}-${p2(d.getMonth()+1)}-${p2(d.getDate())} ${p2(d.getHours())}:00`,atmpr:String(1013-h*0.5),wtem:'15.2'});}
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:rows}}}}));}
  if(url.includes('/api/interpreter')){window.__ovpCalls=(window.__ovpCalls||0)+1; if(window.__ovpFail)return reply(-1,'x');
    return reply(200,JSON.stringify({elements:window.__ovp||[]}));}
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
assert 'tideFcstHghLw' in src
exec(src+'''
    go(12,34.92,128.07,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur&&__QA.RD.pts.length>0&&!__QA.RD.loading"): break
        pg.wait_for_timeout(500)
    # ROMS 수온을 위치·시간마다 다르게: 동쪽일수록 따뜻, 하루에 1.5℃씩 내려감
    w0=E("[__QA.RD.pts.some(p=>p.w&&p.w.some(x=>x!=null)), __QA.tempAt(34.90,128.10,__QA.tH())]")
    w=E("(()=>{(()=>{clearInterval(window.__wt);const f=()=>__QA.RD.pts.forEach(p=>{if(p._f===f)return;p._f=f;p.w=__QA.RD.times.map(t=>14+(p.lon-128.0)*10-(t-Date.now())/864e5*1.5);});f();window.__wt=setInterval(f,10);})(); return [w0=true, __QA.tempAt(34.90,128.10,__QA.tH()), __QA.tempChange(34.90,128.10,__QA.tH())];})()".replace('w0=true','true'))
    w[0]=w0[0] and w0[1] is not None and abs(w0[1]-16.3)<0.01
    check('W1 ROMS 응답의 수온 칸을 읽고 위치·시간으로 보간', w[0] and w[1] is not None and abs(w[1]-(14+1.0))<0.6 and w[2] is not None and abs(w[2]+1.5)<0.2, w)
    main_tab('map')   # 지도 자리의 경고는 지도 탭에서 본다. 오늘 탭의 경고는 '오늘 낚시 자리' 기준이다
    E("window.__wav=2.0; window.__pcp='1.0mm'; __QA.WIND.key=''")
    E("_map.fire('moveend')"); pg.wait_for_timeout(3000)
    # 2026-12-24: 옛 '지금 카드'(#ncPg2·#ncPg3)는 없어졌다. 수온·파고 값은 오늘 탭의 '지금 바다 날씨'에, 경고는 지도 탭에 있다.
    chip=E("[document.querySelector('#warnChip').textContent, getComputedStyle(document.querySelector('#warnChip')).display]")
    main_tab('today'); pg.wait_for_timeout(600)
    now=E("[...document.querySelectorAll('#todayWave,#todayTemp')].map(e=>[e.textContent,e.getClientRects().length>0])"); main_tab('map')
    check('W2 오늘 탭의 파도·수온 값 + 지도 탭의 파도 경고(1.5m 이상)',
          '파도 2.0m' in chip[0] and chip[1]!='none' and now[0]==['2.0 m',True] and now[1][1] and re.fullmatch(r'-?\d+\.\d ℃',now[1][0]), [chip,now])
    check('W3 바람을 꺼 둬도 단기예보(파고·강수)는 받음', E("!!__QA.WX.data&&!__QA.WIND.on"), E("[!!__QA.WX.data,__QA.WIND.on,window.__kmaCalls]"))
    ru=E("window.__asosUrl||''")
    import re as _re
    check('W4 지난 비: 가장 가까운 ASOS(남해 295), 전날까지 요청', 'stnIds=295' in ru and 'dateCd=HR' in ru and E("__QA.RAIN.obs")==0, [ru[-80:], E("__QA.RAIN.obs")])
    E("window.__rn=6; __QA.RAIN.key=''; __QA.RAIN.obs=null"); E("_map.fire('moveend')"); pg.wait_for_timeout(2500)
    r48=E("__QA.rain48()"); wn=E("document.querySelector('#warnChip').textContent")
    check('W5 이틀 비 = ASOS 합 + 오늘 예보 강수 → 30mm 넘으면 흙탕물·민물 경고', r48 is not None and r48>=36 and '흙탕물' in wn, [r48, wn])
    # 추천: 점수 배율·등급·수온 이유
    E("document.querySelector('#planBtn').click()"); pg.wait_for_timeout(200)
    for _ in range(200):
        pg.wait_for_timeout(300)
        if E("!__QA.REC.busy"): break
    E("AndroidBridge._p.recBasis='area'; document.querySelector('.ptabs [data-tab=rec]').click()"); pg.wait_for_timeout(800)
    E("window.__wav=0.5; window.__rn=0; window.__pcp='강수없음'; __QA.RAIN.key=''")
    E("__QA.REC.res=null; document.querySelector('#recGo').click()")
    for _ in range(300):
        if E("!__QA.REC.busy&&!!__QA.REC.res"): break
        pg.wait_for_timeout(300)
    E("(()=>{clearInterval(window.__wt);const f=()=>__QA.RD.pts.forEach(p=>{if(p._f===f)return;p._f=f;p.w=__QA.RD.times.map(t=>14+(p.lon-128.0)*10);});f();window.__wt=setInterval(f,10);})()")
    E("__QA.REC.res=null; document.querySelector('#recGo').click()")
    for _ in range(300):
        if E("!__QA.REC.busy&&!!__QA.REC.res"): break
        pg.wait_for_timeout(300)
    R=E("__QA.REC.res")
    l1=E("[...document.querySelectorAll('#recList li .rcs')].map(x=>x.textContent)")
    shown=[int(x.replace('좋음','').replace('괜찮음','').replace('보통','').replace('약함','').replace('점','')) for x in l1]
    exp=[min(100,math.floor(c['score']*E("__QA.SCORE_SCALE")+0.5)) for c in R['pick']]
    check('W6 보이는 점수 = 계산 점수 × SCORE_SCALE(110) (100에서 멈춤) + 등급 글자', shown==exp and all(any(g in x for g in ['좋음','괜찮음','보통','약함']) for x in l1), [l1[:3], exp[:3]])
    l2=E("[...document.querySelectorAll('#recList li .rc-c')].map(x=>x.textContent)")
    check('W7 이유에 수온과 지역 안 비교(추운 철 → 따뜻한/차가운 편)', all('℃' in x for x in l2) and R['Tmed'] is not None and R['Tmed']<15, [l2[0][-60:], R['Tmed']])
    tw=[(c['T'],c['tc']) for c in R['pick'] if not c.get('fav') and c['T'] is not None]
    check('W8 추운 철엔 이 지역 가운데값보다 따뜻한 곳 수온 점수가 높음', all((t>R['Tmed']+0.3)<= (tc>0.5) for t,tc in tw if abs(t-R['Tmed'])>0.3), tw)
    base=[c['score'] for c in R['pick']]
    # 4단계(r27): 반경이 시·군·구 경계에 걸치면 한 덩어리로 합쳐 한 번에 계산. 사천시·남해군이 242m로 맞닿은 곳(34.921,128.033)에서 시험.
    mg = E("""(()=>{const parts=__QA.recParts({type:'radius',la:34.921,lo:128.033,km:5}); const M=__QA.sgMerge(parts), S=M.sg;
      const names=parts.map(([sg])=>sg.n), tot=parts.reduce((a,[sg,i])=>a+i.length,0);
      let okName=true, okCode=true, okDong=true, okRing=true;
      parts.forEach(([sg,idx],k)=>idx.forEach((i,j)=>{const g=M.off[k]+j;
        if(S.sn[g]!==sg.n)okName=false; if(S.sc[g]!==sg.c)okCode=false;
        if(S.d[S.di[g]]!==((sg.d&&sg.di?sg.d[sg.di[i]]:'')||''))okDong=false; if(S.ri[g]!==(sg.ri?sg.ri[i]:-1))okRing=false;}));
      return {names,tot,n:S.p.length/2,off:M.off,okName,okCode,okDong,okRing,asc:M.off.every((v,i)=>i===0?v===0:v>M.off[i-1])};})()""")
    check('W6b 합치기: 사천시·남해군 두 구역이 한 목록으로(점 수 합, 점마다 시·군·구 이름·코드·동·섬 고리 그대로)',
          len(mg['names'])>=2 and mg['n']==mg['tot'] and mg['okName'] and mg['okCode'] and mg['okDong'] and mg['okRing'] and mg['asc'], mg)
    E("AndroidBridge._p.recBasis='me'; AndroidBridge._p.recKm='5'; __QA.placeMe(34.921,128.033,20); document.querySelector('.ptabs [data-tab=rec]').click()"); pg.wait_for_timeout(800)
    E("__QA.REC.res=null; document.querySelector('#recGo').click()")
    for _ in range(300):
        if E("!__QA.REC.busy&&!!__QA.REC.res"): break
        pg.wait_for_timeout(300)
    RM = E("__QA.REC.res")
    nm = [c.get('sgN') for c in RM.get('pick',[]) if not c.get('fav')]
    check('W6c 경계에 걸친 반경 추천: 두 구역을 한 번에 계산하고 점마다 원래 시·군·구 이름이 남음, 지역 평균 수온 하나',
          RM and not RM.get('err') and len(RM.get('parts',[]))>=2 and nm and all(n in RM['parts'] for n in nm) and (RM.get('Tmed') is None or isinstance(RM['Tmed'],(int,float))), [RM.get('parts'), nm, RM.get('err')])
    E("AndroidBridge._p.recBasis='area'; document.querySelector('.ptabs [data-tab=rec]').click()"); pg.wait_for_timeout(500)
    E("window.__wav=3.0; __QA.REC.res=null; __QA.WIND.key=''; document.querySelector('#recGo').click()")
    for _ in range(300):
        if E("!__QA.REC.busy&&!!__QA.REC.res"): break
        pg.wait_for_timeout(300)
    R2=E("__QA.REC.res"); pens=[c['pen'] for c in R2['pick'] if not c.get('fav')]
    check('W9 파도 2.5m 넘으면 감점 + 이유에 파고 경고 표식',
          pens and all(abs(p-0.15)<1e-6 for p in pens) and E("""() =>
              [...document.querySelectorAll('#recList li:first-child .rc-c .chip')].some(chip =>
                chip.textContent.includes('파도 3.0m') && chip.querySelector('svg[data-symbol="warning"]'))"""), pens)
    # 2단계(r27): 풍속 감점 — 7m/s 이상 -0.03, 10m/s 이상 -0.08, 파고·바람·비 합쳐도 0.25 상한. 바람 자료가 없으면 0.
    def rec_pens(extra):
        E(extra+"; __QA.REC.res=null; __QA.WIND.key=''; document.querySelector('#recGo').click()")
        for _ in range(300):
            if E("!__QA.REC.busy&&!!__QA.REC.res"): break
            pg.wait_for_timeout(300)
        RR=E("__QA.REC.res"); return RR, [c['pen'] for c in RR['pick'] if not c.get('fav')]
    _, p8 = rec_pens("window.__wav=0.5; window.__uuu='8'; window.__vvv='0'")
    _, p11 = rec_pens("window.__wav=0.5; window.__uuu='11'; window.__vvv='0'")
    R3, p3w = rec_pens("window.__wav=3.0; window.__uuu='11'; window.__vvv='0'")
    check('W9b 풍속 8m/s는 -0.03, 11m/s는 -0.08, 파도 3m+11m/s는 0.23 (기상 감점 상한 0.25 아래)',
          p8 and p11 and p3w and all(abs(x-0.03)<1e-6 for x in p8) and all(abs(x-0.08)<1e-6 for x in p11) and all(abs(x-0.23)<1e-6 for x in p3w), [p8[:2], p11[:2], p3w[:2]])
    check('W9c 파고·바람·비가 모두 커도 감점은 0.25에서 멈춤, 바람 자료 없으면 바람 감점 0',
          E("[__QA.wxPen(3,11,50),__QA.wxPen(3,null,50),__QA.wxPen(0.5,8,0),__QA.wxPen(null,null,null),__QA.windPen(7),__QA.windPen(6.9)].map(x=>Math.round(x*1000)/1000)")==[0.25,0.23,0.03,0,0.03,0],
          E("[__QA.wxPen(3,11,50),__QA.wxPen(3,null,50),__QA.wxPen(0.5,8,0)].map(x=>Math.round(x*1000)/1000)"))
    sp = E("(c=>{const p=__QA.scoreParts(c); return [p.pen&&p.pen.name, p.pen&&p.pen.why, p.pen&&Math.round(p.pen.v*100)/100, Math.round(c.pen*__QA.SCORE_SCALE*100)/100]})(__QA.REC.res.pick.find(c=>!c.fav))")
    check('W9d 점수 근거에 파고·바람이 함께 표시되고, 감점 점수가 계산 점수와 같음', sp[0]=='파도·바람·비 감점' and '파도 3.0m' in sp[1] and '바람 11.0m/s' in sp[1] and abs(-sp[3]-sp[2])<0.02, sp)
    wxs = E("""(()=>{const base={best:{sp:0.4,f:1},rocks:1,rule:0.6,ch:0.1,tc:0.5,tnote:'',kind:'보통',str:'mid',score:0.5,pb:0,pen:0};
      const st=o=>__QA.scoreParts({...base,...o}).wxState;
      return [st({wav:0.5,wsp:3}), st({wav:null,wsp:null}), st({pen:0.15,wav:3}), st({wav:null,wsp:4})];})()""")
    check('W9f 날씨 줄: 자료 있고 감점 없으면 ok(양호), 자료 없으면 none(자료 없음), 감점 있으면 pen', wxs == ['ok','none','pen','ok'], wxs)
    # 2026-12-22 위험 날씨 상한(가): 파도 2.5m+/풍속 10m/s+ 이면 점수를 44(약함) 이하로 제한. 자료 없으면 제한 안 함. 점수 근거는 숫자 없이 5단계 말.
    R25, _ = rec_pens("window.__wav=2.5; window.__uuu='5'; window.__vvv='0'")
    R24, _ = rec_pens("window.__wav=2.4; window.__uuu='9.9'; window.__vvv='0'")
    sh=lambda c: __import__('math').floor(c['score']*110+0.5)
    cap = [(bool(c.get('wxCap')), sh(c), c['rawScore']) for c in R25['pick'] if not c.get('fav')]
    cap24 = [(bool(c.get('wxCap')), sh(c), c['rawScore']) for c in R24['pick'] if not c.get('fav')]
    check('W9g 파도 2.5m(바람 5m/s): 원점수가 44를 넘는 자리는 44로 제한(최소 1곳 실제로 걸림), 44 이하는 그대로. 파도 2.4m·바람 9.9m/s는 제한 없음',
          cap and any(w for w,_,_ in cap) and all((w and sc<=44 and raw*110>44) or ((not w) and raw*110<=44.5) for w,sc,raw in cap)
          and cap24 and not any(w for w,_,_ in cap24), [cap[:3], cap24[:3]])
    gw = E("""(()=>{const base={best:{sp:0.4,f:1},rocks:1,rule:0.6,ch:0.1,tc:0.5,tnote:'',kind:'보통',str:'mid',score:0.4,pb:0,pen:0.15,wav:3,wsp:11};
      const lim=o=>{const c={...base,...o}; return [__QA.scoreParts(c).wxCap, __QA.scoreGrade(__QA.shownScore(c.score)).t];};
      const html=__QA.scoreBoxHTML(__QA.scoreParts({...base,wxCap:true}));
      const pt=[...new DOMParser().parseFromString(html,'text/html').querySelectorAll('.pt')].map(e=>e.textContent);
      return {capped:lim({wxCap:true}), notcapped:lim({}), pt, note:/위험한 날씨라 점수를 낮췄어요/.test(html), digits:pt.some(t=>/\d/.test(t)), plusminus:/[+−]\d|\/ \d/.test(html.replace(/<[^>]*>/g,' ').replace(/파도 [\d.]+m|바람 [\d.]+m\/s|\d+m 안|m\/s/g,''))};})()""")
    check('W9h 위험 날씨 상한 표시: wxCap 표시·약함, 점수 근거는 숫자 없이 5단계 말만, 제한 안내 문구', gw['capped'][0] is True and gw['capped'][1]=='약함' and gw['notcapped'][0] is False
          and gw['note'] and not gw['digits'] and not gw['plusminus'] and all(t in ('나쁨','아쉬움','보통','좋음','아주 좋음','도움','없음') for t in gw['pt']), gw)
    lv = E("[1,0.8,0.79,0.6,0.59,0.4,0.39,0.2,0.19,0].map(r=>__QA.SCORE_LEVELS[__QA.scoreLevel(r)])")
    check('W9i 5단계 경계: 80/60/40/20% 이상이 아주 좋음/좋음/보통/아쉬움, 그 아래는 나쁨', lv==['아주 좋음','아주 좋음','좋음','좋음','보통','보통','아쉬움','아쉬움','나쁨','나쁨'], lv)
    # 2026-12-22 비교창(나): 같은 구역(5km 안)이면 추천 점수 + 항목별 5단계 말, 구역이 다르면 점수 없이 실제 값만
    E("__QA.comparePoints.length=0; __QA.comparePoints.push({lat:34.92,lng:128.07,name:'가까운A'},{lat:34.93,lng:128.08,name:'가까운B'}); document.querySelector('#comparePanel').classList.remove('show'); __QA.openComparison()")
    for _ in range(60):
        if E("!!document.querySelector('#compareResults .cmpTable')"): break
        pg.wait_for_timeout(250)
    near = E("document.querySelector('#compareResults').innerText")
    E("__QA.comparePoints.length=0; __QA.comparePoints.push({lat:34.92,lng:128.07,name:'먼A'},{lat:35.10,lng:128.40,name:'먼B'}); __QA.openComparison()")
    for _ in range(60):
        if E("/먼A/.test(document.querySelector('#compareResults').innerText)"): break
        pg.wait_for_timeout(250)
    far = E("document.querySelector('#compareResults').innerText")
    check('W9j 비교창 가까운 두 자리: 추천 점수와 5단계 말이 보이고 숫자 배점(+n/n)은 없음',
          '이 자리 점수' in near and any(w in near for w in ('아주 좋음','좋음','보통','아쉬움','나쁨')) and not __import__('re').search(r'[+−]\d+\s*/\s*\d+', near), near[:400])
    check('W9k 비교창 먼 두 자리(5km 넘음): 점수·5단계 없이 "구역이 달라 견줄 수 없어요"와 실제 값(유속·조석)', '구역이 달라 견줄 수 없어요' in far and '점수로는 견줄 수 없어요' in far and '추천 점수' not in far and '유속' in far, far[:400])
    bd = E("""(()=>{const base={best:{sp:0.4,f:1},rocks:1,rule:0.6,ch:0.1,tc:0.5,tnote:'',kind:'보통',str:'mid',score:0.5,pb:0,pen:0,wav:0.5,wsp:3};
      const mk=(la,lo)=>({lat:la,lng:lo,name:'x',at:Date.now(),speed:0.4,dir:'동',tide:'t',win:null,safety:[],sc:{score:55,parts:__QA.scoreParts(base)}});
      const dl=km=>km/111.32, t=km=>__QA.compareView([mk(34.9,128.0),mk(34.9+dl(km),128.0)],Date.now()).textContent;
      return [/이 자리 점수/.test(t(4.9)), /이 자리 점수/.test(t(5.1)), /구역이 달라/.test(t(5.1))];})()""")
    check('W9l 같은 구역 경계 5km: 4.9km는 점수 비교, 5.1km는 견줄 수 없음', bd==[True,False,True], bd)
    # 2026-12-22 시설 자리(다): 항구·방파제 점이 200m 안이면 암초 항목을 '해당 없음'으로 빼고 나머지를 ÷0.8로 환산. 일반 해안 점은 그대로. 점수 버전 3.
    fac = E("""(()=>{const R=__QA.REC.res, c=R.pick.find(c=>!c.fav);
      const run=()=>__QA.recScore(R.sg,()=>({wins:[c.best.w]}),R.day0,[],null,null,{lat:c.la,lng:c.lo,weather:false,parts:true});
      const keep=__QA.COAST.rows; __QA.COAST.rows=[]; __QA.FAC_CACHE.clear(); const a=run();
      __QA.COAST.rows=[[c.la+0.0005,c.lo,'방파제',0,4,0,0,0]]; __QA.FAC_CACHE.clear(); const b=run();
      __QA.COAST.rows=[[c.la+0.01,c.lo,'먼 방파제',0,4,0,0,0]]; __QA.FAC_CACHE.clear(); const d=run();
      __QA.COAST.rows=keep; __QA.FAC_CACHE.clear();
      const pb=__QA.scoreParts(b), pa=__QA.scoreParts(a), html=__QA.scoreBoxHTML(pb);
      return {a:[!!a.fac,a.rawScore], b:[!!b.fac,b.rawScore], d:[!!d.fac,d.rawScore], rocks:a.rocks, na:pb.rows[1].na===true, naA:!!pa.rows[1].na,
        sumB:pb.rows.reduce((s,r)=>s+r.v,0)/__QA.SCORE_SCALE, html:/해당 없음/.test(html), ver:__QA.SCORE_VER, grade:__QA.scoreGrade(80,3).t};})()""")
    exp = (fac['a'][1]-0.2*min(fac['rocks'],4)/4)/0.8
    check('W9m 시설 자리: 200m 안 항구·방파제 점이면 암초 줄 해당 없음 + 점수=(암초 뺀 점수)÷0.8, 먼 방파제·자료 없음은 그대로, 합계 일치, 버전 3',
          fac['b'][0] and not fac['a'][0] and not fac['d'][0] and abs(fac['b'][1]-exp)<1e-6 and abs(fac['d'][1]-fac['a'][1])<1e-9
          and fac['na'] and not fac['naA'] and fac['html'] and abs(fac['sumB']-fac['b'][1])<1e-6 and fac['ver']==3 and fac['grade']=='좋음', fac)
    ww = E("""(()=>{const th=(Date.now()-new Date().setHours(0,0,0,0))/3600e3, D=n=>({times:[Date.now()],wav:[0.5],pcp:[null],sky:[1],pty:[0],wsp:[n]}); return [__QA.wxWarn(th,34.9,128.1,true,D(11),0).filter(x=>x.includes('바람')), __QA.wxWarn(th,34.9,128.1,true,D(9.9),0).filter(x=>x.includes('바람')), __QA.wxWarn(th,34.9,128.1,true,D(null),0).filter(x=>x.includes('바람'))]})()""")
    check('W9e 풍속 10m/s 이상이면 바람 경고(캐스팅 어려움), 9.9m/s·자료 없음은 경고 없음', len(ww[0])==1 and '11m/s' in ww[0][0] and not ww[1] and not ww[2], ww)
    E("window.__wav=0.5; window.__uuu='2.0'; window.__vvv='-1.0'; __QA.WIND.key=''")
    E("window.__onBack()"); pg.wait_for_timeout(200)
    # 기록: 수온·파고·비 + 관측 기압(늦게 채움)
    for _ in range(100):
        if E("!__QA.REC.busy"): break
        pg.wait_for_timeout(300)
    E("__QA.placeMe(34.93,128.06,20); while(window.__onBack()){}"); E("document.querySelector('#biteFab').click()")
    for _ in range(60):
        L=E("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')")
        if L and L[0].get('pa') is not None: break
        pg.wait_for_timeout(500)
    r=L[0] if L else {}
    check('W10 입질 기록: 수온 예보·파고·하늘·이틀 비', r.get('wt') is not None and r.get('wav') is not None and r.get('sky')=='흐림' and 'rain' in r, {k:r.get(k) for k in ['wt','wav','sky','rain']})
    check('W11 입질 기록: 가까운 조위관측소 관측 수온·기압·3시간 변화 (나중에 채움)', r.get('obsSt')=='삼천포' and r.get('obsWt')==15.2 and abs(r.get('pa',0)-1009.5)<0.01 and r.get('dpa')==-1.5, {k:r.get(k) for k in ['obsSt','obsWt','pa','dpa']})
    E("document.querySelector('#planBtn').click(); document.querySelector('.ptabs [data-tab=log]').click()"); pg.wait_for_timeout(500)
    # 2026-12-08 build-137: 큰 글씨에서 잘리던 한 줄을 이름/값 격자로 바꿨다.
    # 목록은 기압 추세와 반올림한 변화를 보여 주고 CSV는 관측 원값을 보존한다.
    E("document.querySelectorAll('#logList li').forEach(l=>l.classList.add('open'))")  # r13: 조차·바람·수온·기압은 '자세히' 안
    cells=E("""[...document.querySelectorAll('#logList .l2 > .n')].map(e=>{
        const name=e.querySelector('b'), value=e.querySelector('i'), sub=value?.querySelector('small');
        const main=[...(value?.childNodes||[])].filter(n=>n!==sub).map(n=>n.textContent).join('').trim();
        const visible=n=>n?.checkVisibility({visibilityProperty:true,opacityProperty:true})
            && n.getBoundingClientRect().width>0 && n.getBoundingClientRect().height>0;
        return [name?.innerText, main, sub?.innerText||'', !!(visible(name)&&visible(value)&&(!sub||visible(sub)))];
    })""")
    check('W12 기록 격자의 수온·기압 이름과 값',
          [c for c in cells if c[0]=='수온']==[['수온','15.0℃','',True]]
          and [c for c in cells if c[0]=='기압']==[['기압','내려감','3시간 -1',True]], cells)
    E("window.__shared=''; document.querySelector('#logCsv').click()")
    import csv
    from io import StringIO
    table=csv.DictReader(StringIO(E("window.__shared||''").lstrip('\ufeff')))
    rows=[row for row in table if row.get('기록 열쇠')==str(r.get('t'))]
    columns={'관측 수온(℃)','기압(hPa)','3시간 기압 변화','파고(m)','이틀 비(mm)'}
    check('W13 CSV의 날씨 칸과 같은 기록의 기압 원값',
          columns.issubset(table.fieldnames or ()) and len(rows)==1
          and rows[0]['기압(hPa)']=='1009.5' and rows[0]['3시간 기압 변화']=='-1.5',
          [{k:row.get(k) for k in sorted(columns)} for row in rows])
    check('W14 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
