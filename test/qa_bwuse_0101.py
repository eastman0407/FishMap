"""1_67: 방파제 이름 활용: 저장 이름 채우기, 기록에서 이름 고르기, 근처 내 기록, 추천 카드·길 안내."""
from pathlib import Path
PRE = Path(__file__).with_name('qa_bwname_0101.py').read_text(encoding='utf-8').split('    def a():\n')[0]
BODY = r'''
    plain = lambda s: s.replace('\xa0', ' ')
    def unpin():
        ev("()=>{document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show'));}"); tab(page, 'map'); w(300); ev("__QA.pointView('none')")
    def free(r):
        unpin(); ev("([a,b])=>{__QA.map.setView([a,b],17,{animate:false}); __QA.select(a,b,null,{});}", [r[0] + 0.00015, r[1]]); w(1500)
    def a():
        free(one); ev("document.querySelector('#fcStar').click()"); w(900)
        f = ev(J('fishmap.favs.v1')); check('A1 20m 옆을 찍고 별을 누르면 방파제 이름으로 저장', f and plain(f[0]['name']).startswith(one[2]), f)
        unpin(); ev("([a,b])=>{__QA.map.setView([a,b],15,{animate:false}); __QA.select(a,b,null,{});}", [one[0] + 0.004, one[1] + 0.004]); w(1200); ev("document.querySelector('#fcStar').click()"); w(700)
        f = ev(J('fishmap.favs.v1')); check('A2 먼 곳은 방파제 이름을 넣지 않음', len(f) == 2 and one[2] not in plain(f[0]['name']), f)
    guard('A', a)
    def b_():
        ev("([a,b])=>localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:Date.now()-3600e3,lat:a,lng:b,name:'남해 앞바다',fish:'볼락',way:'w'},{t:Date.now()-7200e3,lat:a,lng:b,name:'남해 앞바다',way:'b'}]))", [one[0] + 0.0005, one[1]])
        b = pin(one); m = page.locator('#fishingMine'); check('B1 근처 내 기록 두 건', m.is_visible() and '이 근처 내 기록 2건' in m.inner_text(), m.inner_text() if m.is_visible() else b)
        page.screenshot(path=str(QA_DIR / 'zz_use_mine.png'))
        m.locator('button', has_text='볼락').click(); w(900); li = page.locator('#logList li.open'); check('B2 누르면 그 기록이 열림', li.count() == 1 and '볼락' in li.inner_text())
        li.locator('[data-edit]').click(); w(900); box = li.locator('.nmPick'); check('B3 워킹 기록에 자리 이름 고르기', box.is_visible() and plain(one[2]) in plain(box.inner_text()), box.inner_text() if box.is_visible() else '')
        box.scroll_into_view_if_needed(); page.screenshot(path=str(QA_DIR / 'zz_use_pick.png'))
        box.locator('[data-nm*="학림항"]').first.click(); ev("__QA.renderLog()"); w(900); li = page.locator('#logList li.open, #logList li.editing').first; check('B6 목록을 다시 그려도 고른 이름 유지', li.locator('.nmPick [aria-pressed=true]').inner_text().startswith('학림항')); li.locator('[data-esave]').click(); w(700)
        g = ev(J('fishmap.log.v1'))[0]; check('B4 고른 이름이 저장됨', plain(g['name']).startswith('학림항 방파제'), g)
        li = page.locator('#logList li').nth(1); li.evaluate("e=>e.querySelector('[data-edit]').click()"); w(700)
        check('B5 선상 기록에는 없음', not li.locator('.nmPick').is_visible())
        li.locator('[data-ecancel]').click(); w(300)
    guard('B', b_)
    def c():
        unpin(); ev("()=>{localStorage.setItem('fishmap.log.v1','[]')}")
        r = ev("""async()=>{await __QA.structReady(); const f=__QA.FISHING.all.find(p=>p.plain&&p.named&&p.k==='bw'&&/학림항/.test(p.name)); const el=document.createElement('div'); el.className='rcn'; el.innerHTML='<i class="rk">1</i>학림 해안'; const c={la:f.lat+0.0004,lo:f.lng,dong:'학림',isl:'l',ri:''}; __QA.recFacMark(el,c,{n:'통영시'}); return [el.textContent,el.innerHTML.indexOf('학림항')<el.innerHTML.indexOf('vl')];}""")
        check('C1 추천 이름: 방파제가 앞, 동네가 뒤', '학림항' in r[0] and '해안' in r[0] and r[1], r)
        free(one); ev("document.querySelector('#fcNav').click()"); w(500); page.locator('#navDlg [data-nav]').first.click(); w(1500); n = ev("decodeURIComponent(window.__navLast?.url||'')"); check('C2 길 안내 목적지 이름', '학림항' in n, n)
    guard('C', c)
    check('오류 없음', not errors, errors[:3]); print(f'결과: {sum(results)}/{len(results)}'); browser.close()
'''
exec(PRE + BODY)
