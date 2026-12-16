"""T-R09 실제 터치 제스처, 화면 경계 픽셀, 장소 창의 지도 왕복을 확인한다."""
from base64 import b64encode

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import shot as shot_path
from qa_today_point import open_page, ro, stored, tab


results = []


def check(name, ok, details=''):
    results.append(bool(ok))
    print('✅' if ok else '❌', name, details, flush=True)


def active(page):
    return page.locator('.mainNav [aria-current=page]').get_attribute('data-main-tab')


def touch(session, kind, point=None):
    points = [] if point is None else [{'x': point[0], 'y': point[1]}]
    session.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': points})


def drag(session, start, end, release=True):
    touch(session, 'touchStart', start)
    for step in range(1, 7):
        point = tuple(a + (b - a) * step / 6 for a, b in zip(start, end))
        touch(session, 'touchMove', point)
    if release:
        touch(session, 'touchEnd')


def sample_frame(page, label, name=None):
    rects = page.locator('[data-swipe-view]').evaluate_all(
        'views=>views.map(v=>[v.getBoundingClientRect().left,v.getBoundingClientRect().right]).sort((a,b)=>a[0]-b[0])')
    nav_top = page.locator('.mainNav').bounding_box()['y']
    shot = b64encode(page.screenshot(scale='css', path=shot_path(name) if name else None)).decode('ascii')
    misses = page.evaluate("""async ({shot,navTop,rects})=>{
      const img=new Image();
      img.src='data:image/png;base64,'+shot;
      await img.decode();
      const canvas=document.createElement('canvas');
      canvas.width=img.width; canvas.height=img.height;
      const ctx=canvas.getContext('2d',{willReadFrequently:true});
      ctx.drawImage(img,0,0);
      const points=[.05,.25,.5,.75,.95].flatMap(y=>[1,img.width-2].map(x=>[x,Math.floor(navTop*y)]));
      if(rects.length===2&&rects[0][1]>1&&rects[0][1]<img.width-1){
        const seam=Math.floor(rects[0][1]);
        for(const x of [seam-1,seam,seam+1])points.push([x,Math.floor(navTop/2)]);
      }
      return points.filter(([x,y])=>{
        const [r,g,b]=ctx.getImageData(x,y,1,1).data;
        return r===255&&g===0&&b===253;
      });
    }""", {'shot': shot, 'navTop': nav_top, 'rects': rects})
    joined = (len(rects) == 2 and abs(rects[0][1] - rects[1][0]) < .05
              and rects[0][0] <= 0 and rects[1][1] >= page.viewport_size['width'])
    check(label, joined and not misses, [rects, misses])


def settle_frame(page, label):
    page.locator('[data-swipe-view]').evaluate_all("""views=>{
      for(const view of views)for(const a of view.getAnimations()){a.pause();a.currentTime=93;}
    }""")
    sample_frame(page, label)
    page.locator('[data-swipe-view]').evaluate_all(
        'views=>views.forEach(v=>v.getAnimations().forEach(a=>a.play()))')
    page.wait_for_function("!document.querySelector('[data-swipe-view]')")


