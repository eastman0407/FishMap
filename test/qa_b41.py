# build-41 시험 (REQ-70): 지점 시트를 지도 위 떠 있는 창으로(지도 고정), 손가락 따라가는 접기·펴기(M3·M8), 넓은 잡기 면적, 1/4·튕김 기준. 바탕은 qa_more
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
import sys, time, math, datetime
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
exec(src+'''
    main_tab('map')
    go(12,34.92,128.07,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur&&__QA.RD.pts.length>0&&!__QA.RD.loading"): break
        pg.wait_for_timeout(500)
    pg.set_viewport_size({'width':411,'height':860})
    E("_map.fire('moveend')"); pg.wait_for_timeout(2500)
    def rect(q): return E(f"(()=>{{const r=document.querySelector('{q}').getBoundingClientRect();return [Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),Math.round(r.bottom)];}})()")
    def mid(q): r=rect(q); return [r[0]+r[2]/2, r[1]+r[3]/2]
    def drag(p,dy,slow=True,release=True):
        pg.mouse.move(p[0],p[1]); pg.mouse.down(); n=max(1,int(abs(dy)//10)); 
        for k in range(1,n+1):
            pg.mouse.move(p[0],p[1]+dy*k/n)
            if slow: pg.wait_for_timeout(40)
        if slow: pg.wait_for_timeout(200)
        if release: pg.mouse.up(); pg.wait_for_timeout(350)
    C="(()=>{const c=__QA.map.getCenter();return [+c.lat.toFixed(6),+c.lng.toFixed(6)];})()"
    # build-49 (U-10): M8은 상태창(F28)의 [📈 그래프]로 여는 시트. 아래로 끌면 시트가 내려가고 상태창으로 (두 모습만)
    E("__QA.select(34.92,128.07,'시험 자리')"); pg.wait_for_timeout(600); E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(600)
    m0=rect('#map'); c0=E(C); full=rect('#info')[3]
    MODE="__QA.PV.mode"
    # D1/D2는 시트가 손가락을 따라가고 짧게 놓으면 돌아오는지 본다. 이제 본문을 굴릴 수 있어 손잡이에서 끈다.
    drag(mid('#infoGrip'),30,release=False); hmid=rect('#info')[3]
    check('D1 M8: 손잡이를 30px 내리면 높이가 손가락만큼 줄어듦 (놓기 전)', abs((full-hmid)-30)<=3, [full,hmid])
    pg.mouse.up(); pg.wait_for_timeout(350); back=rect('#info')[3]
    check('D2 1/4 덜 끌고 놓으면 원래대로 (시트 그대로)', abs(back-full)<=2 and E(MODE)=='sheet', [full,back])
    mini=E("__QA.infoMiniH()"); trav=full-mini
    # D3는 같은 자리로 돌아가는 거리 판정을 유지한다. 긴 끌기도 전용 손잡이에서 시작한다.
    selected=E("[__QA.sel().lat,__QA.sel().lng]")
    drag(mid('#infoGrip'),int(trav*0.3)+5)
    check('D3 손잡이를 1/4 넘게 끌고 놓으면 같은 자리의 F28이 다시 뜸', E(MODE)=='card' and E("document.querySelector('#fCard').classList.contains('show')") and not E("document.querySelector('#info').classList.contains('show')") and E("[__QA.sel().lat,__QA.sel().lng]")==selected, E(MODE))
    m1=rect('#map'); c1=E(C)
    # r39: 상태창에서는 재생 줄이 숨어 지도가 그 칸만큼 이어진다(r38 설계). 시트에서 돌아와도 같게 — 높이만 늘고 폭·위치·중심은 그대로.
    check('D4 시트를 내려도 지도(M4) 위치·폭·중심 그대로 (높이는 재생 줄·날짜 칸만큼만 늘 수 있음)', m1[:3]==m0[:3] and m1[3]>=m0[3] and m1[3]-m0[3]<=200 and c1==c0, [m0,m1,c0,c1])
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(500)
    pg.mouse.click(*mid('#iMore')); pg.wait_for_timeout(350); a2=E(MODE)
    pg.mouse.click(*mid('#infoGrip')); pg.wait_for_timeout(450); a3=E(MODE)
    check('D5 다른 곳 톡은 그대로, 손잡이 톡 = 상태창으로', a2=='sheet' and a3=='card', [a2,a3])
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(500)
    # 2026-12-31: ☆은 창 없이 바로 저장한다
    STAR="[__QA.loadFavs().length,document.querySelector('#starBtn').getAttribute('aria-pressed'),document.querySelector('#pointDlg').open]"
    s0=E(STAR); drag(mid('#starBtn'),40); nb=E(STAR)
    if E(MODE)!='sheet': E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(500)
    pg.mouse.click(*mid('#starBtn')); pg.wait_for_timeout(300); nb2=E(STAR)
    check('D6 ☆ 위에서 시작한 끌기로는 저장되지 않고, 누르면 창 없이 저장됨', s0[1:]==['false',False] and nb==s0 and nb2==[s0[0]+1,'true',False], [s0,nb,nb2])
    if nb2: pg.keyboard.press('Escape')
    lg=E("+getComputedStyle(document.querySelector('.legend')).opacity"); fb=E("+getComputedStyle(document.querySelector('#biteFab')).opacity")
    check('D7 시트 펼친 동안 범례(M5)·입질 버튼(M6) 숨김 (build-49)', lg==0 and fb==0, [lg,fb])
    E("__QA.pointView('card')"); pg.wait_for_timeout(250)
    check('D8 상태창일 땐 범례·입질 버튼 보임', E("+getComputedStyle(document.querySelector('.legend')).opacity")==1 and E("+getComputedStyle(document.querySelector('#biteFab')).opacity")==1)
    E("__QA.pointView('none')")
    # 2026-12-24: 끌던 '지금 카드'(M3)와 조석 칩은 없어졌다(D9 삭제). 지도 도구와 오늘 탭의 조석 단추를 잰다.
    sd=rect('.side'); W0=E("innerWidth")
    hits=E("[...document.querySelectorAll('.side .ibtn')].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect();return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))})")
    check('D10 시트를 닫은 뒤 오른쪽 도구가 화면 안에 있고 모든 단추에 닿음', sd[0]+sd[2]<=W0 and len(hits)>=3 and all(hits), [sd,W0,hits])
    main_tab('today'); pg.locator('#todayTide').scroll_into_view_if_needed(); pg.locator('#todayTide').click(timeout=5000)
    pg.wait_for_timeout(400); p3=E("document.querySelector('#tidePanel').classList.contains('show')"); E("document.querySelector('#tidePanel').classList.remove('show')"); pg.wait_for_timeout(200)
    drag(mid('#todayTide'),-60); pg.wait_for_timeout(200); p3b=E("document.querySelector('#tidePanel').classList.contains('show')")
    check('D13 🌊 줄 그냥 누르면 오늘 조석(P3), 끌면 안 열림', p3 and not p3b, [p3,p3b])
    main_tab('map')
    H=E("""new Promise(r=>{const m=document.querySelector('#map'); let h=m.clientHeight, n=0; const t=setInterval(()=>{const v=m.clientHeight; n=v===h?n+1:0; h=v; if(n>=8){clearInterval(t); r(h);}},150);})""")   # 유속 줄이 다 커진 뒤에 잰다
    ll=E(f"(()=>{{const p=__QA.map.containerPointToLatLng([200,{H}-40]);return [p.lat,p.lng];}})()")
    E(f"__QA.select({ll[0]},{ll[1]},'아래쪽 자리')"); pg.wait_for_timeout(500); E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(900)
    ih=rect('#info')[3]; y=E(f"__QA.map.latLngToContainerPoint([{ll[0]},{ll[1]}]).y")
    # r31(2026-12-15 사용자 결정): 상세 시트를 열어도 지도는 움직이지 않는다. 닫으면 자리가 그대로 보인다.
    check('D14 그래프 시트를 열어도 지도가 움직이지 않음', abs(y-(H-40))<=1 and ih>0, [y,H,ih])
    check('D15 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
