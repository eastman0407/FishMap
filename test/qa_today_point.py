"""T-R08 오늘 포인트와 시작 시 근처 안내. 실제 Leaflet과 모의 위치를 사용한다."""
import json
import os
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, ROOT


LEAFLET = Path(os.environ.get('NAMETAG_LEAFLET_DIR', '.qa/t-w10-lib'))
SHOTS = ROOT / '.qa/shots/T-R08'
BASE = {'lat': 34.92, 'lng': 128.07, 'name': '삼천포항'}
FAV = {'lat': 34.925, 'lng': 128.047, 'name': '늑도항'}
FIXED_TIME = datetime.fromisoformat('2026-12-10T10:00:00+09:00')
RESULTS = []



def ro(word):
    # 받침 있으면 '으로', 없거나 ㄹ 받침이면 '로' (앱의 josaRo와 같은 규칙)
    c=ord(word.strip()[-1])-0xAC00
    return '로' if not 0<=c<11172 or c%28 in (0,8) else '으로'

def check(label, passed, detail=''):
    RESULTS.append(bool(passed))
    print('✅' if passed else '❌', label, detail, flush=True)


def open_page(browser, km=5.1, permission='yes', native=True, point=BASE):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul',
                            is_mobile=True, has_touch=True, reduced_motion='reduce')
    page.set_default_timeout(7000)
    page.clock.set_fixed_time(FIXED_TIME)
    page.add_init_script(f"""
      if(!localStorage.getItem('fixture')) {{
        localStorage.setItem('fixture','1');
        localStorage.setItem('onbSeen','1');
        const point={json.dumps(point)};
        if(point)localStorage.setItem('todayPlaceV1',JSON.stringify(point));
        localStorage.setItem('fishmap.favs.v1',JSON.stringify([{json.dumps(FAV)}]));
      }}
      const permission={json.dumps(permission)};
      if({json.dumps(native)})window.AndroidBridge={{
        getPref:k=>localStorage.getItem(k)||'',
        setPref:(k,v)=>localStorage.setItem(k,v),
        locationGranted:()=>permission,
        haptic(){{}}
      }};
      Object.defineProperty(navigator,'permissions',{{value:{{
        query:async ({{name}})=>{{
          if(name!=='geolocation')throw new Error(name);
          return {{state:permission}};
        }}
      }}}});
      window.geoCalls=0;
      Object.defineProperty(navigator,'geolocation',{{value:{{
        getCurrentPosition(ok) {{
          window.geoCalls++;
          ok({{coords:{{latitude:{BASE['lat'] + km * 1000 / 111320},
                     longitude:{BASE['lng']},accuracy:5}}}});
        }}
      }}}});
    """)

    def route(request):
        name = request.request.url.rsplit('/', 1)[-1]
        if name in ('leaflet.min.js', 'leaflet.min.css'):
            return request.fulfill(path=LEAFLET / name)
        if request.request.url.startswith(APP_URL.rsplit('/', 1)[0] + '/'):
            return request.continue_()
        return request.abort()

    page.route('**/*', route)
    page.goto(APP_URL)
    page.wait_for_function("__QA.sggOf(34.92,128.07)")
    return page


def stored(page, key='todayPlaceV1'):
    return page.evaluate("key=>JSON.parse(localStorage.getItem(key))", key)


def tab(page, name):
    page.locator(f'[data-main-tab={name}]').click()


def choose_port(page, name):
    page.locator('#todayPlace').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlaces details').get_by_role('button', name=name, exact=True).click()


MEASURE = """selectors => {
  const controls=[...document.querySelectorAll(selectors)].filter(e=>e.getClientRects().length);
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=1;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});
  const paint=color=>{ctx.fillStyle=color;ctx.fillRect(0,0,1,1);};
  const luminance=()=>[...ctx.getImageData(0,0,1,1).data].slice(0,3).map(v=>{
    const x=v/255;
    return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;
  }).reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
  const contrast=e=>{
    const fills=[];
    for(let node=e;node;node=node.parentElement)fills.unshift(getComputedStyle(node).backgroundColor);
    ['#fff',...fills].forEach(paint);
    const bg=luminance();
    paint(getComputedStyle(e).color);
    const fg=luminance();
    return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);
  };
  const text=controls.filter(e=>[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()));
  const hits=controls.filter(e=>e.matches('button,summary'));
  const overflow=controls.filter(e=>e.id!=='todayPlaceName').map(e=>{
    const r=e.getBoundingClientRect();
    return Math.max(0,Math.ceil(-r.left),Math.ceil(r.right-innerWidth),e.scrollWidth-e.clientWidth);
  });
  return {overflow:Math.max(...overflow),touch:Math.min(...hits.map(e=>{
    const r=e.getBoundingClientRect();return Math.min(r.height,r.width);
  })),contrast:+Math.min(...text.map(contrast)).toFixed(2)};
}"""


