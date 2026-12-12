"""T-R08b — 실제 Leaflet에서 자리 카드의 조작과 읽기 조건을 확인한다."""
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_card import MEASURE as CARD_TEXT, OPEN_PLACE, set_font, settle
from qa_paths import shot
from qa_place import open_map
from qa_today_point import MEASURE as ACCESSIBILITY


GEOMETRY = """() => {
  const get=q=>document.querySelector(q).getBoundingClientRect();
  const card=get('#fCard'), grip=get('#fcGrip span'), map=get('#map'), pin=get('.leaflet-marker-pane .pin');
  const body=document.querySelector('#fCard .cardBody');
  return {h:card.height, top:card.top, bottom:card.bottom, mapBottom:map.bottom,
    gap:card.top-pin.bottom, pinX:pin.left-map.left, pinRight:map.right-pin.right,
    legend:get('.legend').bottom, bite:get('#biteFab').bottom, grip:[grip.width,grip.height],
    bodyScroll:body.scrollHeight-body.clientHeight,
    animations:document.querySelector('#fCard').getAnimations({subtree:true}).length};
}"""

CONTROLS = '#fcGrip,#fcStar,#fcClose,#fcActions button,#fcNavs button,#legendToggle,#biteFab'
TEXT = '#fcName .fc-title,#fcName .co,#iBan,#fCard .lb,#iSlack,#iSlackIn,#iSpeed,#iDir,#iState .tag,#fcTemp,#fcTide'
OPEN_NEAR_BOTTOM = """() => {
  const {map}=__QA, p={x:map.getSize().x/2,y:map.getSize().y-62};
  map.fire('click',{latlng:map.containerPointToLatLng(p)});
}"""


results = []


def check(name, ok, details=''):
    results.append(bool(ok))
    print('✅' if ok else '❌', name, details)


def touch_drag(session, start, end):
    for i in range(7):
        point = {'x': start[0] + (end[0] - start[0]) * i / 6,
                 'y': start[1] + (end[1] - start[1]) * i / 6}
        session.send('Input.dispatchTouchEvent', {'type': 'touchStart' if i == 0 else 'touchMove',
                                                 'touchPoints': [point]})
    session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})


def dimensions(page):
    settle(page)
    return page.evaluate(GEOMETRY)


def drag_grip(page, session, distance):
    grip = page.locator('#fcGrip').bounding_box()
    x, y = grip['x'] + grip['width'] / 2, grip['y'] + grip['height'] / 2
    touch_drag(session, (x, y), (x, y + distance))


def behavior(page, session):
    closed = page.evaluate("""() => ['.legend','#biteFab'].map(q =>
      document.querySelector(q).getBoundingClientRect().bottom)""")
    page.evaluate(OPEN_NEAR_BOTTOM)
    grip = page.locator('#fcGrip')
    card = page.locator('#fCard')
    small = dimensions(page)
    check('S1 작게 열림 · 손잡이 40×5 · 정조·유속·닫기만 보이는 높이',
          grip.get_attribute('aria-expanded') == 'false' and small['grip'] == [40, 5]
          and all(page.locator(q).is_visible() for q in ('#fcName', '#iSlack', '#iSpeed', '#fcClose'))
          and not page.locator('#fcActions').is_visible() and not page.locator('#fcTide').is_visible(), small)
    check('S2 지도 하단 고정 · 찍은 핀이 시트 위',
          0 <= small['mapBottom'] - small['bottom'] <= 36 and small['gap'] >= 0
          and min(small['pinX'], small['pinRight']) >= 0, small)
    before = page.evaluate("""() => {
      window.dragEnded=false;
      __QA.map.once('moveend',()=>{window.dragEnded=true;});
      return __QA.map.getCenter().lng;
    }""")
    touch_drag(session, (75, small['top']-110), (140, small['top']-110))
    page.wait_for_function('before=>window.dragEnded&&Math.abs(__QA.map.getCenter().lng-before)>0.001', arg=before)
    check('S3 열린 시트에서 지도 끌기', card.is_visible() and grip.get_attribute('aria-expanded') == 'false')
    page.evaluate("document.querySelector('#fcTide').textContent='물높이 1.4 m'")
    grip.click()
    large = dimensions(page)
    check('S4 눌러 펼침 · 물높이와 아래 단추 셋 + 이름 위 알약 · 핀 가림 0',
          large['h'] > small['h'] and large['bottom'] == small['bottom'] and large['gap'] >= 0
          and page.locator('#fcTide').is_visible() and page.locator('#fcActions button:visible').count() == 3
          and page.locator('#fcSetToday').is_visible(), large)  # '오늘 포인트로 정하기'는 이름 위 알약으로 옮겨져 아래 단추는 셋
    check('S5 범례와 입질이 시트 높이만큼 비킴',
          all(abs(closed[i] - state[q] - state['h']) <= 1 and state[q] <= state['top']
              for state in (small, large) for i,q in enumerate(('legend','bite'))))
    page.locator('#fcNav').click()
    nav = dimensions(page)
    check('S6 길 안내를 열면 위로 자람 · 바닥 고정',
          nav['h'] > large['h'] and nav['bottom'] == large['bottom'] and nav['gap'] >= 0
          and page.locator('#fcNavs button:visible').count() == 3, [large, nav])
    drag_grip(page, session, 70)
    check('S7 아래로 끌면 작게', grip.get_attribute('aria-expanded') == 'false')
    drag_grip(page, session, -70)
    check('S8 위로 끌면 크게', grip.get_attribute('aria-expanded') == 'true')
    drag_grip(page, session, 70)
    drag_grip(page, session, 70)
    check('S9 작게에서 아래로 끌면 핀과 함께 닫힘',
          not card.is_visible() and page.locator('.leaflet-marker-pane .pin').count() == 0)
    page.evaluate(OPEN_NEAR_BOTTOM)
    page.locator('#fcClose').click()
    check('S10 ×로 닫힘', not card.is_visible() and page.locator('.leaflet-marker-pane .pin').count() == 0)
    reduced = page.evaluate("""() => {
      const fire=q=>document.querySelector(q).click(), grip=document.querySelector('#fcGrip');
      const card=document.querySelector('#fCard'), numbers=()=>[card.offsetHeight,card.getAnimations({subtree:true}).length];
      const point=__QA.map.containerPointToLatLng([160,__QA.map.getSize().y-45]);
      __QA.select(point.lat,point.lng,'삼천포 놓인 자리');
      const a=numbers(); fire('#fcGrip'); const b=numbers();
      const open=grip.getAttribute('aria-expanded')==='true';
      fire('#fcGrip'); const c=numbers();
      return [a,b,c,open,grip.getAttribute('aria-expanded')==='false', !!__QA.map._panAnim?._inProgress];
    }""")
    a,b,c,open_,closed_,pan = reduced
    check('S11 동작 줄이기 · 같은 프레임에 펼침과 접힘 · 지도 이동 애니메이션 0',
          a[0] == c[0] < b[0] and a[1] == b[1] == c[1] == 0 and open_ and closed_ and not pan, reduced)


