"""어종 카드의 도감·낚시 안내·검색·오프라인 경로와 화면 크기를 확인한다."""
import json
import subprocess
import sys

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR, ROOT


CATALOG = json.loads((QA_DIR / 'species.json').read_text(encoding='utf-8'))
for _c in CATALOG['species']:   # 낮밤 줄(2026-12-31)은 card['when'] 하나를 한 줄로 보여 준다
    if _c.get('when'): _c['lines'] = dict(_c['lines'], when=_c['when'].split('\n'))
GALCHI = next(card for card in CATALOG['species'] if card['id'] == 'galchi')
LABELS = dict(season='제철', when='낮밤', tide='입질', spot='자리', gear='채비', reg='규정')
SHOTS = QA_DIR / 'shots'
SHOTS.mkdir(exist_ok=True)
RESULTS = []
# 도감 첫 화면의 칩은 최근 잡은 어종이라 기록 두 건을 먼저 둔다
RECENT = "localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:1765000200000,lat:34.9,lng:128,name:'자리',fish:'갈치'},{t:1765000100000,lat:34.9,lng:128,name:'자리',fish:'우럭'}]))"


def check(label, condition, detail=''):
    RESULTS.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def open_map(browser, errors, mode='assets'):
    page = browser.new_page(viewport={'width': 360, 'height': 800},
                            reduced_motion='reduce', color_scheme='dark')
    page.set_default_timeout(8000)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("localStorage.setItem('onbSeen','1')")
    page.add_init_script(RECENT)
    page.route('**/*', lambda route: route.continue_()
               if route.request.url.startswith(APP_URL.rsplit('/', 1)[0] + '/')
               else route.fulfill(json=[]))
    page.route('**/leaflet.min.js', lambda route: route.fulfill(
        path=QA_DIR / 'stub.js', content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda route: route.fulfill(body='', content_type='text/css'))
    if mode == 'missing':
        page.route('**/species.json', lambda route: route.abort())
    page.goto(APP_URL)
    page.locator('[data-main-tab=map]').click()
    if page.locator('#onbX').is_visible():
        page.locator('#onbX').click()
    return page


def search(page, query):
    page.locator('#q').fill(query)
    page.locator('#q').press('Enter')


def open_spot(page, query, spot_id):
    search(page, query)
    page.locator(f'#results [data-spot="{spot_id}"]').click()
    page.locator('#fishingPanel').wait_for()


def focused(locator):
    return locator.evaluate('el => el === document.activeElement')


def check_directory(page):
    query = page.locator('#q')
    directory = page.locator('#results .speciesDirectory')
    chips = directory.get_by_role('button')
    query.click()
    heading = directory.get_by_role('heading', name='어종 도감', exact=True)
    heading.wait_for()
    check('빈 검색창 첫 화면 맨 위에 도감 머리글, 최근 어종 칩과 전체 찾기',
          directory.evaluate('el => el === el.parentElement.firstElementChild')
          and len(CATALOG['species']) == 69 and chips.all_text_contents() == ['갈치', '우럭', '어종 69종 찾기'],
          chips.all_text_contents())
    for width in (360, 390, 411):
        for scale in (1, 1.6):
            page.set_viewport_size({'width': width, 'height': 800})
            page.evaluate("scale=>document.documentElement.style.setProperty('--fs',scale)", scale)
            overflow, touch, wraps = chips.evaluate_all("""chips => {
              const results = document.querySelector('#results');
              const range = document.createRange();
              return [
                results.scrollWidth - results.clientWidth,
                Math.min(...chips.map(chip => Math.min(chip.offsetWidth, chip.offsetHeight))),
                chips.filter(chip => {
                  range.selectNodeContents(chip);
                  return range.getClientRects().length !== 1 ||
                      range.getBoundingClientRect().width > chip.clientWidth;
                }).length
              ];
            }""")
            check(f'도감 {width}px / {scale:.0%} 크기·한 줄·가로 넘침',
                  chips.count() == 3 and touch >= 44 and wraps == 0 and overflow == 0,
                  f'터치 {touch}px, 꺾임·잘림 {wraps}개, 넘침 {overflow}px')
            if width == 360 and scale == 1.6:
                for theme in ('dark', 'light'):
                    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
                    contrast = page.evaluate(CONTRAST, '.speciesDirectory .speciesChip')
                    check(f'도감 {theme} 모드 칩 글자 대비 4.5:1 이상',
                          contrast >= 4.5, f'{contrast:.2f}:1')
                    directory.screenshot(path=SHOTS / f'species-directory-360-160-{theme}.png')
    page.set_viewport_size({'width': 360, 'height': 800})
    page.evaluate("""() => {
      document.documentElement.style.removeProperty('--fs');
      document.documentElement.dataset.theme = 'dark';
    }""")
    galchi = directory.get_by_role('button', name='갈치', exact=True)
    galchi.click()
    sheet = page.locator('#speciesSheet')
    check('도감 갈치 칩으로 같은 시트 열기',
          sheet.is_visible() and sheet.locator('#speciesName').inner_text() == '갈치')
    page.locator('#speciesClose').click()
    check('도감 카드 닫기 뒤 갈치 칩으로 초점 돌아옴', sheet.is_hidden() and focused(galchi))
    directory.locator('[data-fishdex]').click()
    pick = page.locator('#fishPick')
    pick.locator('#fpQ').fill('ㄱㅊ')
    check('전체 찾기 창에서 초성으로 갈치를 찾음', pick.locator('#fpGrid .fpCard b').first.inner_text() == '갈치')
    pick.locator('#fpGrid .fpCard').first.click()
    check('찾기 창에서 고르면 어종 카드가 열림', sheet.is_visible() and sheet.locator('#speciesName').inner_text() == '갈치')
    page.locator('#speciesClose').click()
    check('카드를 닫으면 보던 검색 목록으로 돌아온다', pick.is_visible() and pick.locator('#fpQ').input_value() == 'ㄱㅊ' and sheet.is_hidden())
    page.locator('#fishPickClose').click()
    query.click()
    directory.wait_for()
    query.fill('풀치')
    check('글자 입력 즉시 도감 숨김', directory.count() == 0)
    query.press('Enter')
    check('도감에서 이름 검색으로 전환', page.locator('#results .speciesResult').inner_text() == '갈치')


MEASURE = """() => {
  const sheet = document.querySelector('#speciesSheet .pbox');
  const blocks = [...sheet.querySelectorAll('#speciesLines > div')];
  const lines = blocks.flatMap(row => [...row.querySelectorAll('p')].map(p => {
    const range = document.createRange();
    range.selectNodeContents(p);
    const rects = [...range.getClientRects()];
    const bounds = p.getBoundingClientRect();
    p.style.whiteSpace = 'nowrap';
    const singleLine = range.getBoundingClientRect().width;
    p.style.removeProperty('white-space');
    return {
      label: row.querySelector('dt').textContent, sentence: p.textContent,
      rows: new Set(rects.map(rect => rect.top)).size,
      fits: singleLine <= bounds.width,
      singleLine, available: bounds.width,
      clipped: rects.some(rect => rect.right > bounds.right + 1)
    };
  }));
  // 사진 출처 문장 안의 인라인 링크는 문장과 함께 줄을 바꾼다.
  const targets = [...sheet.querySelectorAll('button,#speciesPhotoCredit')]
    .filter(el=>el.getClientRects().length);
  const layout = blocks.map(row => {
    const label = row.querySelector('dt').getBoundingClientRect();
    const body = row.querySelector('dd').getBoundingClientRect();
    return {stacked: label.bottom <= body.top && label.left === body.left,
            columns: label.top === body.top && label.right < body.left};
  });
  return {
    lines, layout, overflow: sheet.scrollWidth - sheet.clientWidth,
    touch: Math.min(...targets.map(el=>Math.min(el.offsetWidth,el.offsetHeight)))
  };
}"""

CONTRAST = """(selector) => {
  const lum = color => color.match(/[0-9.]+/g).slice(0,3).map(value => {
    const x = Number(value)/255;
    return x <= .04045 ? x/12.92 : ((x+.055)/1.055)**2.4;
  }).reduce((sum,x,i) => sum+x*[.2126,.7152,.0722][i],0);
  const contrast = node => {
    const text = lum(getComputedStyle(node).color);
    for (let box=node; box; box=box.parentElement) {
      const color = getComputedStyle(box).backgroundColor;
      if (!color.startsWith('rgb(')) continue;
      const fill = lum(color);
      return (Math.max(text,fill)+.05)/(Math.min(text,fill)+.05);
    }
  };
  return Math.min(...[...document.querySelectorAll(selector ??
    '#speciesName,#speciesAliases,#speciesLines dt,#speciesLines p'
  )].map(contrast));
}"""


PHOTO_MEASURE = r"""() => {
  const photo = document.querySelector('#speciesPhoto');
  const image = photo.querySelector('img');
  const {width,height} = photo.getBoundingClientRect();
  const strip = document.querySelector('#speciesPhotoCredit');
  const range = document.createRange();
  range.selectNodeContents(strip);
  const rows = new Set([...range.getClientRects()].map(rect=>rect.top)).size;
  // 두 배경을 흰 사진 픽셀 위에 합성해 가장 낮은 글자 대비를 잰다.
  const style = getComputedStyle(strip);
  const colors = [style.backgroundColor, ...style.backgroundImage.match(/rgba?\([^)]+\)/g).slice(0,1)];
  const bg = colors.reduce((under,css)=> {
    const [r,g,b,a=1] = css.match(/[0-9.]+/g).map(Number);
    return [r,g,b].map((c,i)=>c*a+under[i]*(1-a));
  }, [255,255,255]);
  const luminance = rgb=>rgb.map(c=>c/255)
    .map(c=>c<=.04045 ? c/12.92 : ((c+.055)/1.055)**2.4)
    .reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
  return {ratioError:Math.abs(height-width*.5),
          rows, overflow:Math.max(strip.scrollWidth-strip.clientWidth,photo.closest('.pbox').scrollWidth-photo.closest('.pbox').clientWidth),
          contrast:(luminance(style.color.match(/[0-9.]+/g).map(Number))+.05)/(luminance(bg)+.05)};
}"""


def wait_photo(page):
    page.wait_for_function("document.querySelector('#speciesPhoto img')?.naturalWidth > 0")
    return page.locator('#speciesPhoto img')


def check_photo_interaction(page):
    image = wait_photo(page)
    info = page.locator('#speciesPhotoInfo')
    strip = page.locator('#speciesPhotoCredit')
    credit = GALCHI['credit']
    check('갈치 사진 표시와 대체 글자', image.is_visible() and image.get_attribute('alt') == '갈치 사진')
    check('사진에서만 기본 메뉴·드래그·선택 차단', image.evaluate("""img => {
      const allowed = node => node.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true}));
      return !allowed(img) && allowed(document.querySelector('#speciesLines p')) &&
        !img.draggable && getComputedStyle(img.parentElement).userSelect === 'none' &&
        getComputedStyle(document.querySelector('#speciesLines p')).userSelect !== 'none';
    }"""))
    box = image.bounding_box()
    x, y = box['x'] + box['width']/2, box['y'] + box['height']/2
    mouse = page.mouse
    mouse.move(x, y)
    mouse.down()
    mouse.move(x+9, y)
    page.wait_for_timeout(520)
    check('9px 움직인 누름 취소', strip.is_hidden())
    mouse.up()
    mouse.move(x, y)
    mouse.down()
    mouse.up()
    page.wait_for_timeout(520)
    check('500ms 전에 떼면 취소', strip.is_hidden())
    haptics = page.evaluate('window.__hap || 0')
    mouse.down()
    strip.wait_for(state='visible', timeout=1500)
    check('500ms 길게 누르면 저자·라이선스 표시 및 진동 한 번',
          strip.inner_text() == f"사진: {credit['author']} · {credit['license']} · Wikimedia Commons"
          and page.evaluate('window.__hapLast') == 'tick'
          and page.evaluate('window.__hap || 0') == haptics + 1)
    mouse.up()
    page.wait_for_timeout(2750)
    check('손을 뗀 뒤 3초 가까이 출처 유지', strip.is_visible())
    strip.wait_for(state='hidden', timeout=750)
    check('손을 뗀 뒤 3초에 숨음', strip.is_hidden())
    info.click()
    check('ⓘ 짧은 탭과 원본 링크', strip.is_visible() and strip.get_attribute('href') == credit['page'])
    size = info.bounding_box()
    mark = info.locator('span').bounding_box()
    check('ⓘ 터치 44px, 표시 24px', (size['width'],size['height'],mark['width'],mark['height']) == (44,44,24,24))
    footer = page.locator('#speciesAttribution')
    check('카드에 사진 출처·라이선스·원본·크기 변경 표시',
          footer.is_visible()
          and all(text in footer.inner_text() for text in
                  ('사진 출처', credit['author'], credit['license'], '크기·여백 줄임'))
          and footer.get_by_role('link', name='원본').get_attribute('href') == credit['page'])


def main():
    errors = []
    with sync_playwright() as playwright:
        browser = launch_chromium(playwright)
        page = open_map(browser, errors)
        sheet = page.locator('#speciesSheet')
        toggle = sheet.locator('#speciesSourcesToggle')
        sources = sheet.locator('#speciesSources')
        check_directory(page)
        open_spot(page, '구미동방파제', 'namhae-gumidong')
        chip = page.locator('#fishingTargets').get_by_role('button', name='갈치', exact=True)
        chip_size = chip.bounding_box()
        chip.click()
        check('갈치 칩으로 시트 열기', sheet.is_visible() and sheet.locator('#speciesName').inner_text() == '갈치')
        rows = sheet.locator('#speciesLines > div').evaluate_all(
            "rows=>rows.map(r=>[r.querySelector('dt').textContent,[...r.querySelectorAll('dd p')].map(p=>p.textContent)])")
        check('제철·입질·자리·채비 규정 라벨과 문장이 자료와 일치',
              rows == [[label, GALCHI['lines'][key]] for key, label in LABELS.items()])
        check('별칭에 다른 이름과 가운뎃점 표시', sheet.locator('#speciesAliases').inner_text() == '다른 이름 · 칼치, 풀치')
        check('금어기·금지체장과 기준 줄이 보이고 근거 단추·목록은 안 보임',
              all(sentence in sheet.inner_text() for sentence in GALCHI['lines']['reg'])
              and toggle.is_hidden() and sources.is_hidden() and '법령 기준' in sheet.locator('#speciesUpdated').inner_text())
        sizes = sheet.locator('#speciesLines dd').evaluate_all("""blocks => blocks.map(dd =>
          [...dd.querySelectorAll('p')].map(p => {
            const style = getComputedStyle(p);
            return [parseFloat(style.fontSize), Number(style.fontWeight), parseFloat(style.marginTop)];
          }))""")
        check('첫 문장 16px 이상·굵게, 둘째 문장 12~14px·간격 4px',
              len(sizes) == len(LABELS) and [len(x) for x in sizes].count(1) == 1 and all(lead[0] >= 16 and lead[1] >= 700 and 12 <= note[0] <= 14
                                      and note[2] == 4 for lead, note in (x for x in sizes if len(x) > 1)), sizes)
        for scale, stacked in ((0.9, False), (1.29, False), (1.3, True)):
            sheet.locator('#speciesClose').click()
            page.evaluate("scale=>document.documentElement.style.setProperty('--fs',scale)", scale)
            chip.click()
            layout = page.evaluate(MEASURE)['layout']
            sizes = sheet.locator('#speciesName,#speciesAliases,#speciesLines dt,#speciesLines p').evaluate_all(
                "nodes => nodes.map(node => parseFloat(getComputedStyle(node).fontSize))")
            check(f'{scale:.0%}에서 설명 글자 12px 이상과 라벨 배치',
                  len(layout) == len(LABELS) and all(row['stacked' if stacked else 'columns'] for row in layout)
                  and min(sizes) >= 12, f'최소 {min(sizes):g}px')
        sheet.locator('#speciesClose').click()
        page.evaluate("document.documentElement.style.removeProperty('--fs')")
        chip.click()
        check_photo_interaction(page)
        check('칩·닫기·사진 출처 터치 크기 44px 이상',
              min(chip_size['width'], chip_size['height'], page.evaluate(MEASURE)['touch']) >= 44)
        for theme in ('dark', 'light'):
            page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
            contrast = page.evaluate(CONTRAST)
            check(f'{theme} 모드 글자 대비 4.5:1 이상', contrast >= 4.5, f'{contrast:.2f}:1')
        sheet.locator('.pbox').screenshot(path=SHOTS / 'species-360-light.png')
        page.evaluate("document.documentElement.dataset.theme='dark'")
        sheet.locator('#speciesPhotoInfo').focus()
        page.keyboard.press('Shift+Tab')
        check('시트 안에서 키보드 포커스 순환', focused(sheet.locator('#speciesAttribution a').last))
        page.keyboard.press('Tab')
        sheet.locator('#speciesClose').click()
        check('닫기 단추가 갈치 칩으로 포커스 복귀', sheet.is_hidden() and focused(chip))
        chip.click()
        check('뒤로가기 한 번은 어종 카드만 닫음', page.evaluate('window.__onBack()') and sheet.is_hidden()
              and page.locator('#fishingPanel').is_visible() and focused(chip))
        page.locator('#fishingClose').click()
        open_spot(page, '팔포항', 'sacheon-palpo')
        mullet = page.locator('#fishingTargets li').filter(has_text='숭어')
        mullet.locator('button').click()
        check('낚시 자리의 숭어 칩도 카드가 열림(2026-12-24 카드 추가)', sheet.locator('#speciesName').inner_text() == '숭어')
        sheet.locator('#speciesClose').click()
        page.locator('#fishingClose').click()

        search(page, '풀치')
        card = page.locator('#results .speciesResult')
        place = page.locator('#results [data-spot=namhae-gumidong]')
        place.wait_for()
        check('풀치가 갈치 카드로 연결되고 자리 결과보다 위에 표시',
              card.inner_text() == '갈치' and card.evaluate("el=>el.nextElementSibling.matches('.hd')")
              and card.bounding_box()['y'] < page.locator('#results [data-lat]').first.bounding_box()['y'])
        search_touch = min(card.bounding_box()[key] for key in ('width', 'height'))
        card.click()
        sheet.locator('#speciesClose').press('Escape')
        check('검색 결과로 포커스 복귀', sheet.is_hidden() and focused(card) and search_touch >= 44)
        search(page, '감 · (시)')
        page.locator('#results button[data-species=gamseongdom]').wait_for()
        check('공백·가운뎃점·괄호를 뺀 별칭 검색', card.inner_text() == '감성돔')
        search(page, '갈치')
        page.locator('#results button[data-species=galchi]').wait_for()
        check('기존 갈치 자리 결과 유지', place.is_visible())
        for name, card_id in [('우럭', 'ureok'), ('도다리', 'dodari'), ('노래미', 'noraemi'), ('쥐노래미', 'noraemi')]:
            search(page, name)
            page.locator(f'#results button[data-species="{card_id}"]').wait_for()
        check('포인트 자료의 어종 표기가 카드와 일치', card.inner_text() == '노래미·쥐노래미')

        geometry = {(width, scale): [] for width in (360, 390, 411) for scale in (1, 1.6)}
        photo_samples = []
        license_links = []
        for entry in CATALOG['species']:
            search(page, entry['name'])
            card = page.locator(f'#results button[data-species="{entry["id"]}"]')
            credit = entry['credit']
            for (width, scale), samples in geometry.items():
                page.set_viewport_size({'width': width, 'height': 800})
                page.evaluate("scale=>document.documentElement.style.setProperty('--fs',scale)", scale)
                card.click()
                if (width, scale) == (360, 1) and credit:
                    license_links.append(sheet.locator('#speciesAttribution a').evaluate_all(
                        'links=>links.map(a=>a.getAttribute("href"))') ==
                        [url for url in (credit['licenseUrl'], credit['page']) if url])
                if entry['photo']:
                    wait_photo(page)
                measured = page.evaluate(MEASURE)
                samples.append(measured)
                if width == 360:
                    if scale == 1.6 and credit:
                        info = sheet.locator('#speciesPhotoInfo')
                        info.click()
                        photo_samples.append(page.evaluate(PHOTO_MEASURE))
                    for line in measured['lines']:
                        if line['rows'] > 1:
                            print(f"꺾임 {width}px/{scale:.0%} {entry['name']} · {line['label']} · {line['sentence']} "
                                  f"({line['singleLine']:.1f}px / {line['available']:.1f}px)")
                    if entry == GALCHI:
                        sheet.locator('.pbox').screenshot(path=SHOTS / f'species-360-{scale:.0%}.png')
                        if scale == 1.6:
                            sheet.locator('#speciesAttribution').scroll_into_view_if_needed()
                            sheet.locator('.pbox').screenshot(path=SHOTS / 'species-360-160-bottom.png')
                sheet.locator('#speciesClose').click()
        for (width, scale), samples in geometry.items():
            lines = [line for sample in samples for line in sample['lines']]
            wraps = sum(line['rows'] > 1 for line in lines)
            touch = min(sample['touch'] for sample in samples)
            overflow = max(sample['overflow'] for sample in samples)
            detail = f'한 줄 {len(lines)-wraps}/{len(lines)}, 터치 {touch}px, 가로 넘침 {overflow}px'
            layout = [row for sample in samples for row in sample['layout']]
            check(f'{width}px / {scale:.0%} 라벨 배치·문장 줄 수·잘림 없음·터치',
                  len(layout) == sum(len(c['lines']) for c in CATALOG['species']) and all(row['stacked' if scale == 1.6 else 'columns'] for row in layout)
                  and len(lines) == sum(len(c['lines'][k]) for c in CATALOG['species'] for k in c['lines']) and touch >= 44 and overflow == 0 and all(
                      not line['clipped'] and (line['rows'] == 1 or
                                              (scale == 1.6 and line['rows'] == 2 and not line['fits']))
                      for line in lines), detail)
        overflow = max(sample['overflow'] for sample in photo_samples)
        contrast = min(sample['contrast'] for sample in photo_samples)
        rows = max(sample['rows'] for sample in photo_samples)
        ratio_error = max(sample['ratioError'] for sample in photo_samples)
        credited = sum(bool(c['credit']) for c in CATALOG['species'])
        check(f'360px/160% 사진 {credited}장과 출처 띠 크기·대비', credited >= 59 and len(photo_samples) == credited
              and overflow == 0 and contrast >= 4.5 and rows <= 2 and ratio_error < 1,
              f'넘침 {overflow}px, 대비 {contrast:.2f}:1, 최대 {rows}줄, 사진 비율 오차 {ratio_error:.2f}px')
        check(f'어종 {credited}종 출처 원본 및 라이선스 링크', len(license_links) == credited and all(license_links))
        page.close()

        page = open_map(browser, errors)
        page.route('**/species/galchi.jpg', lambda route: route.abort())
        error_count = len(errors)
        initial_toast = page.locator('#toast').inner_text()
        search(page, '풀치')
        with page.expect_event('requestfailed', predicate=lambda request: request.url.endswith('/galchi.jpg')):
            page.locator('#results .speciesResult').click()
        page.locator('#speciesPhoto').wait_for(state='hidden')
        check('사진 실패 시 사진 칸 숨김·오류 0건', page.locator('#speciesName').is_visible()
              and len(errors) == error_count and page.locator('#toast').inner_text() == initial_toast)
        page.close()

        page = open_map(browser, errors)
        held = []
        page.route('**/species.json', lambda route: held.append(route))
        with page.expect_request('**/species.json'):
            page.locator('#q').click()
        search(page, '풀치')
        held[0].fulfill(json=CATALOG)
        page.locator('#results .speciesResult').wait_for()
        check('자료를 기다리는 동안 검색하면 도감이 뒤늦게 나타나지 않음',
              page.locator('#results .speciesDirectory').count() == 0)
        page.close()

        page = open_map(browser, errors, mode='missing')
        initial_toast = page.locator('#toast').inner_text()
        with page.expect_event('requestfailed', predicate=lambda request: request.url.endswith('/species.json')):
            page.locator('#q').click()
        check('도감 자료 읽기 실패 시 주요 자리만 보이고 오류 안내 없음',
              page.locator('#results .speciesDirectory').count() == 0
              and page.locator('#results .hd').all_text_contents() == ['주요 낚시 자리']
              and page.locator('#toast').inner_text() == initial_toast)
        with page.expect_event('requestfailed', predicate=lambda request: request.url.endswith('/species.json')):
            open_spot(page, '구미동방파제', 'namhae-gumidong')
        check('자료 요청 실패 시 갈치는 글자 칩이고 오류 안내 없음',
              page.locator('#fishingTargets li').filter(has_text='갈치').inner_text() == '갈치'
              and page.locator('#fishingTargets button').count() == 0
              and page.locator('#speciesSheet').is_hidden()
              and '어종 카드 자료' not in page.locator('#toast').inner_text())
        page.close()

        web = QA_DIR / 'web' / 'species.html'
        subprocess.run([sys.executable, 'tools/build_web.py', '--leaflet-js', 'test/leaflet_stub.js',
                        '--leaflet-css', str(web.with_suffix('.css')), '--out', str(web)], cwd=ROOT, check=True)
        context = browser.new_context(offline=True)
        page = context.new_page()
        page.add_init_script("localStorage.setItem('onbSeen','1')")
        page.on('pageerror', lambda error: errors.append(str(error)))
        requests = []
        page.on('request', lambda request: requests.append(request.url) if request.url.endswith('/species.json') else None)
        page.goto(web.as_uri())
        # 위치를 못 잡으면 '자리 고르기' 창이 저절로 뜨고 아래 탭이 잠긴다(의도). 사용자처럼 닫고 간다.
        page.locator('#todayPlaceClose').first.click()
        page.locator('[data-main-tab=map]').click()
        if page.locator('#onbX').is_visible():
            page.locator('#onbX').click()
        page.locator('#q').click()
        page.locator('.speciesDirectory [data-fishdex]').click()
        page.locator('#fpQ').fill('갈치')
        page.locator('#fpGrid .fpCard').first.click()
        check('오프라인 단일 HTML의 검색 첫 화면에서 도감 열기',
              page.locator('#speciesName').inner_text() == '갈치'
              and page.locator('#speciesSheet').is_visible() and not requests)
        image = wait_photo(page)
        check('오프라인 단일 HTML file://에서 내장 사진 디코딩', image.is_visible()
              and image.get_attribute('src').startswith('data:image/jpeg;base64,'))
        page.locator('#speciesClose').click()
        page.locator('#fishPickClose').click()   # 도감에서 연 카드는 닫으면 목록으로 돌아온다
        open_spot(page, '구미동방파제', 'namhae-gumidong')
        page.locator('#fishingTargets').get_by_role('button', name='갈치').click()
        check('임베드 자료로 어종 파일 통신 없이 열림', page.locator('#speciesSheet').is_visible() and not requests)
        check('페이지 스크립트 오류 없음', not errors, errors)
        browser.close()
    print(f'결과 {sum(RESULTS)}/{len(RESULTS)}')


if __name__ == '__main__':
    main()
