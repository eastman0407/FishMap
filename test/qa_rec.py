# 시·군·구 추천 장소 시험 (REQ-46). 가짜 응답은 출조 계획 시험과 같음. 조석 칩 시험의 가짜 응답을 3주로 늘리고 조차가 사리·조금으로 바뀌게 함
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
import sys, time, math, datetime
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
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
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
assert 'tideFcstHghLw' in src
exec(src+'''
    go(11,34.95,128.06,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur"): break
        pg.wait_for_timeout(500)
    E("localStorage.setItem('fishmap.favs.v1',JSON.stringify([{lat:34.9105,lng:128.0405,name:'실안 내 포인트'},{lat:35.10,lng:129.03,name:'부산 방파제'}]))")
    E("document.querySelector('#planBtn').click()"); pg.wait_for_timeout(200)
    for _ in range(200):
        pg.wait_for_timeout(300)
        if E("!__QA.REC.busy"): break
    E("AndroidBridge._p.recBasis='area'; document.querySelector('.ptabs [data-tab=rec]').click()"); pg.wait_for_timeout(1500)
    sd=E("[...document.querySelectorAll('#recSido option')].map(o=>o.textContent)")
    sg=E("[...document.querySelectorAll('#recSgg option')].map(o=>o.textContent)")
    cur=E("document.querySelector('#recSgg').selectedOptions[0].textContent")
    check('R1 시·도 → 시·군·구 고르기 (해안 있는 곳만, 지도 가까운 곳 먼저 선택)', len(sd)==11 and '경남' in sd and '서울' not in sd and any('사천시' in x for x in sg) and '사천시' in cur, [sd, cur, len(sg)])
    t=E("Date.now()"); E("document.querySelector('#recGo').click()")
    for _ in range(200):
        if E("!__QA.REC.busy&&!!__QA.REC.res"): break
        pg.wait_for_timeout(300)
    took=(E("Date.now()")-t)/1000
    R=E("(()=>{const R=__QA.REC.res;return R&&{n:R.n,cov:R.cov,str:R.str,b:R.sg.b,pick:R.pick.map(c=>({la:c.la,lo:c.lo,s:c.score,sp:c.best&&c.best.sp,rocks:c.rocks,kind:c.kind,fav:c.fav}))}})()")
    items=E("[...document.querySelectorAll('#recList>li')].map(l=>l.textContent)")
    check('R2 추천 5곳 (사천시 안, 서로 1.2km 이상 떨어짐) + 목록', R and len([p for p in R['pick'] if not p.get('fav')])==5 and len(items)==len(R['pick']) and all(R['b'][0]-0.01<=p['la']<=R['b'][2]+0.01 and R['b'][1]-0.01<=p['lo']<=R['b'][3]+0.01 for p in R['pick']), [took, R and R['cov'], R and R['n'], items[:2]])
    import math
    def dm(a,b): return math.hypot(a['la']-b['la'],(a['lo']-b['lo'])*math.cos(math.radians(a['la'])))*111320
    P=R['pick']
    # 🔴 2026-12-06 (E-AE): 마지막 승부시간이 지난 저녁에 돌리면 추천이 비어(R2 실패) P가 한 칸뿐이고,
    #   P[i]·min()이 **예외로 묶음을 멈췄다.** 없는 것을 읽지 않고 실패만 남긴다.
    NP=[q for q in P if not q.get('fav')]
    NOREC='추천이 비었다 — R2와 같은 까닭(저녁엔 오늘 승부시간이 없다)'
    if len(NP)>=5:
        gap=min(dm(a,b) for i,a in enumerate(NP) for b in NP[i+1:])
        check('R3 점수 높은 순 + 서로 떨어짐 + 유속 있음', all(P[i]['s']>=P[i+1]['s'] for i in range(4)) and gap>=1200 and all(q['sp'] is not None for q in P), [(round(q['s'],2),q['sp'] and round(q['sp'],2),q['rocks'],q['kind']) for q in P])
    else:
        check('R3 점수 높은 순 + 서로 떨어짐 + 유속 있음', False, NOREC)
    import json
    rocks=json.loads((QA_DIR / 'rocks.json').read_text(encoding='utf-8'))
    py=[sum(1 for r in rocks if math.hypot(r[0]-p['la'],(r[1]-p['lo'])*math.cos(math.radians(p['la'])))*111320<=300) for p in P]
    check('R4 바위 개수(300m 안) 계산 확인', py==[p['rocks'] for p in P], [py,[p['rocks'] for p in P]])
    ld=E("__QA.mulddae(Date.now(),false).ld"); m=((ld-1)%15)+1
    want='strong' if (m<=4 or m>=13) else 'weak' if 7<=m<=10 else 'mid'
    check('R5 오늘 물 세기(음력)로 장소 성격 규칙 적용', R['str']==want and {'strong':'사리 무렵','weak':'조금 무렵','mid':'무렵'}[want] in E("document.querySelector('#recSub').textContent")+('' if want!='mid' else '무렵') and (want!='mid' or '무렵' not in E("document.querySelector('#recSub').textContent")), [ld, R['str'], E("document.querySelector('#recSub').textContent")])
    m1=E("window.__markers||0")
    E("document.querySelector('#recList>li').click()"); pg.wait_for_timeout(400)
    check('R6 누르면 패널 닫고 그 지점 선택', not E("document.querySelector('#planPanel').classList.contains('show')") and (E("__QA.sel()&&__QA.sel().name") or '').startswith('추천 1'), E("__QA.sel()&&__QA.sel().name"))
    check('R7 지도에 ①~⑤ 핀', len(NP)>=5 and (E("__QA.REC.layer.getLayers?__QA.REC.layer.getLayers().length:5")==5 or m1>=5), m1 if len(NP)>=5 else NOREC)
    # 11-16 수정 확인
    # 🔴 2026-12-06: `#recList .l2`는 **아무것도 안 집는다** — `.l2`는 기록(로그) 줄의 이름이고
    #   (index.html:4002) 추천 줄의 둘째 칸은 `.rc-w`다(4333줄). 빈 목록에 `all()`을 걸어
    #   이 판정은 **늘 참이었다.** 재려던 것(줄마다 승부시간과 관측소)을 실제로 재고,
    #   날짜는 줄이 아니라 머리(`#recSub`)에 있으므로 거기서 본다.
    lines=E("[...document.querySelectorAll('#recList .rc-w')].map(x=>x.textContent)")
    names=E("__QA.REC.res.pick.filter(c=>!c.fav).map(c=>c.dong)")
    d0=E("(()=>{const d=new Date(__QA.REC.res.day0);return (d.getMonth()+1)+'/'+d.getDate()})()")
    import re as _re
    sub=E("document.querySelector('#recSub').textContent")
    check('R9 줄마다 승부시간과 만조·간조 · 날짜는 머리에',
          len(lines)>=5 and all(_re.search(r'\d\d:\d\d–\d\d:\d\d', l) and ('만조 ' in l or '간조 ' in l) for l in lines) and d0+'(' in sub,
          [lines[:2] or NOREC, sub[:40]])
    check('R10 위치는 읍·면·동 이름 (사천시 안의 동네)', all(n and n in ['향촌동','동서금동','동서동','남양동','서포면','곤양면','선구동','용현면','사남면','축동면'] for n in names) and all(any(n in t for t in items) for n in names), names)
    kinds=E("__QA.REC.res.pick.map(c=>c.kind)"); st=E("__QA.REC.res.str")
    allk=E("(()=>{const R=__QA.REC.res;return R.pick.length})()")
    check('R11 센 곳·잔잔한 곳은 지역 안 비교 → 조금 날엔 센 곳이, 사리 날엔 잔잔한 곳이 위로', (st=='weak' and kinds.count('센 곳')>=kinds.count('잔잔한 곳')) or (st=='strong' and kinds.count('잔잔한 곳')>=kinds.count('센 곳')) or st=='mid', [st,kinds])
    E("document.querySelector('#planBtn').click()"); E("AndroidBridge._p.recBasis='area'; document.querySelector('.ptabs [data-tab=rec]').click()"); pg.wait_for_timeout(500)
    opts=E("[...document.querySelectorAll('#recDay option')].map(o=>o.textContent)")
    E("const s=document.querySelector('#recDay');s.value='2';"); E("document.querySelector('#recGo').click()")
    for _ in range(200):
        pg.wait_for_timeout(300)
        if E("!__QA.REC.busy"): break
    pg.wait_for_timeout(900)
    see=E("(()=>{const t=document.querySelector('#planPanel .ptabs').getBoundingClientRect().bottom, s=document.querySelector('#recSub').getBoundingClientRect().top, c=document.querySelector('#recList>li').getBoundingClientRect().top; return [Math.round(s-t),c<innerHeight-60];})()")
    check('R16 추천을 받으면 결과 머리와 첫 자리가 바로 보인다', -4<=see[0]<=40 and see[1], see)
    E("document.querySelector('[data-reccond]').click()"); pg.wait_for_timeout(900)
    check('R17 ‘조건 바꾸기’를 누르면 조건 칸으로 돌아간다', E("document.querySelector('#planPanel .pbox').scrollTop")<=2)
    d2=E("(()=>{const d=new Date(__QA.tideDay()+2*86400000);return (d.getMonth()+1)+'/'+d.getDate()})()")
    l2=E("[document.querySelector('#recSub').textContent]")
    check('R12 날짜 고르기 (오늘부터 7일) → 고른 날 승부시간으로 추천', len(opts)==7 and '오늘' in opts[0] and l2 and all(d2+'(' in x for x in l2), [opts[:2], l2[:1]])
    fv=E("__QA.REC.res.pick.filter(c=>c.fav).map(c=>c.fav)"); sc=E("__QA.REC.res.pick.map(c=>c.score)")
    # build-112: 추천 목록의 저장한 자리 이름 앞에 단색 별을 붙인다.
    li=E("[...document.querySelectorAll('#recList>li.fav .rcn')].map(e=>e.innerText)")
    check('R14 이 지역 저장한 자리도 같은 점수로 함께 (지역 밖 저장한 자리는 빠짐), 점수 높은 순', fv==['실안 내 포인트'] and all(sc[i]>=sc[i+1] for i in range(len(sc)-1)) and len(sc)==6 and len(li)==1 and li[0].endswith('★ 실안 내 포인트'), [fv, [round(x,2) for x in sc], li])
    # 2026-12-08 build-137: 큰 글씨에서 제목이 탭을 덮어 두 요소를 .phead 하나로 고정했다.
    header_state="""(() => {
        const box=document.querySelector('#planPanel .pbox'), title=box.querySelector('h3');
        const tabs=box.querySelector('.ptabs'), tr=title.getBoundingClientRect(), br=tabs.getBoundingClientRect();
        const buttons=[...tabs.querySelectorAll('button')].filter(b=>b.offsetParent).map(b=>{
            const r=b.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
            return {tab:b.dataset.tab, w:r.width, h:r.height, hit:b.contains(hit)};
        });
        return {scroll:box.scrollTop, available:box.scrollHeight-box.clientHeight, title:tr.top,
                tabs:br.top, separate:tr.height>0 && tr.bottom<=br.top, buttons};
    })()"""
    samples=[]
    for width, scale in [(411,'m'),(360,'l')]:
        pg.set_viewport_size({'width':width,'height':700})
        pg.locator(f'#fontSeg button[data-fs={scale}]').evaluate('b=>b.click()')
        box=pg.locator('#planPanel .pbox')
        box.evaluate('e=>e.scrollTop=0')
        pg.wait_for_timeout(100)
        before=E(header_state)
        r=box.bounding_box()
        pg.mouse.move(r['x']+r['width']/2,r['y']+r['height']*0.8)
        pg.mouse.wheel(0,before['available']+1)
        pg.wait_for_timeout(250)
        after=E(header_state)
        samples.append((width,scale,before,after))
    check('R13 실제 스크롤 중 제목·탭 위치 유지, 두 탭(추천·날짜별) 중앙에 44px 누름 자리',
          all(b['scroll']==0 and a['scroll']>=44
              and all(abs(a[k]-b[k])<=1 for k in ('title','tabs'))
              and all(s['separate'] and [t['tab'] for t in s['buttons']]==['rec','plan']
                      and all(t['w']>=44 and t['h']>=44 and t['hit'] for t in s['buttons'])
                      for s in (b,a)) for _,_,b,a in samples), samples)
    list_geometry = """() => {
      const el=q=>document.querySelector(q), box=el('#planPanel .pbox');
      const buttons=[...document.querySelectorAll('#recBasis button')];
      const rect=e=>e.getBoundingClientRect(), bottoms=buttons.map(b=>rect(b).bottom);
      const rows=[...document.querySelectorAll('#recList .rc-w')];
      const rangeWidth=e=>{
        const r=document.createRange(); r.selectNodeContents(e);
        return Math.max(...[...r.getClientRects()].map(x=>x.right))-rect(e).left;
      };
      const st=rows.map(row=>row.querySelector('.st'));
      const canvas=document.createElement('canvas'), filtered=document.createElement('canvas');
      canvas.width=canvas.height=filtered.width=filtered.height=1;
      const ctx=canvas.getContext('2d'), out=filtered.getContext('2d',{willReadFrequently:true});
      out.filter=getComputedStyle(box.closest('.panel')).filter;
      const fill=color=>{ctx.fillStyle=color; ctx.fillRect(0,0,1,1);};
      const lum=()=>{
        out.clearRect(0,0,1,1);
        out.drawImage(canvas,0,0);
        return [...out.getImageData(0,0,1,1).data].slice(0,3).reduce((total,v,i)=>{
          const x=v/255;
          return total+[.2126,.7152,.0722][i]*(x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
        },0);
      };
      const contrast=e=>{
        fill(getComputedStyle(box).backgroundColor);
        const card=e.closest('.rc');
        if(card)fill(getComputedStyle(card).backgroundColor);
        fill(getComputedStyle(e.parentElement).backgroundColor);
        fill(getComputedStyle(e).backgroundColor);
        const bg=lum();
        fill(getComputedStyle(e).color);
        const fg=lum();
        return (Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05);
      };
      return {
        count:rows.length,
        contrast:Math.min(...[...buttons,...st].map(contrast)),
        sample:st[0]?.textContent,
        minimum:Math.min(...buttons.flatMap(b=>[rect(b).width, rect(b).height])),
        overflow:box.scrollWidth-box.clientWidth,
        basisClip:Math.max(0,...buttons.map(b=>b.scrollWidth-b.clientWidth)),
        stationClip:Math.max(0,...st.map(e=>Math.ceil(rangeWidth(e)-e.clientWidth-0.5))),
        vertical:buttons.every((b,i)=>!i||rect(b).top>=bottoms[i-1]),
        horizontal:buttons.every(b=>rect(b).top===rect(buttons[0]).top),
        below:rows.every((row,i)=>rect(st[i]).top>=rect(row.querySelector('.tm')).bottom),
        inline:rows.every((row,i)=>rect(st[i]).top<rect(row.querySelector('.tm')).bottom)
      };
    }"""
    pg.emulate_media(reduced_motion='reduce')
    for width in (360,390,411):
        pg.set_viewport_size({'width':width,'height':844})
        for scale in ('m','l'):
            pg.locator(f'#fontSeg button[data-fs={scale}]').evaluate('b=>b.click()')
            for theme in ('light','dark','night'):
                E(f"__QA.setTheme('{theme}')")
                m=E(list_geometry)
                layout=(m['vertical'] and m['below'] if scale=='l'
                        else m['horizontal'] and m['inline'])
                check(f'R15 {width}px {scale} {theme} 기준 단추와 관측소 줄 위치·크기·잘림',
                      m['count']>=5 and m['sample'][:2] in ('만조','간조')
                      and m['minimum']>=44 and m['contrast']>=4.5 and m['overflow']==m['basisClip']==0
                      # 보통 글씨는 관측소 줄을 한 줄 말줄임으로 둔다(지시서 8은 큰 글씨만 줄바꿈). 큰 글씨에서만 잘림 0.
                      and (scale!='l' or m['stationClip']==0)
                      and layout, m)
    check('R8 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