def capture_tiles(route):
    z, y, x = route.request.url.rsplit('/', 3)[-3:]
    tile = Path('.qa/r03-tiles') / f'{z}_{y}_{x}.jpg'
    if tile.is_file():
        route.fulfill(path=tile, content_type='image/jpeg')
    else:
        route.abort()


def matrix(page):
    directory = shot('T-R08b/small.png').parent
    directory.mkdir(exist_ok=True)
    for width, height in ((360,780), (390,844), (411,914)):
        page.set_viewport_size({'width':width,'height':height})
        for scale, percent in (('m',100), ('l',130)):
            set_font(page, scale, percent)
            for theme in ('light','dark','night'):
                page.evaluate('theme=>__QA.setTheme(theme)', theme)
                page.evaluate('__QA.map.setView([34.92,128.07],13,{animate:false})')
                page.evaluate(OPEN_PLACE)
                counts = []
                for state in ('small','large','nav'):
                    geometry = dimensions(page)
                    access = page.evaluate(ACCESSIBILITY, CONTROLS+','+TEXT)
                    clipped = page.locator('#fCard').evaluate(CARD_TEXT)['clipped']
                    counts.append([state,access,clipped,geometry['bodyScroll'],round(geometry['gap'],1)])
                    if (width, percent, theme) == (390,100,'dark') and state != 'nav':
                        page.screenshot(path=directory / f'{state}.png')
                    if state != 'nav':
                        page.locator('#fcGrip' if state == 'small' else '#fcNav').click()
                check(f'G{width}/{percent}/{theme} 넘침 0 · 누름 44 · 대비 4.5 · 핀 가림 0',
                      all(a['overflow']==0 and a['touch']>=44 and a['contrast']>=4.5 and not clip
                          and (state=='nav' or scroll==0) and gap>=0 for state,a,clip,scroll,gap in counts), counts)
                page.locator('#fcClose').click()


def main():
    with sync_playwright() as driver:
        browser = launch_chromium(driver)
        page = browser.new_page(viewport={'width':390, 'height':844}, is_mobile=True, has_touch=True,
                                reduced_motion='reduce', device_scale_factor=1)
        page.set_default_timeout(6000)
        open_map(page, Path('.qa/t-w10-lib'))
        page.evaluate('__QA.map.setView([34.92,128.07],13,{animate:false})')
        behavior(page, page.context.new_cdp_session(page))
        page.locator('#fcClose').click()
        page.route('**/World_Imagery/MapServer/tile/**', capture_tiles)
        matrix(page)
        print(f'결과: {sum(results)}/{len(results)}')
        browser.close()
    raise SystemExit(not all(results))


if __name__ == '__main__':
    main()
