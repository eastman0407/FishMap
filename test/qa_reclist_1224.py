"""낚시 중 '전체 기록 보기'에 이번 입질이 보이는지, 편집의 '목록'이 열린 것으로 보이는지 (2026-12-24)."""
import json
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium

exec(open('test/qa_redesign_map.py', encoding='utf-8').read().split('def map_geometry')[0])
OLD = [{'t': 1765000000000 + i * 3600000, 'lat': 34.9, 'lng': 128.0, 'name': '옛 자리', 'mul': '8물',
        'fish': '갑오징어', 'gear': '에깅'} for i in range(3)]

def edit(li):
    """펼친 카드의 [편집]을 누른다(접혀 있으면 먼저 펼친다)"""
    b = li.locator('[data-edit]')
    if not b.is_visible():
        li.locator('[data-more]').click()
    b.click()


with sync_playwright() as p:
    br = launch_chromium(p)
    page = br.new_page(viewport={'width': 360, 'height': 780})
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    open_page(page, today_point=True)
    page.evaluate("o=>{localStorage.setItem('fishmap.log.v1',JSON.stringify(o));localStorage.setItem('fishmap.fishflt.v1','[\"갑오징어\"]')}", OLD)
    page.evaluate("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")
    page.locator('[data-main-tab=today]').click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(800)
    page.locator('#fishBite').click()
    page.wait_for_timeout(900)
    page.locator('#fishRecentAll').click()
    page.wait_for_timeout(900)
    check('R1 어종 필터가 있어도 전체 기록에 이번 입질이 보임', page.locator('#logList>li').count() == 4)
    top = page.evaluate("document.querySelector('#logListRow').getBoundingClientRect().top")
    check('R2 요약이 아니라 기록 목록부터 보임', -2 <= top < 120, top)
    edit(page.locator('#logList>li').first)
    page.locator('#logList [data-extra]>summary').first.click()
    btn = page.locator('#logList .cbBtn').first
    off = btn.evaluate('e=>getComputedStyle(e).backgroundColor')
    btn.click()
    page.wait_for_timeout(400)
    look = page.evaluate("""()=>{const b=document.querySelector('#logList .cbBtn'), l=b.closest('.cb').querySelector('.cbList'), s=getComputedStyle(l);
      return [getComputedStyle(b).backgroundColor, b.textContent.trim(), s.borderTopWidth, l.querySelectorAll('[aria-selected=true]').length]}""")
    check('R3 열면 단추 색·글이 바뀌고 목록에 테두리와 고른 값 표시', look[0] != off and look[1] == '닫기' and look[2] == '2px' and look[3] == 1, look)
    btn.click()
    check('R4 다시 누르면 닫히고 글이 목록', btn.inner_text().strip() == '목록' and page.locator('#logList .cbList:visible').count() == 0)
    import re
    src = open('app/src/main/assets/index.html', encoding='utf-8').read()
    have = set(re.findall(r'(--[\w-]+)\s*:', src)) | set(re.findall(r"setProperty\(\s*'(--[\w-]+)'", src))
    lost = sorted({m for m in re.findall(r'var\(\s*(--[\w-]+)\s*\)', src) if m not in have})
    check('R6 대신할 값 없이 쓰는 색·간격 이름은 모두 정의돼 있음', not lost, lost)
    lost = page.evaluate("""()=>[...document.body.querySelectorAll('*')].filter(e=>{const at=e.hasAttribute('hidden'); e.setAttribute('hidden',''); const st=getComputedStyle(e), bad=st.display!=='none'&&st.visibility!=='hidden'; if(!at)e.removeAttribute('hidden'); return bad;}).map(e=>e.id||e.tagName)""")
    check('R7 어떤 요소든 hidden이면 보이지 않음', not lost, lost[:8])
    MANY = [{'t': 1700000000000 + i * 5400000, 'lat': 34.9, 'lng': 128.0, 'name': '자리', 'mul': '8물', 'fish': '우럭'} for i in range(600)]
    page.evaluate("o=>localStorage.setItem('fishmap.log.v1',JSON.stringify(o))", MANY)
    page.evaluate("document.querySelector('[data-main-tab=today]').click(); document.querySelector('[data-main-tab=record]').click()")
    page.wait_for_timeout(600)
    last = page.locator('#logList>li').last
    last.scroll_into_view_if_needed()
    edit(last)
    page.wait_for_timeout(300)
    check('R8 기록이 많으면 화면 밖 배치를 미루되 맨 끝 카드도 내려가 편집됨', page.evaluate("document.querySelector('#logList').classList.contains('long')")
          and last.locator('.edt input[type=text]').first.is_visible())
    check('R5 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
