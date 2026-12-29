"""지도의 시간 막대 위 날짜·시각을 눌러 정확히 고르기 (2026-12-28)."""
import os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    shot = lambda n: os.environ.get('SHOT') and page.screenshot(path=os.environ['SHOT'] + n + '.png')
    page.set_viewport_size({'width': 360, 'height': 740})
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(400)
    T = "()=>[__QA.VDAY.k,__QA.tMin()]"
    page.locator('#fcClose').click() if page.locator('#fcClose').count() else page.evaluate("()=>__QA.pointView('none')"); page.wait_for_timeout(500)
    b = page.locator('#timeGo').bounding_box(); s = page.locator('#slider').bounding_box()
    check('A1 날짜·시각은 44px 이상 눌린다', b['height'] >= 44, [b, s])
    hit = page.evaluate("()=>{const r=document.querySelector('#slider').getBoundingClientRect(); return document.elementFromPoint(r.left+r.width/2,r.top+r.height/2).id;}")
    check('A2 막대 가운데는 그대로 막대가 잡힌다', hit == 'slider', hit)
    shot('bar')
    start = page.evaluate(T)
    page.locator('#timeGo').click(); page.wait_for_timeout(300)
    n = [page.locator('#timeDay option').count(), page.locator('#timeHour option').count(), str(page.evaluate("document.querySelector('#timeDay').selectedIndex"))]
    check('A3 오늘부터 8일과 30분 단위가 나오고 지금 보는 날이 골라져 있다', n == [8, 48, '0'], n); shot('panel')
    page.locator('#timeDay').select_option(index=1); page.locator('#timeHour').select_option('330'); page.locator('#timeShow').click(); page.wait_for_timeout(300)
    check('B1 내일 05:30으로 간다', page.evaluate(T) == [0, 1770] and '05:30' in page.locator('#timeLabel').inner_text(), page.evaluate(T))
    page.locator('#timeGo').click(); page.wait_for_timeout(200)
    v = [str(page.evaluate("document.querySelector('#timeDay').selectedIndex")), page.locator('#timeHour').input_value()]
    check('B2 다시 열면 보던 날짜와 시각이 골라져 있다', v == ['1', '330'], v)
    page.locator('#timeDay').select_option(index=3); page.locator('#timeHour').select_option('1410'); page.locator('#timeShow').click(); page.wait_for_timeout(300)
    check('B3 사흘 뒤 23:30도 간다', page.evaluate(T) == [3, 3 * 1440 + 1410], page.evaluate(T))
    page.locator('#timeGo').click(); page.locator('#timeDay').select_option(index=0); page.locator('#timeHour').select_option('0'); page.locator('#timeShow').click(); page.wait_for_timeout(300)
    check('B4 앞날을 보다가 오늘 0시로 돌아온다', page.evaluate(T) == [0, 0], page.evaluate(T))
    page.locator('#nowBtn').click(); page.wait_for_timeout(300)
    check('B5 지금으로 돌아온다', abs(page.evaluate(T)[1] - start[1]) <= 10, [start, page.evaluate(T)])
    page.locator('#timeGo').click(); page.wait_for_timeout(200); page.locator('#timeClose').click(); page.wait_for_timeout(200)
    check('B6 닫으면 시각이 그대로다', not visible(page, '#timePanel') and abs(page.evaluate(T)[1] - start[1]) <= 10)
    far = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)); document.querySelector('#planBtn').click(); await w(200); document.querySelector('.ptabs [data-tab=week], .ptabs [data-tab=cal]')?.click(); await w(600);
      const all=[...document.querySelectorAll('#planPanel button')].filter(b=>/^\\s*\\d{1,2}/.test(b.textContent)&&!b.disabled); const i=all.findIndex(b=>b.getAttribute('aria-pressed')==='true'||b.classList.contains('on')||b.classList.contains('sel'));
      all[i+9].click(); await w(500); [...document.querySelectorAll('#planPanel button')].find(b=>b.textContent.trim()==='지도 보기').click(); await w(800); return [i, __QA.VDAY.k, __QA.tMin()]}""")
    page.locator('#timeGo').click(); page.wait_for_timeout(300)
    lab = page.evaluate("document.querySelector('#timeDay').selectedOptions[0].textContent")
    page.locator('#timeShow').click(); page.wait_for_timeout(400)
    after = page.evaluate(T)
    check('B7 8일보다 뒤 날짜를 보다가 그대로 눌러도 날짜가 안 바뀐다', far[1] >= 8 and after[0] == far[1], [far, lab, after])
    page.locator('#nowBtn').click(); page.wait_for_timeout(300)
    page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()"); page.set_viewport_size({'width': 320, 'height': 640}); page.wait_for_timeout(300); shot('bar_l')
    page.locator('#timeGo').click(); page.wait_for_timeout(300); shot('panel_l')
    box = page.evaluate("()=>[...document.querySelectorAll('#timePanel select,#timePanel button')].map(e=>e.getBoundingClientRect()).every(r=>r.left>=0&&r.right<=innerWidth&&r.height>=44)")
    check('C1 320px 큰 글씨에서도 화면 안에 있다', box)
    cut = page.evaluate("()=>[...document.querySelectorAll('#timePanel select')].map(e=>{const c=getComputedStyle(e), k=document.createElement('canvas').getContext('2d'); k.font=c.fontWeight+' '+c.fontSize+' '+c.fontFamily; const w=Math.max(...[...e.options].map(o=>k.measureText(o.text.trim()).width)); return [Math.round(w),Math.round(e.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight)-18)];}).filter(x=>x[0]>x[1])")
    check('C2 큰 글씨에서도 날짜와 시각이 잘리지 않는다', not cut, cut)
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
