# 오늘 탭 '오늘 추천' 세 곳 (REQ-71). 바탕은 qa_more
# 2026-12-24: build-42의 '지금 카드'·보기 토글(#nowHead·#nowSeg·#ncPages·#tideChip)은 개편 때 없어졌다.
#   살아남은 추천 줄·상태창·출조 도우미와, 그때 재던 뜻(폭 안에 들어가나·누르면 어디로 가나)을 지금 화면에서 잰다.
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
import sys, time, math, datetime
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
src=src.replace("""  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""",
"""  if(url.includes('tideFcstHghLw')&&window.__tideDown)return reply(-1,'x');
  if(url.includes('tideFcstHghLw')){const q=new URL(url).searchParams; window.__tideCalls=(window.__tideCalls||0)+1;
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
      for(const [c,v] of [['UUU','2.0'],['VVV','-1.0'],['WAV',String(window.__wav||0.5)],['PCP',h<=0?(window.__pcp||'강수없음'):'강수없음'],['SKY','4'],['PTY','0']])items.push({category:c,fcstDate:fd,fcstTime:ft,fcstValue:v});}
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
src=src.replace("dataKey:'K'", "dataKey:'K',todayPlaceV1:JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'})")
exec(src+'''
    import re
    pg.set_viewport_size({'width':411,'height':860})
    go(12,34.92,128.07,0)
    main_tab('today')
    for _ in range(300):
        if E("document.querySelectorAll('#nowRec .rr').length>0"): break
        pg.wait_for_timeout(300)
    rows=lambda: E("[...document.querySelectorAll('#nowRec .rr')].map(r=>[r.querySelector('.rrRank').textContent,r.querySelector('strong').textContent.trim(),r.querySelector('small')?.textContent||'',r.querySelector('.sc').textContent])")
    rr=rows(); sc=[int(re.sub('[^0-9]','',x[3]) or -1) for x in rr]
    check('K1 오늘 추천 3곳: 순위·이름·점수(높은 순)·거리', len(rr)==3 and [x[0] for x in rr]==['1','2','3'] and all(x[1] for x in rr) and sc==sorted(sc,reverse=True) and min(sc)>=0 and all('\xa0km' in x[2] for x in rr), rr)
    check('K2 승부는 지금·시각·끝남·날짜 중 하나로 적는다', all(re.search('지금 승부 · |승부 [0-9]+:[0-9]+–|승부는 끝났어요|승부 내일 |승부 .*[0-9]+:[0-9]+',x[2]) for x in rr), [x[2] for x in rr])
    bad=[]
    for w in (320,360,411):
        for fs in (1,1.3,1.7):
            pg.set_viewport_size({'width':w,'height':780}); E(f"document.documentElement.style.setProperty('--fs','{fs}')"); pg.wait_for_timeout(120)
            v=E("(()=>{const c=document.querySelector('#nowCard').getBoundingClientRect();return [...document.querySelectorAll('#nowRec .rr')].map(r=>{const b=r.getBoundingClientRect();const kids=[...r.querySelectorAll('.rrRank,.rrPlace,.sc')].map(x=>x.getBoundingClientRect());return [b.right<=innerWidth+.5&&b.right<=c.right+.5,b.height>=44,kids.every(k=>k.right<=b.right+.5&&k.left>=b.left-.5),kids[0].right<=kids[1].left+.5&&kids[1].right<=kids[2].left+.5];});})()")
            if len(v)!=3 or not all(all(x) for x in v): bad.append([w,fs,v])
    check('K3 폭 320·360·411, 글자 100·130·170%에서 추천 줄이 카드 안에 들고 겹치지 않으며 44px 이상', not bad, bad[:3])
    E("document.documentElement.style.removeProperty('--fs')"); pg.set_viewport_size({'width':411,'height':860}); pg.wait_for_timeout(200)
    st=lambda: E("[document.body.dataset.main,document.querySelector('#pinPop').classList.contains('show'),document.querySelector('#info').classList.contains('show'),document.querySelector('#fCard').classList.contains('show')]")
    if len(rr)==3:
        pg.locator('#nowRec .rr').nth(1).click(); pg.wait_for_timeout(700); s1=st(); name=E("document.querySelector('#pinPop').textContent")
        check('K4 추천 줄을 누르면 지도에 그 자리 추천 상태창만 뜬다', s1==['map',True,False,False] and rr[1][1] in name, [s1,rr[1][1],name[:60]])
        main_tab('today'); pg.wait_for_timeout(400)
        check('K5 오늘 탭으로 돌아오면 추천 목록 그대로', rows()==rr, rows())
    else:
        check('K4 추천 줄을 누르면 지도에 그 자리 추천 상태창만 뜬다', False, '추천 줄이 없다'); check('K5 오늘 탭으로 돌아오면 추천 목록 그대로', False, '추천 줄이 없다')
    pg.locator('#todayPlan').scroll_into_view_if_needed(); pg.locator('#todayPlan').click(); pg.wait_for_timeout(400)
    check('K6 [출조 도우미]가 열린다', E("document.querySelector('#planPanel').classList.contains('show')"))
    E("while(window.__onBack&&window.__onBack()){}"); pg.wait_for_timeout(200)
    # 예외: 계산이 실패하면 이유와 [다시 시도], 누르면 다시 받는다
    main_tab('today'); E("__QA.REC.today={pick:[],err:'해안 자료를 못 받았어요'}; __QA.nowRecRender()"); pg.wait_for_timeout(200)
    e1=E("[document.querySelector('#nowRec').innerText,!!document.querySelector('#nowRec [data-retry-today]')]")
    if e1[1]: E("document.querySelector('#nowRec [data-retry-today]').click()")
    for _ in range(300):
        if E("document.querySelectorAll('#nowRec .rr').length>0"): break
        pg.wait_for_timeout(300)
    check('K7 추천을 못 만들면 이유와 [다시 시도], 누르면 다시 계산해 3곳', '해안 자료를 못 받았어요' in e1[0] and e1[1] and len(rows())==3, [e1,rows()])
    # 예외: 조석 관측소를 찾는 동안 둘이 함께 물으면 같은 답을 받는다(예전에는 뒤에 물은 쪽이 '없음'을 받아 추천의 승부시간이 하루 내내 비었다)
    c0=E("window.__tideCalls||0"); sh=E("(async()=>{AndroidBridge.setPref('tideSt2','null');__QA.TIDE.st=null;__QA.TIDE.scan=null;const [a,b]=await Promise.all([__QA.tideStations(),__QA.tideStations()]);return [a&&a.length,b&&b.length,a===b,__QA.TIDE.scan];})()"); c1=E("window.__tideCalls||0")
    check('K8 조석 관측소를 찾는 중에 또 물어도 한 번만 찾고 같은 답', sh[0]>=1 and sh[2] and sh[3] is None and c1-c0<=E("__QA.TIDE_CODES.length"), [sh,c1-c0,E("__QA.TIDE_CODES.length")])
    # 예외: 조석이 끊긴 채 만든 추천 → 승부시간 없이 보이고, 10분 안에는 다시 묻지 않으며, 10분 뒤(또는 인터넷이 돌아오면) 다시 만든다
    def wait_rec(cond,n=200):
        for _ in range(n):
            if E("!__QA.REC.busy") and E(cond): return True
            pg.wait_for_timeout(200)
        return False
    E("window.__tideDown=true; __QA.REC.ex=new Map(); localStorage.clear(); caches&&0; window.__cache&&window.__cache.clear&&window.__cache.clear(); __QA.REC.todayKey=null; __QA.nowRecRender(true)"); pg.wait_for_timeout(300)
    ok=wait_rec("!!__QA.REC.today"); a=[E("__QA.REC.today&&__QA.REC.today.noTide"),rows()]
    check('K9 조석이 끊겨도 추천 3곳은 보이고 승부시간은 지어내지 않는다', ok and a[0] is True and len(a[1])==3 and all('승부' not in x[2] and '지금' not in x[2] for x in a[1]), a)
    r0=E("window.__r0=__QA.REC.today;1"); E("__QA.nowRecRender(true)"); pg.wait_for_timeout(500); same=E("__QA.REC.today===window.__r0&&!__QA.REC.busy")
    E("__QA.REC.today.at=Date.now()-11*60000; __QA.nowRecRender(true)"); busy=E("__QA.REC.busy"); keep=len(rows()); wait_rec("true"); fail=[E("!!__QA.REC.today&&!!__QA.REC.today.pick.length"),len(rows())]
    check('K10 10분 안에는 다시 만들지 않고, 10분 뒤 다시 만드는 동안과 또 실패했을 때 보이던 추천을 지우지 않는다', same and busy and keep==3 and fail==[True,3], [same,busy,keep,fail])
    E("window.__tideDown=false; window.dispatchEvent(new Event('online'))"); ok=wait_rec("__QA.REC.today&&!__QA.REC.today.noTide"); b=rows()
    check('K11 인터넷이 돌아오면 승부시간이 들어온다', ok and len(b)==3 and all(re.search('지금 승부 · |승부 [0-9]+:[0-9]+–|승부는 끝났어요|승부 내일 |승부 .*[0-9]+:[0-9]+',x[2]) for x in b), b)
    check('K12 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
