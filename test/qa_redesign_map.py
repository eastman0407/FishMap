"""지도 도구, 예보를 옮긴 곳, 다른 날 지도 및 확대 설정을 실제 Leaflet으로 확인한다."""
import os
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_card import BRIDGE, set_font
from qa_paths import APP_URL
from qa_place import VIEWPORTS


LEAFLET = Path(os.environ.get('NAMETAG_LEAFLET_DIR', '.qa/t-w10-lib'))
SHOTS = os.environ.get('R03_SHOTS')
TILES = Path(os.environ.get('R03_TILES', '.qa/r03-tiles'))
FIXED_TIME = datetime.fromisoformat('2026-12-08T10:00:00+09:00')
results = []


def check(name, ok, details=''):
    results.append(bool(ok))
    print('✅' if ok else '❌', name, details, flush=True)


def open_page(page, today_point=False):
    page.set_default_timeout(6000)
    page.clock.set_fixed_time(FIXED_TIME)
    if today_point:
        page.add_init_script(BRIDGE + """
          AndroidBridge._p.todayPlaceV1=JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'});""")
    else:
        page.add_init_script(BRIDGE)

    def route(request):
        url = request.request.url
        name = url.rsplit('/', 1)[-1]
        if name in ('leaflet.min.js', 'leaflet.min.css'):
            return request.fulfill(path=LEAFLET / name)
        if url.startswith(APP_URL.rsplit('/', 1)[0] + '/'):
            return request.continue_()
        if SHOTS and '/World_Imagery/MapServer/tile/' in url:
            tile = TILES / ('_'.join(url.rsplit('/', 3)[-3:]) + '.jpg')
            if tile.is_file():
                return request.fulfill(path=tile)
        if SHOTS and url.startswith('https://tile.openstreetmap.org/'):
            z, x, y = url.rsplit('/', 3)[-3:]
            tile = TILES / f'{z}_{y.removesuffix(".png")}_{x}.png'
            if tile.is_file():
                return request.fulfill(path=tile, headers={'Access-Control-Allow-Origin':'*'})
        return request.abort()

    page.route('**/*', route)
    page.goto(APP_URL)
    page.wait_for_function('window.__QA')
    page.locator('[data-main-tab=map]').click()
    page.evaluate('__QA.map.setView([34.92,128.07],13,{animate:false})')


def map_geometry(page):
    return page.evaluate(r"""() => {
      const box=document.querySelector('.mapbox').getBoundingClientRect();
      const controls=[...document.querySelectorAll('.side button,#biteFab,#legendToggle')];
      const rects=controls.map(b=>b.getBoundingClientRect());
      const overlap=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))
                          *Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
      const boxes=[...document.querySelectorAll('.side,.legend,#biteFab')].map(e=>e.getBoundingClientRect());
      const area=boxes.reduce((sum,a,i)=>sum+boxes.slice(i+1).reduce((s,b)=>s+overlap(a,b),0),0);
      const inside=boxes.every(r=>r.width>0&&r.height>0&&r.left>=box.left&&r.right<=box.right&&r.top>=box.top&&r.bottom<=box.bottom);
      const blocked=rects.flatMap((r,i)=>{
        const target=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
        return controls[i].contains(target)?[]:[[controls[i].id,target?.id||target?.className]];
      });
      const badge=document.querySelector('#dataModeBadge'), badgeRect=badge.getBoundingClientRect();
      const colors=s=>s.match(/[\d.]+/g).map(Number);
      const lum=rgb=>rgb.slice(0,3).map(c=>c/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4)
          .reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
      const contrast=(fg,bg)=>{
        const a=lum(fg), b=lum(bg);
        return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
      };
      const text=[...document.querySelectorAll('.side button,#biteFab,#legendTitle,#legendTicks span,#legendHint,'
          +'#mapCredits .leaflet-control-attribution,#mapCredits a,#dataModeBadge .samplebadge,.slLabel')];
      const ratios=text.filter(e=>e.checkVisibility({visibilityProperty:true})).map(e=>{
        let layers=[];
        for(let p=e;p;p=p.parentElement){
          const bg=colors(getComputedStyle(p).backgroundColor), alpha=bg[3]??1;
          if(alpha)layers.unshift([bg,alpha]);
          if(alpha===1||p.matches('#mapCredits .leaflet-control-attribution,#biteFab'))break;
        }
        const fg=colors(getComputedStyle(e).color);
        return [e.id||e.textContent||e.className,Math.min(...[0,255].map(base=>contrast(fg,
          layers.reduce((rgb,[bg,a])=>rgb.map((c,i)=>a*bg[i]+(1-a)*c),[base,base,base]))))];
      });
      return {area,inside,blocked,min:Math.min(badgeRect.width,badgeRect.height,...rects.flatMap(r=>[r.width,r.height])),
        contrast:ratios.reduce((min,row)=>row[1]<min[1]?row:min,['',Infinity])};
    }""")


