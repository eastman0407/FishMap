import re, io, math, json, time
from PIL import Image, ImageDraw
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, MOCK_URL, QA_DIR
def proj(lat,lng,z):
    s=256*2**z; return ((lng+180)/360*s,(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*s)
CX,CY=proj(34.92,128.07,15)
def tile(z,x,y):
    k=2**(15-z); im=Image.new('RGB',(256,256),(170,211,223)); d=ImageDraw.Draw(im)
    P=lambda gx,gy:((gx/k)-x*256,(gy/k)-y*256)
    d.rectangle([P(CX-2000,CY+150),P(CX+2000,CY+3000)],fill=(242,239,233))
    d.rectangle([P(CX+300,CY+40),P(CX+2000,CY+3000)],fill=(242,239,233))
    d.rectangle([P(CX-60,CY+38),P(CX+300,CY+43)],fill=(170,170,170))
    b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()
stub=(QA_DIR / 'stub.js').read_text(encoding='utf-8')
BRIDGE=r"""
window.__calls=[];
window.AndroidBridge={_p:__PREFS__,shareText(t){window.__shared=t},getPref(k){return this._p[k]||''},setPref(k,v){this._p[k]=v},dropCache(u){__calls.push('drop:'+u.slice(0,60))},clearCache(){},
 httpGet(url,id,m){ __calls.push(url.split('?')[0].split('/').slice(-1)[0]+'|'+m);
  const reply=(c,b)=>setTimeout(()=>window.__nativeCb(id,c,b),5);
  // 조석예보(고,저조) — 활용가이드(261106) 응답 모양 그대로 (예전 시험은 짐작한 '시계열' 모양이라 실기기 결함을 못 잡았음)
  if(url.includes('tideFcstHghLw')){
    const u=new URL(url),code=u.searchParams.get('obsCode'),rd=u.searchParams.get('reqDate');
    if(code!=='DT_0061')return reply(200,JSON.stringify({response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'},body:{}}}));
    const day0=Date.parse(`${rd.slice(0,4)}-${rd.slice(4,6)}-${rd.slice(6,8)}T00:00:00+09:00`),P=12.42*3600e3,items=[],p2=v=>String(v).padStart(2,'0');
    const k0=Math.floor(day0/P);for(let k=k0-2;k<=k0+3;k++)for(const hi of [true,false]){const t=k*P+(hi?P/4:-P/4); if(t<day0||t>=day0+86400e3)continue;
      const d=new Date(t+9*3600e3),pm=d.getUTCHours()>=12;
      items.push({obsvtrNm:'삼천포',lot:'128.069',lat:'34.934',predcDt:`${d.getUTCFullYear()}-${p2(d.getUTCMonth()+1)}-${p2(d.getUTCDate())} ${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}`,predcTdlvVl:(hi?300:0).toFixed(1),extrSe:String(hi?(pm?3:1):(pm?4:2))});}
    items.sort((a,b)=>a.predcDt<b.predcDt?-1:1);
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{totalCount:items.length,items:{item:items.slice(0,+u.searchParams.get('numOfRows')||10)}}}}));}
  if(url.includes('VilageFcst')){const items=[];const d=new Date();d.setMinutes(0,0,0);
    for(let h=-30;h<72;h++){const t=new Date(d.getTime()+h*3600e3);const p=n=>String(n).padStart(2,'0');const fd=`${t.getFullYear()}${p(t.getMonth()+1)}${p(t.getDate())}`,ft=p(t.getHours())+'00';
      items.push({category:'UUU',fcstDate:fd,fcstTime:ft,fcstValue:'6'},{category:'VVV',fcstDate:fd,fcstTime:ft,fcstValue:'0'});}
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{totalCount:items.length,items:{item:items}}}}));}
  const u2=url.replace('https://apis.data.go.kr/1192136/roms/GetRomsApiService','__QA_MOCK_URL__/roms');
  fetch(u2).then(r=>r.text().then(t=>window.__nativeCb(id,r.status,t))).catch(e=>window.__nativeCb(id,-1,String(e)));}};
"""
results=[]
def check(name,cond,detail=''):
    results.append((name,bool(cond),detail)); print(('✅' if cond else '❌'),name,('— '+str(detail) if detail else ''))

def tool(q):  # build-36: 도구 버튼은 레이어 시트 안에 있음 → 시트를 열고 누름
    E(pg,"document.querySelector('#layerPanel').classList.add('show')"); pg.click(q); E(pg,"document.querySelector('#layerPanel').classList.remove('show')")

def open_favorites(pg):
    if pg.locator('#info.show').is_visible():
        pg.evaluate('__QA.INFO_DRAG.animate(true)')
    pg.locator('#mapFavBtn').click()

def page(br,prefs):
    ctx=br.new_context(viewport={'width':390,'height':760},geolocation={'latitude':34.915,'longitude':128.06},permissions=['geolocation'])
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script(BRIDGE.replace('__PREFS__',json.dumps(prefs)).replace('__QA_MOCK_URL__',MOCK_URL))
    pg.route('**/leaflet.min.js',lambda r:r.fulfill(body=stub,content_type='text/javascript'))
    pg.route('**/leaflet.min.css',lambda r:r.fulfill(body='',content_type='text/css'))
    def ht(r):
        m=re.search(r'/(\d+)/(\d+)/(\d+)\.png',r.request.url)
        if not m: return r.abort()
        z,x,y=map(int,m.groups()); r.fulfill(body=tile(z,x,y),content_type='image/png',headers={'Access-Control-Allow-Origin':'*'})
    pg.route('**/tile.openstreetmap.org/**',ht)
    pg.route('**/nominatim.openstreetmap.org/**',lambda r:r.fulfill(body=json.dumps([{'name':'신수도','display_name':'신수도, 사천시, 경상남도','lat':'34.905','lon':'128.06'}]),content_type='application/json',headers={'Access-Control-Allow-Origin':'*'}))
    pg.goto(APP_URL); pg.wait_for_timeout(1500)
    pg.locator('[data-main-tab=map]').click()
    if pg.locator('#onbX').is_visible():
        pg.locator('#onbX').click()
    return pg,errs
E=lambda pg,js:pg.evaluate(js)

with sync_playwright() as p:
    br=launch_chromium(p)
    # ===== A. 키 없는 샘플 모드 =====
    print('\n[A] 샘플 모드 (키 없음)')
    pg,errs=page(br,{})
    check('A1 앱 시작·오류 없음', not errs, errs[:2])
    check('A2 샘플 배지', '샘플' in pg.inner_text('.samplebadge'), pg.inner_text('.samplebadge'))
    E(pg,"_map._z=10;_map.fire('moveend')"); pg.wait_for_timeout(1500)
    check('A3 흐름선 입자 생성', E(pg,"__QA.parts().length")>100, E(pg,"__QA.parts().length"))
    v=E(pg,"JSON.stringify(__QA.flowAt(34.9,128.0,__QA.tMin()/60))")
    check('A4 샘플 흐름값 계산', v and 'vE' in v, v)
    pg.close()

    # ===== B. 실제 예보 모드 =====
    print('\n[B] 실제 예보 모드 (키 있음)')
    pg,errs=page(br,{'dataKey':'TESTKEY'})
    E(pg,"__QA.SIMMODE.on=false; _map.fire('moveend')")  # 2026-12-26: 항내 추정이 기본 → B절은 기본 예보를 재므로 계산만 끈다(D절이 계산을 잰다)
    try:
        # 2026-12-06: 딱지 글귀가 '실제 예보' → '실제'로 짧아졌다(한 줄 규칙). '샘플'과 한 쌍이다.
        pg.wait_for_function("document.querySelector('.samplebadge').textContent === '실제'", timeout=30000)
    except PlaywrightTimeoutError:
        pass
    badge=pg.inner_text('.samplebadge')
    check('B1 실제 예보 배지', badge=='실제', badge)
    E(pg,"_map._z=11;_map.fire('moveend')"); pg.wait_for_timeout(4000)
    check('B2 ROMS 자료 수신·보간(REQ-07)', E(pg,"__QA.RD.pts.length")>0 and E(pg,"__QA.RD.times.length")>0, f"{E(pg,'__QA.RD.pts.length')}지점 {E(pg,'__QA.RD.times.length')}시각")
    v=E(pg,"(()=>{const f=__QA.flowAt(34.9,128.05,__QA.tMin()/60);return f?Math.hypot(f.vE,f.vN):null})()")
    check('B3 지점 유속 값', v is not None and 0<=v<5, v)
    # 광역(8단계)
    E(pg,"_map._z=8;_map.fire('moveend')"); pg.wait_for_timeout(3000)
    check('B4 광역 8단계 표시(REQ-18)', E(pg,"__QA.RD.pts.length")>0 and '자료 없음' not in pg.inner_text('.samplebadge'), pg.inner_text('.samplebadge'))
    E(pg,"_map._z=11;_map.fire('moveend')"); pg.wait_for_timeout(2500)
    # 흐름선 이동량 보정은 낚시 기준 색 단계에 영향을 주지 않는다.
    check('B5 색 단계 고정(빨강 2.0)', E(pg,"__QA.VIEW.breaks")==[0.3,0.6,1,1.4,1.7,2], E(pg,"__QA.VIEW.breaks"))
    # 지점 선택·정보카드
    E(pg,"_map.fire('contextmenu',{latlng:{lat:34.9,lng:128.05}})"); pg.wait_for_timeout(800)
    check('B6 지점 정보카드(상태창 F28, build-49)', pg.is_visible('#fCard') and 'm/s' in pg.inner_text('#iSpeed'), pg.inner_text('#iSpeed')+' '+pg.inner_text('#iDir'))
    check('B7 유속 그래프 이벤트(물 약해짐)', len(E(pg,"__QA.EV().slack"))>0, pg.inner_text('#iSlack'))
    # 시간 슬라이더
    # build-126: 실제 현재를 따라갈 때는 '현재로'가 숨는다.
    if pg.is_visible('#nowBtn'):
        pg.click('#nowBtn')
    pg.locator('#fCard [data-timechip]').click()
    pg.fill('#slider','600'); pg.dispatch_event('#slider','input'); pg.wait_for_timeout(300)
    check('B8 시간 슬라이더', E(pg,"__QA.tMin()")==600, pg.inner_text('#timeLabel'))
    pg.click('#play'); pg.wait_for_timeout(1500); t1=E(pg,"__QA.tMin()"); pg.click('#play')
    check('B9 재생 버튼', t1>600, f"600→{t1:.0f}")
    pg.locator('#timeBack').click()
    # 저장한 자리
    # 2026-12-31: ☆은 창 없이 바로 저장, 이름·메모는 저장 목록의 '관리'에서 고친다
    pg.click('#fcStar'); f1=E(pg,"[__QA.loadFavs().length,document.querySelector('#fcStar').getAttribute('aria-pressed'),document.querySelector('#pointDlg').open]")
    check('B10a ☆ 한 번에 창 없이 저장(REQ-06)', f1==[1,'true',False], f1)
    open_favorites(pg)
    row=pg.locator('#favList .fav').first; row.locator('.favMore').click(); row.get_by_role('button',name='이름·메모 고치기',exact=True).click()
    dlg=pg.get_by_role('dialog',name='이름·메모 고치기')
    dlg.get_by_label('자리 이름').fill('테스트포인트')
    dlg.get_by_label('메모 (선택)',exact=True).fill('썰물 때 문어')
    dlg.get_by_role('button',name='저장',exact=True).click()
    check('B10 저장 목록의 고치기 창에서 이름·메모 저장(REQ-06)', any(f['name']=='테스트포인트' and f.get('memo')=='썰물 때 문어' for f in E(pg,"__QA.loadFavs()")))
    check('B11 저장한 자리 목록에 현재 흐름', 'm/s' in pg.inner_text('#favList') or '불러와요' in pg.inner_text('#favList'), pg.inner_text('#favList')[:60])
    # build-126 E-6: 행의 더보기 메뉴를 열어 지운다.
    row=pg.locator('#favList .fav',has_text='테스트포인트')
    row.locator('.favMore').click()
    row.get_by_role('button',name='지우기',exact=True).click(); pg.wait_for_timeout(200)
    check('B12 저장한 자리 삭제', len(E(pg,"__QA.loadFavs()"))==0)
    pg.click('#favClose')
    # 검색
    pg.fill('#q','삼천포'); pg.press('#q','Enter'); pg.wait_for_timeout(1800)
    check('B13 내장 포인트 검색(REQ-05)', '삼천포항' in pg.inner_text('#results'))
    pg.fill('#q','신수도'); pg.press('#q','Enter'); pg.wait_for_timeout(2000)
    check('B14 지역 검색(인터넷)', '신수도' in pg.inner_text('#results'), pg.inner_text('#results')[:80])
    pg.click("#results div[data-lat][data-name='신수도']"); pg.wait_for_timeout(800)
    check('B15 검색결과 이동·선택', E(pg,"__QA.sel()&&__QA.sel().name")=='신수도', [E(pg,"__QA.sel()&&__QA.sel().name"), pg.locator('#results').text_content()[:200]])
    # 현위치
    pg.click('#locBtn'); pg.wait_for_timeout(2000)
    check('B16 현위치(REQ-04)', E(pg,"__QA.sel()&&__QA.sel().name")=='내 위치', E(pg,"JSON.stringify(__QA.sel())"))
    # 뒤로가기
    r=E(pg,"window.__onBack()")
    check('B17 뒤로가기 → 정보창 닫기', r is True and not E(pg,"!!__QA.sel()"))
    # 지도 순환
    m0=E(pg,"__QA.mode()"); tool('#layerBtn'); m1=E(pg,"__QA.mode()"); tool('#layerBtn'); m2=E(pg,"__QA.mode()")
    check('B18 지도 전환(REQ-03/20)', m0!=m1 and m1!=m2 or (m0!=m1), f"{m0}→{m1}→{m2}")
    pg.close()

    # ===== C. 바람 =====
    print('\n[C] 바람 (REQ-12)')
    pg,errs=page(br,{'dataKey':'TESTKEY','vworldKey':'VW'})
    tool('#windBtn'); pg.wait_for_timeout(2500)
    check('C1 바람 예보 수신', E(pg,"!!__QA.WIND.data"), E(pg,"__QA.WIND.data&&__QA.WIND.data.times.length"))
    w=E(pg,"__QA.windText(__QA.tH())")   # 바람 칩은 없어졌고 같은 글자를 오늘 탭과 자리 카드가 쓴다
    check('C2 바람 글자', '서풍' in w and 'm/s' in w, w)
    tool('#layerBtn'); m1=E(pg,"__QA.mode()"); tool('#layerBtn'); m2=E(pg,"__QA.mode()"); tool('#layerBtn'); m3=E(pg,"__QA.mode()")
    check('C3 브이월드 키 있을 때 3단 순환', [m1,m2,m3]==['esri','street','sat'], [m1,m2,m3])
    pg.close()

    # ===== D. 항내 추정 =====
    print('\n[D] 항내 추정 (REQ-09/11)')
    pg,errs=page(br,{'dataKey':'TESTKEY'})
    E(pg,"document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")  # 흐름선과 함께 기본 켜짐. 꺼져 있으면 켠다.
    E(pg,"_map._z=16;_map.fire('moveend')")
    done=False
    for k in range(50):
        pg.wait_for_timeout(1000)
        if E(pg,"__QA.SIM.done"): done=True; break
    check('D1 항내 계산 완료', done, f"구역 {E(pg,'__QA.SIM.view.length')}개 badge={pg.inner_text('.samplebadge')}")
    PT="JSON.stringify([[34.918,128.065],[34.921,128.072],[34.916,128.075]].map(([a,o])=>{const v=__QA.flowAt(a,o,__QA.tH());return v?[+v.vE.toFixed(6),+v.vN.toFixed(6)]:null}))"
    u=E(pg,PT)
    E(pg,"_map.panBy(80,-60)"); pg.wait_for_timeout(1500)
    for k in range(40):
        if E(pg,"__QA.SIM.done"): break
        pg.wait_for_timeout(1000)
    check('D2 조금 이동해도 같은 곳 결과 동일(재현성)', E(pg,PT)==u, u)
    # build-66: 화면의 고정 격자에서 실제 추정값이 나온 지점을 눌러 표시를 확인한다.
    est=E(pg,"""()=>{
      const {W,H,tH,isWater,flowSee}=__QA;
      for(let row=1;row<12;row++)for(let col=1;col<12;col++){
        const x=col*W()/12,y=row*H()/12;
        if(!isWater(x,y))continue;
        const latlng=_map.containerPointToLatLng([x,y]);
        const v=flowSee(latlng.lat,latlng.lng,tH());
        if(v?.est&&!v.pend&&!v.stuck){_map.fire('contextmenu',{latlng});return latlng;}
      }
      return null;
    }""")
    pg.wait_for_timeout(500)
    speed,state,source=[pg.inner_text(q) for q in ('#iSpeed','#iState','#pointDataStatus')]
    check('D3 항내 지점 카드 "추정" 표시', bool(est) and pg.is_visible('#fCard') and ('추정' in state or '추정' in source or '약' in speed), [est,speed,state,source])
    pg.close()

    # ===== E. 바위·조위 =====
    print('\n[E] 바위·조위 (REQ-13/14)')
    pg,errs=page(br,{'dataKey':'TESTKEY','rockOn':'1'})
    E(pg,"_map._z=13;_map._c={lat:34.92,lng:128.07};_map.fire('moveend')"); pg.wait_for_timeout(5000)
    check('E1 바위 자료 로드', E(pg,"__QA.ROCK.data&&__QA.ROCK.data.length")==9762, E(pg,"__QA.ROCK.data&&__QA.ROCK.data.length"))
    # 다른 레이어의 clearLayers()도 지우는 창 전역 기록 대신, 해당 그리기의 바위만 읽는다.
    drawn= """async()=>{
      const make=L.circleMarker, marks=[];
      L.circleMarker=(point,options)=>{if(options.pane==='rocks')marks.push(options);return make(point,options);};
      try{await __QA.drawRocks();return marks.map(({color,fillOpacity})=>[color,fillOpacity]);}
      finally{L.circleMarker=make;}
    }"""
    nr=len(E(pg,drawn))
    check('E2 화면 내 바위 표시', nr>0, f"{nr}개")
    check('E3 조위 지점 인식', E(pg,"__QA.TIDE.cur&&__QA.TIDE.cur.st.n")=='삼천포', E(pg,"__QA.TIDE.err"))
    tn=E(pg,"__QA.tideNow()")
    check('E4 현재 조위(m)', tn is not None and -1<tn<4, tn)
    # build-118 C-06-5: 같은 조위에서 잠긴 점과 드러난 점은 색과 원 채움이 다르다.
    E(pg,"__QA.ROCK.data=[[34.92,128.07,1,1],[34.921,128.07,1,-10]]")
    marks=E(pg,drawn)
    check('E5 잠김/드러남은 색이 다르고 속 빈 원/채운 원으로 구분', len(marks)==2 and marks[0][0]!=marks[1][0] and marks[0][1]==.12 and marks[1][1]==.9, marks)
    E(pg,"_map._z=10;_map.fire('moveend')"); pg.wait_for_timeout(800)
    check('E6 12단계 미만엔 바위 숨김', E(pg,drawn)==[])
    pg.close()

    # ===== F. 오류 상황 =====
    print('\n[F] 오류 상황')
    pg,errs=page(br,{'dataKey':'TESTKEY'})
    tool('#setBtn'); pg.evaluate("document.querySelector('#grpKey').open=true"); pg.click('#keyTest'); pg.wait_for_timeout(2000)
    check('F1 연결 시험 버튼', '성공' in pg.inner_text('#testOut'), pg.inner_text('#testOut')[:50])
    pg.click('#setClose')
    check('F2 전체 시험 중 스크립트 오류 없음', not errs, errs[:3])
    pg.close()
    print('\n[G] 조석예보 미신청 상태 (결함 회귀 시험)')
    G_BRIDGE=BRIDGE.replace("if(url.includes('tideFcstHghLw')){","if(url.includes('tideFcstHghLw')){return reply(200,'<OpenAPI_ServiceResponse><cmmMsgHeader><returnAuthMsg>SERVICE_KEY_IS_NOT_REGISTERED_ERROR</returnAuthMsg></cmmMsgHeader></OpenAPI_ServiceResponse>');")
    BR0=BRIDGE; BRIDGE=G_BRIDGE
    pg,errs=page(br,{'dataKey':'TESTKEY','rockOn':'1'})
    BRIDGE=BR0
    E(pg,"_map._z=13;_map.fire('moveend')"); pg.wait_for_timeout(5000)
    calls=E(pg,"__calls.filter(c=>c.startsWith('GetTideFcstHghLwApiService'))")
    check('G1 미신청 응답을 저장하지 않음(저장시간 0)', calls and all(c.endswith('|0') for c in calls), f"{len(calls)}회, 예:{calls[:1]}")
    check('G2 미신청 안내 표시', '활용신청' in E(pg,"__QA.TIDE.err"), E(pg,"__QA.TIDE.err"))
    n1=len(calls); E(pg,"_map.panBy(50,0)"); pg.wait_for_timeout(2500)
    n2=E(pg,"__calls.filter(c=>c.startsWith('GetTideFcstHghLwApiService')).length")
    check('G3 실패 후 지도 이동해도 재탐색 안 함(하루)', n2==n1, f"{n1}→{n2}")
    tool('#setBtn'); pg.evaluate("document.querySelector('#grpKey').open=true"); before_save=E(pg,"+AndroidBridge.getPref('tideScanFailAt2')"); pg.click('#keySave'); pg.wait_for_timeout(300)
    check('G4 설정 저장하면 재탐색 허용', before_save>0 and (lambda v:v==0 or v>before_save)(E(pg,"+AndroidBridge.getPref('tideScanFailAt2')")))   # 풀리자마자 다시 찾다 실패하면 새 시각이 적힌다
    check('G5 스크립트 오류 없음', not errs, errs[:2])
    pg.close()
    print('\n[H] 개선 5종 (REQ-22~26)')
    pg,errs=page(br,{'dataKey':'TESTKEY','rockOn':'1'})
    lab=pg.inner_html('#timeLabel')
    check('H1 물때 표시(남해 8물때식)', ('물' in lab or '조금' in lab or '무시' in lab) and '음 ' in lab, re.sub('<[^>]+>',' ',lab))
    m=E(pg,"__QA.mulddae(Date.parse('2026-11-14T12:00:00+09:00'),false).name+'/'+__QA.mulddae(Date.parse('2026-11-14T12:00:00+09:00'),true).name")
    check('H2 물때식 구분 (남해 13물 / 서해 12물)', m=='13물/12물', m)
    E(pg,"_map.fire('contextmenu',{latlng:{lat:36.33,lng:126.5}})"); pg.wait_for_timeout(500)
    check('H3 서해 지점 누르면 7물때식', (lambda t: any(k in t for k in ['물','조금','무시']) and E(pg,"__QA.mulddae(Date.now(),true).name") in t)(pg.locator('#timeLabel').text_content()), pg.locator('#timeLabel').text_content())   # 시간 막대가 접혀 있어도 글자는 바뀐다
    E(pg,"_map._z=13;_map._c={lat:34.92,lng:128.07};_map.fire('moveend')"); pg.wait_for_timeout(5000)
    E(pg,"__QA.pointView('none')")  # U-27(build-52): 창이 떠 있으면 지도 누르기 = 닫기 → 먼저 닫고 새 자리 누름
    E(pg,"_map.fire('contextmenu',{latlng:{lat:34.915,lng:128.06}})"); pg.wait_for_timeout(800)
    ts=pg.inner_text('#iTide'); nowh=E(pg,"__QA.tideNow()")   # 칸 이름이 '물높이'에서 만조·간조 시각(물높이 m)으로 바뀌었다
    check('H4 만조·간조 시각과 물높이 표시(REQ-22)', len(re.findall(r'(만조|간조) (?:내일 )?\d\d:\d\d \(-?\d+\.\d ?m\)',ts))==2 and nowh is not None, [ts,nowh])
    # 따라가기
    pg.click('#locBtn'); pg.wait_for_timeout(1500)
    pg.click('#locBtn'); pg.wait_for_timeout(800)
    check('H5 ◎ 두 번 → 따라가기 켜짐(REQ-24)', E(pg,"__QA.FOLLOW.on") and 'follow' in pg.get_attribute('#locBtn','class'))
    pg.context.set_geolocation({'latitude':34.905,'longitude':128.075}); pg.wait_for_timeout(2500)
    s2=E(pg,"__QA.sel()")
    check('H6 걸어가면 내 위치 갱신 (GPS 잠깐 끊겨도 유지)', s2 and abs(s2['lat']-34.905)<1e-4 and E(pg,"__QA.FOLLOW.on"), s2)
    E(pg,"_map.fire('dragstart')"); pg.wait_for_timeout(300)
    check('H7 지도 손으로 움직이면 따라가기 꺼짐', not E(pg,"__QA.FOLLOW.on"))
    # 저장한 자리 백업
    pg.click('#fcStar'); open_favorites(pg)
    row=pg.locator('#favList .fav').first; row.locator('.favMore').click(); row.get_by_role('button',name='이름·메모 고치기',exact=True).click()
    dlg=pg.get_by_role('dialog',name='이름·메모 고치기')
    dlg.get_by_label('자리 이름').fill('백업시험A')
    dlg.get_by_label('메모 (선택)',exact=True).fill('선착장 앞')
    dlg.get_by_role('button',name='저장',exact=True).click()
    pg.click('#favExport'); pg.wait_for_timeout(300)
    shared=E(pg,"window.__shared||''")
    check('H8 저장한 자리 백업 보내기(REQ-25)', shared.startswith('바다흐름지도-즐겨찾기:') and '백업시험A' in shared and '선착장 앞' in shared, shared[:90])
    check('H9 스크립트 오류 없음', not errs, errs[:2])
    pg.close()
    # 새 폰(빈 앱)에 복원
    pg,errs=page(br,{})
    open_favorites(pg); pg.click('#favImportOpen'); pg.fill('#favImportText','카톡에서 복사:\n'+shared); pg.click('#favImport'); pg.wait_for_timeout(300)
    check('H10 백업 넣기(이름·메모 복원)', any(f['name']=='백업시험A' and f.get('memo')=='선착장 앞' for f in E(pg,"__QA.loadFavs()")), pg.inner_text('#toast'))
    pg.click('#favImportOpen'); pg.fill('#favImportText',shared); pg.click('#favImport'); pg.wait_for_timeout(300)
    check('H11 같은 백업 두 번 넣어도 중복 안 생김', len(E(pg,"__QA.loadFavs()"))==1, pg.inner_text('#toast'))
    pg.close()
    # 오프라인: 앱이 저장 자료(90분 전)를 돌려주는 상황
    OFF=BRIDGE.replace("fetch(u2).then(r=>r.text().then(t=>window.__nativeCb(id,r.status,t)))","fetch(u2).then(r=>r.text().then(t=>window.__nativeCb(id,1090,t)))")
    BR0=BRIDGE; BRIDGE=OFF; pg,errs=page(br,{'dataKey':'TESTKEY'}); BRIDGE=BR0
    E(pg,"_map._z=11;_map.fire('moveend')"); pg.wait_for_timeout(4000)
    b=pg.inner_text('.samplebadge')
    check('H12 인터넷 없을 때 저장 예보 표시(REQ-23)', '저장분' in b and '2시간 전' in b, b)
    check('H13 저장 예보로도 흐름 계산', E(pg,"__QA.RD.pts.length")>0, E(pg,"__QA.RD.pts.length"))
    pg.close()
    br.close()

ok=sum(1 for r in results if r[1]); print(f"\n결과: {ok}/{len(results)} 통과")
(QA_DIR / 'results.json').write_text(json.dumps([[a,b,str(c)] for a,b,c in results],ensure_ascii=False),encoding='utf-8')