def accessibility(page):
    panel = page.locator('#todayPlacePanel')
    for width, height in ((360, 780), (390, 844), (411, 914)):
        page.set_viewport_size({'width': width, 'height': height})
        for scale in ('m', 'l'):
            page.locator(f'#fontSeg [data-fs={scale}]').evaluate('b=>b.click()')
            for theme in ('light', 'dark', 'night'):
                page.evaluate('theme=>__QA.setTheme(theme)', theme)
                header = page.evaluate(MEASURE, '.todayHead button, .todayPlaceLabel, .todayPlaceName, #todayNearby, #todayNearby span, #todayNearby button')
                page.locator('#todayPlace').click()
                picker = page.evaluate(MEASURE, '#todayPlacePanel .pbox, #todayPlacePanel .x, #todayPlaces *')
                page.get_by_text('주요 항구 20곳', exact=True).click()
                ports = page.evaluate(MEASURE, '#todayPlaces details button, #todayPlaces summary')
                page.keyboard.press('Escape')
                tab(page, 'map')
                page.evaluate("__QA.select(34.92,128.07,'삼천포항')")
                page.locator('#fcGrip').click()
                page.locator('#fcSetToday').evaluate("e=>e.scrollIntoView({block:'nearest'})")
                card = page.evaluate(MEASURE, '#fcSetToday')
                page.locator('#fcClose').evaluate('b=>b.click()')
                tab(page, 'today')
                sizes = [header, picker, ports, card]
                check(f'G{width}-{scale}-{theme} 가로 넘침 0px · 터치 44px · 글자 4.5:1',
                      all(g['overflow'] == 0 and g['touch'] >= 44 and g['contrast'] >= 4.5 for g in sizes), sizes)


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as driver:
        browser = launch_chromium(driver)
        for km, permission, native, count, visible in (
            (4.9, 'yes', True, 1, False), (5.1, 'yes', True, 1, True),
            (5.1, 'no', True, 0, False), (5.1, 'prompt', False, 0, False),
            (5.1, 'denied', False, 0, False), (5.1, 'granted', False, 1, True),
            (60, 'yes', True, 1, False),
        ):
            page = open_page(browser, km, permission, native)
            if visible:
                expect(page.locator('#todayNearby')).to_be_visible()
            page.evaluate('() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
            check(f'N{km}/{permission} 근처 안내와 위치 요청 횟수',
                  page.locator('#todayNearby').is_visible() == visible and page.evaluate('geoCalls') == count)
            page.close()

        long_name = '삼천포항 방파제에서 신수도 선착장까지 이어지는 아주 긴 이름의 오늘 포인트'
        page = open_page(browser, permission='no', point={**BASE, 'name': long_name})
        name = page.locator('#todayPlaceName')
        check('P0 긴 이름은 한 줄 말줄임, 접근성 이름은 전체 이름',
              name.evaluate("""e=>e.scrollWidth>e.clientWidth &&
                  getComputedStyle(e).textOverflow==='ellipsis' && getComputedStyle(e).whiteSpace==='nowrap'""")
              and long_name in page.locator('#todayPlace').aria_snapshot())
        page.close()

        page = open_page(browser)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        expect(page.locator('#todayNearby')).to_be_visible()
        check('N1 근처 장소 이름과 닫기 버튼을 읽을 수 있음',
              page.get_by_role('button', name='오늘은 근처 안내 닫기').is_visible()
              and page.locator('#todayNearbyText').inner_text() == page.evaluate("""() =>
                '지금 '+__QA.placeName(34.92+5100/111320,128.07)+' 근처예요'"""))
        startup_m = page.evaluate("Math.abs(__QA.map.getCenter().lat-34.92)*111320")
        check('P1 앱 시작 지도는 저장 포인트 가운데', startup_m < 20, startup_m)
        tab(page, 'map')
        center = page.evaluate('__QA.map.getCenter()')
        page.mouse.move(175, 380)
        page.mouse.down()
        page.mouse.move(50, 530, steps=12)
        page.mouse.up()
        page.wait_for_function('c=>Math.abs(__QA.map.getCenter().lat-c.lat)>.005', arg=center)
        page.mouse.click(210, 370)
        page.locator('#fcGrip').click()
        expect(page.locator('#fcSetToday')).to_be_visible()
        tab(page, 'today')
        check('P2 지도 끌기와 일반 자리 누르기 뒤에도 포인트·추천 기준 보존',
              stored(page) == BASE and page.locator('#todayPlaceName').inner_text() == BASE['name']
              and page.evaluate('__QA.nowRecQ().la') == BASE['lat'])
        tab(page, 'map')
        page.locator('#fcSetToday').click()
        point = stored(page)
        # r28: 자리 카드에서 정하면 저장 후 오늘 화면으로 넘어간다(지도에 남지 않는다).
        check('P3 자리 카드에서 포인트 변경 → 오늘 화면으로 이동하고 알림',
              point != BASE and page.locator('[aria-current=page]').get_attribute('data-main-tab') == 'today'
              and page.locator('#todayPlaceName').inner_text() == point['name']
              and page.locator('#toast').is_visible()
              and page.locator('#toast').inner_text() == f"오늘 포인트를 {point['name']}{ro(point['name'])} 바꿨어요")
        tab(page, 'today')
        page.locator('#todayPlace').click()
        page.get_by_role('button', name='지도에서 고르기').click()
        page.mouse.click(160, 415)
        page.wait_for_function('old=>localStorage.getItem("todayPlaceV1")!==JSON.stringify(old)', arg=point)
        # T-R09에서 장소 창으로 시작한 선택은 저장 즉시 오늘로 돌아온다.
        check('P4 장소 창에서 시작한 지도 누름은 포인트 저장 후 오늘로 복귀',
              stored(page) != point and page.locator('[aria-current=page]').get_attribute('data-main-tab') == 'today'
              and page.locator('body > #toast').is_visible())
        page.locator('#todayPlace').click()
        check('P5 현재 장소·동작·나의 포인트·최근·검색·접힌 항구 순서',
              page.locator('#todayPlaces > *').evaluate_all("nodes=>nodes.map(e=>e.tagName)") ==
              ['DIV','DIV','H4','BUTTON','H4','BUTTON','BUTTON','DETAILS']  # 최근 2곳 중 지금 곳은 목록에서 뺀다(2026-12-10)
              and page.locator('#todayPlaces details').get_attribute('open') is None
              and page.locator('#todayPlaces details button').count() == 20)
        page.get_by_role('button', name=FAV['name'], exact=True).click()
        ports = ['남해 미조항', '통영항', '거제 지세포항', '부산 기장 대변항', '울산 정자항', '포항 구룡포항']
        for name in ports:
            choose_port(page, name)
        choose_port(page, ports[-3])
        recent = stored(page, 'todayRecentPlacesV1')
        page.locator('#todayPlace').click()
        check('P6 최근 5곳 상한, 재선택을 맨 앞으로, 날짜와 백업',
              [p['name'] for p in recent] == [ports[i] for i in (3,5,4,2,1)]
              and page.locator('#todayPlaces time').count() == 4  # 5곳 저장, 지금 곳은 목록에서 뺌
              and page.evaluate("JSON.parse(__QA.bakMake().split('백업:')[1]).prefs.todayRecentPlacesV1")
              == page.evaluate("localStorage.getItem('todayRecentPlacesV1')"))
        page.keyboard.press('Escape')
        expect(page.locator('#todayNearby')).to_be_visible()
        page.locator('#todayPage').evaluate('e=>e.scrollTop=0')
        page.evaluate('document.activeElement.blur()')
        page.locator('#toast').evaluate("e=>e.style.display='none'")
        page.screenshot(path=SHOTS / '오늘-근처-안내.png')
        page.set_viewport_size({'width': 390, 'height': 1120})
        page.locator('#todayPlace').click()
        page.locator('#todayPlacePanel .pbox').screenshot(path=SHOTS / '오늘-포인트-장소-창.png')
        page.keyboard.press('Escape')
        accessibility(page)

        page.locator('#todayNearbyClose').click()
        expect(page.locator('#todayNearby')).to_be_hidden()
        page.reload()
        check('N2 같은 날 다시 실행해도 표시와 위치 요청을 생략',
              not page.locator('#todayNearby').is_visible() and page.evaluate('geoCalls') == 0)
        page.clock.set_fixed_time(datetime.fromisoformat('2026-12-11T10:00:00+09:00'))
        page.reload()
        expect(page.locator('#todayNearby')).to_be_visible()
        page.locator('#todayNearbyUse').click()
        expect(page.locator('#todayNearby')).to_be_hidden()
        new_point = stored(page)
        expect(page.locator('#toast')).to_be_visible()
        notice = page.locator('#toast').inner_text()
        check('N3 다음 날 다시 표시, 여기로 보기는 해당 해안 이름과 위치를 저장',
              abs(new_point['lat']-(34.92+5100/111320))<1e-6
              and notice == f"오늘 포인트를 {new_point['name']}{ro(new_point['name'])} 바꿨어요", [new_point, notice])
        check('P7 브라우저 오류 0건', not errors, errors)
        page.close()
        browser.close()
    print(f'결과: {sum(RESULTS)}/{len(RESULTS)}')
    return 0 if all(RESULTS) else 1


if __name__ == '__main__':
    raise SystemExit(main())
