"""기록 탭(r13): 0건 안내 카드 · 입질 N번 머리말 · 카드 3칸+자세히 · 데이터 옮기기 시트 시험 (2026-12-14)."""
import sys, json
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

BASE = int(datetime.fromisoformat('2026-12-08T10:00:00+09:00').timestamp() * 1000)
def rec(days, h, name, fish, mul, phase, rg, sp, dir_):
    return dict(t=BASE - days * 86400000 - (10 - h) * 3600000, name=name, lat=34.92, lng=128.07, fish=fish, memo='', mul=mul,
                phase=phase, rg=rg, sp=sp, dir=dir_, wind=3.6, wdir='북풍', wt=14.2, pa=1018, wav=0.5)
LOG = [rec(1, 6, '삼천포 대방', '갑오징어', '열두물', '중들물', 2.4, 1.2, '북동'),
       rec(3, 17, '사천 선구동 방파제', '', '여덟물', '초날물', 1.9, 0.8, '남서'),
       rec(6, 5, '삼천포 대방', '쭈꾸미', '열한물', '막들물', 2.6, 1.5, '동')]
CSV_HEAD = '"날짜","시각","장소","위도","경도","음력","물때","들물/날물","조차(m)","유속(m/s)","유향","바람(m/s)","풍향","어종","메모"'
CSV = CSV_HEAD + '\n"2026-11-11","00:58","삼천포항 동물양장","34.926312","128.069188","3","열물","","","","","","","문어","사진 기록"\n' \
      '"2026-11-14","23:21","신수도 선착장 옆","34.926562","128.065438","6","열셋물","","","","","","","갑오징어","사진 기록"'