def swipe_areas(browser):
    page = open_page(browser, permission='no')
    page.set_viewport_size({'width': 390, 'height': 500})
    page.emulate_media(reduced_motion='no-preference')
    page.evaluate("""() => {
      for(const e of [document.documentElement,document.body])e.style.backgroundColor='#ff00fd';
      AndroidBridge.haptic=kind=>(window.buzz ||= []).push(kind);
      AndroidBridge.setPref('haptic','1');
    }""")
    session = page.context.new_cdp_session(page)
    nav = page.locator('.mainNav').bounding_box()
    y = nav['y'] + nav['height'] / 2
    drag(session, (275, y), (185, y), release=False)
    sample_frame(page, 'A1 오늘→지도 끄는 중 가장자리 10점과 경계 3점에 바탕 노출 0', 'T-R09_탭밀기.png')
    touch(session, 'touchEnd')
    settle_frame(page, 'A2 오늘→지도 놓은 뒤 가장자리 10점과 경계 3점에 바탕 노출 0')
    check('B1 넘겼을 때 진동 한 번', active(page) == 'map' and page.evaluate('window.buzz') == ['selection'])
    drag(session, (230, y), (180, y), release=False)
    page.wait_for_timeout(150)
    sample_frame(page, 'A3 지도→기록 끄는 중 가장자리 10점과 경계 3점에 바탕 노출 0')
    touch(session, 'touchEnd')
    settle_frame(page, 'A4 지도 제자리 복귀 중 가장자리 10점과 경계 3점에 바탕 노출 0')
    check('A5 제자리 복귀 후 지도 유지와 기록 화면 숨김',
          active(page) == 'map' and page.locator('#recordPage').is_hidden())
    drag(session, (165, y), (265, y), release=False)
    sample_frame(page, 'A6 지도→오늘 역방향 경계가 화면에 붙음')
    touch(session, 'touchEnd')
    page.wait_for_function("!document.querySelector('[data-swipe-view]')")

    page.emulate_media(reduced_motion='reduce')
    for dx, expected in [(77, 'today'), (78, 'map')]:
        drag(session, (280, y), (280 - dx, y), release=False)
        check(f'B2 {dx}px 끌기 중 동작 줄이기 적용',
              active(page) == 'today' and page.locator('[data-swipe-view]').count() == 0)
        page.wait_for_timeout(150)
        touch(session, 'touchEnd')
        check(f'B3 390px의 1/5 경계 · {dx}px', active(page) == expected)
    for dx, speed, pause, expected in [(29,.4,50,'today'),(30,.29,50,'today'),
                                      (30,.3,120,'map'),(30,.4,121,'today')]:
        tab(page, 'today')
        page.locator('.mainNav').evaluate("""(nav,[dx,speed,pause,y])=>{
          const send=(type,x,time)=>{
            const e=new PointerEvent(type,{bubbles:true,isPrimary:true,pointerId:42,clientX:x,clientY:y});
            Object.defineProperty(e,'timeStamp',{value:time});
            nav.dispatchEvent(e);
          };
          send('pointerdown',250,0);
          send('pointermove',250-dx,dx/speed);
          send('pointerup',250-dx,dx/speed+pause);
        }""", [dx,speed,pause,y])
        check(f'B4 튕김 {dx}px · {speed}px/ms · 놓기 전 {pause}ms', active(page) == expected)

    tab(page, 'today')
    drag(session, (270, 340), (180, 370))
    check('C1 오늘 아래 1/3에서 dx 90, dy 30 밀면 지도', active(page) == 'map')
    tab(page, 'today')
    page.evaluate("""() => {
      const p={t:Date.now(),lat:34.92,lng:128.07,name:'시험 기록',memo:'스크롤 시험'};
      __QA.saveLog(Array.from({length:12},(_,i)=>({...p,t:p.t-i*86400000})));
    }""")
    for name, dx in [('today', -115), ('record', 115)]:
        tab(page, name)
        view = page.locator(f'#{name}Page')
        view.evaluate('e=>e.scrollTop=0')
        drag(session, (195, 120), (195 + dx, 120))
        check(f'C2 {name} 위 2/3에서 밀어도 탭 유지', active(page) == name)
        drag(session, (195, 380), (193, 190))
        scroll = view.evaluate('e=>e.scrollTop')
        check(f'C3 {name} 아래 1/3의 세로 밀기는 스크롤', active(page) == name and scroll > 0, scroll)
        view.evaluate('e=>e.scrollTop=0')
        y4 = 360
        bb = page.evaluate("(()=>{const t=document.querySelector('#insTrack');if(!t||!t.offsetParent)return null;const r=t.getBoundingClientRect();return [r.top,r.bottom,innerHeight]})()")
        if name == 'record' and bb and bb[0] <= y4 <= bb[1]: y4 = min(int(bb[1]) + 20, int(bb[2]) - 30)  # r15: 패턴·통계 칸 위의 가로 밀기는 그 칸이 쓴다
        drag(session, (195, y4), (195 + dx, y4))
        check(f'C4 {name} 아래 1/3에서 가로 밀면 지도', active(page) == 'map')
    tab(page, 'record')
    page.locator('#recordPage').evaluate("""view=>{
      const fixture=document.createElement('div');
      fixture.id='gestureFixture';
      fixture.style='position:absolute;top:320px;left:20px;width:340px;height:100px;background:var(--panel)';
      fixture.innerHTML='<input type="range" style="width:320px;height:40px"><div style="height:44px;touch-action:none"><span>끌어 보는 그래프</span></div>';
      view.append(fixture);
    }""")
    for selector in ['#gestureFixture input', '#gestureFixture span']:
        box = page.locator(selector).bounding_box()
        y_control = box['y'] + box['height'] / 2
        drag(session, (box['x']+12, y_control), (box['x']+152, y_control))
        check(f'C5 {selector} 시작 가로 동작은 기록 유지', active(page) == 'record')
    tab(page, 'map')
    for selector in ['#slider', '#slDayA', '#map', '#fcGrip']:
        if selector == '#fcGrip':
            page.evaluate("__QA.select(34.92,128.07,'자리 시험')")
        box = page.locator(selector).bounding_box()
        x = max(25, box['x']+12)
        y_control = box['y'] + box['height'] / 2
        drag(session, (x,y_control),(x+110,y_control))
        card_stays_open = selector != '#fcGrip' or page.evaluate("__QA.PV.mode === 'card'")
        check(f'C6 지도 {selector} 시작 가로 동작은 지도·열린 카드 유지',
              active(page) == 'map' and card_stays_open)
    page.evaluate("__QA.pointView('none')")
    box = page.locator('.mapTimeHead').bounding_box()
    y_head = box['y'] + box['height'] / 2
    drag(session, (130,y_head),(250,y_head))
    check('C7 지도 시간 판의 머리 줄에서 밀면 오늘', active(page) == 'today')
    page.close()


