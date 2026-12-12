"""C-02/C-08: 두 팝업의 단추·통제 줄, 큰 글자, 아래쪽 지도 도구."""
import json

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR, shot


SCALES = {"s": 90, "m": 100, "l": 130}
ACTIONS = ["상세 보기", "길 안내", "주변 추천"]
# T-W35 실측 상한(px). build-137에서 0px가 되면 해당 상한을 걷는다.
# 물높이 한 줄을 열기 전의 자리·길 안내를 펼친 자리·추천 핀·길 안내를 펼친 추천 핀 순서다.
BODY_OVERFLOW = {
    (360, 90): (0, 12, 57, 109), (360, 100): (0, 28, 72, 124), (360, 130): (349, 460, 468, 541),
    (390, 90): (0, 12, 57, 109), (390, 100): (0, 28, 72, 124), (390, 130): (349, 460, 468, 541),
    (411, 90): (0, 0, 57, 109), (411, 100): (0, 28, 72, 124), (411, 130): (252, 363, 468, 541),
}
PIN_INNER_OVERFLOW = {
    90: {'.fc-title': 1, '[data-a="copy"]': 10},
    100: {'.fc-title': 2, '[data-a="copy"]': 9},
    # 2026-12-10 큰 글씨 170→130: 상한은 170에서 잰 값이었다. 130에서 실측 6px(100의 9px보다 작다).
    130: {'.fc-title': 3, '[data-a="copy"]': 6},
}
BRIDGE = """window.AndroidBridge={
  _p:{onbSeen:'1',theme:'dark',currentDisplayUnit:'m/s'},
  getPref(k){return this._p[k]||''},setPref(k,v){this._p[k]=v},
  haptic(){},openExt(){return 'ok';},
  httpGet(url,id){setTimeout(()=>window.__nativeCb(id,200,'{"response":{"header":{"resultCode":"03"}}}'),3);}
}"""
OPEN_PIN = """() => {
  const pt=__QA.map.containerPointToLatLng([innerWidth/2,420]);
  const now=Date.now();
  __QA.pinPop({la:pt.lat,lo:pt.lng,dong:'삼천포',score:.696,
    best:{sp:.42/.514444,f:1,w:{s:now,t:now+5400000,ms:now+2700000}}},0,{n:'삼천포'});
}"""
OPEN_PLACE = """() => {
  const pt=__QA.map.containerPointToLatLng([innerWidth/2,document.querySelector('#map').clientHeight-36]);
  __QA.select(pt.lat,pt.lng,'삼천포 낚시 자리');
  // 수치 길이를 고정해 예보의 유무와 무관하게 잘림을 재현한다.
  document.querySelector('#iSpeed').textContent='0.42 m/s';
  document.querySelector('#iSlack').textContent='내일 13:05';
  __QA.setSlackIn(__QA.tMin()+96);
  document.querySelector('#fcTide').textContent='물높이 1.4 m · 올라가는 중 · 다음 만조 13:05';
}"""


def set_font(page, setting, percent):
    page.locator(f'#fontSeg [data-fs="{setting}"]').evaluate('(button) => button.click()')
    actual = page.evaluate("Number(getComputedStyle(document.documentElement).getPropertyValue('--fs')) * 100")
    assert round(actual) == percent


VERTICAL_OVERFLOW = """root => [root, ...root.querySelectorAll('*')].flatMap(el => {
  if (!el.checkVisibility({opacityProperty:true,visibilityProperty:true}) || el.closest('.srOnly')) return [];
  const {width,height}=el.getBoundingClientRect(), overflow=getComputedStyle(el).overflowY;
  if (!width || !height || !['auto','scroll','hidden','clip'].includes(overflow)) return [];
  const px=el.scrollHeight-el.clientHeight;
  const where=el.id ? '#'+el.id : el.hasAttribute('data-a') ? `[data-a="${el.dataset.a}"]` :
    el.classList.length ? [...el.classList].map(name=>'.'+name).join('') : el.localName;
  return px>0 ? [{where, px}] : [];
})"""


def overflow_limit(width, percent, overflow, tide_height):
    limits = {}
    regressions = []
    for i, (card, found) in enumerate(overflow.items()):
        limit = {'.cardBody': BODY_OVERFLOW[width, percent][i]}
        if i == 0:
            # 물높이는 기본 표시로 옮겼으므로 추가된 행의 높이만 계산한다.
            limit['.cardBody'] += tide_height
        if i >= 2:
            limit.update(PIN_INNER_OVERFLOW[percent])
        limits[card] = limit
        for item in found:
            maximum = limit.get(item['where'], 0)
            if item['px'] > maximum:
                regressions.append(dict(item, card=card, maximum=maximum))
    return limits, regressions


