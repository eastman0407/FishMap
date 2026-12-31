# build-49 시험: U-1 바로 앞바다, U-3(H-10) 조석 시험 6가지, U-10 지점 상태창·시트, U-7 그래프, U-11 추천 정리, U-2 입질 위치, U-4 M2, U-5, U-8, U-12 움직임
# 바탕은 qa_b48 (조석·바람·주소 가짜 응답) + TideBED 가짜 응답(문서 예시 좌표+min=60만 00, 나머지 10)
from qa_paths import shot
import sys, time, math
sys.argv=sys.argv[:1]
_c=open('test/qa_b48.py').read(); exec(_c.split("exec(src+'''")[0])
src=src+_c.split("exec(src+'''")[1].split("    go(13,34.92,128.07,0); pg.wait_for_timeout(800)\n    btn=")[0]
src=src.replace("""  if(url.includes('tideFcstHghLw')){""","""  if(url.includes('/tidebed/')){window.__tbCalls=(window.__tbCalls||[]); window.__tbCalls.push(url); const q=new URL(url).searchParams;
    if(q.get('min')==='60'&&q.get('lat')==='33.96194'){const it=[];for(let k=0;k<5;k++)it.push({obsvtrNm:'모슬포',lat:'33.2',lot:'126.2',slctdDt:'2026-11-21 0'+k+':00',slctdHgt:String(100+k)});
      return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:it}}}}));}
    return reply(200,JSON.stringify({response:{header:{resultCode:'10',resultMsg:'INVALID_REQUEST_PARAMETER_ERROR'}}}));}
  if(url.includes('tideFcstHghLw')){""",1)
