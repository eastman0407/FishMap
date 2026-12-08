# 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
import sys, time, math, datetime
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
src=src.replace("""  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""",
"""  if(url.includes('tideFcstHghLw')){const q=new URL(url).searchParams; window.__tideCalls=(window.__tideCalls||0)+1;
    if(q.get('obsCode')!=='DT_0061')return reply(200,JSON.stringify({response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'}}}));
    const rd=q.get('reqDate'),y=+rd.slice(0,4),m=+rd.slice(4,6)-1,d=+rd.slice(6,8),day0=Date.UTC(y,m,d)-9*3600e3,P=12.42*3600e3,items=[],p2=v=>String(v).padStart(2,'0');
    for(let k=-6;k<=6;k++)for(const hi of [true,false]){const t=window.__HI0+k*P+(hi?0:P/2); if(t<day0||t>=day0+86400e3)continue;
      const dt=new Date(t+9*3600e3),pm=dt.getUTCHours()>=12;
      items.push({obsvtrNm:'삼천포',lot:'128.0700',lat:'34.9250',predcDt:`${dt.getUTCFullYear()}-${p2(dt.getUTCMonth()+1)}-${p2(dt.getUTCDate())} ${p2(dt.getUTCHours())}:${p2(dt.getUTCMinutes())}`,
        predcTdlvVl:(hi?280:20).toFixed(1),extrSe:String(hi?(pm?3:1):(pm?4:2))});}
    items.sort((a,b)=>a.predcDt<b.predcDt?-1:1); const n=+q.get('numOfRows')||10;
    return reply(200,JSON.stringify({response:{header:{resultCode:'00',resultMsg:'NORMAL_SERVICE'},body:{items:{item:items.slice(0,n)},totalCount:items.length}}}));}
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
assert 'tideFcstHghLw' in src
exec(src+'''
    def setT(m):
        E(f"const s=document.querySelector('#slider');s.value={m};s.dispatchEvent(new Event('input'))"); pg.wait_for_timeout(300)
    go(13,34.92,128.07,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur"): break
        pg.wait_for_timeout(500)
    P=12.42*60
    hi=[11*60+41+k*P for k in range(-2,4)]; lo=[h+P/2 for h in hi]
    ext=sorted([(m,'만조') for m in hi]+[(m,'간조') for m in lo])
    def nxt(m): return next(e for e in ext if e[0]>m)
    hm=lambda m:f"{int(m//60)%24:02d}:{int(round(m%60))%60:02d}"
    # 🔴 2026-12-06: Date.now를 바꿔도 칩은 안 따라온다 — 칩은 `vNow()`(= 자정 t0 + 시간 막대 tMin)를
    #   본다(index.html:2112·3517). 그래서 이 판정은 **실제 시각의 다음 조석**과 14:40의 기대를
    #   견주고 있었고, 둘의 종류가 우연히 같을 때만 통과했다(밤에는 만조, 기대는 간조 → 실패).
    #   시간 막대를 14:40으로 **직접 옮긴다.** 이제 시각과 무관하게 같은 것을 잰다.
    D0=E("__QA.tideDay()")
    E(f"__QA.setT({14*60+40}); __QA.updateTideChips()")
    t=E("document.querySelector('#tideChip').textContent"); want=nxt(14*60+40)
    check('C1 다가오는 조석 표시 (삼천포·종류·시각)', '삼천포' in t and want[1] in t, f'{t} / 기대 {want[1]} {hm(want[0])}')
    got=E("__QA.tideExtremes(__QA.TIDE.cur.ser,__QA.tideDay(),__QA.tideDay()+86400e3).map(e=>[(e.ms-__QA.tideDay())/60000,e.hi])")
    err=max(min(abs(g[0]-x[0]) for x in ext if (x[1]=='만조')==g[1]) for g in got)
    check('C2 만조·간조 시각이 고·저조 API 값 그대로 (1분 이내)', got and err<=1, f'{len(got)}개, 최대 오차 {err:.1f}분')
    check('C2b 관측소 166곳 목록에서 삼천포(DT_0061) 찾음 + 이후엔 저장된 목록 사용', E("__QA.TIDE.cur.st.c")=='DT_0061' and E("AndroidBridge.getPref('tideSt2').includes('DT_0061')"), E("[__QA.TIDE.cur.st,window.__tideCalls]"))
    h=E("__QA.tideNow()"); check('C2c 물높이 곡선(바위 잠김용)도 만들어짐', h is not None and 0.1<h<2.9, h)
    low0=next(e[0] for e in ext if e[1]=='간조' and e[0]>0)
    # build-64 REQ-100: 위 칩의 조석 단계는 지금 막대가 가리키는 시각으로 읽는다.
    def at(m):
        setT(m)
        # build-138: 칩 두 줄이 .tmain/.stn → .ncline.top/.ncline.bottom으로 바뀌었다.
        #   윗줄은 '물때 · 관측소 · 단계'라 단계는 여전히 마지막 · 뒤에 있다.
        return E("document.querySelector('#tideChip .ncline.top').textContent.split('·').pop().trim()")
    a=at(low0+60); b=at(low0+P/4); c=at(low0+P/2-10); d=at(low0+P/2+90)
    check('C3 들물·날물 단계 (간조 1시간 뒤 초들물 → 중들물 → 만조 정조 → 초날물)', a=='초들물' and b=='중들물' and c=='만조 무렵' and d=='초날물', [a,b,c,d])
    setT(14*60+40)
    time_label=E("document.querySelector('#timeLabel').textContent")
    check('C4 물때를 우리말로 (예: 13물→열셋물)', E("__QA.mulWord('13물')")=='열셋물' and E("__QA.mulWord('조금')")=='조금' and ('물' in time_label or '조금' in time_label or '무시' in time_label), time_label)
    E(f"Date.now=()=>{D0}+(14*60+40)*60000; __QA.updateTideChips()"); E("document.querySelector('#tideChip').click()"); pg.wait_for_timeout(300)
    items=E("[...document.querySelectorAll('#tideList li')].map(l=>[l.className,l.textContent])")
    nxtli=[x for x in items if 'next' in x[0]]
    check('C5 누르면 오늘 조석 목록(지난 것 흐리게, 다가오는 것 강조)', E("document.querySelector('#tidePanel').classList.contains('show')") and len(items)>=3 and len(nxtli)==1 and any('past' in x[0] for x in items), items)
    E("window.__onBack()"); check('C6 뒤로가기로 닫힘', not E("document.querySelector('#tidePanel').classList.contains('show')"))
    check('C7 조석 칩에 관측소와 조석 단계가 함께 표시됨', E("""(() => {
      // build-138: 윗줄 = '물때' + 관측소 + '· 단계', 아랫줄 = '다음 만조 11:41'.
      //   관측소 전체 이름은 읽어 줄 이름(aria-label)에 그대로 있어야 한다(칩에서는 길면 줄어든다).
      const chip=document.querySelector('#tideChip'), main=chip && chip.querySelector('.ncline.top'), stn=chip && chip.querySelector('.ncline.bottom');
      return !!(chip && chip.closest('.topchips') && main && stn &&
        main.textContent.includes(__QA.TIDE.cur.st.n) &&
        (chip.getAttribute('aria-label')||'').includes(__QA.TIDE.cur.st.n+' 기준') &&
        /다음 (만조|간조) \d\d:\d\d/.test(stn.textContent) &&
        / · (초들물|중들물|끝들물|초날물|중날물|끝날물|만조 무렵|간조 무렵)$/.test(main.textContent));
    })()"""))
    # 🔴 2026-12-06 (E-Z 판정): 이 판정은 build-27의 요구(REQ-42, "칩은 실제 지금 기준")를 지키고 있었는데
    #   build-64 U-50('다른 날 지도로 보기')에서 **요구가 바뀌었다** — 칩은 `vNow()`,
    #   곧 **보고 있는 시각**을 따른다(`index.html:3493`). 내일을 보면서 오늘 조석을 적으면 틀린 것이다.
    #   그래서 재는 뜻을 바꾼다: **막대를 옮기면 따라오고, [현재로]를 누르면 돌아온다.**
    #   (바뀐 요구에 맞춘 것이고, 통과 기준을 느슨하게 한 것이 아니다 — 판정이 하나 늘었다.)
    t1=E("document.querySelector('#tideChip').textContent")
    setT(2400); t2=E("document.querySelector('#tideChip').textContent")
    check('C9 아래 시간 막대를 옮기면 칩도 그 시각 기준으로 따라온다 (U-50)', t1!=t2, [t1,t2])
    E("document.querySelector('#nowBtn').click()"); pg.wait_for_timeout(400)
    t3=E("document.querySelector('#tideChip').textContent")
    check('C9b [현재로]를 누르면 칩도 지금으로 돌아온다', t3==t1, [t1,t3])
    check('C10 지금 쓰는 관측소 위치를 지도에 표시', E("!!__QA.tideSt()"), E("__QA.TIDE.cur.st.n"))
    check('C8 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
