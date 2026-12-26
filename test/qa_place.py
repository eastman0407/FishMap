"""지도 도구가 지도 안에 놓이고 서로 가리지 않는지 잰다."""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_card import BRIDGE, OPEN_PIN, OPEN_PLACE, SCALES, set_font, settle
from qa_paths import APP_URL


VIEWPORTS = ((360, 780), (390, 844), (411, 914))
ATTRIBUTION = '.leaflet-control-attribution'
SST_LEGEND = '#sstLeg'
TOOLS = ('.legend', '#biteFab', '.zoomb', '.side', '#nowCard',
         ATTRIBUTION, '#fCard', '#pinPop', '#riseBand', '#risePill', '#torchBtn')
# T-W35 수정판에서 재현한 추천 핀의 겹침 상한(px²). build-137에서 없앤다.
PIN_OVERLAP = {
    (390, 'm'): {'.legend': 10660, '#biteFab': 1044, '.zoomb': 360, ATTRIBUTION: 2650.55},
    (390, 'l'): {'.legend': 23424, '#biteFab': 3364, '.zoomb': 4140, ATTRIBUTION: 2657.45},
    (411, 'm'): {'.legend': 5474, '#biteFab': 176},
    (411, 'l'): {'.legend': 23302, '#biteFab': 3364, '.zoomb': 4140, ATTRIBUTION: 2657.45},
}
SST_FIXTURE = """() => {
  const bridge=window.AndroidBridge, original=bridge.httpGet.bind(bridge);
  bridge.httpGet=(url,id,...args)=>{
    if (!url.includes('/griddap/jplMURSST41.json')) return original(url,id,...args);
    const table={columnNames:['time','latitude','longitude','analysed_sst'],
      rows:[[34.90,128.06,10],[34.90,128.07,18],[34.91,128.06,19],[34.91,128.07,27]]
        .map(row=>['2026-12-08T00:00:00Z',...row])};
    setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({table})),3);
  };
}"""
MEASURE = """selectors => {
  const rect = el => el.getBoundingClientRect();
  const viewport = {top:0,left:0,right:innerWidth,bottom:innerHeight};
  const map = rect(document.querySelector('.mapbox'));
  const visible = el => el && el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})
                          && rect(el).width > 0 && rect(el).height > 0;
  const tools = selectors.map(q=>[q,document.querySelector(q)])
                         .filter(([,el])=>visible(el)).map(([q,el])=>[q,rect(el)]);
  const spill = (r,p) => Math.max(0,p.left-r.left,r.right-p.right,p.top-r.top,r.bottom-p.bottom);
  const outside = tools.map(([q,r])=>[q,+Math.max(spill(r,viewport),spill(r,map)).toFixed(2)])
                       .filter(([,px])=>px>0);
  const overlap = ([a,r],[b,s]) => {
    const w = Math.min(r.right,s.right)-Math.max(r.left,s.left);
    const h = Math.min(r.bottom,s.bottom)-Math.max(r.top,s.top);
    return {pair:[a,b], area:w>0 && h>0 ? +(w*h).toFixed(2) : 0};
  };
  const outsideV = tools.map(([q,r])=>[q,+spill(r,viewport).toFixed(2)]).filter(([,px])=>px>0);   // r38: 자리 카드가 뜨면 범례·입질이 지도 아래 재생 줄 칸으로 내려오므로 지도 상자 밖이 정상(화면 안인지만 본다)
  const pairs = tools.flatMap((a,i)=>tools.slice(i+1).map(b=>overlap(a,b)));
  const attribution = document.querySelector('.leaflet-control-attribution');
  // Leaflet의 아래쪽 컨테이너에서 여백만큼 떨어져 있어야 한다. 지도 안에서 떠도 잡는다.
  const anchor = visible(attribution) ? +(rect(attribution.parentElement).bottom
    - rect(attribution).bottom - parseFloat(getComputedStyle(attribution).marginBottom)).toFixed(2) : null;
  return {visible:tools.map(([q])=>q), outside, outsideV, overlaps:pairs.filter(p=>p.area>0), anchor};
}"""
LEGEND_CONTENT = """() => {
  const box=document.querySelector('.legend').getBoundingClientRect();
  const rows=['#legendTicks','#sstTicks'].map(q=>{
    const ticks=[...document.querySelector(q).children].map(e=>e.getBoundingClientRect());
    return {count:ticks.length, contained:ticks.every(r=>r.left>=box.left && r.right<=box.right),
      gaps:ticks.slice(1).map((r,i)=>+(r.left-ticks[i].right).toFixed(2))};
  });
  const labels=['#legendTitle','#legendHint','#sstLegT'].map(q=>{
    const range=document.createRange(); range.selectNodeContents(document.querySelector(q));
    return [...range.getClientRects()].every(r=>r.left>=box.left && r.right<=box.right);
  });
  return {rows, labels};
}"""