exec(src+r'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None
    def rect(q): return E(f"(()=>{{const e=document.querySelector('{q}'); if(!e)return null; const r=e.getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom,getComputedStyle(e).display,getComputedStyle(e).visibility,+getComputedStyle(e).opacity]}})()")
    def shown(q): r=rect(q); return bool(r and r[4]!='none' and r[5]!='hidden' and r[2]-r[0]>0)
    def tap(x,y):
        E(f"(()=>{{const m=document.querySelector('#map').getBoundingClientRect(); _map.fire('contextmenu',{{latlng:_map.containerPointToLatLng([{x}-m.left,{y}-m.top])}});}})()"); pg.wait_for_timeout(400)
    def slots(q, attr):
        return E(f"""[...document.querySelectorAll('{q} .fc-a > button')].map(b=>{{
            const r=b.getBoundingClientRect(); return [b.getAttribute('{attr}'),r.left,r.top,r.width,r.height];
        }})""")
    def three_slots(buttons, order):
        return ([b[0] for b in buttons]==order and all(b[3]>0 and b[4]>=44 for b in buttons)
                and all(a[1]+a[3]<=b[1]+1 and abs(a[2]-b[2])<1 for a,b in zip(buttons,buttons[1:])))
    def selected_pin():
        return E("(()=>{const p=__QA.map.latLngToContainerPoint([__QA.sel().lat,__QA.sel().lng]);const m=document.querySelector('#map').getBoundingClientRect();return [p.x+m.left,p.y+m.top]})()")
    # 2026-12-24: r38부터 상태창이 뜨면 재생 줄이 숨고 그 칸까지 지도가 늘어나며 범례·입질 단추가 상태창 아래로 내려간다.
    #   그래서 고정선은 '상태창이 닫혀 있을 때의 지도 바닥'이고, 아래 도구와 겹치지 않아야 한다.
    BASE=[0]
    def bottom_anchor():
        b=E("(()=>{const t=document.querySelector('#mapTime'), m=document.querySelector('.mapbox').getBoundingClientRect().bottom; return getComputedStyle(t).visibility==='hidden'?m-t.offsetHeight:m;})()")   # 카드가 뜨면 숨은 시간 줄만큼 지도가 늘어난다
        return min(b,min(rect(q)[1] for q in ('.legend','#biteFab')))
    W=411
    # ── U-10 상태창 ──
    def tapn(x,y):  # U-27(build-52): 떠 있는 창이 있으면 지도 누르기 = 닫기 → 이 시험은 '새 자리 찍기'를 보므로 먼저 닫고 누름
        E("__QA.pinPopClose();__QA.pointView('none')"); tap(x,y)
    main_tab('map')
    E("document.querySelector('#zoomButtonsChk').click()")
    go(13,34.92,128.07,0); pg.wait_for_timeout(1500); BASE[0]=rect('.mapbox')[3]
    # 하단에 찍은 핀은 지도 도구 위에 고정된 카드의 아래쪽에서도 볼 수 있어야 한다.
    tapn(200,E("__QA.H()")-36)
    fc=rect('#fCard'); inf=shown('#info'); pin=selected_pin()
    # C1은 어느 창이 실제로 열리는지 본다. build-124의 표시 상태는 flex다.
    check('C1 바다를 찍으면 시트 대신 상태창(F28)이 뜸', shown('#fCard') and fc[4]=='flex' and not inf and E("__QA.PV.mode")=='card', [fc,inf])
    # C2의 핀 가림 판정은 유지하고, 꼬리 정렬 대신 아래 고정선과 꼬리 부재를 잰다.
    tail=E("!!document.querySelector('#fCard .tail')"); anchor=bottom_anchor()
    check('C2 F28은 꼬리 없이 아래 고정선에 붙고 선택 핀을 덮지 않음', fc and not tail and abs(fc[3]-anchor)<=1 and (pin[1]+10<=fc[1] or pin[1]-10>=fc[3]), [fc,pin,tail,anchor])
    check('C3 상태창 화면 안 (좌우 8px 이상 여유)', fc[0]>=7 and fc[2]<=W-7, fc)
    bg=E("getComputedStyle(document.querySelector('#fCard')).backgroundColor")
    # C4는 의도된 카드 표면을 고정한다. F28은 현행 불투명 패널 색을 쓴다.
    panel=E("(()=>{const e=document.createElement('span');e.style.background='var(--panel)';document.body.append(e);const c=getComputedStyle(e).backgroundColor;e.remove();return c})()")
    check('C4 F28 표면은 불투명 패널 색', bg==panel and bg.startswith('rgb('), [bg,panel])
    txt=E("document.querySelector('#fCard').innerText")
    # C5는 값과 조작의 자리를 검사한다. 세 단추는 문구가 바뀌어도 동작 순서와 한 줄의 세 칸으로 찾는다.
    fc_slots=slots('#fCard','id')
    # 2026-12-24: 상태창의 셋째 값은 수온이다(물높이는 상세 보기의 그래프로 옮겼다).
    check('C5 다음 정조·유속·수온 값 칸, 아래 세 칸, ☆·✕', all(k in txt for k in ['유속','다음 정조','수온']) and all(shown(q) for q in ('#iSlack','#iSpeed','#fcStar','#fcClose')) and three_slots(fc_slots,['fcGraph','fcNav','fcNearRec']), [txt.replace('\n',' | '),fc_slots])
    # C6은 이동 후에도 같은 자리를 읽는지 잰다. 선택 핀만 지도와 움직이고 F28의 고정선은 유지된다.
    coord=E("[__QA.sel().lat,__QA.sel().lng]")
    E("_map.panBy(30,40)"); pg.wait_for_timeout(300); fc2=rect('#fCard')
    pin2=selected_pin()
    check('C6 이동하면 핀은 지도를 따라가고 F28은 같은 자리 값과 경계 유지', fc2 and all(abs(a-b)<=1 for a,b in zip(fc[:4],fc2[:4])) and abs(pin2[0]-pin[0]+30)<=2 and abs(pin2[1]-pin[1]+40)<=2 and E("[__QA.sel().lat,__QA.sel().lng]")==coord, [fc,fc2,pin,pin2])
    E("_map.panBy(-30,-40)"); pg.wait_for_timeout(300)
    # C7은 위쪽 핀에서도 읽을 수 있는 배치인지 잰다. 아래 붙박이는 방향 전환 클래스 없이 위쪽 카드를 피한다.
    tapn(200,175); fc3=rect('#fCard'); p3=selected_pin()
    # 2026-12-24: '지금 카드'는 오늘 탭으로 옮겨 지도에 없다. 지도 위에 떠 있는 도구(위 단추 줄·확대 단추)와 겹치지 않는지 잰다.
    nc=[0,0,0,max(rect('.side')[3],rect('.zoomb')[3])]
    check('C7 위쪽 핀에서도 F28은 아래 고정선에 있고 지도 도구와 떨어짐', fc3 and fc3[1]>=max(p3[1]+10,nc[3]) and abs(fc3[3]-bottom_anchor())<=1 and E("!document.querySelector('#fCard').classList.contains('below')"), [fc3,p3,nc])
    tapn(200,470)
    # 그래프 → 시트
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(500)
    # C8은 첫 칸의 동작을 그대로 검증한다. 단추 문구는 상세 보기로 바뀌었다.
    check('C8 상세 보기 → 상태창 닫히고 시트(그래프) 열림', shown('#info') and not shown('#fCard') and E("__QA.PV.mode")=='sheet')
    ih=rect('#info');
    # C9는 긴 시트가 화면을 다 차지하지 않는지 본다. 본문 스크롤이 생긴 현행 상한 72vh를 실제 높이로 잰다.
    check('C9 긴 상세 시트가 화면 높이 72%에서 멈춤', ih and (ih[3]-ih[1])<=860*.72+1, ih)
    lg=rect('.legend'); bf=rect('#biteFab')
    check('C10 시트 펼친 동안 범례·입질 FAB 숨김', lg[6]==0 and bf[6]==0, [lg[6],bf[6]])
    st=E("document.querySelector('#info').innerText")
    # C-03-2(build-124)에 네 칸의 내용이 바뀌었다: 위성 수온(멈춘 값) → 수온(wtemp, 슬라이더를 따라간다).
    #   위성 수온은 칸 아래 **지도로 가는 줄**(.sstrow)이 됐다. 칸은 여전히 넷이므로 `.sstrow`는 세어서 뺀다.
    check('C11 시트: 저장(별)·비교·✕ + 유속 줄 + 수온·바람 칩 + 그래프 + 자리 정보(접힘)',
          E("!!document.querySelector('#starBtn')&&!!document.querySelector('#compareAdd')&&!!document.querySelector('#closeInfo')&&!document.querySelector('#biteBtn,#alertBtn,#infoDown')")
          and E("(()=>{const b=document.querySelector('#starBtn');return [b.getAttribute('aria-label'),b.getAttribute('aria-pressed'),b.querySelector('svg').getBoundingClientRect().width>0]})()")==['자리 저장','false',True]
          and E("/^(비교 (담기|보기|바꾸기)|담음)( 1\\/2)?$/.test(document.querySelector('#compareAdd').textContent.trim())")
          and E("document.querySelectorAll('#detailChips .infoChip').length")==2 and E("document.querySelector('#infoMore').open")
          and E("document.querySelectorAll('#iMore>div:not(.sstrow)').length") in (1,2) and E("document.querySelectorAll('#iMore>.sstrow').length")==0 and E("document.querySelector('#iSum').textContent.length")>5, st.replace('\n',' | '))
    wcell=E("document.querySelector('#chipWind').textContent")
    check('C12 바람 칩에 세기 숫자(m/s) 함께, 하늘 문장 없음', ('m/s' in wcell or '정보 없음' in wcell) and not E("document.querySelector('#iWind')"), wcell)
    pg.screenshot(path=shot('b49_sheet.png'))
    # 시트 아래로 끌기 → 상태창
    g=E("(()=>{const r=document.querySelector('#infoGrip').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    pg.mouse.move(g[0],g[1]); pg.mouse.down();
    for k in range(1,9): pg.mouse.move(g[0],g[1]+k*30); pg.wait_for_timeout(16)
    pg.mouse.up(); pg.wait_for_timeout(600)
    check('C13 시트를 아래로 끌면 시트가 내려가고 상태창이 다시 뜸', shown('#fCard') and not shown('#info') and E("!!__QA.sel()"))
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(400)
    E("__QA.INFO_DRAG.animate(true)"); pg.wait_for_timeout(600)
    check('C14 시트 ▾ 버튼 → 상태창', shown('#fCard') and not shown('#info'))
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(400)
    b1=E("window.__onBack()"); pg.wait_for_timeout(500); m1=E("__QA.PV.mode")
    b2=E("window.__onBack()"); pg.wait_for_timeout(200); m2=E("__QA.PV.mode")
    check('C15 뒤로가기: 시트 → 상태창 → 닫힘', b1 and m1=='card' and b2 and m2=='none' and not E("!!__QA.sel()"), [b1,m1,b2,m2])
    tapn(200,470); E("document.querySelector('#fcClose').click()"); pg.wait_for_timeout(200)
    check('C16 ✕ → 둘 다 닫힘', not shown('#fCard') and not shown('#info') and not E("!!__QA.sel()"))
    tapn(200,470); pg.screenshot(path=shot('b49_card.png'))
    # 2026-12-31: 상태창 ☆은 창 없이 바로 저장하고, 다시 누르면 뺀다. 상태창은 그대로 남고 뒤로가기 한 번에 닫힌다.
    STAR="[__QA.loadFavs().length,document.querySelector('#fcStar').getAttribute('aria-pressed'),__QA.PV.mode,document.querySelector('#pointDlg').open]"
    f0=E(STAR); pg.locator('#fcStar').click(); pg.wait_for_timeout(300); f1=E(STAR)
    pg.locator('#fcStar').click(); pg.wait_for_timeout(300); f2=E(STAR)
    b3=E("window.__onBack()"); m3=E("__QA.PV.mode")
    check('C17 상태창 ☆ → 창 없이 저장, 다시 누르면 빼기, 뒤로가기 → 상태창 닫힘', f0[1:]==['false','card',False] and f1==[f0[0]+1,'true','card',False] and f2==f0 and b3 and m3=='none', [f0,f1,f2,b3,m3])
    # 누르는 범위
    tapn(200,470)
    hits=E("""(()=>{const o=[];for(const q of ['#fcStar','#fcClose','#fcGraph','#fcNearRec']){const e=document.querySelector(q),r=e.getBoundingClientRect(),a=getComputedStyle(e,'::after');
      const w=Math.max(r.width,parseFloat(a.width)||0),h=Math.max(r.height,parseFloat(a.height)||0); const top=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); o.push([q,Math.round(w),Math.round(h),top===e||e.contains(top)]);}return o;})()""")
    check('C18 상태창 버튼 누르는 범위 40+ · 가운데 누르면 자기 자신', all(h[1]>=40 and h[2]>=40 and h[3] for h in hits), hits)
    E("document.querySelector('#fcClose').click()")
    # ── U-1 바로 앞바다 ──
    go(14,34.882,128.096,6000)
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()"); t=wait("__QA.SIM.on&&__QA.SIM.done",150)
    pt=E("""(()=>{const th=__QA.tH(); for(let y=120;y<__QA.H()-60;y+=3)for(let x=20;x<__QA.W()-20;x+=3){if(__QA.isWater(x,y))continue; let near=false; for(const [dx,dy] of [[8,0],[-8,0],[0,8],[0,-8]])if(__QA.isWater(x+dx,y+dy))near=true;
      if(!near)continue; const ll=_map.containerPointToLatLng([x,y]); const nf=__QA.nearFlow(ll.lat,ll.lng,th); if(__QA.flowAt(ll.lat,ll.lng,th)===null&&!(nf&&nf.v.stuck))return [x,y,ll.lat,ll.lng];} return null;})()""")
    if pt:
        E(f"__QA.select({pt[2]},{pt[3]},'육지 칸')"); pg.wait_for_timeout(400)
        s1=E("[document.querySelector('#iState').textContent,document.querySelector('#iSpeed').textContent,document.querySelector('#iNear').textContent]")
        # A-01(build-125): 딱지가 (바로 앞바다)에서 북서 75m 앞바다 값이 됐다.
        #   **느슨하게 한 것이 아니다** - 전에는 글자 하나를 못 박았는데, 이제 **어느 쪽 몇 m인지**를
        #   꼴까지 맞춰 본다. 재는 것이 늘었다. 자세한 것은 qa_near.py가 본다.
        import re as _re1
        _m1=_re1.match(r'^(북|북북동|북동|동북동|동|동남동|남동|남남동|남|남남서|남서|서남서|서|서북서|북서|북북서) (50|75|100)m 앞바다 값$', s1[2])
        check('N1 육지 칸을 찍어도 "자료 없음" 대신 앞바다 값 + "어느 쪽 몇 m" 딱지', s1[0]!='자료 없음' and 'm/s' in s1[1] and bool(_m1), [t,s1])
    else: check('N1 육지 칸(벽) 찾기', False, t)
    nf=E("(()=>{const r=__QA.nearFlow(34.5,129.5,__QA.tH()); return r?r.k:null})()")
    check('N2 근처에 바다 값이 없고 예보도 없으면 null → "자료 없음" 그대로', nf is None, nf)
    E("document.querySelector('#flowBtn').click()"); E("__QA.pointView('none')")
    # ── H-10 조석 시험 6가지 ──
    E("__QA.tbTest()"); wait("window.__tbRes&&window.__tbRes.length===6",20)
    out=E("document.querySelector('#tbOut').textContent"); cs=E("window.__tbCalls.slice(-6)")
    check('T1 ⚙️ 조석 시험이 6가지 모양을 한 번에 물어봄', len(cs)==6 and 'min=60' in cs[0] and 'lat=33.96194' in cs[0] and 'min=1&' in cs[2] and 'min=' not in cs[3] and 'reqDate' not in cs[4], [c.split('?')[1].replace('serviceKey=K&','') for c in cs])
    check('T2 결과에 ✅/❌와 "되는 모양: ① 문서 예시 그대로"', '되는 모양: ① 문서 예시 그대로' in out and out.count('❌')==5 and out.count('✅')==1, out[:300])
    check('T3 키가 안 보임', 'serviceKey=K' not in out)
    ERRS_AT=len(errs)
''' + open('test/qa_b49_part2.py').read() + r'''
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
''')
