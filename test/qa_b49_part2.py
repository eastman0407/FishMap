# 묶음지원: qa_b49가 이어 붙여 실행하는 시험 조각
    # ── U-7 그래프 ──
    go(13,34.92,128.07,0); pg.wait_for_timeout(800); tapn(200,470); E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(500)
    g=E("(()=>{const c=document.querySelector('#tide'),G=c._g;return [c.clientHeight,G.sp.filter(v=>v!=null).length,G.hs.filter(v=>v!=null).length,G.ex.length,G.sl.length,G.D]})()")
    check('G1 그래프 0~24시: 물높이 145칸·유속 145칸·만조/간조·정조 시각', g[0]==200 and g[1]>=140 and g[2]>=140 and g[3]>=2 and g[4]>=1 and g[5]==0, g)
    pg.screenshot(path=shot('b49_graph_today.png'))
    E("const s=document.querySelector('#slider');s.value=1440+15*60;s.dispatchEvent(new Event('input'))"); pg.wait_for_timeout(500)
    g2=E("(()=>{const G=document.querySelector('#tide')._g;return [G.D,G.m0,G.hs.filter(v=>v!=null).length]})()")
    check('G2 재생이 내일로 넘어가면 그래프도 다음 날(0~24시)', g2[0]==1 and g2[1]==1440 and g2[2]>=140, g2)
    pg.screenshot(path=shot('b49_graph_tmr.png'))
    # G3의 지도 여유는 긴 본문에도 필요하다. 현행 72vh 상한과 그래프 본문의 스크롤을 함께 확인한다.
    ih=rect('#info')
    check('G3 그래프 시트가 72vh 안에 있고 긴 본문은 굴릴 수 있음', (ih[3]-ih[1])<=860*.72+1 and E("(()=>{const b=document.querySelector('.infoBody');return b.contains(document.querySelector('#tide'))&&getComputedStyle(b).overflowY==='auto'})()"), ih)
    E("document.querySelector('#nowBtn').click()"); E("__QA.pointView('none')")
    # ── U-11 추천 정리 + 주변 추천 ──
    import math
    def dm(a,b,c,d): return math.hypot(a-c,(b-d)*math.cos(math.radians(a)))*111320
    def recwait(lim=240):
        for _ in range(lim*3):
            if E("!__QA.REC.busy"): return True
            pg.wait_for_timeout(330)
        return False
    go(12,34.93,128.07,0); pg.wait_for_timeout(1500)
    E("document.querySelector('#planBtn').click()"); pg.wait_for_timeout(1200)
    # R1은 탭의 순서와 진입 상태를 검사한다. 지도 단추에서 날짜별이 열리고 추천 탭으로 이동할 수 있어야 한다.
    tabs=E("[...document.querySelectorAll('.ptabs button')].map(b=>[b.dataset.tab,b.getAttribute('aria-selected')])")
    E("document.querySelector('.ptabs [data-tab=rec]').click()"); wait("document.querySelector('#recSgg').options.length>0",10)
    # 2026-12-24: 지도 단추의 이름이 '자리 추천'이 되면서 추천 탭으로 연다(날짜별은 오늘 탭의 '다른 날'이 연다).
    check('R1 출조 도우미 탭 순서 추천·날짜별·기록, 지도의 자리 추천 단추는 추천 탭을 엶', tabs==[['rec','true'],['plan','false'],['log','false']] and shown('#tabRec') and not shown('#tabPlan'), tabs)
    # R2는 세 기준과 반경 선택을 그대로 본다. 지역은 반경을 숨기므로 자리 주변을 고른 뒤 기본값을 잰다.
    E("document.querySelector('#recBasis [data-b=pt]').click()")
    bs=E("[[...document.querySelectorAll('#recBasis button')].map(b=>b.dataset.b),[...document.querySelectorAll('#recKm button')].map(b=>[Number(b.dataset.km),b.classList.contains('on')])]")
    check('R2 기준 3가지(자리·내 위치·지역)와 반경 3·5·10km(기본 5)', bs==[['pt','me','area'],[[3,False],[5,True],[10,False]]] and shown('#recRad'), bs)
    E("document.querySelector('#recBasis [data-b=area]').click()"); pg.wait_for_timeout(300)
    # R3/R4는 지역 선택과 결과 범위를 그대로 재고, 선택지가 비면 예외 대신 실패를 남긴다.
    ar=E("[getComputedStyle(document.querySelector('#recAreaBox')).display,getComputedStyle(document.querySelector('#recRad')).display,document.querySelector('#recSgg').selectedOptions[0]?.textContent||'',document.querySelector('#recDong').value,[...document.querySelectorAll('#recDong option')].map(o=>o.textContent)]")
    check('R3 지역: 시·도 → 시·군·구 → 읍·면·동(해안 있는 곳만, 기본 전체)', ar[0]!='none' and ar[1]=='none' and '사천시' in ar[2] and ar[3]=='-1' and len(ar[4])>=5 and ar[4][0]=='읍·면·동 전체', [ar[2],ar[4][:6]])
    dn=E("(()=>{const s=document.querySelector('#recDong'), o=[...s.options].find(o=>o.textContent==='서포면'); if(!o)return null; s.value=o.value; s.dispatchEvent(new Event('change')); return o.textContent})()")
    # 2026-12-06: 저녁에 돌리면 '오늘 남은 승부시간이 없어요'가 와서 추천이 비고, 그 빈 값을
    #   읽다 R6이 예외로 묶음을 멈췄다(같은 커밋이 몇 시간 전엔 57/57). **시각에 딸린 시험**이었다.
    #   재는 뜻(고른 동네 · 반경)은 날짜와 무관하므로 **날짜를 내일로 고정**해 시각에서 떼어 놓는다.
    E("(()=>{const s=document.querySelector('#recDay'); if(s){s.value='1'; s.dispatchEvent(new Event('change'));}})()")
    E("document.querySelector('#recGo').click()"); ok=recwait()
    rr=E("(()=>{const R=__QA.REC.res; return R&&!R.err?[R.Q.label,R.pick.filter(c=>!c.fav).map(c=>c.dong)]:[R&&R.err]})()")
    check('R4 읍·면·동 하나만 골라 계산 → 추천이 모두 그 동네', ok and dn and len(rr)==2 and len(rr[1])>=1 and all(d==dn for d in rr[1]) and dn in rr[0], [dn,rr])
    E("document.querySelector('#planClose').click()"); pg.wait_for_timeout(300)
    # 상태창 주변 추천
    go(13,34.93,128.07,0); pg.wait_for_timeout(1500)
    tapn(200,470); cen=E("[__QA.sel().lat,__QA.sel().lng]")
    E("document.querySelector('#fcNearRec').click()"); pg.wait_for_timeout(300); ok=recwait()
    R=E("(()=>{const R=__QA.REC.res; return R&&!R.err?{q:[R.Q.type,R.Q.km,R.Q.la,R.Q.lo],p:R.pick.filter(c=>!c.fav).map(c=>[c.la,c.lo]),n:R.pick.length,lay:__QA.REC.layer.getLayers().map(l=>l.options&&l.options.dashArray||'')}:R})()")
    tst=E("[document.querySelector('#toast').textContent,getComputedStyle(document.querySelector('#toast')).display]")
    check('R5 상태창 [⭐ 주변 추천] → 그 자리 반경 5km 계산, 추천이 모두 5km 안', ok and R and R.get('q',[None])[0]=='radius' and R['q'][1]==5 and abs(R['q'][2]-cen[0])<1e-9 and len(R['p'])>=1 and all(dm(p[0],p[1],cen[0],cen[1])<=5000 for p in R['p']), [R and R.get('n'), R and [round(dm(p[0],p[1],cen[0],cen[1])) for p in R.get('p',[])]])
    # R6은 알림 문구가 길어져도 반경 원·실제 표시된 핀·목록 동작을 모두 요구한다.
    # 🔴 2026-12-06: R5가 빈 결과를 받으면 R6이 R['lay']를 읽다 **예외로 묶음을 멈췄다** —
    #   판정 하나가 아니라 **뒤의 판정 스물여섯을 잃었다.** 없는 것을 읽지 않고 실패만 남긴다.
    lay = R.get('lay') if isinstance(R, dict) else None
    check('R6 지도에 반경 점선 원과 핀, 추천 개수와 목록 알림', lay is not None and E("__QA.REC.pinsVisible") and lay.count('6 6')==1 and len(lay)>=R['n']+1 and f"추천 낚시 자리 {R.get('n')}곳" in tst[0] and '목록 ›' in tst[0] and tst[1]=='block', [lay, tst])
    E("document.querySelector('#toast button')?.click()"); pg.wait_for_timeout(600)
    li=E("[document.querySelector('#planPanel').classList.contains('show'),document.querySelectorAll('#recList>li').length,document.querySelector('#recSub').textContent]")
    # R7은 같은 개수와 반경의 추천 목록으로 가는지 확인한다. 추천 탭 선택도 직접 확인한다.
    check('R7 목록 › → 출조 도우미 추천 탭에 같은 목록', R and li[0] and li[1]==R.get('n') and '찍은 자리 주변 5km' in li[2] and shown('#tabRec'), li)
    E("document.querySelector('#planClose').click()"); pg.wait_for_timeout(300)
    # 2026-12-24: 오늘 추천의 빠른 기준 칩(내 주변·찍은 자리 주변)은 없어졌다. 기준은 오늘 낚시 자리 하나다.
    main_tab('today'); pg.wait_for_timeout(500)
    m4=E("document.querySelector('#nowRec').textContent")
    check('R9 오늘 낚시 자리를 정하기 전에는 추천 대신 자리를 고르라고 안내', '자리를 고르면' in m4 and E("document.querySelectorAll('#nowRec .rr').length")==0, m4)
    main_tab('map'); tapn(200,470); E("[...document.querySelectorAll('#fCard button')].find(b=>b.textContent.includes('오늘 자리로 정하기')).click()"); pg.wait_for_timeout(500)
    main_tab('today'); pg.wait_for_timeout(500); recwait(); wait("document.querySelectorAll('#nowRec .rr').length>0",60)
    m3=E("[document.querySelectorAll('#nowRec .rr').length,document.querySelector('#nowRec').textContent,[...document.querySelectorAll('#nowRec .rr small')].map(e=>e.textContent)]")
    # R8의 5km 범위와 상위 3곳은 그대로 잰다. 줄마다 거리가 적히고 모두 5km 안이어야 한다.
    check('R8 오늘 추천: 오늘 낚시 자리 주변 5km, 상위 3곳, 줄마다 거리',
          1<=m3[0]<=3 and '5km' in m3[1] and len(m3[2])==m3[0] and all(float(__import__('re').search(r'([\d.]+)\s+km',t).group(1))<=5 for t in m3[2]), m3)
    E("__QA.pointView('none')"); E("document.querySelector('#nowRec .rr')?.click()"); pg.wait_for_timeout(1300)
    pp=rect('#pinPop'); pin=E("(()=>{const P=document.querySelector('#pinPop')._c; if(!P)return null; const p=__QA.map.latLngToContainerPoint([P.c.la,P.c.lo]);const m=document.querySelector('#map').getBoundingClientRect();return [p.x+m.left,p.y+m.top]})()")
    # 2026-12-24: 번호 창은 r30(승인)부터 핀 옆이 아니라 지도 한가운데에 뜨고, 그 자리는 핀 강조(.sel)로 알린다. 가운데·지도 안·강조·세 단추를 잰다.
    pp_slots=slots('#pinPop','data-a'); mp=rect('#map')
    check('R10 추천 줄 → 지도 한가운데의 번호 창, 핀 강조, 세 단추', shown('#pinPop') and pp[4]=='flex' and not shown('#info') and pin and abs((pp[0]+pp[2])/2-(mp[0]+mp[2])/2)<=2 and abs((pp[1]+pp[3])/2-(mp[1]+mp[3])/2)<=2 and pp[1]>=mp[1] and pp[3]<=mp[3] and E("document.querySelector('#map').classList.contains('pinFocus')") and three_slots(pp_slots,['sel','navs','near']), [pp,pin,mp,pp_slots])
    pg.screenshot(path=shot('b49_recpop.png'))
    E("__QA.pinPopClose()"); main_tab('map')
    # ── U-4 M2 아이콘만 ──
    E("__QA.pointView('none')"); pg.wait_for_timeout(200)
    # U4a는 아이콘 전용 지도 버튼과 접근성을 잰다. C-07의 세 SVG 버튼과 보기 안의 밤낚시 위치를 확인한다.
    m2=E("[...document.querySelectorAll('.side .ibtn')].map(b=>[b.id,b.textContent.trim(),!!b.querySelector('svg[aria-hidden=true] path'),b.getAttribute('aria-label'),Math.round(b.getBoundingClientRect().width),Math.round(b.getBoundingClientRect().height)])")
    check('U4a M2의 내 위치·지도 보기·저장한 자리·자리 추천 네 버튼은 그림과 짧은 이름·접근성 이름·44px 이상', [x[0] for x in m2]==['locBtn','layersBtn','mapFavBtn','planBtn'] and all(x[1] and x[2] and x[3] and x[4]>=44 and x[5]>=44 for x in m2) and E("!!document.querySelector('#layerPanel #nightBtn')&&!document.querySelector('#layerPanel #planBtn')"), m2)
    # U4b는 보기 시트 제목으로 지도 도구의 목적지를 확인한다. 현행 이름은 ‘지도 보기’다.
    check('U4b 보기 시트 제목 "지도 표시"', E("document.querySelector('#layerPanel h3').firstChild.textContent.trim()")=='지도 표시')
    b=E("(()=>{const r=document.querySelector('#planBtn').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    pg.mouse.move(b[0],b[1]); pg.mouse.down(); pg.wait_for_timeout(700); tip=E("[document.querySelector('#toast').textContent,getComputedStyle(document.querySelector('#toast')).display]"); pg.mouse.up(); pg.wait_for_timeout(200)
    check('U4c 길게 누르면 토스트에 이름 + 출조 도우미는 안 열림', tip==['자리 추천','block'] and not E("document.querySelector('#planPanel').classList.contains('show')"), tip)
    pg.mouse.click(b[0],b[1]); pg.wait_for_timeout(300)
    check('U4d 짧게 누르면 출조 도우미 열림', E("document.querySelector('#planPanel').classList.contains('show')")); E("document.querySelector('#planClose').click()")
    # ── U-5 ──
    # U5는 물때 이름이 카드에 중복되는지 잰다. 지금 카드 전체와 시간 막대의 숫자 표기를 확인한다.
    pc=E("[document.querySelector('#nowCard').innerText,document.querySelector('#timeLabel small').innerText]")
    mt=E("(()=>{const p=__QA.map.getCenter();return __QA.mulddae(Date.now(),__QA.isWestSea(p.lat,p.lng))})()")
    mw=E(f"__QA.mulWord('{mt['name']}')")
    check('U5 위 카드에 물때 이름 없음, 시간 막대에는 정확한 날짜와 물때가 표시됨', mw not in pc[0] and mt['name'] not in pc[0] and pc[1]==f"음 {mt['ld']}일 · {mt['name']}", [pc,mt])
    # ── U-8 시간 막대 ──
    sl=E("""(()=>{const s=document.querySelector('#slider').getBoundingClientRect(), m=document.querySelector('.slw .slmid').getBoundingClientRect(), n=document.querySelector('#slNow').getBoundingClientRect();
      const nm=(Date.now()-new Date(new Date().setHours(0,0,0,0)))/60000; return [s.left+11+(s.width-22)/2, m.left+m.width/2, s.left+11+nm/2880*(s.width-22), n.left+n.width/2, !document.querySelector('#slDate')]})()""")
    check('U8a 자정 자리(가운데)에 끊김, 중복 날짜 없음', abs(sl[0]-sl[1])<=1.5 and sl[4], sl)
    check('U8b 진짜 지금 흰 눈금 위치', abs(sl[2]-sl[3])<=1.5, sl[2:4])
    s=E("(()=>{const r=document.querySelector('#slider').getBoundingClientRect();return [r.left,r.top+r.height/2,r.width]})()")
    pg.mouse.move(s[0]+s[2]*0.40,s[1]); pg.mouse.down()
    for k in range(1,11): pg.mouse.move(s[0]+s[2]*(0.40+k*0.02),s[1]); pg.wait_for_timeout(10)
    pg.mouse.up(); v=E("+document.querySelector('#slider').value")
    check('U8c 자정을 넘어 끌어도 걸리지 않음(멈춤 없음)', v>1440+60, v)
    E("document.querySelector('#nowBtn').click()")
    # ── U-2 입질 위치 ──
    E("__QA.saveLog([])"); E("__QA.pointView('none')")
    E("__QA.placeMe(34.93,128.07,10)"); E("document.querySelector('#biteFab').click()"); pg.wait_for_timeout(200)
    L1=E("__QA.loadLog()[0]")
    check('B1 찍은 곳 없음 → 현위치로 기록', L1 and abs(L1['lat']-34.93)<1e-6 and L1['name'].endswith('앞바다'), L1 and [L1['lat'],L1['name']])
    pg.wait_for_timeout(450); E("__QA.select(34.9305,128.0705,'가까운 곳')"); E("document.querySelector('#biteFab').click()"); pg.wait_for_timeout(200); L2=E("__QA.loadLog()[0]")
    check('B2 100m 안 → 찍은 곳으로', L2['name']=='가까운 곳' and E("document.querySelector('#biteAsk').style.display")!='flex', [L2['name']])
    pg.wait_for_timeout(450); E("__QA.select(34.94,128.08,'먼 곳')"); n0=E("__QA.loadLog().length"); E("document.querySelector('#biteFab').click()"); pg.wait_for_timeout(200)
    ask=E("[document.querySelector('#biteAsk').style.display,document.querySelector('#biteAskMsg').textContent,__QA.loadLog().length]")
    check('B3 100m 밖 → 고르는 창(거리 표시), 아직 기록 안 함', ask[0]=='flex' and 'km' in ask[1] and ask[2]==n0, ask)
    E("document.querySelector('#biteMe').click()"); L3=E("__QA.loadLog()[0]")
    check('B4 고르는 창에서 ◎ 지금 내 위치 → 현위치로 기록', L3['name'].endswith('앞바다') and E("document.querySelector('#biteAsk').style.display")=='none')
    pg.wait_for_timeout(450); E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(300); E("document.querySelector('#biteFab').click()"); pg.wait_for_timeout(200)
    check('B5 시트 🎣 입질!도 같은 규칙(100m 밖 → 고르는 창)', E("document.querySelector('#biteAsk').style.display")=='flex')
    b5=E("window.__onBack()"); check('B6 뒤로가기로 고르는 창 닫힘', b5 and E("document.querySelector('#biteAsk').style.display")=='none')
    E("__QA.pointView('none')")
    # ── U-12 움직임 ──
    pg.wait_for_timeout(450); sp0=E("window.__splash||0"); E("document.querySelector('#biteFab').click()"); pg.wait_for_timeout(120)
    spl=E("[window.__splash||0, document.querySelectorAll('.mapbox .splash').length, document.querySelectorAll('.mapbox .splash i').length]"); pg.wait_for_timeout(600)
    check('M1 입질 기록 순간 물방울 튐(0.45초 뒤 사라짐)', spl[0]==sp0+1 and spl[1]==1 and spl[2]==7 and E("document.querySelectorAll('.mapbox .splash').length")==0, spl)
    E("window.dispatchEvent(new Event('offline'))"); pg.wait_for_timeout(300); pg.screenshot(path=shot('b49_main.png')); off=E("[getComputedStyle(document.querySelector('#offBar')).display,document.querySelector('#offBar').textContent]")
    E("window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(300); on=E("[getComputedStyle(document.querySelector('#offBar')).display,document.querySelector('#toast').textContent]")
    check('M2 인터넷 끊김 = 그림 + 쉬운 안내, 다시 연결되면 사라지고 알림', off[0]=='flex' and '인터넷이 끊겼어요' in off[1] and E("!!document.querySelector('#offBar svg')") and on[0]=='none' and '다시 연결' in on[1], [off,on])
    E("__QA.select(34.92,128.07,'굴림')"); r0=E("window.__rolled||0")
    E("const s=document.querySelector('#slider');s.value=+s.value+180;s.dispatchEvent(new Event('input'))"); pg.wait_for_timeout(50)
    rl=E("[window.__rolled||0, document.querySelector('#iSpeed').classList.contains('rollin'), document.querySelector('#iSpeed').textContent]")
    check('M3 시각을 바꿔 유속 숫자가 바뀌면 굴러 올라감(글자는 새 값 그대로)', rl[0]==r0+1 and rl[1] and rl[2].endswith('m/s') and rl[2].count('m/s')==1, rl)
    E("__QA.select(34.925,128.075,'새 자리')"); r1=E("window.__rolled||0"); check('M4 새 자리를 고를 땐 굴리지 않음', r1==rl[0], [r1,rl[0]])
    E("document.querySelector('#nowBtn').click()"); E("__QA.pointView('none')")
    # M5 로딩 물결 → ✓
    E("__QA.REC.res={pick:[1]}; __QA.REC.ovOn=true; __QA.loadOv()"); pg.wait_for_timeout(200); pg.screenshot(path=shot('b49_load.png')); l1=E("[document.querySelector('#loadOv').className, getComputedStyle(document.querySelector('#loadOv .wave')).display]")
    E("__QA.REC.ovOn=false; __QA.loadOv()"); pg.wait_for_timeout(150); l2=E("[document.querySelector('#loadOv').className, getComputedStyle(document.querySelector('#loadOv .ok')).display, document.querySelector('#loadTx').textContent]")
    pg.wait_for_timeout(800); l3=E("document.querySelector('#loadOv').className")
    check('M5 계산 중 = 물결·물고기, 끝나면 ✓ "다 찾았어요" 0.7초 뒤 사라짐', 'show' in l1[0] and l1[1]!='none' and 'done' in l2[0] and l2[1]=='block' and '다 찾았어요' in l2[2] and 'show' not in l3, [l1,l2,l3])
    E("__QA.REC.res=null")
    E("window.dispatchEvent(new Event('offline'))"); pg.wait_for_timeout(400); ob=rect('#offBar'); tb=E("(()=>{const t=document.querySelector('#toast');t.style.display='block';const r=t.getBoundingClientRect();return [r.top,r.bottom]})()")
    check('M6 인터넷 끊김 안내가 화면 안(좌우 여유)에 있고 알림 띠와 안 겹침', ob[0]>=8 and ob[2]<=W-8 and (ob[3]<=tb[0] or ob[1]>=tb[1]), [ob,tb])
    E("window.dispatchEvent(new Event('online'))")
