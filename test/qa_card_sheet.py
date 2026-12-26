"""T-R08b — 실제 Leaflet에서 자리 카드의 조작과 읽기 조건을 확인한다."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_card import MEASURE as CARD_TEXT, OPEN_PLACE, set_font, settle
from qa_paths import QA_DIR, shot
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
    center:(p=>[p.lat,p.lng])(__QA.map.containerPointToLatLng([0,0])),
    animations:document.querySelector('#fCard').getAnimations({subtree:true}).length};
}"""

CONTROLS = '#fcGrip,#fcStar,#fcClose,#fcActions button,#legendToggle,#biteFab'
TEXT = '#fcName .fc-title,#fcName .co,#iBan,#fCard .lb,#iSlack,#iSlackIn,#iSpeed,#iDir,#iState .tag,#fcTemp'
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
    c0 = page.evaluate('(p=>[p.lat,p.lng])(__QA.map.containerPointToLatLng([0,0]))')
    page.evaluate(OPEN_NEAR_BOTTOM)
    grip = page.locator('#fcGrip')
    card = page.locator('#fCard')
    summary = dimensions(page)
    check('S1 요약 · 손잡이 40×5 · 정조·유속·버튼 셋 표시',
          grip.get_attribute('aria-label') == '상세 보기 (위로 끌어도 열려요)'
          and grip.get_attribute('aria-expanded') is None and grip.get_attribute('aria-controls') is None
          and summary['grip'] == [40, 5]
          and page.evaluate("(()=>{const g=document.querySelector('#fcGrip span').getBoundingClientRect(),c=document.querySelector('#fCard').getBoundingClientRect();return Math.abs((g.left+g.right)/2-(c.left+c.right)/2)<=1})()")
          and card.evaluate("e => e.classList.contains('expanded')")
          and all(page.locator(q).is_visible() for q in ('#fcName', '#iSlack', '#iSpeed', '#fcClose'))
          and page.locator('#fcActions button:visible').count() == 3
          and not page.locator('#fcMore').is_visible(), summary)
    check('S2 지도 하단 고정 · 핀이 카드에 가려져도 지도는 안 움직임(r31)',
          0 <= summary['mapBottom'] - summary['bottom'] <= 36 + 130 and summary['center'] == c0   # r38: 재생 줄 칸만큼 지도가 아래로 늘어남
          and min(summary['pinX'], summary['pinRight']) >= 0, [summary, c0])
    before = page.evaluate("""() => {
      window.dragEnded=false;
      __QA.map.once('moveend',()=>{window.dragEnded=true;});
      return __QA.map.getCenter().lng;
    }""")
    touch_drag(session, (75, summary['top']-110), (140, summary['top']-110))
    page.wait_for_function('before=>window.dragEnded&&Math.abs(__QA.map.getCenter().lng-before)>0.001', arg=before)
    check('S3 요약 카드가 열린 채로 지도 끌기', card.is_visible() and page.evaluate("__QA.PV.mode === 'card'"))
    strip = page.evaluate("""() => { const t=document.querySelector('#mapTime').getBoundingClientRect(), c=document.querySelector('#fCard').getBoundingClientRect(),
      l=document.querySelector('.legend').getBoundingClientRect(), b=document.querySelector('#biteFab').getBoundingClientRect();
      return {hidden:document.querySelector('#mapTime').classList.contains('slideOut'), vis:getComputedStyle(document.querySelector('#mapTime')).visibility,
              tTop:Math.round(t.top), tBottom:Math.round(t.bottom), cBottom:Math.round(c.bottom), l:[Math.round(l.top),Math.round(l.bottom)], b:[Math.round(b.top),Math.round(b.bottom)]}; }""")
    mb = page.evaluate("document.querySelector('.mapbox').getBoundingClientRect().bottom")
    check('S5 (r38) 카드가 뜨면 재생 줄은 숨고, 지도가 그 칸까지 이어지며 범례·입질은 카드 아래 지도 바닥에 놓임',
          strip['hidden'] and strip['vis'] == 'hidden' and strip['l'][0] >= strip['cBottom'] - 1 and strip['b'][0] >= strip['cBottom'] - 1
          and 60 <= mb - strip['cBottom'] <= 140 and strip['l'][1] <= mb and strip['b'][1] <= mb and mb - strip['l'][1] <= 16, [strip, mb])
    pill_visible = page.locator('#fcSetToday').is_visible()
    c_card = page.evaluate('(p=>[p.lat,p.lng])(__QA.map.containerPointToLatLng([0,0]))')
    grip.tap()
    page.wait_for_timeout(600)
    check('S4b 상세 시트를 열어도 지도는 안 움직임(r31)', page.evaluate('(p=>[p.lat,p.lng])(__QA.map.containerPointToLatLng([0,0]))') == c_card)
    check('S4 이름 위 오늘 낚시 자리 알약 · 손잡이를 누르면 상세 시트',
          pill_visible and page.evaluate("__QA.PV.mode === 'sheet'")
          and page.locator('#info').is_visible() and not card.is_visible())
    page.locator('#infoGrip').click()
    page.wait_for_function("__QA.PV.mode === 'card'")
    before_nav = dimensions(page)
    page.locator('#fcNav').click()
    nav = dimensions(page)
    check('S6 길 안내는 모달 · 요약 카드 위치와 크기 유지',
          nav['h'] == before_nav['h'] and nav['bottom'] == before_nav['bottom'] and nav['center'] == before_nav['center']
          and page.locator('#navDlg:modal button[data-nav]:visible').count() == 3, [before_nav, nav])
    page.locator('#navCancel').click()
    drag_grip(page, session, -70)
    check('S8 위로 끌면 상세 시트', page.evaluate("__QA.PV.mode === 'sheet'"))
    page.locator('#infoGrip').click()
    page.wait_for_function("__QA.PV.mode === 'card'")
    drag_grip(page, session, 70)
    check('S7 아래로 끌면 카드가 닫힘', page.evaluate("__QA.PV.mode === 'none'") and not card.is_visible())
    check('S9 카드가 닫히면 선택 핀도 사라짐', page.locator('.leaflet-marker-pane .pin').count() == 0)
    page.evaluate(OPEN_NEAR_BOTTOM)
    page.locator('#fcClose').click()
    check('S10 ×로 닫힘', not card.is_visible() and page.locator('.leaflet-marker-pane .pin').count() == 0)
    page.wait_for_timeout(500)
    back = page.evaluate("""() => { const t=document.querySelector('#mapTime'), l=document.querySelector('.legend').getBoundingClientRect(), tb=t.getBoundingClientRect();
      return {slide:t.classList.contains('slideOut'), vis:getComputedStyle(t).visibility, legendAboveTime:l.bottom<=tb.top+1}; }""")
    check('S10b (r38) 카드를 닫으면 재생 줄이 다시 나오고 범례·입질은 원래 자리(재생 줄 위)로', not back['slide'] and back['vis'] == 'visible' and back['legendAboveTime'], back)
    reduced = page.evaluate("""async () => {
      const card=document.querySelector('#fCard'), sheet=document.querySelector('#info');
      const point=__QA.map.containerPointToLatLng([160,__QA.map.getSize().y-45]);
      __QA.select(point.lat,point.lng,'삼천포 놓인 자리');
      const cardAnimations=card.getAnimations({subtree:true}).length;
      document.querySelector('#fcGrip').click();
      const opened=__QA.PV.mode==='sheet' && sheet.classList.contains('show');
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
      return [opened, cardAnimations, sheet.getAnimations().length, !!__QA.map._panAnim?._inProgress];
    }""")
    check('S11 동작 줄이기 · 같은 프레임에 상세 열림 · 카드·시트·지도 이동 애니메이션 0',
          reduced == [True, 0, 0, False], reduced)


