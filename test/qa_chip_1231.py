"""지도만 보기에서 돌아올 때 '추천 N곳' 칸이 위쪽 줄과 겹치지 않는다(2026-12-31 지적)."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
res = []
def ok(n, c, x=''):
    res.append(bool(c)); print('✅' if c else '❌', n, '' if c else x)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = browser.new_context(viewport=dict(width=390, height=800), device_scale_factor=2, has_touch=True).new_page(); page.on('pageerror', lambda e: errors.append(str(e)))
    open_page(page); page.wait_for_timeout(900)
    page.evaluate("document.querySelector('[data-main-tab=map]')?.click(); __QA.pointView('none')"); page.wait_for_timeout(1200)
    page.evaluate("()=>{const R=__QA.REC, m=L.marker([34.92,128.07]); R.layer.getLayers=()=>[m,m,m]; R.pinSource='rec'; R.pinsVisible=true; __QA.map.fire('layeradd',{layer:{}});}"); page.wait_for_timeout(500)
    st = lambda: page.evaluate("""()=>{const c=document.querySelector('#recChip').getBoundingClientRect(), t=document.querySelector('.mapbox>.top'), hit=[...t.querySelectorAll('button')].filter(b=>{const r=b.getBoundingClientRect(); return r.width&&r.left<c.right&&r.right>c.left&&r.top<c.bottom&&r.bottom>c.top;}).map(b=>b.textContent.trim()); return [Math.round(c.top), Math.round(c.height), hit];}""")
    a = st(); ok('C1 처음에는 위쪽 줄 아래에 있다', a[1] > 30 and not a[2], a)
    page.mouse.click(180, 400); page.wait_for_timeout(700)
    page.evaluate("__QA.map.fire('layeradd',{layer:{}})"); page.wait_for_timeout(500)   # 비켜 있는 동안 다시 잰다
    page.mouse.click(180, 400); page.wait_for_timeout(700); b = st()
    ok('C2 비켜 있는 동안 다시 재도 돌아오면 같은 자리이고 겹치지 않는다', b[0] == a[0] and not b[2], [a, b])
    page.mouse.click(180, 400); page.wait_for_timeout(700); page.mouse.click(180, 400); page.evaluate("__QA.map.fire('layeradd',{layer:{}})"); page.wait_for_timeout(900); c = st()
    ok('C3 돌아오는 도중에 재도 겹치지 않는다', c[0] == a[0] and not c[2], [a, c])
    page.evaluate("()=>{localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:Date.now(),lat:34.92,lng:128.07,name:'실안'}])); __QA.setPref('logPins','1'); __QA.mapFltDraw();}"); page.wait_for_timeout(600)
    d = page.evaluate("""()=>{const f=document.querySelector('#mapFishFlt').getBoundingClientRect(), c=document.querySelector('#recChip').getBoundingClientRect(); return [f.height, Math.round(f.bottom), Math.round(c.top)];}""")
    ok('C5 지도 기록 필터 줄이 나중에 생겨도 그 아래로 내려간다', d[0] > 30 and d[2] >= d[1], d)
    ok('C4 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(res)}/{len(res)}')
