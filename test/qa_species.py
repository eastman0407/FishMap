"""어종 카드의 낚시 안내·검색·오프라인 경로와 화면 크기를 확인한다."""
import json
import subprocess
import sys

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR, ROOT


CATALOG = json.loads((QA_DIR / 'species.json').read_text(encoding='utf-8'))
GALCHI = next(card for card in CATALOG['species'] if card['id'] == 'galchi')
LABELS = dict(season='철·시간', tide='물때', spot='포인트', gear='채비', reg='규제')
SHOTS = QA_DIR / 'shots'
SHOTS.mkdir(exist_ok=True)
RESULTS = []


def check(label, condition, detail=''):
    RESULTS.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def open_map(browser, errors, mode='assets'):
    page = browser.new_page(viewport={'width': 360, 'height': 800},
                            reduced_motion='reduce', color_scheme='dark')
    page.set_default_timeout(8000)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("localStorage.setItem('onbSeen','1')")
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
      clipped: rects.some(rect => rect.right > bounds.right + 1)
    };
  }));
  const targets = [...sheet.querySelectorAll('button,a')].filter(el=>el.getClientRects().length);
  return {
    lines, overflow: sheet.scrollWidth - sheet.clientWidth,
    touch: Math.min(...targets.map(el=>Math.min(el.offsetWidth,el.offsetHeight)))
  };
}"""

CONTRAST = """() => {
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
  return Math.min(...[...document.querySelectorAll(
    '#speciesName,#speciesAliases,#speciesLines dt,#speciesLines p,#speciesSourcesToggle,#speciesSources a,#speciesSources small,#speciesUpdated'
  )].map(contrast));
}"""


def main():
    errors = []
    with sync_playwright() as playwright:
        browser = launch_chromium(playwright)
        page = open_map(browser, errors)
        sheet = page.locator('#speciesSheet')
        toggle = sheet.locator('#speciesSourcesToggle')
        sources = sheet.locator('#speciesSources')
        open_spot(page, '구미동방파제', 'namhae-gumidong')
        chip = page.locator('#fishingTargets').get_by_role('button', name='갈치', exact=True)
        chip_size = chip.bounding_box()
        chip.click()
        check('갈치 칩으로 시트 열기', sheet.is_visible() and sheet.locator('#speciesName').inner_text() == '갈치')
        rows = sheet.locator('#speciesLines > div').evaluate_all(
            "rows=>rows.map(r=>[r.querySelector('dt').textContent,[...r.querySelectorAll('dd p')].map(p=>p.textContent)])")
        check('요령 다섯 라벨과 문장이 자료와 일치',
              rows == [[label, GALCHI['lines'][key]] for key, label in LABELS.items()])
        check('별칭과 자료 갱신일', sheet.locator('#speciesAliases').inner_text() == '다른 이름: 칼치, 풀치'
              and sheet.locator('#speciesUpdated').inner_text() == f"자료 갱신 {CATALOG['updated']} · 오프라인에서도 열려요")
        check('근거 자료는 처음 접힘', sources.is_hidden() and toggle.get_attribute('aria-expanded') == 'false')
        toggle.click()
        links = sources.locator('a').evaluate_all(
            "links=>links.map(a=>[a.firstChild.textContent,a.getAttribute('href'),a.querySelector('small').textContent,a.target])")
        check('근거 자료 펼침과 새 창 링크', sources.is_visible() and toggle.get_attribute('aria-expanded') == 'true'
              and links == [[s['title'], s['url'], f"{s['kind']} · {s['outlet']}", '_blank'] for s in GALCHI['sources']])
        check('칩·카드·출처 터치 크기 44px 이상',
              min(chip_size['width'], chip_size['height'], page.evaluate(MEASURE)['touch']) >= 44)
        for theme in ('dark', 'light'):
            page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
            contrast = page.evaluate(CONTRAST)
            check(f'{theme} 모드 글자 대비 4.5:1 이상', contrast >= 4.5, f'{contrast:.2f}:1')
        toggle.click()
        sheet.locator('.pbox').screenshot(path=SHOTS / 'species-360-light.png')
        toggle.click()
        page.evaluate("document.documentElement.dataset.theme='dark'")
        sheet.locator('#speciesClose').focus()
        page.keyboard.press('Shift+Tab')
        check('시트 안에서 키보드 포커스 순환', focused(sources.locator('a').last))
        page.keyboard.press('Tab')
        sheet.locator('#speciesClose').click()
        check('닫기 단추가 갈치 칩으로 포커스 복귀', sheet.is_hidden() and focused(chip))
        chip.click()
        check('뒤로가기 한 번은 어종 카드만 닫음', page.evaluate('window.__onBack()') and sheet.is_hidden()
              and page.locator('#fishingPanel').is_visible() and focused(chip))
        page.locator('#fishingClose').click()
        open_spot(page, '팔포항', 'sacheon-palpo')
        mullet = page.locator('#fishingTargets li').filter(has_text='숭어')
        check('자료 없는 숭어는 글자 칩', mullet.inner_text() == '숭어' and mullet.locator('button').count() == 0)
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
        for entry in CATALOG['species']:
            search(page, entry['name'])
            page.locator(f'#results button[data-species="{entry["id"]}"]').click()
            for (width, scale), samples in geometry.items():
                page.set_viewport_size({'width': width, 'height': 800})
                page.evaluate("scale=>document.documentElement.style.setProperty('--fs',scale)", scale)
                measured = page.evaluate(MEASURE)
                samples.append(measured)
                if width == 360:
                    for line in measured['lines']:
                        if line['rows'] > 1:
                            print(f"꺾임 {width}px/{scale:.0%} {entry['name']} · {line['label']} · {line['sentence']}")
                    if entry == GALCHI:
                        sheet.locator('.pbox').screenshot(path=SHOTS / f'species-360-{scale:.0%}.png')
                        if scale == 1.6:
                            sheet.locator('#speciesUpdated').scroll_into_view_if_needed()
                            sheet.locator('.pbox').screenshot(path=SHOTS / 'species-360-160-bottom.png')
            sheet.locator('#speciesClose').click()
        for (width, scale), samples in geometry.items():
            lines = [line for sample in samples for line in sample['lines']]
            wraps = sum(line['rows'] > 1 for line in lines)
            touch = min(sample['touch'] for sample in samples)
            overflow = max(sample['overflow'] for sample in samples)
            detail = f'한 줄 {len(lines)-wraps}/{len(lines)}, 터치 {touch}px, 가로 넘침 {overflow}px'
            check(f'{width}px / {scale:.0%} 짧은 문장 한 줄·잘림 없음·터치',
                  lines and touch >= 44 and overflow == 0 and all(
                      not line['clipped'] and (line['rows'] == 1 or not line['fits']) for line in lines), detail)
        page.close()

        page = open_map(browser, errors, mode='missing')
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
        page.locator('[data-main-tab=map]').click()
        if page.locator('#onbX').is_visible():
            page.locator('#onbX').click()
        open_spot(page, '구미동방파제', 'namhae-gumidong')
        page.locator('#fishingTargets').get_by_role('button', name='갈치').click()
        check('임베드 자료로 어종 파일 통신 없이 열림', page.locator('#speciesSheet').is_visible() and not requests)
        check('페이지 스크립트 오류 없음', not errors, errors)
        browser.close()
    print(f'결과 {sum(RESULTS)}/{len(RESULTS)}')


if __name__ == '__main__':
    main()
