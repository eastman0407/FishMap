"""바위 켜짐/꺼짐 안내 토스트(r26): 지도로 돌아왔을 때 범례 · 물결 모션/페이드 · 처음 3번만 · 폭 360/큰 글씨."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
from qa_paths import shot

def fresh(browser, width=390, big=False, rm=False):
    page = page_for(browser, True)
    page.set_viewport_size({'width': width, 'height': 844}); page.wait_for_timeout(500)
    page.emulate_media(reduced_motion='reduce' if rm else 'no-preference')
    page.evaluate("()=>{for(const k of Object.keys(localStorage))if(/^qa:(rock|wave)/.test(k))localStorage.removeItem(k)}")
    page.reload(); page.wait_for_timeout(1200)
    if big: page.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()')
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(500)
    return page

def hint(E): return E("(()=>{const t=document.querySelector('#toast');return {shown:t.style.display==='block',cls:t.className,rows:t.querySelectorAll('.rhL').length,head:(t.querySelector('.rhH')||{}).textContent||'',txt:t.textContent}})()")
def rockOn(E): return E("document.querySelector('#rockBtn').getAttribute('aria-pressed')==='true'")

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errs = []
    page = fresh(browser); page.on('pageerror', lambda e: errs.append(str(e))); E = page.evaluate
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(300)
    if rockOn(E): E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(200)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(300)
    h = hint(E)
    check('R1 지도 보기 창이 열려 있는 동안에는 안내를 띄우지 않음', 'rockHint' not in h['cls'], h)
    E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(260)
    h = hint(E)
    check('R2 창을 닫아 지도로 돌아오면 범례 토스트(3줄)가 뜸', h['shown'] and 'rockHint' in h['cls'] and h['rows'] == 3 and '바위 표시 켬' in h['head'], h)
    check('R3 점 모양 3종(꽉 찬 주황·파란 빈 점·흰 점)이 글 옆에 그려짐', E("document.querySelectorAll('#toast .rhI i').length")==3 and E("[...document.querySelectorAll('#toast .rhI i')].map(i=>i.className).join()")=='ex,sb,wh')
    check('R4 보통 폰은 물결(wave)로 시작', 'wave' in h['cls'], h['cls'])
    page.screenshot(path=shot('rock_wave_mid.png')); page.wait_for_timeout(600)
    page.screenshot(path=shot('rock_hint_390.png'))
    r = E("(()=>{const b=document.querySelector('#toast').getBoundingClientRect();return [b.left,b.right,innerWidth,b.height]})()")
    check('R5 토스트가 화면 안에 들어옴(390)', r[0] >= 0 and r[1] <= r[2], r)
    page.wait_for_timeout(4200)
    check('R6 4.5초 뒤 토스트가 사라짐', not hint(E)['shown'], hint(E))
    # 끄기
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(250)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(250)
    h = hint(E)
    check('R7 끌 때는 창 안에서 바로 짧은 한 줄', h['shown'] and h['txt'] == '바위 표시를 껐어요' and 'rockHint' not in h['cls'], h)
    # 켰다가 닫기 전에 다시 끄면 안내 없음
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(150); E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(2300)
    E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(500)
    check('R8 켰다 닫기 전에 끄면 닫아도 안내가 뜨지 않음', 'rockHint' not in hint(E)['cls'], hint(E))
    # 처음 3번만
    E("localStorage.setItem('qa:rockHintN','3')")
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(250)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(200)
    E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(500)
    h = hint(E)
    z = E("__QA.map?__QA.map.getZoom():null") if False else None
    check('R9 4번째부터는 범례를 안 띄움(확대 부족 안내가 아닐 때)', h['rows'] == 0 or '확대' in h['head'], h)
    errs_main = list(errs); page.close()
    # 움직임 줄이기 → 페이드
    page = fresh(browser, rm=True); E = page.evaluate; page.on('pageerror', lambda e: errs.append(str(e)))
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(250)
    if rockOn(E): E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(150)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(200); E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(350)
    h = hint(E)
    check('R10 움직임 줄이기 설정이면 물결 없이 페이드', h['shown'] and 'fade' in h['cls'] and 'wave' not in h['cls'], h['cls']); page.close()
    # 느린 폰(두 번 연속 느림) → 페이드
    page = fresh(browser); E = page.evaluate; page.on('pageerror', lambda e: errs.append(str(e)))
    E("localStorage.setItem('qa:waveSlow','2'); localStorage.setItem('qa:waveSkip','1')")
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(250)
    if rockOn(E): E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(150)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(200); E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(350)
    h = hint(E)
    check('R11 느린 폰으로 기록돼 있으면 페이드', 'fade' in h['cls'] and 'wave' not in h['cls'], h['cls']); page.close()
    # 폭 360 + 큰 글씨
    page = fresh(browser, 360, True); E = page.evaluate; page.on('pageerror', lambda e: errs.append(str(e)))
    E("document.querySelector('#layersBtn').click()"); page.wait_for_timeout(250)
    if rockOn(E): E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(150)
    E("document.querySelector('#rockBtn').click()"); page.wait_for_timeout(200); E("document.querySelector('#layerClose').click()"); page.wait_for_timeout(900)
    r = E("(()=>{const b=document.querySelector('#toast').getBoundingClientRect(),n=document.querySelector('#toast');return [b.left,b.right,innerWidth,b.top,b.bottom,innerHeight,n.scrollWidth>n.clientWidth+1]})()")
    page.screenshot(path=shot('rock_hint_360_big.png'))
    check('R12 360폭·큰 글씨에서도 안 잘리고 화면 안', r[0] >= 0 and r[1] <= r[2] and r[4] <= r[5] and not r[6], r)
    check('R13 화면 오류 없음', not errs, errs)
    browser.close()
print(f"\n결과: {sum(results)}/{len(results)} 통과")
raise SystemExit(0 if all(results) else 1)
