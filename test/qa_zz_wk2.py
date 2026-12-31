from pathlib import Path
src = (Path(__file__).parent / 'qa_zz_wk1.py').read_text(encoding='utf-8').split("    day = page.evaluate(")[0]
exec(src + r'''
    r = page.evaluate("""()=>{__QA.vdaySet(10); const t=document.querySelector('#vdayTag'), out={}; for(const th of ['light','dark','night']){document.documentElement.dataset.theme=th; const c=getComputedStyle(t); out[th]=[c.color,c.backgroundColor,!!t.getClientRects().length];} return out;}"""); print('열흘 뒤 표시', r)
    check('열흘 뒤에는 그날 표시가 보임', all(v[2] for v in r.values()))
    page.evaluate("()=>{document.documentElement.dataset.theme='light'; __QA.vdaySet(0);}")
    # 다른 화면에서 넘어오기: 시각 고르기 판, 날짜별 '지도 보기'
    page.evaluate("()=>document.querySelector('#timeGo').click()"); page.wait_for_timeout(400)
    page.evaluate("()=>{const d=document.querySelector('#timeDay'); d.value=d.options?d.options[4].value:d.value; d.dispatchEvent(new Event('change')); document.querySelector('#timeShow').click();}"); page.wait_for_timeout(400); r = page.evaluate(S); check('시각 고르기에서 나흘 뒤', r['on'].startswith('4/') and '1/4' in r['label'], r)
    page.evaluate("()=>{document.querySelector('[data-main-tab=today]').click();}"); page.wait_for_timeout(300); page.evaluate("()=>{document.querySelector('#todayWeek').click();}"); page.wait_for_function("()=>document.querySelector('#weekBody [data-wi]')", timeout=9000)
    page.evaluate("()=>document.querySelector('#weekBody [data-wi=\"6\"]').click()"); page.wait_for_timeout(400)
    b = page.evaluate("()=>{const b=[...document.querySelectorAll('#weekPanel button')].find(x=>x.getClientRects().length&&/지도/.test(x.innerText)); if(b)b.click(); return b&&b.innerText;}"); page.wait_for_timeout(1500); r = page.evaluate(S); check('이번 주 토요일(1/2)을 지도로', b and r['k'] == 2, [b, r['k'], r['t']])
    page.evaluate("()=>{const c=document.querySelector('#fcClose'); if(c)c.click();}")
    page.evaluate("()=>document.querySelector('[data-main-tab=today]').click()"); page.wait_for_timeout(300); page.evaluate("()=>document.querySelector('[data-main-tab=map]').click()"); page.wait_for_timeout(500); r = page.evaluate(S); check('탭을 오가도 칸과 시각이 같음', r['on'].startswith('2/') and '1/2' in r['label'], r)
    # 바람 범례까지 켠 좁은 화면 큰 글씨
    for w, h, fs in ((320, 693, 1.3), (360, 640, 1.3), (412, 780, 1)):
        page.set_viewport_size({'width': w, 'height': h}); page.evaluate("fs=>{document.documentElement.style.setProperty('--fs',fs); document.documentElement.dataset.fs=fs>1?'l':'m'; document.querySelector('#windLeg').hidden=false; document.querySelector('#windBar').innerHTML=document.querySelector('#legendBar').innerHTML;}", fs); page.wait_for_timeout(400)
        r = page.evaluate("()=>{const b=s=>{const r=document.querySelector(s).getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom].map(Math.round);}; return {legend:b('.legend'),title:b('#legendTitle'),bar:b('#legendBar'),wt:b('.windLegT'),wb:b('#windBar'),last:b('#windLeg .ticks span:last-child'),bite:b('#biteFab')};}")
        check(f'{w}px 바람 범례: 제목 한 줄, 히트와 안 겹침', r['title'][3] - r['title'][1] < 26 and r['legend'][2] <= r['bite'][0] and r['last'][2] <= r['legend'][2] and r['bar'][2] - r['bar'][0] >= 28, r); page.screenshot(path=str(QA_DIR / f'wkw_{w}.png'))
    print('오류', errors[:3]); print(f'결과 {ok}/{ok + fail}'); browser.close()
''')
