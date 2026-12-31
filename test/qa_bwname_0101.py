"""3_70: 방파제 이름이 핀 → 창 → 카드 → 저장한 자리·히트 기록·오늘 자리·백업까지 그대로 가는지 (진짜 Leaflet, 화면을 눌러 확인)."""
from pathlib import Path
from qa_paths import real_leaflet
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0]
     .replace("route.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript')", "route.fulfill(path=real_leaflet() / 'leaflet.min.js', content_type='text/javascript')")
     .replace("route.fulfill(body='', content_type='text/css')", "route.fulfill(path=real_leaflet() / 'leaflet.min.css', content_type='text/css')"))
import json
from collections import Counter
J = lambda k: f"JSON.parse(localStorage.getItem('{k}')||'[]')"
ROWS = [r for r in json.loads((QA_DIR / 'coastal-points.json').read_text(encoding='utf-8'))['rows'] if not r[3]]
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); ev = page.evaluate; w = page.wait_for_timeout
    toast = lambda: ev("(()=>{const t=document.querySelector('#toast');return getComputedStyle(t).display==='none'?'':t.innerText})()")
    def guard(n, f):
        try: f()
        except Exception as e: check(n + ' (시험이 멈춤)', False, str(e)[:300])
    def go(r, z=17):
        ev("""()=>{document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show')); const t=document.querySelector('#toast'); t.removeAttribute('data-fav-undo'); t.style.display='none';}""")
        tab(page, 'map'); w(300); ev("__QA.pointView('none')"); ev("([a,b,z])=>__QA.map.setView([a,b],z,{animate:false})", [r[0], r[1], z]); w(500)
        if ev("document.querySelector('#fishingLayerBtn').getAttribute('aria-pressed')") != 'true': ev("document.querySelector('#fishingLayerBtn').click()"); w(1200)
    def pin(r):
        go(r); b = ev("""([la,lo])=>{const m=document.querySelector('#map').getBoundingClientRect(), p=__QA.map.latLngToContainerPoint([la,lo]); let best=null; for(const e of document.querySelectorAll('.fishingPin')){const q=e.getBoundingClientRect(), d=Math.hypot(q.left+q.width/2-m.left-p.x, q.top+q.height/2-m.top-p.y); if(!best||d<best.d)best={d,x:q.left+q.width/2,y:q.top+q.height/2,title:e.title,cls:e.className};} return best;}""", r[:2])
        page.mouse.click(b['x'], b['y']); w(500)
        if r[2]: r[2]=read(page,'#fishingName')   # 1_64: 같은 이름은 번호를 붙여 보여 준다
        return b
    lone = lambda r: all(o is r or abs(o[0]-r[0]) > .0015 or abs(o[1]-r[1]) > .002 for o in ROWS)
    named = [r for r in ROWS if r[2] and lone(r)]; long = max(named, key=lambda r: len(r[2])); one = next(r for r in named if r[2] == '학림항 방파제') if any(r[2] == '학림항 방파제' for r in named) else named[0]
    none = next(r for r in ROWS if not r[2] and lone(r))
    print('  고른 자리', one[:3], long[:3], none[:3])
    def a():
        for tag, r in (('이름 있음', one), ('가장 긴 이름', long)):
            b = pin(r); nm = read(page, '#fishingName'); check(f'A1 {tag}: 핀과 창의 이름', r[2] in b['title'] and nm == r[2], [b, nm])
            page.screenshot(path=str(QA_DIR / f'zz_bw_{len(r[2])}.png'))
            page.locator('#fishingSave').click(); w(500); f = [x for x in ev(J('fishmap.favs.v1')) if x['name'] == r[2]]
            check(f'A2 {tag}: 이 자리 저장', len(f) == 1 and '저장했어요' in toast(), [f, toast()])
            check(f'A3 {tag}: 카드 이름·별', read(page, '#fcName').split('\n')[0].strip() == r[2] and page.locator('#fcStar').get_attribute('aria-pressed') == 'true', read(page, '#fcName'))
            page.screenshot(path=str(QA_DIR / f'zz_bw_card_{len(r[2])}.png'))
            fit = ev("(()=>{const e=document.querySelector('#fcName');return [e.scrollWidth,e.clientWidth]})()"); print('  카드 이름 폭', fit)
            ev("document.querySelector('#biteFab').click()"); w(700); g = ev(J('fishmap.log.v1'))[0]
            check(f'A4 {tag}: 히트 기록 이름', g['name'].replace('\xa0',' ') == r[2].replace('\xa0',' ') and r[2].replace('\xa0',' ') in toast().replace('\xa0',' '), [g['name'], toast()])
    guard('A', a)
    def b_():
        pin(one); check('B1 저장한 방파제를 다시 누르면 저장됨', read(page, '#fishingSave') == '저장됨' and page.locator('#fishingSave').is_disabled())
        page.locator('#fishingClose').click(); w(200)
        tab(page, 'record'); w(400); t = page.locator('#logList').inner_text(); check('B2 기록 목록에 이름', one[2] in t and long[2] in t, t[:200]); page.screenshot(path=str(QA_DIR / 'zz_bw_rec.png'))
        ev("document.querySelector('#logPins').checked||document.querySelector('#logPins').click()")
        ev("__QA.openFavs()"); w(400); t = page.locator('#favList').inner_text(); check('B3 저장한 자리 목록에 이름', one[2] in t and long[2] in t, t[:200]); page.screenshot(path=str(QA_DIR / 'zz_bw_fav.png'))
        page.locator('#favList .fav', has_text=one[2]).first.locator('.favMore').click(); w(200); page.locator('#favList .fav', has_text=one[2]).first.locator('[data-fav-edit]').click(); w(400)
        check('B4 이름 고치기 창에 이름', page.locator('#favName').input_value() == one[2]); page.locator('#favName').fill('내 방파제'); page.locator('#pointDlg button[type=submit]').click(); w(400)
        b = pin(one); check('B5 이름을 바꾼 뒤 핀 창', read(page, '#fishingSave') == '저장됨', b); print('  창 이름', read(page, '#fishingName'))
        page.locator('#fishingFlow').click(); w(600); print('  바꾼 뒤 핀으로 연 카드', read(page, '#fcName')); shown = read(page, '#fcName').split('\n')[0].strip()
        ev("document.querySelector('#biteFab').click()"); w(700); g = ev(J('fishmap.log.v1'))[0]['name']
        check('B6 이름을 고친 자리는 핀으로 열어도 고친 이름', shown == '내 방파제' and g == '내 방파제', [shown, g])
    guard('B', b_)
    def c():
        b = pin(none); nm = read(page, '#fishingName'); check('C1 이름 없는 방파제는 지역 이름', nm.endswith('방파제') and len(nm) > 4, [b, nm]); page.locator('#fishingFlow').click(); w(500)
        ev("document.querySelector('#fcSetToday').click()"); w(900); check('C2 오늘 자리 이름', nm in page.locator('#todayPlace').inner_text(), page.locator('#todayPlace').inner_text())
        r = next(x for x in named if x[2] not in (one[2], long[2])); pin(r); page.locator('#fishingFlow').click(); w(500); ev("document.querySelector('#fcSetToday').click()"); w(900)
        check('C3 이름 있는 방파제를 오늘 자리로', r[2] in page.locator('#todayPlace').inner_text(), page.locator('#todayPlace').inner_text())
        start_fishing(page); w(500); ev("([a,b])=>gps.move(a,b)", r[:2]); w(500); print('  낚시 화면', page.locator('#fishPage').inner_text().replace('\n', ' / ')[:200])
        page.locator('#fishPage #fishBite, #fishPage [id*=ite]').filter(visible=True).first.click(); w(700); g = ev(J('fishmap.log.v1'))[0]; check('C4 낚시 중 히트 기록 이름', g['name'] == r[2], g['name'])
    guard('C', c)
    def d():
        c = Counter(r[2] for r in ROWS if r[2]); n = '진촌항 방파제'; g = [r for r in ROWS if r[2] == n]; go(g[2], 14); w(300)
        print('  진촌항 14배율 핀', ev("[...document.querySelectorAll('.fishingPin')].map(e=>e.title).slice(0,12)")); page.screenshot(path=str(QA_DIR / 'zz_bw_group.png'))
        go(g[2], 19); print('  19배율 핀', ev("[...document.querySelectorAll('.fishingPin')].map(e=>e.title).slice(0,12)"))
        for r in g[:2]: pin(r); page.locator('#fishingSave').click(); w(500)
        f = [x for x in ev(J('fishmap.favs.v1')) if x['name'].replace('\xa0',' ').startswith(n)]; check('D1 이름이 같은 두 방파제도 따로 저장된다', len(f) == 2 and f[0]['name'] != f[1]['name'], f)
        ev("__QA.openFavs()"); w(500); print('  목록', page.locator('#favList').inner_text().replace('\n', ' / ')[:300]); page.screenshot(path=str(QA_DIR / 'zz_bw_same.png')); print('  관리 단추', ev("(()=>{const b=document.querySelector('#favList .favMore'),r=document.createRange();r.selectNodeContents(b);const q=r.getBoundingClientRect(),o=b.getBoundingClientRect();return [o.top,o.bottom,q.top,q.bottom,b.scrollHeight,b.clientHeight,getComputedStyle(b).fontFamily.slice(0,40)]})()"))
    guard('D', d)
    def e():
        bak = ev('__QA.bakMake()'); fav, log = ev(J('fishmap.favs.v1')), ev(J('fishmap.log.v1')); ev("()=>{localStorage.setItem('fishmap.favs.v1','[]');localStorage.setItem('fishmap.log.v1','[]');document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show'))}")
        page.reload(); w(1200); tab(page, 'record') if visible(page, '[data-main-tab=record]') else None; w(300); ev("document.querySelector('#dataMove').click()"); w(300)
        page.set_input_files('#logFile', files=[dict(name='b.json', mimeType='application/json', buffer=bak.encode())]); w(600); page.locator('#bakMerge').click(); w(2600)
        nm = lambda a: sorted(x['name'] for x in a); check('E1 백업 파일로 되살린 이름', nm(ev(J('fishmap.favs.v1'))) == nm(fav) and nm(ev(J('fishmap.log.v1'))) == nm(log), nm(ev(J('fishmap.favs.v1'))))
        link = ev("__QA.xferMake({fav:true})"); print('  옮기기 링크 길이', len(link))
    guard('E', e)
    check('오류 없음', not errors, errors[:3]); print(f'결과: {sum(results)}/{len(results)}'); browser.close()
