"""설정 '내 채비로 계산'과 낚시 중 '봉돌이 밀려요' (2026-12-29)."""
import base64
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
NOW = "()=>[document.querySelector('#redKn').value, document.querySelector('.legend').textContent.replace(/\\s+/g,' '), document.querySelector('#redAll').textContent]"
OUT = "()=>document.querySelector('#rigOut').textContent"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 390, 'height': 780}); page.wait_for_selector('#todayCurve polyline')
    def settings():
        page.evaluate("()=>{[...document.querySelectorAll('button')].find(b=>b.offsetParent&&b.textContent.trim()==='설정').click()}"); page.wait_for_timeout(600)
    def close():
        page.evaluate("()=>document.querySelectorAll('.panel.show').forEach(x=>x.classList.remove('show'))"); page.wait_for_timeout(300)
    def rig(ho, depth, line):
        for sel, v in (('#rigHo', ho), ('#rigDepth', depth), ('#rigLine', line)): page.locator(sel).select_option(str(v))
        page.wait_for_timeout(200)
        return page.evaluate(OUT)
    settings()
    r = page.evaluate(OUT)
    check('R1 처음값 30호·20m·합사 2호 ≈ 0.80 m/s 계산값', '0.80 m/s' in r and '계산값' in r, r)
    a, b, c, d = rig(100, 20, 2), rig(30, 50, 2), rig(30, 20, 4), rig(30, 20, 1)
    num = lambda t: float(__import__('re').search(r'([0-9.]+) m/s', t).group(1))
    check('R2 무거우면 더, 깊거나 줄이 굵으면 덜 버틴다', num(a) > 0.8 > num(b) and num(c) < 0.8 < num(d), [a, b, c, d])
    r = rig(3, 50, 6)
    check('R3 설정 범위 밖이면 그렇게 알린다', '범위 밖이라 0.62 m/s' in r, r)
    rig(100, 20, 2); page.locator('#rigUse').click(); page.wait_for_timeout(300); n = page.evaluate(NOW)
    check('R4 정하면 설정값·지도 색 띠 끝·환산 줄이 함께 바뀐다', n[0] == f'{num(a):.2f}' and (n[0] + '+') in n[1] and n[2].startswith(n[0]) and '쓰고 있어요' in page.locator('#rigUse').inner_text(), [n, a])
    r = rig(100, 30, 2)
    check('R4b 다른 채비를 고르면 쓰고 있다는 표시가 풀린다', page.locator('#rigUse').inner_text() == '낚시 기준으로 쓰기')
    rig(100, 20, 2)
    page.locator('#redKn').fill('1.1'); page.locator('#redKn').blur(); page.wait_for_timeout(300)
    check('R5 직접 적으면 쓰고 있다는 표시가 풀린다', page.locator('#rigUse').inner_text() == '낚시 기준으로 쓰기')
    rig(30, 20, 2); page.locator('#currentDisplayUnit').select_option('kn'); page.wait_for_timeout(400)
    check('R6 단위를 바꾸면 계산값 단위도 바뀐다', '1.6 노트' in page.evaluate(OUT), page.evaluate(OUT))
    page.locator('#currentDisplayUnit').select_option('m/s'); page.locator('#rigUse').click(); page.wait_for_timeout(300); close()
    page.locator('[data-main-tab=today]').click(); start_fishing(page); page.wait_for_timeout(2500)
    d = page.locator('#fishDrag'); flow = page.locator('#fishFlow').inner_text()
    check('D1 유속 숫자가 있을 때만 밀려요 단추를 보인다', d.is_visible() == ('m/s' in flow), [d.is_visible(), flow])
    page.set_viewport_size({'width':390,'height':1000}); page.wait_for_timeout(600)
    cam = page.locator('#fishCamera'); cam.scroll_into_view_if_needed(); page.wait_for_timeout(300); b = cam.bounding_box()
    # 그림자는 눌림 판정에 안 잡히므로 화면의 점 색을 본다. 잘리면 위 테두리 자리가 바탕색과 같아진다
    shot = page.screenshot(clip={'x': b['x'] + b['width'] / 2, 'y': b['y'] - 3, 'width': 1, 'height': 8})
    n = page.evaluate("""async u=>{const i=new Image(); i.src=u; await i.decode(); const c=document.createElement('canvas'); c.width=i.width; c.height=i.height; const g=c.getContext('2d'); g.drawImage(i,0,0); const d=g.getImageData(0,0,i.width,i.height).data, o=new Set(); for(let k=0;k<d.length;k+=4)o.add(d[k]+','+d[k+1]+','+d[k+2]); return o.size}""", 'data:image/png;base64,' + base64.b64encode(shot).decode())
    check("D4 '히트!' 아래 단추의 윗부분이 잘리지 않는다", n > 1, n)
    page.set_viewport_size({'width':800,'height':360}); page.wait_for_timeout(600)
    page.evaluate("()=>{const p=document.querySelector('#fishPage'), b=document.querySelector('#fishBite').getBoundingClientRect(), m=document.querySelector('#fishMini').getBoundingClientRect(); p.scrollTop+=m.top-b.top;}"); page.wait_for_timeout(900)
    page.evaluate("()=>{const d=document.createElement('div'); d.id='qaPane'; d.style.cssText='position:absolute;inset:0;z-index:400;background:red;pointer-events:none'; const m=document.querySelector('#fishMini'); m.hidden=false; if(getComputedStyle(m).position==='static')m.style.position='relative'; m.append(d);}"); page.wait_for_timeout(300)
    box = page.locator('#fishBite').bounding_box(); A = page.screenshot(clip=box)
    page.evaluate("()=>document.querySelector('#fishMini').style.visibility='hidden'"); page.wait_for_timeout(300); B = page.screenshot(clip=box)
    page.evaluate("()=>{document.querySelector('#qaPane').remove(); document.querySelector('#fishMini').style.visibility=''; document.querySelector('#fishPage').scrollTop=0}")
    check("D5 '히트!' 위에 작은 지도의 선이 그려지지 않는다", A == B, [len(A), len(B)]); page.set_viewport_size({'width':360,'height':740}); page.wait_for_timeout(400)
    before = page.evaluate("()=>document.querySelector('#redKn').value")
    r = page.evaluate("""()=>{const d=document.querySelector('#fishDrag'); d.hidden=false; d.dataset.kn='2.2'; d.click();
      return [document.querySelector('#redKn').value, d.innerText, localStorage.getItem('fishmap.sinkerRows')];}""")
    check('D2 한 번 누르면 확인만 하고 저장하지 않는다', r[0] == before and '한 번 더' in r[1] and '저장할 예보 유속 1.13' in r[1] and page.locator('#fishDragNo').evaluate('e=>!e.hidden') and '합사 2호' in r[1], r)
    r = page.evaluate("""()=>{document.querySelector('#fishDrag').click(); return localStorage.getItem('fishmap.sinkerRows');}""")
    check('D2a 바로 겹쳐 눌리면 저장하지 않는다', '1.13' not in str(r) and '"kn"' not in str(r), r)
    page.wait_for_timeout(700)
    r = page.evaluate("""()=>{document.querySelector('#fishDrag').click();
      return [document.querySelector('#redKn').value, document.querySelector('#toast').innerText, document.querySelector('#rigOut').textContent];}""")
    check('D2b 두 번째에 내 값이 되고 설정값이 바뀐다', r[0] == '1.13' and '30호' in r[1] and '내 값' in r[2], r)
    page.locator('#toast button.undo').click(); page.wait_for_timeout(400)
    r = page.evaluate("""()=>{const d=document.querySelector('#fishDrag'); d.hidden=false; d.dataset.kn='1.5'; d.click(); const was=!!d.dataset.arm;
      document.querySelector('[data-main-tab=map]').click(); const after=!!d.dataset.arm; document.querySelector('[data-main-tab=today]').click(); return [was, after, document.querySelector('#fishDragNo').hidden];}""")
    check('D2e 다른 화면에 갔다 오면 확인 상태가 풀린다', r[0] and not r[1] and r[2], r)
    page.evaluate("""()=>{const d=document.querySelector('#fishDrag'); d.hidden=false; d.dataset.kn='0.6'; d.click();}"""); page.wait_for_timeout(700)
    r = page.evaluate("""()=>{document.querySelector('#fishDrag').click(); return document.querySelector('#toast').innerText;}""")
    check('D2d 저장 알림은 화면 위에 떠서 히트를 가리지 않는다', page.locator('#toast').evaluate("t=>t.getBoundingClientRect().bottom<innerHeight/2"))
    check('D2c 범위보다 느린 값은 지도 기준이 어디부터인지 말한다', '부터예요' in r and '0.62' in r, r)
    page.locator('#toast button.undo').click(); page.wait_for_timeout(400)
    r = page.evaluate(OUT)
    check('D3 되돌리면 계산값으로', '계산값' in r and page.evaluate("()=>document.querySelector('#redKn').value") == before, r)
    html = (Path(__file__).parent.parent / 'app/src/main/assets/index.html').read_text(encoding='utf-8')
    check('B1 백업 항목에 들어 있다', "'redKn','sinkerRows','sinkerSel','rig'," in html)
    for width, fs, theme in ((360, 'l', 'light'), (360, 'l', 'dark'), (390, 'm', 'dark'), (390, 'm', 'light')):
        page.set_viewport_size({'width': width, 'height': 780}); close()
        page.locator('[data-main-tab=today]').click()
        page.evaluate("([f,t])=>{document.documentElement.dataset.theme=t; document.querySelector(`#fontSeg [data-fs=${f}]`).click()}", [fs, theme])
        page.evaluate("()=>{document.querySelector('#setPanel').classList.add('show'); document.querySelector('#sinkerBox').scrollIntoView()}"); page.wait_for_timeout(500)
        r = page.evaluate("()=>[...document.querySelectorAll('#sinkerBox select,#sinkerBox button,#rigOut b')].filter(e=>e.offsetParent&&(e.scrollWidth>e.clientWidth+1&&e.tagName!=='B')).map(e=>e.id)")
        h = page.evaluate("()=>Math.min(...[...document.querySelectorAll('#sinkerBox select,#sinkerBox button,#sinkerBox summary')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().height))")
        check(f'S8 {width}·{fs}·{theme}: 잘리지 않고 누르는 곳 44px', r == [] and h >= 43.5, [r, h])
        page.locator('#sinkerBox').screenshot(path=str(Path(os.environ['QA_DIR']) / f'sinker_{width}_{fs}_{theme}.png'))
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