MEASURE = """root => {
  const grid=root.querySelector('.fc-a'), card=root.getBoundingClientRect(), base=grid.getBoundingClientRect();
  const actions=[...grid.children].map(button=>{
    const r=button.getBoundingClientRect();
    const label=button.cloneNode(true);
    label.querySelectorAll('[aria-hidden],.be').forEach(e=>e.remove());
    return {label:label.textContent.trim(), x:(r.left-base.left)/base.width,
            y:r.top-base.top, w:r.width/base.width, h:r.height};
  });
  const clipped=[];
  const nodes=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  const range=document.createRange();
  while(nodes.nextNode()){
    const node=nodes.currentNode, el=node.parentElement, text=node.textContent.trim();
    // `.srOnly`는 화면 읽어 주는 기게만 보는 글자다 — 1×1px로 **일부러 가리는 것**이니
    //   잔린 것으로 셀지 않는다(그걸 세면 `수온` 같은 읽기용 글자가 자끄마다 잔힄다고 나온다).
    if(!text||!el.checkVisibility()||el.closest('.srOnly')||(el.closest('.nm')&&!el.closest('.co')))continue;
    range.selectNodeContents(node);
    for(const r of range.getClientRects()){
      if(!r.width)continue;
      let left=card.left, right=card.right, top=-Infinity, bottom=Infinity;
      for(let parent=el;parent!==root;parent=parent.parentElement){
        const s=getComputedStyle(parent), p=parent.getBoundingClientRect();
        if((s.overflowX!=='visible'&&s.display!=='inline')||parent.matches('button,.pointMetric')){
          left=Math.max(left,p.left+parent.clientLeft); right=Math.min(right,p.left+parent.clientLeft+parent.clientWidth);
        }
        if(s.overflowY==='hidden'||s.overflowY==='clip'||parent.matches('button')){
          top=Math.max(top,p.top); bottom=Math.min(bottom,p.bottom);
        }
      }
      if(r.left<left-1||r.right>right+1||r.top<top-1||r.bottom>bottom+1){clipped.push(text);break;}
    }
  }
  const warning=root.querySelector('#iBan,.pp-ban');
  const safety=warning?.checkVisibility()?warning.getBoundingClientRect():null;
  const heading=root.querySelector('.fc-h')?.getBoundingClientRect();
  const tools=['.legend','#biteFab','#zoomInBtn','#zoomOutBtn'].map(q=>{
    const r=document.querySelector(q).getBoundingClientRect();
    const w=Math.max(0,Math.min(r.right,card.right)-Math.max(r.left,card.left));
    const h=Math.max(0,Math.min(r.bottom,card.bottom)-Math.max(r.top,card.top));
    return {q,gap:+(r.top-card.bottom).toFixed(1),area:+(w*h).toFixed(1)};
  });
  const scroller=root.querySelector('.cardBody')||root;
  const map=document.querySelector('.mapbox').getBoundingClientRect();
  return {actions,clipped,safety:safety&&heading?safety.top-heading.bottom:null,width:card.width,height:card.height,
          content:scroller.scrollHeight,scroll:scroller.scrollHeight-scroller.clientHeight,tools,
          fitsMap:card.top>=map.top-1&&card.bottom<=map.bottom+1};
}"""


def settle(page):
    page.evaluate("""async () => {
      const cards=['#fCard','#pinPop'].map(q=>document.querySelector(q));
      await Promise.allSettled(cards.flatMap(card=>card.getAnimations().map(animation=>animation.finished)));
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
    }""")