def map_choices(browser):
    page = open_page(browser, permission='no')
    page.emulate_media(reduced_motion='no-preference')
    page.evaluate("""() => {
      window.entrances=[];
      const animate=Element.prototype.animate;
      Element.prototype.animate=function(frames,options){
        if(this.matches('#todayPage .mainPageInner'))window.entrances.push(options.duration);
        return animate.call(this,frames,options);
      };
    }""")
    tab(page, 'map')
    tab(page, 'today')

    def pick(lat, lng):
        page.evaluate('([lat,lng])=>__QA.map.fire("click",{latlng:{lat,lng}})', [lat,lng])

    def open_places(label):
        page.locator('#todayPlace').click()
        page.locator('#todayPlacePanel').get_by_role('button', name=label, exact=True).click()

    def returned(label, old):
        page.wait_for_function("document.querySelector('#toast').textContent.includes('바꿨어요')")
        new = stored(page)
        check(label, new != old and active(page) == 'today' and page.locator('body > #toast').is_visible()
              and page.locator('#toast').inner_text() == f"오늘 낚시 자리를 {new['name']}{ro(new['name'])} 바꿨어요", new)
        return new

    old = stored(page)
    open_places('지도에서 고르기')
    pick(37.55, 127.8)
    page.get_by_text('해안 근처에서 오늘 낚시 자리를 골라 주세요', exact=True).wait_for()
    check('D1 해안 밖 선택은 안내 후 지도에 남고 저장값 유지', active(page) == 'map' and stored(page) == old)
    pick(34.845, 128.425)
    old = returned('D2 지도에서 고르기 · 다시 해안을 찍으면 저장 후 오늘 복귀', old)
    check('D3 일반 탭 전환과 같은 오늘 진입 동작', page.evaluate('window.entrances') == [160,160])
    page.screenshot(path=shot_path('T-R09_오늘복귀.png'), animations='disabled')
    page.emulate_media(reduced_motion='reduce')
    open_places('내 위치로')
    old = returned('D4 내 위치로 · 저장 후 오늘 복귀', old)
    open_places('지역 이름으로 찾기')
    page.locator('#results').get_by_text('삼천포항', exact=True).click()
    old = returned('D5 지역 이름으로 찾기 · 저장 후 오늘 복귀', old)
    check('D6 동작 줄이기에서는 오늘 진입 효과 생략', page.evaluate('window.entrances') == [160,160])
    tab(page, 'map')
    page.evaluate("__QA.pointView('none')")
    pick(34.713, 128.047)
    check('D7 지도에서 직접 고른 자리는 지도에 남고 오늘 낚시 자리 유지', active(page) == 'map'
          and stored(page) == old and page.evaluate('__QA.sel().lat') == 34.713)
    page.close()


def geometry(browser):
    page = open_page(browser, permission='no')
    for width in (360,390,411):
        page.set_viewport_size({'width':width,'height':844})
        for scale in ('m','l'):
            page.locator(f'#fontSeg [data-fs={scale}]').evaluate('b=>b.click()')
            sizes = []
            for name, controls in [('today','#todayPlace,#todaySettings'),
                                   ('map','#dataModeBadge,#nowBtn,#play'),
                                   ('record','#logMng button')]:
                tab(page, name)
                sizes.append(page.evaluate("""([name,selector])=>{
                  const view=document.querySelector(name==='map'?'.app':'#'+name+'Page');
                  const controls=[...document.querySelectorAll('.mainNav button,'+selector)]
                    .filter(e=>e.checkVisibility({visibilityProperty:true}));
                  const rects=controls.map(e=>e.getBoundingClientRect());
                  return [Math.max(view.scrollWidth-view.clientWidth,...rects.map(r=>Math.max(0,-r.left,r.right-innerWidth))),
                    Math.min(...rects.map(r=>Math.min(r.width,r.height)))];
                }""", [name,controls]))
            check(f'E {width}px {scale} 세 화면 넘침 0px · 누름 44px',
                  all(overflow == 0 and touch_size >= 44 for overflow,touch_size in sizes), sizes)
    page.close()


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = launch_chromium(playwright)
        swipe_areas(browser)
        map_choices(browser)
        geometry(browser)
        browser.close()
    print(f'결과 {sum(results)}/{len(results)}')
    raise SystemExit(0 if all(results) else 1)