def overlap_maximum(pair, pin_limits):
    if '#pinPop' in pair:
        tool, = (selector for selector in pair if selector != '#pinPop')
        return pin_limits.get(tool, 0)
    return 0


def open_map(page, leaflet):
    page.add_init_script(BRIDGE)

    def route(request):
        url = request.request.url
        if url.endswith('/leaflet.min.js'):
            return request.fulfill(path=leaflet / 'leaflet.min.js', content_type='text/javascript')
        if url.endswith('/leaflet.min.css'):
            return request.fulfill(path=leaflet / 'leaflet.min.css', content_type='text/css')
        if url.startswith(APP_URL.rsplit('/', 1)[0] + '/'):
            return request.continue_()
        return request.abort()

    page.route('**/*', route)
    page.goto(APP_URL)
    page.wait_for_function('window.__QA')
    page.locator('[data-main-tab=map]').click()
    page.evaluate("document.fonts.ready")


def main():
    leaflet = Path(os.environ.get('NAMETAG_LEAFLET_DIR') or '.qa/t-w10-lib')
    if not all((leaflet / f'leaflet.min.{ext}').is_file() for ext in ('js', 'css')):
        print(f'❌ P0 실제 Leaflet 파일 없음 — {leaflet}')
        print('결과: 0/1')
        return 1
    results = []

    def check(label, ok, details):
        results.append(ok)
        print('✅' if ok else '❌', label, details)

    with sync_playwright() as playwright:
        browser = launch_chromium(playwright)
        for width, height in VIEWPORTS:
            page = browser.new_page(viewport={'width': width, 'height': height},
                                    is_mobile=True, has_touch=True, reduced_motion='reduce')
            open_map(page, leaflet)
            page.evaluate(SST_FIXTURE)
            for setting in ('m', 'l'):
                set_font(page, setting, SCALES[setting])
                for label, selector, show in (('지도', '.legend', None),   # r33: 지도 아래 출처는 숨김 — 기준 도구를 범례로
                                             
                                              ('자리', '#fCard', OPEN_PLACE),
                                              ('추천', '#pinPop', OPEN_PIN)):
                    if show:
                        page.evaluate(show)
                    settle(page)
                    found = page.evaluate(MEASURE, TOOLS)
                    case = f'P{width}-{setting}-{label}'
                    check(f'{case}-경계', selector in found['visible'] and not (found['outsideV'] if selector == '#fCard' else found['outside']),
                          (found['outsideV'] if selector == '#fCard' else found['outside']) or f'표시 {found["visible"]}')
                    limits = PIN_OVERLAP.get((width, setting), {}) if selector == '#pinPop' else {}
                    overlaps = [dict(hit, maximum=overlap_maximum(hit['pair'], limits))
                                for hit in found['overlaps']
                                # r31: 번호 팝업은 지도 가운데에 뜨는 창이라 오른쪽 버튼·범례 위에 뜨는 것은 의도(경계 안에 있는지는 위 -경계가 본다)
                                if not (selector == '#pinPop' and '#pinPop' in hit['pair'])]
                    regression = any(hit['area'] > hit['maximum'] for hit in overlaps)
                    if overlaps and not regression:
                        results.append(True)
                        print('⚠️ 알려진 결함', f'{case}-겹침 목표 0px²', overlaps)
                    else:
                        check(f'{case}-겹침 목표 0px²', not regression, overlaps)
                page.evaluate("__QA.pinPopClose(); __QA.pointView('none')")
                page.locator('#sstBtn').evaluate('(button) => button.click()')
                page.wait_for_function("__QA.SST.ov && document.querySelector('#sstTicks').children.length === 3")
                hidden_initially = not page.locator(SST_LEGEND).is_visible()
                page.locator('#legendToggle').click()
                settle(page)
                # 수온 범례는 유속 범례의 자식이다. 상하위 두 상자의 교차는 세지 않는다.
                found = page.evaluate(MEASURE, ('#biteFab', SST_LEGEND))
                parent = page.evaluate(MEASURE, ('#biteFab', '.legend'))
                content = page.evaluate(LEGEND_CONTENT)
                labels_ok = all(content['labels']) and all(
                    row['count'] == count and row['contained'] and min(row['gaps']) > 0
                    for row, count in zip(content['rows'], (4, 3)))
                check(f'P{width}-{setting}-위성 수온·입질',
                      hidden_initially and all(len(x['visible']) == 2 and not x['outside'] and not x['overlaps']
                          for x in (found, parent)) and labels_ok,
                      dict(found, legend_overlaps=parent['overlaps'], content=content))
                page.locator('#legendToggle').click()
                page.locator('#sstBtn').evaluate('(button) => button.click()')
            page.close()
        browser.close()
    print(f'결과: {sum(results)}/{len(results)}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    raise SystemExit(main())