def verify_flows(page):
    page.evaluate(OPEN_PIN)
    popup = page.locator('#pinPop')
    popup.locator('[data-a="fav"]').wait_for()
    page.wait_for_function("getComputedStyle(document.querySelector('#pinPop')).opacity === '1'")
    page.screenshot(path=shot('favorite-before.png'))
    page.evaluate("""() => {
      const sheet=document.querySelector('#info'), popup=document.querySelector('#pinPop');
      window.cardFrames=[];
      const observer=new MutationObserver(records=>{
        for(const r of records)window.cardFrames.push({surface:r.target.id,old:r.oldValue,now:r.target.className});
      });
      for(const el of [sheet,popup])observer.observe(el,{attributes:true,attributeFilter:['class'],attributeOldValue:true});
    }""")
    popup.locator('[data-a="fav"]').click()
    page.screenshot(path=shot('favorite-after.png'))
    frames = page.evaluate('cardFrames')
    saved = page.evaluate("__QA.loadFavs().length===1 && document.querySelector('#pinPop [data-a=fav]')?.textContent==='★'")
    direct = saved and popup.is_visible() and not page.locator('#info').is_visible() and not frames
    print('☆ 첫 클릭:', json.dumps({'saved': saved, 'direct': direct, 'surfaceChanges': frames}, ensure_ascii=False))
    if direct:
        page.locator('#toast').wait_for(state='hidden')
        page.screenshot(path=shot('favorite-settled.png'))
        popup.locator('[data-a="fav"]').click()
        removed = page.evaluate('__QA.loadFavs().length===0')
        page.locator('#toast .undo').click()
        undone = page.evaluate("__QA.loadFavs().length===1 && document.querySelector('#pinPop [data-a=fav]').getAttribute('aria-pressed')==='true'")
        print(f'☆ 삭제 {removed}, 되돌리기 {undone}')
        direct = removed and undone
    page.evaluate("document.querySelector('#toast').style.display='none'; __QA.pointView('none')")
    page.evaluate(OPEN_PIN)
    page.locator('#pinPop [data-a="sel"]').click()
    page.evaluate('__QA.infoFold(true)')
    page.wait_for_function("__QA.PV.mode!=='sheet'")
    from_pin = popup.is_visible()
    page.evaluate('__QA.pinPopClose()')
    page.evaluate(OPEN_PLACE)
    page.locator('#fcGrip').click()
    page.locator('#fcGraph').click()
    page.evaluate('__QA.infoFold(true)')
    page.wait_for_function("__QA.PV.mode!=='sheet'")
    from_place = page.locator('#fCard').is_visible()
    print(f'상세 내리기: 추천 팝업 {from_pin}, 자리 카드 {from_place}')
    return direct and from_pin and from_place