def open_record(browser, width=390, big=False, log=None):
    page = page_for(browser, True)
    page.set_viewport_size({'width': width, 'height': 844}); page.wait_for_timeout(600)
    if log is not None: page.evaluate("(l)=>localStorage.setItem('fishmap.log.v1',JSON.stringify(l))", log)
    page.reload(); page.wait_for_timeout(1200)
    if big: page.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()')
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(700)
    return page

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errs = []
    # ── 기록 0건 ──
    page = open_record(browser, 390, False, [])
    page.on('pageerror', lambda e: errs.append(str(e)))
    vis = lambda sel: page.locator(sel).is_visible()
    check('R1 0건: 안내 카드가 보이고 건수·목록·통계·지도표시는 없음',
          vis('#logGuide') and not any(vis(s) for s in ('#logHead', '#logListHead', '#logInsight', '#logPinRow')))
    b = page.locator('#logToToday').bounding_box()
    check('R2 0건: 오늘 탭으로 단추가 48px 이상, 카드 폭을 채움', b['height'] >= 48 and b['width'] >= 300, b)
    check('R3 제목줄 오른쪽에 데이터 옮기기 단추(44px 이상)', page.evaluate("""()=>{const t=document.querySelector('#recordTitle').getBoundingClientRect(),b=document.querySelector('#dataMove').getBoundingClientRect();
      return b.height>=44&&b.right>innerWidth-24&&Math.abs((b.top+b.height/2)-(t.top+t.height/2))<8}"""))
    page.locator('#dataMove').click(); page.wait_for_timeout(300)
    check('R4 0건 시트: 저장하기는 숨고 불러오기·붙여넣기는 남음, 없다는 안내',
          not vis('#movePanel #logCsv') and vis('#movePanel #logImp') and vis('#moveEmpty') and vis('#movePanel #logPasteSum'))
    check('R5 시트는 뒤로가기로 닫힘', back(page) and not page.locator('#movePanel').evaluate("e=>e.classList.contains('show')") and active(page) == '기록')
    page.locator('#logToToday').click(); page.wait_for_timeout(500)
    check('R6 오늘 탭으로 단추는 오늘 탭으로 이동', active(page) == '오늘')
    # ── 시트에서 가져오기 ──
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(500)
    page.locator('#dataMove').click(); page.wait_for_timeout(300)
    page.locator('#logPasteSum').click(); page.locator('#logPasteBox').fill(CSV)
    page.locator('#logPaste').click(); page.wait_for_timeout(600)
    n = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]').length")
    check('R7 붙여넣어 가져오면 2건이 들어오고 시트가 닫히고 목록이 바로 보임',
          n == 2 and not page.locator('#movePanel').evaluate("e=>e.classList.contains('show')") and vis('#logHead') and not vis('#logGuide')
          and page.locator('#logCount').inner_text() == '잡은 기록 2건' and page.locator('#logList li').count() == 2 and not errs, [n, errs])
    page.locator('#dataMove').click(); page.wait_for_timeout(300)
    check('R8 기록이 생기면 시트에 저장하기가 나타남', vis('#movePanel #logCsv') and not vis('#moveEmpty'))
    page.close()
    # ── 기록 3건 ──
    for w, big in ((390, False), (360, True)):
        page = open_record(browser, w, big, LOG)
        vis = lambda sel: page.locator(sel).is_visible()
        check(f'R9[{w}] 머리말 입질 3번 + 안내 카드는 숨음', page.locator('#logCount').inner_text() == '잡은 기록 3건' and not vis('#logGuide') and '많이 잡은 물때' in page.locator('#logSum').inner_text())
        g = page.evaluate("""()=>{const l=document.querySelector('#logList li'),m=l.querySelector('.l2.main'),k=[...m.children].map(e=>e.getBoundingClientRect()),more=l.querySelector('.l2.more');
          return [k.length,Math.max(...k.map(r=>r.top))-Math.min(...k.map(r=>r.top)),getComputedStyle(more).display,l.querySelector('[data-more]').getAttribute('aria-expanded'),document.documentElement.scrollWidth-innerWidth,
                  l.querySelector('[data-more]').getBoundingClientRect().height]}""")
        if big: check(f'R10[{w}·큰글씨] 카드 3칸이 한 열로 쌓임', g[0] == 3 and g[1] > 20, g)
        else:   check(f'R10[{w}] 카드 3칸이 한 줄', g[0] == 3 and g[1] <= 2, g)
        check(f'R11[{w}] 자세히는 처음에 접혀 있고 누르기 44px 이상, 가로 넘침 없음', g[2] == 'none' and g[3] == 'false' and g[5] >= 44 and g[4] <= 0, g)
        page.locator('#logList li').first.locator('[data-more]').click(); page.wait_for_timeout(250)
        o = page.evaluate("""()=>{const l=document.querySelector('#logList li'),b=l.querySelector('[data-more]');return [b.getAttribute('aria-expanded'),getComputedStyle(l.querySelector('.l2.more')).display,b.getAttribute('aria-label'),l.querySelector('.l2.more').textContent.includes('바람')]}""")
        check(f'R12[{w}] 자세히를 누르면 펼쳐지고 aria-expanded=true, 나머지 칸(바람 등) 보임', o[0] == 'true' and o[1] != 'none' and '접기' in o[2] and o[3], o)
        page.locator('#logList li').first.locator('[data-more]').click(); page.wait_for_timeout(200)
        check(f'R13[{w}] 한 번 더 누르면 접힘', page.locator('#logList li').first.locator('[data-more]').get_attribute('aria-expanded') == 'false')
        order = page.evaluate("""()=>['#logHead','.insTabs','#wayFlt','#fishFlt','#logList','#logPinRow'].map(s=>document.querySelector(s).getBoundingClientRect().top)""")
        check(f'R14[{w}] 순서: 머리말 → 보기 탭 → 방법 → 어종 → 기록 → 지도 표시', order == sorted(order), order)
        page.close()
    check('R15 페이지 오류 없음', not errs, errs)
    print(f'결과: {sum(results)}/{len(results)}')
    browser.close()
raise SystemExit(0 if all(results) else 1)