def click_tab(page, tab):
    page.locator(f'[data-main-tab={tab}]').click()


def touch_drag(session, start, end):
    x, y = start
    session.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
    for step in range(1, 7):
        point = {'x': x + (end[0] - x) * step / 6, 'y': y + (end[1] - y) * step / 6}
        session.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [point]})
    session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})


def forecast_labels(page):
    page.evaluate("""() => {
      const {map,CF,CONF,TIDE,cfDraw,drawTideStation}=__QA;
      const size=map.getSize();
      const point=(c,n,x,y)=>{
        const p=map.containerPointToLatLng([x,y]);
        return {c,n,la:p.lat,lo:p.lng};
      };
      const center=point('center','삼천포',size.x/2,size.y/2);
      CF.st=[center,point('edge','오른쪽',size.x-3,size.y/2)];
      for(const [i,station] of CF.st.entries()){
        const t=Array.from({length:49},(_,k)=>Date.now()+(k-24)*36e5);   // 실제 자료처럼 1시간 간격
        CF.ser.set(station.c,{t,vE:t.map(()=>0),vN:t.map(()=>3-i)});
      }
      CONF.realData=true;
      TIDE.cur={st:center};
      cfDraw();
      drawTideStation();
    }""")
    page.evaluate('() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    return page.evaluate("""() => {
      const box=document.querySelector('#map').getBoundingClientRect();
      const cf=[...document.querySelectorAll('.cfst')];
      const tide=document.querySelector('.tidest'), rect=tide.getBoundingClientRect();
      const currents=cf.map(e=>e.getBoundingClientRect()).sort((a,b)=>a.x-b.x);
      const overlap=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))
                          *Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
      return {count:currents.length,bothValues:cf.every(e=>e.textContent.includes('m/s')),
        area:currents.reduce((sum,r)=>sum+overlap(r,rect),0),
        below:rect.top>=currents[0].bottom,
        inside:[rect,...currents].every(r=>r.left>=box.left&&r.right<=box.right&&r.top>=box.top&&r.bottom<=box.bottom),
        edgeOverflow:Math.max(0,currents.at(-1).right-box.right)};
    }""")


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    for width, height in VIEWPORTS:
        page = browser.new_page(viewport={'width':width,'height':height}, timezone_id='Asia/Seoul',
                                is_mobile=True, has_touch=True, device_scale_factor=1)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        open_page(page, today_point=True)
        for theme in ('dark', 'light', 'night'):
            page.evaluate('theme => __QA.setTheme(theme)', theme)
            for mode, percent in (('m',100),('l',130)):
                set_font(page, mode, percent)
                geometry = map_geometry(page)
                toggle = page.locator('#legendToggle')
                toggle.evaluate('(button)=>button.click()')
                expanded = map_geometry(page)
                toggle.evaluate('(button)=>button.click()')
                check(f'B1 {width}px · {percent}% · {theme} 접힘/펼침',
                      all(g['inside'] and not g['blocked'] and g['area']==0 and g['min']>=44 and g['contrast'][1]>=4.5
                          for g in (geometry,expanded)), [geometry,expanded])
                current_line = page.evaluate("""() => {
                  const speed=document.querySelector('#mnSpd'), state=document.querySelector('#mnState');
                  __QA.mapNowLineWithFlow({pend:true});
                  const waiting=[speed.textContent,state.hidden,getComputedStyle(state).display,
                    parseFloat(getComputedStyle(speed).fontSize),getComputedStyle(speed).color,
                    speed.scrollWidth<=speed.clientWidth,speed.getBoundingClientRect().right<=innerWidth];
                  // 예보 값이 있으면 계산 중에도 그 값을 '예보 값 · 계산 중'으로 밝혀 보인다(2026-12-26)
                  __QA.mapNowLineWithFlow({pend:true},{vE:0.6,vN:0});
                  window.__waitLine=[speed.textContent,state.hidden,state.textContent,state.getBoundingClientRect().right<=innerWidth];
                  __QA.mapNowLineWithFlow({vE:0.6,vN:0});
                  return [waiting,speed.textContent,!state.hidden&&!!state.textContent,
                    parseFloat(getComputedStyle(speed).fontSize),getComputedStyle(speed).color];
                }""")
                waiting, speed, judged, size, color = current_line
                wl = page.evaluate('window.__waitLine')
                check(f'B1b {width}px · {percent}% · {theme} 계산 중에는 예보 값이라고 밝힌 숫자',
                      wl[0]=='0.31 m/s' and not wl[1] and '예보 값' in wl[2] and '계산 중' in wl[2] and '추정' not in wl[2] and wl[3], wl)
                check(f'B1a {width}px · {percent}% · {theme} 유속 계산 대기와 완료',
                      waiting[:3]==['유속 계산 중…',True,'none'] and waiting[3]<size
                      and waiting[4]!=color and all(waiting[5:])
                      and speed=='0.31 m/s' and judged, current_line)
                if SHOTS and width==390 and theme=='light':
                    page.locator('#toast').wait_for(state='hidden')
                    # Leaflet calculates the tile fade from the wall clock.
                    page.clock.set_fixed_time(FIXED_TIME+timedelta(seconds=1))
                    page.wait_for_function("""() => [...document.querySelectorAll('#map .leaflet-tile-loaded')]
                        .filter(tile=>tile.src.includes('/World_Imagery/')&&tile.naturalWidth>0
                            &&getComputedStyle(tile).opacity==='1'
                            &&getComputedStyle(tile.parentElement).opacity==='1').length>=4""")
                    path = Path(SHOTS) / f"실제_지도_{'390' if mode=='m' else '130'}.png"
                    page.screenshot(path=path, animations='disabled')
        if width!=390:
            page.close()
            continue

        check('B2 지도 도구 순서 및 지금 카드 이동', page.locator('.side button').evaluate_all(
              '(buttons)=>buttons.map(button=>button.id)')==['locBtn','layersBtn','mapFavBtn','planBtn']
              and not page.locator('.mapbox #nowCard').count()
              and page.locator('#mapNow,#mapTime #slider,.leaflet-control-attribution,.legend').count()==4)
        page.locator('#mapFavBtn').click()
        check('B3 내 자리 단추로 저장한 자리 열기', page.locator('#favPanel').is_visible())
        page.locator('#favClose').click()
        page.locator('#planBtn').click()
        check('B4 자리 추천 단추로 추천 탭 열기', page.locator('#planPanel').is_visible()
              and page.locator('.ptabs [data-tab=rec]').get_attribute('aria-selected')=='true')
        page.locator('#planClose').click()
        check('B5 지도 확대·축소 기본 숨김', not page.locator('.zoomb').is_visible())
        page.locator('#layersBtn').click()
        page.locator('#setBtn').click()
        page.get_by_text('지도에 확대·축소 단추 표시', exact=True).click()
        page.locator('#setClose').click()
        zoom = page.evaluate('__QA.map.getZoom()')
        page.locator('#zoomInBtn').click()
        page.wait_for_function('z=>__QA.map.getZoom()===z+1&&!__QA.map._animatingZoom', arg=zoom)
        page.locator('#zoomOutBtn').click()
        page.wait_for_function('z=>__QA.map.getZoom()===z&&!__QA.map._animatingZoom', arg=zoom)
        check('B6 설정을 켜면 확대·축소 동작 및 저장', page.evaluate("__QA.pref('zoomButtons','')==='1'"))
        page.evaluate('__QA.vdaySet(3)')
        check('B7a 칸에 있는 날은 칸만 표시', not page.locator('#vdayTag').is_visible() and page.locator('.wday[aria-pressed=true]').count()==1)
        page.evaluate('__QA.vdaySet(10)')
        check('B7 날짜를 옮기면 그날 표시와 복귀 단추', page.locator('#vdayTag').is_visible()
              and page.locator('#nowBtn').inner_text().strip()=='오늘로')
        page.locator('#nowBtn').click()
        check('B8 오늘로 복귀', not page.locator('#vdayTag').is_visible()
              and page.evaluate('__QA.VDAY.k===0&&__QA.NOWF.on&&__QA.tMin()===__QA.nowMin()'))
        page.evaluate("""() => {
          const grid=__QA.kmaGrid(34.92,128.07);
          __QA.WX.data={grid,times:[Date.now()],wav:[2.8],sky:[4],pty:[1],pcp:[70]};
          __QA.updateWxChip();
        }""")
        check('B9 지도에서 파도·비 경고 진입', page.locator('#mapWxWarning').is_visible())
        if page.locator('#mapWxWarning').is_visible():
            page.locator('#mapWxWarning').click()
        else:
            click_tab(page,'today')
        check('B10 경고 제목에는 위치·시각을 붙이지 않고 경고 원문을 표시', page.locator('#todayWxWarning').is_visible()
              and page.locator('#todayWxContext').inner_text()=='파도·비 경고'
              and '파도 2.8m' in page.locator('#warnChip').inner_text())
        check('B11 오늘 추천만 기본으로 펼침', page.locator('#todayRecTitle').is_visible()
              and page.locator('#nowSeg,#forecastContext').count()==0)
        check('B12 오늘 추천의 자료 없음 안내', page.locator('#nowRec').is_visible()
              and '공공데이터 키' in page.locator('#nowRec').inner_text())

        check('B13 브라우저 오류 없음', not errors, errors)
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 500}, timezone_id='Asia/Seoul',
                            is_mobile=True, has_touch=True, device_scale_factor=1)
    gesture_errors = []
    page.on('pageerror', lambda error: gesture_errors.append(str(error)))
    open_page(page)
    page.locator('[data-main-tab=today]').tap()
    page.locator('[data-main-tab=today][aria-current=page]').wait_for()
    touch = page.context.new_cdp_session(page)
    active = page.locator('.mainNav [aria-current=page]')
    touch_drag(touch, (105, 390), (101, 160))
    pan_y = page.locator('#todayPage').evaluate("el=>getComputedStyle(el).touchAction.includes('pan-y')")
    check('B14 오늘의 세로 끌기는 탭 유지, 세로 스크롤 허용', pan_y and active.get_attribute('data-main-tab')=='today')
    page.locator('#todayPage').evaluate('el=>el.scrollTop=0')
    touch_drag(touch, (310, 35), (90, 36))
    check('B15 오늘 위쪽 본문을 좌우로 밀어도 오늘 유지', active.get_attribute('data-main-tab')=='today')
    click_tab(page, 'map')
    touch_drag(touch, (275, 240), (95, 240))
    check('B16 지도 본문 좌우 끌기는 탭 유지, Leaflet 드래그 활성',
          active.get_attribute('data-main-tab')=='map' and page.evaluate('__QA.map.dragging.enabled()'))
    nav = page.locator('.mainNav').bounding_box()
    y = nav['y'] + nav['height'] / 2
    touch_drag(touch, (315, y), (105, y))
    check('B17 지도에서 탭 줄을 왼쪽으로 밀면 기록', active.get_attribute('data-main-tab')=='record'
          and page.locator('#recordPage #tabLog').is_visible())
    touch_drag(touch, (305, 30), (90, 30))
    check('B18 마지막 탭의 위쪽 본문을 왼쪽으로 밀면 기록 유지', active.get_attribute('data-main-tab')=='record')
    touch_drag(touch, (90, 30), (305, 30))
    check('B19 기록 위쪽 본문을 좌우로 밀어도 기록 유지', active.get_attribute('data-main-tab')=='record')
    touch_drag(touch, (106, y), (316, y))
    check('B19a 기록에서 탭 줄을 오른쪽으로 밀면 지도', active.get_attribute('data-main-tab')=='map')
    touch_drag(touch, (106, y), (316, y))
    check('B20 지도에서 탭 줄을 오른쪽으로 밀면 오늘', active.get_attribute('data-main-tab')=='today')
    page.mouse.move(200, y)
    page.mouse.down()
    page.mouse.move(50, y, steps=6)
    page.mouse.up()
    check('B21 같은 탭 단추 위를 마우스로 밀어도 클릭이 따라오지 않음',
          active.get_attribute('data-main-tab')=='map')
    click_tab(page, 'today')
    check('B22 드래그 직후에도 단추 클릭으로 탭 전환', active.get_attribute('data-main-tab')=='today')
    click_tab(page, 'map')
    edge_y = page.evaluate("""() => {
      for(let y=140;y<365;y+=10){
        const isMap=x=>{const el=document.elementFromPoint(x,y);
          return el?.closest('#map')&&!el.closest('.leaflet-control,.leaflet-interactive');};
        if(isMap(68)&&isMap(innerWidth-68))return y;
      }
      throw new Error('지도 양쪽 가장자리를 시험할 빈 곳이 없습니다');
    }""")
    touch_drag(touch, (36, edge_y), (40, edge_y + 100))
    check('B23 지도 가장자리에서 세로로 밀면 지도 유지', active.get_attribute('data-main-tab')=='map')
    touch_drag(touch, (322, edge_y), (80, edge_y))
    check('B24 지도 오른쪽 가장자리를 밀어도 지도 유지', active.get_attribute('data-main-tab')=='map')
    touch_drag(touch, (68, edge_y), (300, edge_y))
    check('B25 지도 왼쪽 가장자리를 밀어도 지도 유지', active.get_attribute('data-main-tab')=='map'
          and page.evaluate('__QA.map.dragging.enabled()'))
    page.emulate_media(reduced_motion='no-preference')
    def slow_drag(x0, x1, release=True):
        touch.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':x0,'y':y}]})
        for step in range(1, 5):
            touch.send('Input.dispatchTouchEvent', {'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*step/4,'y':y}]})
            page.wait_for_timeout(120)
        # T-R09에서는 지도 바닥과 시간 판을 포함한 전체 화면을 옮긴다.
        shift = page.evaluate("document.querySelector('.app').style.transform")
        touch.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
        page.wait_for_timeout(300)
        return shift
    shift = slow_drag(250, 190)
    check('B25a 임계점 전에는 화면이 따라오다가 놓으면 제자리', shift=='translateX(-60px)'
          and active.get_attribute('data-main-tab')=='map'
          and page.evaluate("document.querySelector('.app').style.transform")=='', shift)
    slow_drag(300, 150)
    check('B25b 천천히 밀어도 임계점을 넘기면 다음 탭', active.get_attribute('data-main-tab')=='record')
    page.emulate_media(reduced_motion='reduce')
    click_tab(page, 'map')
    check('B26 밀기 중 브라우저 오류 없음', not gesture_errors, gesture_errors)
    rank_layers = page.evaluate("""() => {
      const {map,REC,recRender,todayPins,drawTodayRanks}=__QA;
      const sg={n:'삼천포'}, make=(lat,lng,score)=>({la:lat,lo:lng,score,dong:'시험 자리'});
      const regular={sg,pick:[make(34.920,128.070,.6),make(34.921,128.071,.5)]};
      recRender(document.querySelector('#recList'),regular);
      drawTodayRanks([make(34.918,128.074,.7)],sg);
      const first=[map.hasLayer(todayPins),map.hasLayer(REC.layer),todayPins.getLayers()[0].options.title];
      document.querySelector('#recShow').click();
      return [first,[map.hasLayer(todayPins),map.hasLayer(REC.layer),REC.layer.getLayers()[0].options.title]];
    }""")
    check('B27 목록을 바꿔도 지도에는 해당 추천 번호만 표시', rank_layers==[
        [True,False,'오늘 추천 1위'],[False,True,'자리 추천 1위']], rank_layers)
    check('B27a 순위를 새로 표시할 때 열린 추천 팝업의 옛 번호 제거', page.evaluate("""() => {
      const {REC,recRender}=__QA, list=document.querySelector('#recList'), popup=document.querySelector('#pinPop');
      REC.layer.getLayers()[0].fire('click');
      const wasOpen=popup.classList.contains('show');
      recRender(list,list._R);
      return wasOpen&&!popup.classList.contains('show');
    }"""))
    picked = page.evaluate("""() => {
      const {REC}=__QA, popup=document.querySelector('#pinPop'), before=document.body.dataset.main;
      REC.layer.getLayers()[0].fire('click'); const c=popup._c;
      popup.querySelector('[data-a=today]').click();
      const at=__QA.todayLocation(), r=[popup.classList.contains('show'), document.body.dataset.main, Math.abs(at.lat-c.c.la)<1e-6&&Math.abs(at.lng-c.c.lo)<1e-6, at.name===c.nm];
      document.querySelector('[data-main-tab=map]').click(); return r;
    }""")
    check('B27b 추천 창의 오늘 자리로 정하기가 그 자리로 바꾸고 오늘 화면으로 간다', picked==[False,'today',True,True], picked)
    for width in (360,390):
        page.set_viewport_size({'width':width,'height':844})
        for mode,percent in (('m',100),('l',130)):
            set_font(page,mode,percent)
            measured = page.evaluate("""() => {
              const button=document.querySelector('#dataModeBadge'), badge=button.querySelector('.samplebadge');
              badge.textContent='항내 추정';
              document.querySelector('#mnSpd').textContent='약 0.06 m/s';
              document.querySelector('#mnState').textContent='거의 정조 · 추정';
              const range=document.createRange(); range.selectNodeContents(badge);
              const r=badge.getBoundingClientRect(), b=button.getBoundingClientRect();
              return [range.getClientRects().length,badge.scrollWidth<=badge.clientWidth,r.right<=innerWidth,
                parseFloat(getComputedStyle(badge).fontSize),r.height<b.height,Math.min(b.width,b.height)>=44];
            }""")
            check(f'B28 {width}px {percent}% 13px 항내 추정 한 줄, 44px 터치',
                  measured==[1,True,True,13,True,True], measured)
    check('B29 지도 아래 출처 칸은 숨김(r33: 출처는 시작 화면 한 줄로 이동)', page.evaluate("getComputedStyle(document.querySelector('#mapCredits')).display")=='none')
    page.emulate_media(reduced_motion='no-preference')
    feedback = page.evaluate("""() => {
      const b=tab=>document.querySelector(`[data-main-tab=${tab}]`);
      window.tapFeedback=[];
      AndroidBridge.haptic=kind=>window.tapFeedback.push(kind);
      AndroidBridge.setPref('haptic','1');
      b('record').click(); b('record').click();
      const animation=document.querySelector('#recordPage .mainPageInner').getAnimations()[0];
      return [window.tapFeedback.slice(), animation?.effect.getTiming().duration];
    }""")
    check('B30 탭 이동은 한 번만 진동하고 짧게 전환', feedback==[['selection'],160], feedback)
    page.emulate_media(reduced_motion='reduce')
    reduced = page.evaluate("""() => {
      AndroidBridge.setPref('haptic','0');
      document.querySelector('[data-main-tab=map]').click();
      return [window.tapFeedback.slice(), document.querySelector('.mapbox').getAnimations().length];
    }""")
    check('B31 진동 끄기와 시스템 동작 줄이기 적용', reduced==[['selection'],0], reduced)
    page.evaluate("AndroidBridge.setPref('haptic','1'); window.tapFeedback=[]")
    nav = page.locator('.mainNav').bounding_box()
    y = nav['y'] + nav['height'] / 2
    touch_drag(touch, (315, y), (105, y))
    check('B32 탭 줄 밀기로 탭이 바뀔 때도 한 번만 진동',
          active.get_attribute('data-main-tab')=='record' and page.evaluate('window.tapFeedback')==['selection'],
          [active.get_attribute('data-main-tab'), page.evaluate('window.tapFeedback'), y, page.evaluate("[innerWidth,document.querySelector('.mainNav').getBoundingClientRect().top]")])
    click_tab(page,'map')
    toggle=page.get_by_role('button',name='범례, 펼치기')
    check('B33 범례 첫 화면은 설명을 접음', toggle.get_attribute('aria-expanded')=='false'
          and not page.locator('#legendHint').is_visible() and page.locator('#legendTicks').is_visible())
    toggle.focus()
    page.keyboard.press('Enter')
    check('B34 범례 키보드 펼침과 다시 접기',
          page.get_by_role('button',name='범례, 접기').get_attribute('aria-expanded')=='true'
          and page.locator('#legendHint').is_visible())
    page.keyboard.press('Space')
    check('B35 범례 다시 접힘', toggle.get_attribute('aria-expanded')=='false'
          and not page.locator('#legendHint').is_visible())
    page.evaluate('__QA.vdaySet(0); __QA.slDeco()')
    days=page.evaluate("""() => {
      const q=id=>document.getElementById(id), r=id=>q(id).getBoundingClientRect();
      const visible=id=>q(id).checkVisibility({visibilityProperty:true});
      return [visible('slDayA'),visible('slDayB'),visible('slCurrent'),r('slCurrent').top>r('slNow').bottom,
              r('slDayB').left>document.querySelector('.slmid').getBoundingClientRect().right,
              getComputedStyle(q('slCurrent')).fontWeight];
    }""")
    check('B36 오늘·내일과 지금의 위치 및 강조', days==[True,True,True,True,True,'750'], days)
    page.clock.set_fixed_time(FIXED_TIME-timedelta(hours=10))
    page.evaluate('__QA.slDeco()')
    check('B37 겹친 오늘만 숨기고 지금과 내일을 표시',
          page.locator('#slCurrent').is_visible() and not page.locator('#slDayA').is_visible()
          and page.locator('#slDayB').is_visible())
    page.evaluate('__QA.vdaySet(3)')
    dates=[page.locator(f'#slDay{k}').text_content() for k in 'AB']
    check('B38 다른 날에는 해당 날짜와 다음 날짜를 표시하고 지금 숨김',
          dates==['12/11','12/12'] and all(page.locator(f'#slDay{k}').is_visible() for k in 'AB')
          and not page.locator('#slCurrent').is_visible(), dates)
    page.clock.set_fixed_time(FIXED_TIME)
    page.evaluate('__QA.vdaySet(0); __QA.map.setView([34.92,128.07],13,{animate:false})')
    labels=forecast_labels(page)
    check('B39 겹친 삼천포는 유속 아래, 오른쪽 유속은 지도 안',
          labels=={'count':2,'bothValues':True,'area':0,'below':True,'inside':True,'edgeOverflow':0}, labels)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
