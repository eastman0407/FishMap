# 할 일 시험 (U-37, 11-21) — 사용자가 하는 일을 처음부터 끝까지 따라감. UX 가이드 7장 '과업 기반 시험'.
# 버튼은 가능한 한 '보이는 글자'로 찾아 실제 손가락처럼 누름(화면 모양이 바뀌어도 덜 깨지게). 누른 횟수도 잼.
# 각 과업의 통과 기준은 형상관리.md '1-3. 통과 기준(H-9)'의 같은 번호와 맞춤.
import sys, time, re
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
sys.argv=sys.argv[:1]
_c=open('test/qa_b48.py').read(); exec(_c.split("exec(src+'''")[0])
src=src+_c.split("exec(src+'''")[1].split("    go(13,34.92,128.07,0); pg.wait_for_timeout(800)\n    btn=")[0]
exec(src+r'''
    TAPS=[0]
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None
    def tapmap(x,y):
        TAPS[0]+=1; E(f"(()=>{{const m=document.querySelector('#map').getBoundingClientRect(); _map.fire('contextmenu',{{latlng:_map.containerPointToLatLng([{x}-m.left,{y}-m.top])}});}})()"); pg.wait_for_timeout(400)
    def tap(locator):
        try:
            locator.click(timeout=3000)
        except PlaywrightTimeoutError:
            return False
        TAPS[0]+=1
        return True
    def press(text, within='body'):
        """보이는 버튼·칩·줄 가운데 글자가 들어 있는 것을 손가락으로 누름. 못 찾으면 False"""
        r=E(f"""(()=>{{const els=[...document.querySelectorAll('{within} button, {within} .rr, {within} li, {within} [data-go], {within} label, {within} .fav')].filter(e=>e.checkVisibility&&e.checkVisibility({{opacityProperty:true,visibilityProperty:true}})&&e.getBoundingClientRect().width>0);
          const e=els.find(e=>e.textContent.replace(/\\s+/g,' ').includes({text!r})); if(!e)return null; e.scrollIntoView({{block:'nearest'}}); const r=e.getBoundingClientRect(); return [r.left+r.width/2,r.top+r.height/2];}})()""")
        if not r: return False
        TAPS[0]+=1; pg.mouse.click(r[0],r[1]); pg.wait_for_timeout(450); return True
    def shown(q): return E(f"(()=>{{const e=document.querySelector('{q}'); return !!(e&&e.checkVisibility({{opacityProperty:true,visibilityProperty:true}}))}})()")
    def text(q): return E(f"(()=>{{const e=document.querySelector('{q}'); return e?e.innerText:''}})()")
    pg.get_by_role('button', name='지도', exact=True).click()
    go(13,34.93,128.07,0); pg.wait_for_timeout(1200)
    # ── T1 찍은 자리의 '언제 물이 멈추나'를 한 번에 ──
    TAPS[0]=0; tapmap(200,470)
    ready=wait(r"""(() => {
      const card=document.querySelector('#fCard');
      return card.checkVisibility({opacityProperty:true,visibilityProperty:true}) &&
        /\d\d:\d\d/.test(document.querySelector('#iSlack').innerText) &&
        document.querySelector('#iSpeed').innerText.includes('m/s');
    })()""",3)
    c=text('#fCard')
    # 2026-12-11: F28 남은 시간 딱지가 "4시간 뒤"(두 낱말)라 정조 시각 앞에 낱말 둘까지 허용. 기준선부터 빨갛던 T1의 원인(앱 결함 아님).
    check('T1 바다를 한 번 누르면 유속·방향·다음 정조 시각이 바로 보임 (누름 1번)', TAPS[0]==1 and ready is not None and re.search(r'다음 정조\s*\n?\s*(?:\S+\s+){0,2}\d\d:\d\d',c) and 'm/s' in c, [TAPS[0], c.replace('\n',' | ')[:120]])
    # ── T2 그래프로 하루 흐름 보고, 시각을 옮기면 값이 따라옴, 내리면 같은 자리 상태창 ──
    TAPS[0]=0; ok=tap(pg.locator('#fcGraph'))
    g1=E("[document.querySelector('#tide')._g&&document.querySelector('#tide')._g.hs.filter(v=>v!=null).length, document.querySelector('#iSum').innerText]")
    E("const s=document.querySelector('#slider');s.value=+s.value+240;s.dispatchEvent(new Event('input'))"); pg.wait_for_timeout(400)
    g2=E("document.querySelector('#iSum').innerText")
    down=tap(pg.locator('#infoGrip'))
    card_ready=wait("document.querySelector('#fCard').checkVisibility({opacityProperty:true,visibilityProperty:true}) && !document.querySelector('#info').classList.contains('show')",3)
    check('T2 [그래프] → 하루 물높이·유속 그래프, 시각을 옮기면 요약이 바뀌고, 손잡이를 누르면 같은 자리 상태창으로', ok and down and g1[0] is not None and g1[0]>=140 and g1[1]!=g2 and card_ready is not None, [ok,g1[0],g1[1][:30],g2[:30]])
    E("document.querySelector('#nowBtn').click()")
    # ── T3 저장한 자리 저장 → 목록에서 다시 열기 ──
    TAPS[0]=0
    # 2026-12-31: ☆은 창 없이 바로 저장한다
    E("__QA.saveFavs([]); __QA.sel().name='흐름 시험 자리'; __QA.updateUI()")
    saved_point=tap(pg.locator('#fcStar')) and TAPS[0]==1 and E("""(() => {
      const f=__QA.loadFavs();
      return __QA.PV.mode==='card' && !document.querySelector('#pointDlg').open && f.length===1 &&
        f[0].name==='흐름 시험 자리' && document.querySelector('#fcStar').getAttribute('aria-pressed')==='true';
    })()""")
    E("__QA.pointView('none')")
    ok=(tap(pg.locator('#mapFavBtn'))
        and tap(pg.locator('#favList .fav b',has_text='흐름 시험 자리')))
    reopened=E("""(() => {
      const saved=__QA.loadFavs()[0], selected=__QA.sel();
      return __QA.PV.mode==='card' && !!saved && !!selected &&
        selected.name==='흐름 시험 자리' && selected.lat===saved.lat && selected.lng===saved.lng;
    })()""")
    check('T3 ☆ → 바로 저장(누름 1번) → 저장한 자리 목록에서 같은 자리 열기', saved_point and ok and reopened and TAPS[0]<=3, [TAPS[0], text('#fcName')])
    E("while(window.__onBack()){}; __QA.pointView('none')")
    pg.get_by_role('button', name='지도', exact=True).click()
    # ── T4 입질 기록 → 기록 탭에서 어종 적기 → 다시 열어도 남아 있음 ──
    E("__QA.saveLog([])"); E("__QA.placeMe(34.93,128.07,10)")
    TAPS[0]=0
    recorded=tap(pg.get_by_role('button',name='잡은 기록 남기기',exact=True))
    n=E("__QA.loadLog().length")
    opened=recorded and tap(pg.locator('#toast').get_by_role('button',name='어종·메모 적기'))
    if opened:
        press('이름 없는','#logList') or press('내 위치','#logList')
    if opened:  # r15: 어종은 카드의 '편집'에서 적고 '저장'을 눌러야 반영
        if not pg.locator('#logList>li.editing').count(): pg.locator('#logList>li [data-edit]').first.evaluate('(b)=>b.click()'); pg.wait_for_timeout(200)
        pg.locator('#logList>li .edt [data-e=fish]').first.evaluate("(i)=>{i.value='갑오징어';}")
        pg.locator('#logList>li .edt [data-esave]').first.evaluate('(b)=>b.click()'); pg.wait_for_timeout(200)
    E("document.querySelector('#planClose').click()"); E("document.querySelector('#planBtn').click()"); press('기록','.ptabs')
    saved_fish=E("__QA.loadLog()[0]?.fish || ''")
    check('T4 🎣 한 번에 기록 → 📓 기록 탭에서 어종 적기 → 다시 열어도 남음', opened and n==1 and saved_fish=='갑오징어' and '갑오징어' in text('#logList'), [n, saved_fish])
    E("document.querySelector('#planClose').click()")
    # ── T5 주변 추천 → 핀 → 길 안내 앱이 그 자리로 ──
    E("document.querySelector('[data-main-tab=map]').click()")  # 2026-12-23: '기록 보기'는 기록 탭으로 간다
    go(13,34.93,128.07,0); pg.wait_for_timeout(800)
    E("window.__nav=[]; window.AndroidBridge.openExt=(u,p)=>{window.__nav.push([u,p]); return 'ok';}")
    TAPS[0]=0; tapmap(200,470); tap(pg.locator('#fcNearRec')); t=wait("!__QA.REC.busy&&__QA.REC.res&&__QA.REC.res.pick&&__QA.REC.res.pick.length>0",240)
    pin=E("__QA.REC.layer.getLayers().filter(l=>l.options&&l.options.icon).length")
    E("__QA.REC.layer.getLayers().find(l=>l.options&&l.options.icon).fire('click')"); TAPS[0]+=1; pg.wait_for_timeout(500)
    c=E("[document.querySelector('#pinPop')._c.c.la, document.querySelector('#pinPop')._c.c.lo]")
    press('길 안내','#pinPop'); press('TMAP','#navDlg'); nav=E("window.__navLast?[window.__navLast.url,window.__navLast.pkg]:null")
    okc=nav and f"rGoX={c[1]:.6f}" in nav[0] and f"rGoY={c[0]:.6f}" in nav[0]
    check('T5 자리 → ⭐ 주변 추천 → 핀 → TMAP: 그 핀 좌표로 길 안내 (누름 5번)', t is not None and pin>0 and okc and TAPS[0]==5, [t, pin, TAPS[0], nav and nav[0][:90]])
    E("__QA.pinPopClose()")
    # ── T6 뒤로가기(제스처)는 늘 맨 위 창부터 닫음 ──
    tapmap(200,470); tap(pg.locator('#fcGraph')); E("document.querySelector('#planBtn').click()")
    seq=[]
    for step in range(4):
        # 지도 내부의 닫기 순서를 잰 뒤 앱 뒤로가기는 새 첫 화면에서 잰다.
        if step==3:
            pg.get_by_role('button', name='오늘', exact=True).click()
        r=E("window.__onBack()"); pg.wait_for_timeout(350)
        seq.append([r, E("document.querySelector('#planPanel').classList.contains('show')"), E("__QA.PV.mode")])
    check('T6 뒤로가기: 출조 도우미 → 그래프 시트 → 상태창 → 끝(앱 뒤로)', seq==[[True,False,'sheet'],[True,False,'card'],[True,False,'none'],[False,False,'none']], seq)
    # ── T7 인터넷이 끊겨도 본 곳의 흐름·조석은 계속 보임 ──
    pg.get_by_role('button', name='지도', exact=True).click()
    go(13,34.93,128.07,0)
    wait("!__QA.RD.loading && __QA.RD.pts.length>0 && !!__QA.TIDE.cur",20)
    tapmap(200,470)
    tap(pg.locator('#fcGrip'))
    pg.locator('#iTide').wait_for()
    before,after=E("""(() => {
      const read=()=>['#detailSpeed','#iTide'].map(q=>document.querySelector(q).innerText);
      const before=read();
      window.dispatchEvent(new Event('offline'));
      return [before,read()];
    })()""")
    banner=wait("document.querySelector('#offBar').checkVisibility({opacityProperty:true})",3)
    check('T7 인터넷이 끊겨도 안내가 뜨고, 본 곳의 유속·조석은 그대로', banner is not None and 'm/s' in after[0] and bool(after[1]) and before==after, after)
    E("window.dispatchEvent(new Event('online'))")
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
''')