def main():
    results = []
    stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
    with sync_playwright() as playwright:
        browser = launch_chromium(playwright)
        print('Chromium', browser.version)
        for width in (360, 390, 411):
            page = browser.new_page(viewport={'width': width, 'height': 780},
                                    device_scale_factor=1, is_mobile=True, has_touch=True,
                                    reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.add_init_script(BRIDGE)

            def route(request):
                url = request.request.url
                if url.endswith('/leaflet.min.js'):
                    return request.fulfill(body=stub, content_type='text/javascript')
                if url.endswith('/leaflet.min.css'):
                    return request.fulfill(body='', content_type='text/css')
                if url.startswith(APP_URL.rsplit('/',1)[0]+'/'):
                    return request.continue_()
                return request.abort()

            page.route('**/*', route)
            page.goto(APP_URL)
            page.locator('[data-main-tab=map]').click()
            page.wait_for_function('window.__QA')
            page.evaluate("__QA.map.setView([34.92,128.07],15); document.fonts.ready")
            page.evaluate(OPEN_PLACE)
            page.wait_for_function('__QA.BAN.data')
            for setting, percent in SCALES.items():
                set_font(page, setting, percent)
                page.evaluate(OPEN_PLACE)
                place = page.locator('#fCard')
                place.locator('#fcGrip').click()
                settle(page)
                collapsed = place.evaluate(MEASURE)
                overflow = {'자리 카드': place.evaluate(VERTICAL_OVERFLOW)}
                if percent in (100,130):
                    page.screenshot(path=shot(f'place-{width}-{percent}.png'))
                assert place.locator('#fcTide').is_visible()
                tide_height = place.locator('#fcTide').evaluate("""e => {
                  const s=getComputedStyle(e);
                  return Math.ceil(e.getBoundingClientRect().height + parseFloat(s.marginTop));
                }""")
                assert place.evaluate("""e => Math.abs(e.querySelector('#iSlack').getBoundingClientRect().right
                  - e.querySelector('#iSpeed').getBoundingClientRect().right) <= 1""")
                place.locator('#fcNav').evaluate('(b)=>b.click()')
                assert place.locator('#fcNavs').is_visible()
                settle(page)
                expanded = place.evaluate(MEASURE)
                overflow['펼친 자리 카드'] = place.evaluate(VERTICAL_OVERFLOW)
                place_value = place.locator('#iSpeed').text_content()
                if percent in (100,130):
                    place.locator('#iSpeed').evaluate("(e)=>e.scrollIntoView({block:'nearest'})")
                    page.screenshot(path=shot(f'place-nav-{width}-{percent}.png'))
                page.evaluate(OPEN_PIN)
                popup = page.locator('#pinPop')
                page.wait_for_function("document.querySelector('#pinPop')._c?.addr")
                settle(page)
                overflow['추천 핀 팝업'] = popup.evaluate(VERTICAL_OVERFLOW)
                if percent in (100,130):
                    page.screenshot(path=shot(f'pin-{width}-{percent}.png'))
                popup.locator('[data-a="navs"]').evaluate('(b)=>b.click()')
                assert popup.locator('.navs').is_visible()
                settle(page)
                pin = popup.evaluate(MEASURE)
                overflow['길 안내를 펼친 추천 핀 팝업'] = popup.evaluate(VERTICAL_OVERFLOW)
                score = popup.locator('.pp-score').evaluate("e=>{const r=e.getBoundingClientRect(), t=document.createRange(); t.selectNodeContents(e); const x=t.getBoundingClientRect(); return {text:e.textContent.trim(), width:r.width, textWidth:x.width, font:getComputedStyle(e).fontSize, clipped:x.right>r.right+1}}")
                print('score', width, percent, json.dumps(score, ensure_ascii=False))
                pin_value = popup.locator('.pointMetric:last-child .pointValue').text_content()
                assert popup.locator('.pointMetric:first-child .pointValue').evaluate("""e => {
                  const range=document.createRange(); range.selectNodeContents(e);
                  return range.getClientRects().length===1 && e.textContent.includes('–');
                }""")
                if percent in (100,130):
                    popup.locator('.pointMetric:last-child .pointValue').evaluate("(e)=>e.scrollIntoView({block:'nearest'})")
                    page.screenshot(path=shot(f'pin-nav-{width}-{percent}.png'))
                page.evaluate('__QA.pinPopClose()')
                place_actions = collapsed['actions']
                # '오늘 포인트로 정하기'는 이름 위 알약(#fcSetToday)으로 옮겨져 아래 단추 줄에는 셋만 남는다
                pill = page.locator('#fCard #fcSetToday').bounding_box() or dict(height=44, y=-44)
                head_box = page.locator('#fCard .fc-h').bounding_box()
                heading_top = head_box['y'] if head_box else 1
                slots_ok = ([b['label'] for b in place_actions] == ACTIONS
                            and [b['label'] for b in pin['actions']] == ACTIONS
                            and page.locator('#fCard #fcSetToday').inner_text().strip() == '오늘 포인트로 정하기'
                            and pill is not None and pill['height'] >= 44 and pill['y'] + pill['height'] <= heading_top + 1
                            and all(all(abs(b['y'])<1 and b['h']>=44 for b in card['actions'][:3])
                                for card in (collapsed,pin))
                            and all(abs(a['x']-b['x'])<.01 and abs(a['w']-b['w'])<.01
                                    for a,b in zip(collapsed['actions'],pin['actions'])))
                safety_gap = (round(abs(collapsed['safety']-pin['safety']),1)
                              if collapsed['safety'] is not None and pin['safety'] is not None else None)
                clipped = sorted(set(collapsed['clipped']+expanded['clipped']+pin['clipped']))
                clear = all(tool['area']==0 for card in (collapsed,expanded) for tool in card['tools'])
                limits, regressions = overflow_limit(width, percent, overflow, tide_height)
                status = '❌ 악화' if regressions else '⚠️ 알려진 결함' if any(overflow.values()) else '✅ 목표 충족'
                print(status, f'V{width}-{percent} 세로 넘침(px), 목표 0',
                      json.dumps(dict(actual=overflow, limits=limits, regressions=regressions), ensure_ascii=False))
                print(json.dumps(dict(width=width,font=percent,clipping=len(clipped),texts=clipped,slots=slots_ok,
                                      safety_gap=safety_gap,place=collapsed,expanded=expanded,pin=pin), ensure_ascii=False))
                values_shown = place_value==pin_value=='0.42 m/s'
                results.append(slots_ok and (safety_gap is None or safety_gap<=1) and not clipped and not score['clipped'] and bool(score['text']) and clear and values_shown
                               and all(card['fitsMap'] for card in (collapsed,expanded,pin)))
                results.append(not regressions)
            if width==411:
                page.locator('#fontSeg [data-fs="m"]').evaluate('(b)=>b.click()')
                page.emulate_media(reduced_motion='no-preference')
                results.append(verify_flows(page))
            print(f'{width}px 페이지 오류: {errors}')
            results.append(not errors)
            page.close()
        browser.close()
    print(f'결과: {sum(results)}/{len(results)}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
