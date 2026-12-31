"""2026-12-31 통일: 워킹/선상 하나, 추천 날짜=지도 날짜, 날짜별=이번 주 보기, 저장 단추 하나."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
ok = fail = 0


def check(n, c, got=None):
    global ok, fail
    if c:
        ok += 1; print('✅', n)
    else:
        fail += 1; print('❌', n, got)


ON = "s=>[...document.querySelectorAll(s+' [aria-pressed=true]')].map(b=>b.innerText.trim())"
with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = browser.new_page(viewport=dict(width=390, height=844)); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:150]))
    open_page(page, today_point=True); page.set_default_timeout(15000); page.wait_for_timeout(900)
    page.evaluate("""()=>{const t=Date.now(); localStorage.setItem('fishmap.log.v1',JSON.stringify([
      {t:t-1e6,lat:34.92,lng:128.07,fish:'감성돔',way:'w'},{t:t-2e6,lat:34.93,lng:128.07,fish:'문어',way:'b'},{t:t-3e6,lat:34.91,lng:128.07,fish:'볼락'}]));}""")
    page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(500)
    page.locator('#todayWay [data-way=b]').click()
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(500)
    r = page.evaluate("()=>[[...document.querySelectorAll('#logList li[data-t]')].length, document.querySelector('#logList').textContent]")
    check('1 선상을 고르면 기록 목록도 선상', r[0] == 1 and '문어' in r[1], r)
    check('1 기록의 방법 단추도 선상', page.evaluate(ON, '#wayFlt') == ['선상'])
    page.locator('#wayFlt [data-way=""]').click()
    check('1 전체를 누르면 모두 보임', page.evaluate("()=>document.querySelectorAll('#logList li[data-t]').length") == 3)
    page.locator('#wayFlt [data-way=w]').click()
    page.locator('[data-main-tab=today]').click()
    check('1 기록에서 워킹을 누르면 오늘 화면도 워킹', page.evaluate(ON, '#todayWay') == ['워킹'])
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(500)
    page.evaluate("()=>document.querySelector('#weekRow .wday:nth-child(3)').click()"); page.wait_for_timeout(300)
    page.locator('#planBtn').click(); page.wait_for_timeout(700)
    check('1 추천 창에도 워킹', page.evaluate(ON, '#recWay') == ['워킹'])
    r = page.evaluate("()=>[document.querySelector('#recDay').value, document.querySelector('#favBtn'), !!document.querySelector('[data-tab=plan]')]")
    check('2 추천 날짜가 지도 날짜를 따름', r[0] == '2', r)
    check('3·4 날짜별 탭과 저장한 자리 단추가 없음', r[1] is None and r[2] is False, r)
    page.locator('#recWeek').click(); page.wait_for_timeout(1200)
    r = page.evaluate("()=>[document.querySelector('#weekPanel').classList.contains('show'), document.querySelector('#planPanel').classList.contains('show')]")
    check('3 날짜별 물때 보기는 이번 주 보기를 엶', r == [True, False], r)
    page.evaluate("()=>window.__onBack()"); page.locator('#mapFavBtn').click()
    check('4 저장 단추는 지도에서 열림', page.evaluate("()=>document.querySelector('#favPanel').classList.contains('show')"))
    check('오류 없음', not errs, errs[:3])
    print(f'결과 {ok}/{ok+fail}'); browser.close()
    if fail:
        raise SystemExit(1)
