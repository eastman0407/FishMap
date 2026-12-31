"""오늘 탭으로 돌아가기 단추 · 승부 띠 글자/빗금 · 날씨 한 줄 시험 (2026-12-14)."""
import sys
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = page_for(browser, True)
    page.wait_for_timeout(1500)
    page.locator('[data-main-tab=map]').click()
    page.wait_for_timeout(700)
    check('B1 지도 탭을 직접 눌러 들어오면 단추가 안 보임', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.locator('[data-main-tab=today]').click()
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#todayPage').scrollTop=180")
    top0 = page.evaluate("document.querySelector('#todayPage').scrollTop")
    page.locator('#todayOpenMap').click()
    page.wait_for_timeout(100)
    check('B2 넘어온 직후에는 숨어 있다가', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.wait_for_timeout(700)
    geo = page.evaluate("""()=>{const b=document.querySelector('#backToday'),c=document.querySelector('.crosshair').getBoundingClientRect(),r=b.getBoundingClientRect();
      return [b.classList.contains('show'),Math.round(r.left+r.width/2-c.left),Math.round(c.top-(r.top+r.height/2)),Math.round(r.height),Math.round(r.width),b.getAttribute('aria-label'),getComputedStyle(b).visibility]}""")
    check('B3 250ms 뒤 십자 위 56px에 높이 48 이상·96 이상으로 나타남', geo[0] and abs(geo[1]) <= 6 and abs(geo[2]-56) <= 3 and geo[3] >= 48 and geo[4] >= 96 and geo[5] == '오늘 탭으로 돌아가기' and geo[6] == 'visible', geo)
    page.evaluate("_map.fire('movestart')")
    check('B4 지도가 움직이기 시작하면 바로 숨음', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.wait_for_timeout(600)
    check('B5 움직임이 끝나기 전에는 계속 숨음', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.evaluate("_map.fire('moveend')")
    page.wait_for_timeout(150)
    check('B6 멈춘 직후 150ms에는 아직 안 보임(250ms 대기)', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.wait_for_timeout(400)
    check('B7 멈춘 뒤 다시 나타남', page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.locator('#backToday').click()
    page.wait_for_timeout(700)
    check('B8 누르면 오늘 탭으로 돌아오고 스크롤 위치가 남음', active(page) == '오늘' and abs(page.evaluate("document.querySelector('#todayPage').scrollTop") - top0) <= 2, page.evaluate("document.querySelector('#todayPage').scrollTop"))
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(700)
    check('B9 돌아온 뒤 지도 탭으로 다시 가도 단추는 없음', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    # 겹침: 핀 팝업이 단추 자리를 덮으면 숨음
    page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(300)
    page.locator('#todayOpenMap').click(); page.wait_for_timeout(700)
    page.evaluate("""()=>{const p=document.querySelector('#fCard'); const b=document.querySelector('#backToday').getBoundingClientRect();
      p.classList.add('show'); p.style.cssText='display:block;position:fixed;left:'+b.left+'px;top:'+b.top+'px;width:'+b.width+'px;height:'+b.height+'px';}""")
    page.wait_for_timeout(900)
    check('B10 자리 카드가 단추 자리를 덮으면 단추는 숨음', not page.locator('#backToday').evaluate("e=>e.classList.contains('show')"))
    page.close()

    for width in (390, 360):
        page = page_for(browser, True); page.set_viewport_size({'width': width, 'height': 844}); page.wait_for_timeout(1500)
        s = page.evaluate("""()=>{const v=document.querySelector('.todayPlot svg'),t=v.querySelector('.bandText'),h=v.querySelector('.bandHatch');
          const px=+v.dataset.bw*v.getBoundingClientRect().width/320;
          return [Math.round(px),!!v.dataset.wide,getComputedStyle(t).display,getComputedStyle(h).display,document.querySelector('.todayPlot figcaption').innerText,document.querySelector('.todayPlot').getAttribute('aria-label')]}""")
        ok = (s[1] and s[2] != 'none' and s[3] == 'none' and '승부시간' not in s[4]) if s[0] >= 40 else (not s[1] and s[2] == 'none' and s[3] != 'none' and '승부시간' in s[4])
        check(f'W{width} 승부 띠 {s[0]}px: 40px 이상이면 \'승부!\', 아니면 빗금+설명', ok and '승부시간 07:30부터 10:30까지' in s[5], s)
        w = page.evaluate("""()=>{const dl=document.querySelector('.todayWeather:not(.fishConditions)'),k=[...dl.children].map(e=>e.getBoundingClientRect());
          return [getComputedStyle(dl).display,Math.max(...k.map(r=>r.top))-Math.min(...k.map(r=>r.top)),dl.getBoundingClientRect().height,[...dl.children].every(e=>e.scrollWidth<=e.clientWidth+1),[...dl.querySelectorAll('dd')].map(e=>e.innerText).join('|')]}""")
        check(f'W{width} 바람·파도·수온이 한 줄(높이 <=56, 넘침 없음)', w[0] == 'flex' and w[1] <= 2 and w[2] <= 56 and w[3], w)
        page.close()
    page = page_for(browser, True); page.wait_for_timeout(800)
    page.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()'); page.wait_for_timeout(500)
    g = page.evaluate("getComputedStyle(document.querySelector('.todayWeather:not(.fishConditions)')).display")
    check('W130 글자 큼에서는 세 칸(grid)으로 돌아감', g == 'grid', g)
    page.close()
    print(f'결과: {sum(results)}/{len(results)}')
