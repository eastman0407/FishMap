# r33 시험: 시작(로딩) 화면 — 출처 한 줄 · 지금 열기 없음 · 막대는 한 번 차오르고 멈춤(뒤로 안 감) · 지도 아래 출처는 숨김
import re, sys, pathlib
sys.path.insert(0, 'test')
from qa_browser import launch_chromium
from playwright.sync_api import sync_playwright

HTML = pathlib.Path('app/src/main/assets/index.html').read_text(encoding='utf-8')
STYLES = ''.join(re.findall(r'<style[^>]*>.*?</style>', HTML, re.S))
BOOT = re.search(r'<div id="boot".*?</div></div></div>|<div id="boot".*?</p></div>', HTML, re.S).group(0)
res = []
def check(label, ok, details=''):
    res.append(bool(ok)); print('✅' if ok else '❌', label, details)

with sync_playwright() as p:
    br = launch_chromium(p)
    for w, fs in ((360, 1), (360, 1.3), (411, 1.3)):
        pg = br.new_page(viewport={'width': w, 'height': 780})
        pg.set_content(f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{STYLES}</head><body style="--fs:{fs}">{BOOT}</body></html>')
        pg.wait_for_timeout(300)
        info = pg.evaluate("""() => {
          const c=document.querySelector('#boot .bCredit'), r=c.getBoundingClientRect(), b=document.querySelector('#boot').getBoundingClientRect();
          const cs=getComputedStyle(c), lh=parseFloat(cs.lineHeight), pad=parseFloat(cs.paddingTop)+parseFloat(cs.borderTopWidth);
          const i=document.querySelector('#boot .bBar i.now'), a=getComputedStyle(i,'::after');
          return {text:[...c.children].map(e=>e.textContent).join('|'), lines:Math.round((r.height-pad)/lh), spanFit:[...c.children].every(e=>e.scrollWidth<=e.clientWidth), fits:c.scrollWidth<=c.clientWidth, inView:r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,
                  font:getComputedStyle(c).fontSize, skip:!!document.querySelector('#bSkip,.bSkip'),
                  iter:a.animationIterationCount, dir:a.animationDirection,
                  gap:Math.round(r.top-document.querySelector('#boot .bWait').getBoundingClientRect().bottom)};
        }""")
        check(f'B1 {w}@{int(fs*100)}% 출처는 세 줄(줄마다 한 줄)·잘리지 않음·화면 안', info['lines']==3 and info['fits'] and info['spanFit'] and info['inView'], info)
        check(f'B2 {w}@{int(fs*100)}% 출처 글자(1줄 지도·날씨 / 2~3줄 낚시 자리) 11px', info['text']=='브이월드 · 국립해양조사원 · 기상청 · 국립수산과학원|해양수산부 · 해양경찰청 · 통영시|© OpenStreetMap contributors' and info['font']=='11px', info)
        check(f'B3 {w}@{int(fs*100)}% 지금 열기 단추 없음', not info['skip'])
        check(f'B4 {w}@{int(fs*100)}% 막대는 한 번 차오르고 멈춤(반복·왕복 없음)', info['iter']=='1' and info['dir']=='normal', info)
        check(f'B5 {w}@{int(fs*100)}% 진행 영역과 출처가 겹치지 않음', info['gap']>=8, info['gap'])
        pg.close()
    pg = br.new_page(viewport={'width': 360, 'height': 780}, reduced_motion='reduce')
    pg.set_content(f'<!doctype html><html><head><meta charset="utf-8">{STYLES}</head><body>{BOOT}</body></html>')
    check('B6 움직임 줄이기: 막대 정지', pg.evaluate("getComputedStyle(document.querySelector('#boot .bBar i.now'),'::after').animationName")=='none')
    check('B7 지도 아래 출처 칸은 숨김(#mapCredits display:none)', re.search(r'#mapCredits\{display:none', HTML) is not None)
    # 설정의 '자료 출처' 항목: 모든 출처 이름이 있고 큰 글씨·좁은 폭에서도 가로로 넘치지 않는다
    BOX = re.search(r'<details id="creditsBox".*?</details>', HTML, re.S).group(0)
    for w, fs in ((360, 1.3), (411, 1)):
        pg = br.new_page(viewport={'width': w, 'height': 780})
        pg.set_content(f'<!doctype html><html><head><meta charset="utf-8">{STYLES}</head><body style="--fs:{fs};padding:16px">{BOX}</body></html>')
        pg.evaluate("document.querySelector('#creditsBox').open=true")
        info = pg.evaluate("""() => { const b=document.querySelector('#creditsBox'), r=b.getBoundingClientRect();
          return {text:b.textContent.replace(/\\s+/g,' '), over:b.scrollWidth>b.clientWidth||r.right>innerWidth}; }""")
        names = ('브이월드', 'Esri', 'OpenStreetMap', 'Leaflet', '국립해양조사원', '기상청', '국립수산과학원', '해양수산부')
        check(f'B8 설정 자료 출처 {w}@{int(fs*100)}% 모든 출처 이름이 있고 넘치지 않음', all(n in info['text'] for n in names) and not info['over'], info)
        pg.close()
    br.close()
print(f'결과: {sum(res)}/{len(res)}')
