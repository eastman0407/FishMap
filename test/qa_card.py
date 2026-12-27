"""C-02/C-08: 두 팝업의 단추·통제 줄, 큰 글자, 아래쪽 지도 도구."""
import json

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR, shot


SCALES = {"s": 90, "m": 100, "l": 130}
ACTIONS = ["상세 보기", "길 안내", "주변 추천"]
# 추천 핀 내부 요소의 기존 세로 넘침 상한(px).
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
    best:{sp:.42/.514444,f:1,w:{s:now,t:now+5400000,ms:now+2700000,hi:true}}},0,{n:'삼천포'});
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


def overflow_limit(percent, overflow):
    limits = {}
    regressions = []
    for card, found in overflow.items():
        limit = PIN_INNER_OVERFLOW[percent] if card == '추천 핀 팝업' else {}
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
    saved = page.evaluate("__QA.loadFavs().length===1 && document.querySelector('#pinPop [data-a=fav]')?.classList.contains('on')")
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
                settle(page)
                summary = place.evaluate(MEASURE)
                overflow = {'자리 카드': place.evaluate(VERTICAL_OVERFLOW)}
                if percent in (100,130):
                    page.screenshot(path=shot(f'place-{width}-{percent}.png'))
                assert not place.locator('#fcMore').is_visible()
                assert place.evaluate("""e => Math.abs(e.querySelector('#iSlack').getBoundingClientRect().right
                  - e.querySelector('#iSpeed').getBoundingClientRect().right) <= 1""")
                nav = page.locator('#navDlg:modal')
                place.locator('#fcNav').click()
                assert nav.locator('[data-nav]:visible').count() == 3
                assert place.evaluate(MEASURE)['height'] == summary['height']
                place_value = place.locator('#iSpeed').text_content()
                if percent in (100,130):
                    page.screenshot(path=shot(f'place-nav-{width}-{percent}.png'))
                nav.locator('#navCancel').click()
                page.evaluate(OPEN_PIN)
                popup = page.locator('#pinPop')
                page.wait_for_function("document.querySelector('#pinPop')._c?.addr")
                settle(page)
                pin = popup.evaluate(MEASURE)
                overflow['추천 핀 팝업'] = popup.evaluate(VERTICAL_OVERFLOW)
                if percent in (100,130):
                    page.screenshot(path=shot(f'pin-{width}-{percent}.png'))
                popup.locator('[data-a="navs"]').click()
                assert nav.locator('[data-nav]:visible').count() == 3
                assert popup.evaluate(MEASURE)['height'] == pin['height']
                if percent in (100,130):
                    page.screenshot(path=shot(f'pin-nav-{width}-{percent}.png'))
                nav.locator('#navCancel').click()
                score = popup.locator('.pp-score').evaluate("e=>{const r=e.getBoundingClientRect(), t=document.createRange(); t.selectNodeContents(e); const x=t.getBoundingClientRect(); return {text:e.textContent.trim(), width:r.width, textWidth:x.width, font:getComputedStyle(e).fontSize, clipped:x.right>r.right+1}}")
                print('score', width, percent, json.dumps(score, ensure_ascii=False))
                pin_value = popup.locator('.pointMetric:last-child .pointValue').text_content()
                assert popup.locator('.pointMetric:first-child .pointValue').evaluate("""e => {
                  const range=document.createRange(); range.selectNodeContents(e);
                  return range.getClientRects().length===1 && e.textContent.includes('–');
                }""")
                page.evaluate('__QA.pinPopClose()')
                place_actions = summary['actions']
                # '오늘 자리로 정하기'는 이름 위 알약(#fcSetToday)으로 옮겨져 아래 단추 줄에는 셋만 남는다
                pill = page.locator('#fCard #fcSetToday').bounding_box() or dict(height=44, y=-44)
                head_box = page.locator('#fCard .fc-h').bounding_box()
                heading_top = head_box['y'] if head_box else 1
                slots_ok = ([b['label'] for b in place_actions] == ACTIONS
                            and [b['label'] for b in pin['actions']] == ACTIONS
                            and page.locator('#fCard #fcSetToday').inner_text().strip() == '오늘 자리로 정하기'
                            and pill is not None and pill['height'] >= 44 and pill['y'] + pill['height'] <= heading_top + 1
                            and all(b['h']>=44 for card in (summary,pin) for b in card['actions'][:3])
                            and all(abs(b['y'])<1 for b in pin['actions'][:3])
                            # 좁은 폰 + 큰 글씨의 자리 카드만 두 줄: 위에 상세 보기, 아래에 나머지 둘 (2026-12-28)
                            and ((abs(summary['actions'][0]['w']-1)<.01 and abs(summary['actions'][1]['y']-summary['actions'][2]['y'])<1)
                                 if width<=380 and percent==130 else
                                 (all(abs(b['y'])<1 for b in summary['actions'][:3])
                                  and all(abs(a['x']-b['x'])<.01 and abs(a['w']-b['w'])<.01
                                          for a,b in zip(summary['actions'],pin['actions'])))))
                safety_gap = (round(abs(summary['safety']-pin['safety']),1)
                              if summary['safety'] is not None and pin['safety'] is not None else None)
                clipped = sorted(set(summary['clipped']+pin['clipped']))
                clear = all(tool['area']==0 for tool in summary['tools'])
                limits, regressions = overflow_limit(percent, overflow)
                status = '❌ 악화' if regressions else '⚠️ 알려진 결함' if any(overflow.values()) else '✅ 목표 충족'
                print(status, f'V{width}-{percent} 세로 넘침(px), 목표 0',
                      json.dumps(dict(actual=overflow, limits=limits, regressions=regressions), ensure_ascii=False))
                print(json.dumps(dict(width=width,font=percent,clipping=len(clipped),texts=clipped,slots=slots_ok,
                                      safety_gap=safety_gap,place=summary,pin=pin), ensure_ascii=False))
                values_shown = place_value==pin_value=='0.42 m/s'
                results.append(slots_ok and (safety_gap is None or safety_gap<=1) and not clipped and not score['clipped'] and bool(score['text']) and clear and values_shown
                               and all(card['fitsMap'] for card in (summary,pin)))
                results.append(not regressions)
            if width==411:
                page.locator('#fontSeg [data-fs="m"]').evaluate('(b)=>b.click()')
                page.emulate_media(reduced_motion='no-preference')
                results.append(verify_flows(page))
            print(f'{width}px 페이지 오류: {errors}')
            results.append(not errors)
            page.close()
        browser.close()
    print(f'\n결과 {sum(results)}/{len(results)}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