def matrix(page):
    directory = shot('T-R08b/summary.png').parent
    directory.mkdir(exist_ok=True)
    for width, height in ((360,780), (390,844), (411,914)):
        page.set_viewport_size({'width':width,'height':height})
        for scale, percent in (('m',100), ('l',130)):
            set_font(page, scale, percent)
            for theme in ('light','dark','night'):
                page.evaluate('theme=>__QA.setTheme(theme)', theme)
                page.evaluate('__QA.map.setView([34.92,128.07],13,{animate:false})')
                c0 = page.evaluate('(p=>[p.lat,p.lng])(__QA.map.containerPointToLatLng([0,0]))')
                page.evaluate(OPEN_PLACE)
                geometry = dimensions(page)
                access = page.evaluate(ACCESSIBILITY, CONTROLS+','+TEXT)
                clipped = page.locator('#fCard').evaluate(CARD_TEXT)['clipped']
                if (width, percent, theme) == (390,100,'dark'):
                    page.screenshot(path=directory / 'summary.png')
                page.locator('#fcNav').click()
                nav_access = page.evaluate(ACCESSIBILITY, '#navDlg :is(button,h2)')
                if (width, percent, theme) == (390,100,'dark'):
                    page.screenshot(path=directory / 'nav.png')
                page.locator('#navCancel').click()
                check(f'G{width}/{percent}/{theme} 요약·길 안내 넘침 0 · 누름 44 · 대비 4.5 · 지도 안 움직임',
                      all(a['overflow']==0 and a['touch']>=44 and a['contrast']>=4.5
                          for a in (access, nav_access))
                      and not clipped and geometry['bodyScroll']==0 and geometry['center']==c0,
                      [access, nav_access, clipped, geometry['bodyScroll'], geometry['center'], c0])
                page.locator('#fcClose').click()


def main():
    with sync_playwright() as driver:
        browser = launch_chromium(driver)
        page = browser.new_page(viewport={'width':390, 'height':844}, is_mobile=True, has_touch=True,
                                reduced_motion='reduce', device_scale_factor=1)
        page.set_default_timeout(6000)
        open_map(page, Path(os.environ.get('NAMETAG_LEAFLET_DIR') or QA_DIR / 'leaflet'))
        page.evaluate('__QA.map.setView([34.92,128.07],13,{animate:false})')
        behavior(page, page.context.new_cdp_session(page))
        page.evaluate("__QA.pointView('none')")
        matrix(page)
        print(f'\n결과 {sum(results)}/{len(results)}')
        browser.close()
    raise SystemExit(not all(results))


if __name__ == '__main__':
    main()
