"""r31 자리 카드와 추천 번호 팝업을 실제 Leaflet에서 확인한다."""
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from qa_card import ACTIONS, set_font, settle
from qa_card_sheet import drag_grip
from qa_paths import real_leaflet


leaflet = real_leaflet()
source = Path('test/qa_b49.py').read_text(encoding='utf-8')
head = source.split('    # ── U-10 상태창 ──')[0]
fixture = head.split("exec(src+r'''")[0]
exec(fixture)
src = src.split('    def go(')[0].replace(
    "br.new_page(viewport={'width':411,'height':700})",
    "br.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, "
    "reduced_motion='reduce', device_scale_factor=1)",
).replace(
    "r.fulfill(body=stub,content_type='text/javascript')",
    "r.fulfill(path=leaflet / 'leaflet.min.js', content_type='text/javascript')",
).replace(
    "r.fulfill(body='',content_type='text/css')",
    "r.fulfill(path=leaflet / 'leaflet.min.css', content_type='text/css')",
)

body = r'''
    pg.set_default_timeout(8000)
    main_tab('map')
    E("__QA.map.setView([34.9260,128.0498],13,{animate:false})")
    card = pg.locator('#fCard')
    sheet = pg.locator('#info')
    grip = card.locator('#fcGrip')
    nav = pg.locator('#navDlg')
    popup = pg.locator('#pinPop')
    cdp = pg.context.new_cdp_session(pg)

    def open_card():
        E("__QA.select(34.9260,128.0498,'삼천포대교 밑')")
        settle(pg)

    def sheet_open():
        return E("__QA.PV.mode") == 'sheet' and sheet.is_visible() and not card.is_visible()

    open_card()
    grip.tap()
    settle(pg)
    check('R1 손잡이 톡 → 상세 · 접근성 이름 · 토글 속성 없음',
          sheet_open() and grip.get_attribute('aria-label') == '상세 보기 (위로 끌어도 열려요)'
          and grip.get_attribute('aria-expanded') is None and grip.get_attribute('aria-controls') is None)
    STAR = """() => {
      const b=document.querySelector('#fcStar'), v=b.querySelector('svg'), bb=b.getBoundingClientRect(), vb=v.getBoundingClientRect();
      const box=v.querySelector('path').getBBox();   // 별 모양 자체의 중심(24칸 안)
      const cx=vb.left+vb.width*(box.x+box.width/2)/24, cy=vb.top+vb.height*(box.y+box.height/2)/24;
      return {dx:+(cx-(bb.left+bb.width/2)).toFixed(2), dy:+(cy-(bb.top+bb.height/2)).toFixed(2), glyph:b.textContent.trim(), w:bb.width, h:bb.height};
    }"""
    for percent, setting in ((100, 'm'), (130, 'l')):
        set_font(pg, setting, percent)
        E("__QA.pointView('card')"); settle(pg)
        st = E(STAR)
        check(f'R0 즐겨찾기 별은 도형이고 누르는 칸(44px 이상)의 가운데에서 0.75px 안 {percent}%',
              st['glyph'] == '' and abs(st['dx']) <= 0.75 and abs(st['dy']) <= 0.75 and st['w'] >= 44 and st['h'] >= 44, st)
    set_font(pg, 'm', 100)
    # r33 A: 상세 보기 단추 — 채움 · ∧ 오른쪽 · 44px · 한 줄 · 대비 4.5 (360·130%에서도)
    GRAPH = """() => {
      const b=document.querySelector('#fcGraph'), v=b.querySelector('svg.chev'), r=b.getBoundingClientRect(), vr=v.getBoundingClientRect();
      const lines=new Set(); for(const n of b.childNodes)if(n.nodeType===3){const range=document.createRange(); range.selectNode(n); for(const x of range.getClientRects())if(x.width)lines.add(Math.round(x.top));}   // 글자 줄만 센다(화살표 그림은 0.1px만 어긋나도 다른 줄로 세어졌다)
      const cs=getComputedStyle(b);
      const px=c=>c.match(/[\\d.]+/g).map(Number).slice(0,3);
      const L=c=>{const [r,g,bl]=px(c).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*r+.7152*g+.0722*bl};
      const a=L(cs.color), z=L(cs.backgroundColor), hi=Math.max(a,z), lo=Math.min(a,z);
      const others=['#fcNav','#fcNearRec'].map(q=>getComputedStyle(document.querySelector(q)).backgroundColor);
      return {text:b.textContent.trim(), h:Math.round(r.height), overflow:b.scrollWidth>b.clientWidth+1, lines:lines.size, arrowRight:vr.left>=r.left+r.width*0.5, up:v.querySelector('path').getAttribute('d')==='m6 15 6-6 6 6',
              contrast:+((hi+.05)/(lo+.05)).toFixed(2), filled:cs.backgroundColor!==others[0]&&cs.backgroundColor!==others[1]};
    }"""
    for w_, p_, st_ in ((360, 130, 'l'), (390, 100, 'm'), (411, 130, 'l')):
        pg.set_viewport_size({'width': w_, 'height': 780}); set_font(pg, st_, p_)
        E("__QA.pointView('card')"); settle(pg)
        g = E(GRAPH)
        check(f'R12 상세 보기 단추 {w_}px/{p_}% 채움·∧ 오른쪽·44px 이상·한 줄·대비 4.5',
              g['text'] == '상세 보기' and g['h'] >= 44 and not g['overflow'] and g['lines'] == 1 and g['arrowRight'] and g['up'] and g['contrast'] >= 4.5 and g['filled'], g)
    pg.set_viewport_size({'width': 390, 'height': 844}); set_font(pg, 'm', 100)
    # r33 B: 처음 한 번 말풍선 — 처음엔 보이고, 누르면 걷히고, 다시 열면 안 뜬다
    E("window.__HINT_TEST=1; localStorage.removeItem('cardHint'); __QA.pointView('none')"); settle(pg)
    open_card()
    h1 = E("""(() => { const h=document.querySelector('#cardHint'), r=h.getBoundingClientRect(), c=document.querySelector('#fCard').getBoundingClientRect();
      return {shown:!h.hidden&&r.width>0, inView:r.left>=0&&r.right<=innerWidth&&r.top>=0, above:r.bottom<=c.top, text:h.textContent.replace(/\\s+/g,' ').trim(), nudge:document.querySelector('#fcGrip').classList.contains('nudge')}; })()""")
    check('R13 카드를 처음 열면 말풍선이 카드 위에 보임 · 손잡이 움직임', h1['shown'] and h1['inView'] and h1['above'] and '상세 보기' in h1['text'] and h1['nudge'], h1)
    pg.locator('#fcName').click(); pg.wait_for_timeout(200)
    check('R14 카드를 누르면 말풍선이 걷힘', E("document.querySelector('#cardHint').hidden"))
    E("__QA.pointView('none')"); settle(pg); open_card()
    check('R15 다시 열어도 말풍선은 안 뜸', E("document.querySelector('#cardHint').hidden"))
    E("window.__HINT_TEST=0; __QA.pointView('card')"); settle(pg)
    E("__QA.pointView('card')")
    settle(pg)
    drag_grip(pg, cdp, -48)
    check('R2 손잡이를 32px 넘게 위로 끌면 상세 열림', sheet_open())
    pg.locator('#officialSpot').wait_for()
    layout = E("""(() => {
      const graph=document.querySelector('#pointTime'), spot=document.querySelector('#officialSpot');
      return [graph.getBoundingClientRect().bottom, spot.getBoundingClientRect().top];
    })()""")
    check('R3 상세에서 공식 포인트 줄은 그래프 아래', layout[0] <= layout[1], layout)

    E("""() => {
      __QA.pointView('card');
      window.__nav = [];
      AndroidBridge.openExt = (url,pkg) => {
        window.__nav.push({url,pkg,dialogOpen:document.querySelector('#navDlg').open});
        return window.__noApp ? 'store' : 'ok';
      };
    }""")
    card.locator('#fcNav').click()
    nav.wait_for()
    apps = nav.locator('[data-nav]:visible').evaluate_all('buttons => buttons.map(b => b.dataset.nav)')
    check('R4 카드 길 안내 → 모달에 TMAP·카카오맵·네이버지도',
          nav.evaluate("e => e.matches(':modal')") and apps == ['tmap','kakao','naver']
          and E("!document.querySelector('#fcNavs,#ppNavs')"), apps)

    nav.evaluate("e => { window.navCloses=0; e.addEventListener('close', () => window.navCloses++); }")
    nav.locator('#navCancel').click()
    pg.wait_for_function('window.navCloses === 1')
    check('R5 취소로 모달 닫힘', not nav.is_visible() and card.is_visible())
    card.locator('#fcNav').click()
    pg.mouse.click(8, 8)
    pg.wait_for_function('window.navCloses === 2')
    check('R6 바깥을 눌러 모달 닫힘', not nav.is_visible() and card.is_visible())
    card.locator('#fcNav').click()
    handled = E('window.__onBack()')
    pg.wait_for_function('window.navCloses === 3')
    check('R7 뒤로가기로 모달만 닫힘', handled and not nav.is_visible() and card.is_visible())

    E('window.__noApp=1')
    card.locator('#fcNav').click()
    nav.locator('[data-nav=tmap]').click()
    try:
        pg.wait_for_function("window.__nav.length === 1 && document.querySelector('#toast').textContent.includes('스토어')")
    except PlaywrightTimeoutError:
        pass
    calls, last, notice_text = E("[window.__nav, window.__navLast, document.querySelector('#toast').textContent]")
    check('R8 앱 선택은 모달을 먼저 닫고 길 안내 실행',
          len(calls) == 1 and not nav.is_visible() and not calls[0]['dialogOpen']
          and calls[0]['url'].startswith('tmap://route?') and calls[0]['pkg'] == 'com.skt.tmap.ku'
          and '스토어' in notice_text, [calls, last, notice_text, nav.is_visible(), errs[:3]])
    E('window.__noApp=0')

    # 가장 좁은 폭과 큰 글씨에서 실제 주변 추천 경로의 알림을 잰다.
    pg.set_viewport_size({'width':360,'height':780})
    set_font(pg, 'l', 130)
    E("__QA.select(34.93,128.07,'삼천포 주변')")
    card.locator('#fcNearRec').click()
    toast = pg.locator('#toast').filter(has_text='추천 낚시 자리')
    toast.wait_for(timeout=180000)
    notice = toast.evaluate("""e => {
      const text=e.firstChild, range=document.createRange(), css=getComputedStyle(e);
      range.selectNodeContents(text);
      const lines=[...range.getClientRects()];
      const line=document.createElement('span');
      line.style.cssText='display:block;position:absolute;visibility:hidden;white-space:nowrap';
      line.textContent=text.textContent;
      e.append(line);
      const lineHeight=line.getBoundingClientRect().height;
      line.remove();
      const button=e.querySelector('button'), action=button.getBoundingClientRect();
      const contentHeight=e.clientHeight-parseFloat(css.paddingTop)-parseFloat(css.paddingBottom);
      return {message:text.textContent, label:button.textContent, lines:lines.length,
        textHeight:range.getBoundingClientRect().height, lineHeight, contentHeight,
        actionHeight:action.height,
        sameRow:lines.some(r=>r.top<action.bottom && action.top<r.bottom)};
    }""")
    count = E('__QA.REC.res.pick.length')
    check('R9 360px/130% 추천 알림과 목록 버튼 한 줄',
          notice['message'] == f'추천 낚시 자리 {count}곳' and notice['label'] == '목록 ›'
          and notice['lines'] == 1 and notice['textHeight'] <= notice['lineHeight']
          and notice['contentHeight'] <= max(notice['lineHeight'], notice['actionHeight']) + 1
          and notice['sameRow'], notice)

    pin = pg.locator('#map .recpin').first
    selected_number = pin.text_content().strip()
    for width, height in ((360,780), (390,844), (411,914)):
        pg.set_viewport_size({'width':width, 'height':height})
        for setting, percent in (('m',100), ('l',130)):
            set_font(pg, setting, percent)
            open_card()
            buttons = card.locator('#fcActions button:visible')
            labels = [label.strip() for label in buttons.all_text_contents()]
            check(f'R10 {width}px/{percent}% 요약 버튼 셋 즉시 표시 · 추가 행 숨김',
                  card.is_visible() and card.evaluate("e => e.classList.contains('expanded')")
                  and labels == ACTIONS and not card.locator('#fcMore').is_visible(), labels)
            E("__QA.pointView('none')")
            pin.click()
            settle(pg)
            p = popup.evaluate("""e => {
              const r=e.getBoundingClientRect(), box=e.offsetParent.getBoundingClientRect();
              const body=e.querySelector('.cardBody'), map=document.querySelector('#map');
              const dimmed=[...map.querySelectorAll('.recpin:not(.sel)')];
              return {left:r.left-box.left,right:box.right-r.right,top:r.top-map.getBoundingClientRect().top,
                bottom:map.getBoundingClientRect().bottom-r.bottom,width:r.width,expectedWidth:Math.min(box.width-32,400),
                heights:[e.scrollHeight,e.clientHeight,body.scrollHeight,body.clientHeight],
                overflow:getComputedStyle(body).overflowY, focus:map.classList.contains('pinFocus'),
                selected:[...map.querySelectorAll('.recpin.sel')].map(pin=>pin.textContent.trim()),
                dimmed:dimmed.map(pin=>+getComputedStyle(pin).opacity)};
            }""")
            h = p['heights']
            check(f'R11 {width}px/{percent}% 번호 팝업 중앙·스크롤 없음·선택 핀 강조',
                  popup.is_visible() and abs(p['left']-p['right']) <= 1 and abs(p['top']-p['bottom']) <= 1
                  and abs(p['width']-p['expectedWidth']) <= 1 and h[0]<=h[1] and h[2]<=h[3]
                  and p['overflow'] in ('visible','auto') and p['focus'] and p['selected']==[selected_number]
                  and bool(p['dimmed']) and all(opacity==.45 for opacity in p['dimmed']), p)
            E('__QA.pinPopClose()')

    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
raise SystemExit(not all(res))
'''
exec(src + body)
