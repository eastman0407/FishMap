"""기능별 예외 상황 — 같은 때 두 장, 여러 장 한꺼번에, 편집 중 새 기록, 같은 순간 기록, 깨진 백업, 자정 넘김.
실행: python test/tools/run_one.py qa_edge_1224"""
import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__)
exec(HERE.with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])
src = HERE.with_name('qa_redesign_record2.py').read_text(encoding='utf-8')
exec('import struct, io\n' + src[src.index('def make_jpeg'):src.index('def open_record')] if 'def make_jpeg' in src else '')
from PIL import Image

results = []
KEY = 'fishmap.log.v1'
LS = "k=>JSON.parse(localStorage.getItem(k)||'null')"


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


def photo(path, when, seed, gps=(34.925, 128.07)):
    """찍은 시각·위치가 든 작은 JPEG"""
    im = Image.new('RGB', (320, 240), ((seed * 53) % 255, (seed * 91) % 255, (seed * 37) % 255))
    ex = Image.Exif()
    if when:
        ex.get_ifd(0x8769)[0x9003] = when
    if gps:
        def dms(v):
            d = int(v); m = int((v - d) * 60); return (float(d), float(m), round((v - d - m / 60) * 3600, 3))
        g = ex.get_ifd(0x8825); g[1] = 'N'; g[2] = dms(gps[0]); g[3] = 'E'; g[4] = dms(gps[1])
    im.save(path, exif=ex.tobytes())
    return path


def rec(ms, **kw):
    return {**dict(t=ms, lat=34.925, lng=128.07, name='삼천포항', ld=1, mul='5물', phase='들물', st='삼천포', rg=2, sp=.5, dir='북', wind=3, wdir='남풍',
                   fish='', memo='', wt=14, wav=.5, sky='맑음', rain=0, sc=None, scs=''), **kw}


def edit(li):
    """펼친 카드의 [편집]을 누른다(접혀 있으면 먼저 펼친다, 2026-12-28)"""
    if not li.locator('[data-edit]').is_visible():
        li.locator('[data-more]').click()
    li.locator('[data-edit]').click()


with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    br = launch_chromium(pw)
    errs = []

    def opened(log=(), prefs='', now=START, width=360):
        page = br.new_page(viewport={'width': width, 'height': 800}, is_mobile=True, has_touch=True, timezone_id='Asia/Seoul', locale='ko-KR')
        page.set_default_timeout(8000)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.set_fixed_time(now)
        page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL) + prefs)
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
        page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
        page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
        page.goto(APP_URL)
        page.evaluate("([k,l])=>localStorage.setItem(k,JSON.stringify(l))", [KEY, list(log)])
        page.reload()
        page.wait_for_timeout(700)
        return page

    day = START.strftime('%Y:%m:%d')
    yday = (START - timedelta(days=1))
    Y = yday.strftime('%Y:%m:%d')
    ms = lambda d: int(d.timestamp() * 1000)
    base = ms(yday.replace(hour=9, minute=0))
    log = lambda p: p.evaluate(LS, KEY)
    pics = lambda p: p.evaluate(LS, 'fishmap.logph.v1') or {}
    P = lambda n, when, gps=(34.925, 128.07): photo(os.path.join(tmp, f'{n}.jpg'), when, n, gps)
    a, b, c = P(1, f'{Y} 09:30:10'), P(2, f'{Y} 09:30:40'), P(3, f'{Y} 11:00:00')

    # ── 1. 사진: 같은 시각·같은 자리에 두 장 ──
    page = opened()
    page.locator('[data-main-tab=record]').click()
    page.locator('#photoAdd2').click()
    page.set_input_files('#photoFile', a)
    page.wait_for_selector('#photoSave:not([disabled])')
    page.locator('#photoSave').click()
    page.wait_for_timeout(300)
    check('X1 첫 사진 저장', len(log(page)) == 1 and len(pics(page)) == 1)
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', b)
    page.wait_for_selector('#photoBody:not([hidden])')
    page.locator('#photoFish').fill('문어')
    page.locator('#photoSave').click()
    check('X2 같은 시각·자리의 다른 사진은 막지 않고 물음', '이미 기록이 있어요' in page.locator('#photoErr').inner_text()
          and page.locator('#photoMore').is_visible() and not page.locator('#photoAttach').is_visible() and len(log(page)) == 1)
    page.screenshot(path=str(QA_DIR / 'edge_dup.png'))
    page.locator('#photoMore').click()
    page.wait_for_timeout(300)
    L = log(page)
    check('X3 따로 넣으면 두 건, 시각 열쇠가 달라 사진도 따로', len(L) == 2 and len({r['t'] for r in L}) == 2 and len(set(pics(page).values())) == 2
          and page.locator('#logList>li .phBtn').count() == 2, L)
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', a)
    page.wait_for_selector('#photoBody:not([hidden])')
    page.locator('#photoSave').click()
    check('X4 똑같은 사진은 이미 넣었다고 알림', '이미 넣은 사진' in page.locator('#photoErr').inner_text() and not page.locator('#photoAttach').is_visible())
    page.locator('#photoTime').fill(yday.strftime('%Y-%m-%dT07:00'))
    check('X5 시각을 고치면 물음이 사라짐', not page.locator('#photoDup').is_visible() and not page.locator('#photoErr').is_visible())
    page.locator('#photoClose').click()

    # ── 2. 먼저 누른 입질에 사진 붙이기 ──
    page.evaluate("([k,l])=>{localStorage.setItem(k,JSON.stringify(l));localStorage.setItem('fishmap.logph.v1','{}')}", [KEY, [rec(base + 32 * 60000, memo='먼저 쓴 메모')]])
    page.locator('[data-main-tab=today]').click()
    page.locator('[data-main-tab=record]').click()
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', a)
    page.wait_for_selector('#photoBody:not([hidden])')
    page.locator('#photoFish').fill('갑오징어')
    page.evaluate("document.querySelector('#photoExtra').open=true"); page.locator('#photoMemo').fill('새 메모')
    page.locator('#photoSave').click()
    page.locator('#photoAttach').click()
    page.wait_for_timeout(300)
    L = log(page)
    check('X6 입질 기록에 사진을 붙이고 빈 칸만 채움', len(L) == 1 and L[0]['fish'] == '갑오징어' and L[0]['memo'] == '먼저 쓴 메모' and len(pics(page)) == 1
          and page.locator('#logList>li .phBtn').count() == 1, L)

    # ── 3. 여러 장 한꺼번에 ──
    page.evaluate("k=>{localStorage.setItem(k,'[]');localStorage.setItem('fishmap.logph.v1','{}')}", KEY)
    page.locator('[data-main-tab=today]').click()
    page.locator('[data-main-tab=record]').click()
    page.locator('#photoAdd2').click()
    page.set_input_files('#photoFile', [a, b, c])
    page.wait_for_selector('#photoBody:not([hidden])')
    check('X7 몇 번째 사진인지 보임', page.locator('#photoCount').inner_text() == '사진 3장 중 1번째' and page.locator('#photoBack').inner_text() == '건너뛰기')
    page.screenshot(path=str(QA_DIR / 'edge_multi.png'))
    page.locator('#photoSave').click()
    page.wait_for_function("document.querySelector('#photoCount').textContent.includes('2번째')&&!document.querySelector('#photoSave').disabled")
    page.locator('#photoSave').click()
    page.locator('#photoMore').click()
    page.wait_for_function("document.querySelector('#photoCount').textContent.includes('3번째')&&!document.querySelector('#photoSave').disabled")
    check('X8 다음 사진의 시각으로 바뀜', page.locator('#photoTime').input_value().endswith('T11:00'), page.locator('#photoTime').input_value())
    page.locator('#photoBack').click()
    page.wait_for_timeout(300)
    check('X9 건너뛴 것 빼고 두 건, 창이 닫히고 결과를 알림', len(log(page)) == 2 and len(pics(page)) == 2 and not page.locator('#photoPanel .pbox').is_visible()
          and '사진 2장을 넣었어요' in page.locator('#toast').inner_text(), page.locator('#toast').inner_text())
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', [c, a])
    page.wait_for_selector('#photoBody:not([hidden])')
    page.evaluate("()=>{const b=document.querySelector('#photoSave');b.click();b.click();b.click();}")
    page.wait_for_timeout(500)
    check('X10 저장을 세 번 연달아 눌러도 한 건만', len(log(page)) == 3, len(log(page)))
    page.locator('#photoClose').click()
    check('X11 중간에 닫으면 남은 장수를 알림', '남은 1장' in page.locator('#toast').inner_text(), page.locator('#toast').inner_text())
    bad = os.path.join(tmp, 'bad.jpg'); Path(bad).write_bytes(b'broken')
    nog = P(9, '0000:00:00 00:00:00', (0, 0))
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', [bad, nog])
    page.wait_for_selector('#photoBody:not([hidden])')
    check('X12 못 읽는 사진은 건너뛰라고 안내', '건너뛰어 주세요' in page.locator('#photoErr').inner_text())
    page.locator('#photoBack').click()
    page.wait_for_function("document.querySelector('#photoCount').textContent.includes('2번째')&&!document.querySelector('#photoSave').disabled")
    check('X13 0000년·0도 사진은 시각·위치 없음으로 보고 직접 고르게', page.locator('#photoTime').input_value() == '' and page.locator('#photoPlace').input_value() == '')
    page.locator('#photoClose').click()

    # ── 4. 편집하던 글은 새 기록이 들어와도 남고, 엉뚱한 기록을 고치지 않음 ──
    page.evaluate("([k,l])=>{localStorage.setItem(k,JSON.stringify(l));localStorage.setItem('fishmap.logph.v1','{}')}", [KEY, [rec(base + 3600000, name='가'), rec(base, name='나')]])
    page.locator('[data-main-tab=today]').click()
    page.locator('[data-main-tab=record]').click()
    li = page.locator('#logList>li').nth(1)
    edit(li)
    li.locator('[data-e=memo]').fill('쓰던 메모')
    page.locator('#photoAdd').click()
    page.locator('#photoManual').click()
    page.locator('#photoPlace').select_option('map')
    page.locator('#photoSave').click()
    page.wait_for_timeout(400)
    ed = page.locator('#logList>li.editing')
    check('X14 새 기록을 넣어도 쓰던 편집이 남음', page.locator('#logList>li').count() == 3 and ed.count() == 1 and ed.locator('[data-e=memo]').input_value() == '쓰던 메모')
    ed.locator('[data-esave]').click()
    page.wait_for_timeout(200)
    L = log(page)
    check('X15 그 기록에만 저장되고 편집이 닫힘', [r['memo'] for r in L if r['name'] == '나'] == ['쓰던 메모'] and sum(r['memo'] == '쓰던 메모' for r in L) == 1
          and page.locator('#logList>li.editing').count() == 0, L)
    page.close()

    # ── 5. 같은 순간의 기록 ──
    page = opened([rec(base, name='가', memo='첫째'), rec(base, name='나', memo='둘째'), rec(base, name='다', lat=35.1, lng=129.03)])
    L = log(page)
    check('X16 같은 시각으로 남은 옛 기록 셋을 떼어 놓음', len({r['t'] for r in L}) == 3 and max(r['t'] for r in L) - base < 5, L)
    page.locator('[data-main-tab=record]').click()
    edit(page.locator('#logList>li').nth(1))
    page.locator('#logList>li').nth(1).locator('[data-del]').click()
    check('X17 두 번째를 지우면 두 번째만 사라짐', [r['name'] for r in log(page)] == ['가', '다'])
    page.locator('#toast .undo').click()
    page.wait_for_timeout(200)
    check('X18 되돌리기', [r['name'] for r in log(page)] == ['가', '나', '다'])
    bak = page.evaluate("(()=>{window.__shared=null;window.AndroidBridge.shareText=t=>{window.__shared=t};document.querySelector('#bakOut').click();const mv=document.querySelector('#movePanel');if(!mv.classList.contains('show'))return '';document.querySelector('#moveAll').click();document.querySelector('#moveClose').click();return window.__backup})()")

    def restore(text, how):
        page.evaluate("t=>{document.querySelector('#bakText').value=t;document.querySelector('#bakApply').click();}", text)
        if how:
            with page.expect_navigation():
                page.evaluate("id=>document.querySelector(id).click()", how)
            page.wait_for_timeout(700)

    restore(bak, '#bakMerge')
    check('X19 같은 백업을 합쳐도 늘거나 줄지 않음', [r['memo'] for r in log(page)] == [r['memo'] for r in L], log(page))
    old = json.loads(bak[bak.index('{'):])
    old['ls'][KEY] = json.dumps([rec(base, memo='첫째'), rec(base, memo='둘째')])
    restore(json.dumps(old), '#bakReplace')
    check('X20 같은 시각이 든 옛 백업도 둘 다 살림', [r['memo'] for r in log(page)] == ['첫째', '둘째'] and len({r['t'] for r in log(page)}) == 2)

    # ── 6. 깨진 백업 ──
    old['ls'][KEY] = json.dumps([rec(base, fish=7, memo={'a': 1}, sp='0.7', wind='셈', mul=5)])
    restore(json.dumps(old), '#bakReplace')
    n0 = len(errs)
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(300)
    r = log(page)[0]
    check('X21 칸 형식이 틀린 백업도 기록 화면이 멈추지 않음', page.locator('#logList>li').count() == 1 and r['fish'] == '7' and r['sp'] == .7 and 'wind' not in r and r['memo'] == '' and len(errs) == n0, [r, errs])
    old['ls'][KEY] = json.dumps([{**rec(base), 't': '어제'}])
    restore(json.dumps(old), None)
    check('X22 시각이 없는 기록은 받지 않고 이유를 알림', not page.locator('#bakChoices').is_visible() and '시각' in page.locator('#toast').inner_text(), page.locator('#toast').inner_text())

    # ── 7. 사진 200장: 지운 기록의 사진 자리를 다시 씀 ──
    page.evaluate("""([k,l])=>{localStorage.setItem(k,JSON.stringify(l));const m={};for(const r of l)m[r.t+'|'+r.lat.toFixed(5)+'|'+r.lng.toFixed(5)]='data:image/jpeg;base64,AA'+r.t;localStorage.setItem('fishmap.logph.v1',JSON.stringify(m));localStorage.removeItem('fishmap.log.bak');}""",
                  [KEY, [rec(base - i * 3600000) for i in range(200)]])
    page.reload(); page.wait_for_timeout(700)
    page.locator('[data-main-tab=record]').click()
    edit(page.locator('#logList>li').first)
    page.locator('#logList>li').first.locator('[data-del]').click()
    page.evaluate("document.querySelector('#toast').style.display='none'")
    edit(page.locator('#logList>li').first)
    page.locator('#logList>li').first.locator('[data-del]').click()
    page.evaluate("document.querySelector('#toast').style.display='none'")
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', c)
    page.wait_for_selector('#photoBody:not([hidden])')
    page.locator('#photoSave').click()
    page.wait_for_timeout(300)
    check('X23 사진이 꽉 차도 지운 기록 자리에 새 사진이 들어감', len(pics(page)) <= 200 and sum(v.startswith('data:image/jpeg;base64,/9') for v in pics(page).values()) == 1,
          [len(pics(page)), page.locator('#toast').inner_text()])
    page.close()

    # ── 8. 낚시: 연속 두 번, 같은 밀리초, 자리 옮김, 두 번 끝내기 ──
    page = opened(prefs="localStorage.setItem('qa:fishTarget','galchi');")
    page.locator('#todayChoose').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.locator('#fishStart').click()
    page.wait_for_timeout(600)
    page.evaluate("()=>{const b=document.querySelector('#fishBite');b.click();b.click();}")
    page.wait_for_timeout(500)
    check('X24 입질을 실수로 두 번 눌러도 한 건', len(log(page)) == 1, len(log(page)))
    page.locator('#fishBite').click()
    page.wait_for_timeout(200)
    check('X25 시계가 같은 순간이어도 두 입질의 시각이 다름', len(log(page)) == 2 and len({r['t'] for r in log(page)}) == 2)
    page.evaluate('gps.move(34.925,128.07)')
    page.locator('#depthSonar').fill('25')
    page.locator('#depthSonar').press('Enter')
    page.evaluate('gps.move(34.928,128.07)')
    page.wait_for_timeout(300)
    page.locator('[data-step="1"]').click()
    check('X26 300m 옮기면 앞 자리 바닥을 쓰지 않음', '다시 재야' in page.locator('#depthFloor').inner_text() and not page.locator('#depthSrc').is_visible(), page.locator('#depthFloor').inner_text())
    page.locator('#fishBite').click()
    page.wait_for_timeout(200)
    asked = page.locator('#biteAsk').is_visible()
    page.evaluate("()=>{const b=document.querySelector('#fishEnd');b.click();b.click();}")
    page.wait_for_timeout(300)
    check('X27 어디에 기록할지 묻는 중에 끝내면 창도 닫히고 기록이 안 생김', asked and not page.locator('#biteAsk').is_visible() and len(log(page)) == 2 and page.evaluate('document.body.dataset.main') == 'today', [asked, len(log(page))])
    page.close()

    # ── 9. 자정 넘김 ──
    late = START.replace(hour=23, minute=58)
    page = opened(now=late)
    page.locator('[data-main-tab=map]').click()
    page.evaluate("window.__mark=1")
    page.clock.set_fixed_time(late + timedelta(minutes=5))
    page.evaluate("document.activeElement?.blur()")
    page.locator('#layersBtn').click()
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(300)
    check('X28 창을 열어 둔 동안은 새로 열지 않음', page.evaluate('window.__mark') == 1)
    page.locator('#layerClose').click()
    with page.expect_navigation():
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(900)
    check('X29 날이 바뀌면 새 날짜 기준으로 다시 열고 보던 탭으로 돌아감', page.evaluate("window.__mark") is None and page.evaluate("document.body.dataset.main") == 'map'
          and int(page.locator('#slider').input_value()) < 10, [page.evaluate("document.body.dataset.main"), page.locator('#slider').input_value()])
    page.evaluate("window.__mark=2;document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(300)
    check('X30 같은 날에는 다시 열지 않음', page.evaluate('window.__mark') == 2)
    page.close()

    # ── 10. 다시 검토에서 찾은 것 ──
    # 옛 버전에서 같은 시각의 두 기록을 가져온 뒤 새 버전으로 바뀌고, 가져오기를 되돌린다
    two = [rec(base, name='갑', lat=34.9), rec(base, name='을', lat=34.95)]
    keys = [f"{r['t']}|{r['lat']:.5f}|{r['lng']:.5f}" for r in two]
    page = opened(log=two, prefs="if(!sessionStorage.once){sessionStorage.once=1;}")
    page.evaluate("([l,k])=>{localStorage.setItem('fishmap.log.v1',JSON.stringify(l));localStorage.setItem('fishmap.log.bak.v1',JSON.stringify(l));localStorage.setItem('fishmap.log.imp.v1',JSON.stringify(k));localStorage.setItem('fishmap.logph.v1',JSON.stringify({[k[0]]:'data:image/jpeg;base64,/9AA'}))}", [two, keys])
    page.reload()
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#logUndoImp')?.click()")
    page.wait_for_timeout(400)
    now_l, ph = log(page), pics(page)
    kk = [f"{r['t']}|{r['lat']:.5f}|{r['lng']:.5f}" for r in now_l]
    check('X31 옛 가져오기를 업데이트 뒤 되돌려도 기록이 늘지 않고 사진이 그 기록에 남음',
          sorted(r['name'] for r in now_l) == ['갑', '을'] and len(set(kk)) == 2 and list(ph) == [k for k, r in zip(kk, now_l) if r['name'] == '갑'], [kk, list(ph)])
    page.evaluate("l=>{localStorage.setItem('fishmap.log.v1',JSON.stringify(l));localStorage.setItem('fishmap.logph.v1',JSON.stringify({[l[0].t]:'data:image/jpeg;base64,/9BB'}))}", two)
    page.reload()
    page.wait_for_timeout(700)
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(200)
    check('X31b 시각만으로 붙인 옛 사진도 시각을 옮긴 뒤 두 기록에 전처럼 보임', page.locator('#logList img[src*="9BB"]').count() == 2, pics(page))
    # 가져온 뒤 새로 넣은 기록이 옛 사본의 옮긴 시각과 겹쳐도 되돌릴 때 남는다. 사본에만 있던 사진도 남는다
    extra = rec(base + 1, name='새 기록', lat=34.9)
    page.evaluate("([a,b,i,k])=>{localStorage.setItem('fishmap.log.v1',JSON.stringify(a));localStorage.setItem('fishmap.log.bak.v1',JSON.stringify(b));localStorage.setItem('fishmap.log.imp.v1',JSON.stringify(i));localStorage.setItem('fishmap.logph.v1',JSON.stringify({[k]:'data:image/jpeg;base64,/9CC'}))}",
                  [[extra, rec(base + 9 * 3600000, name='가져온 것')], two, [f'{base + 9 * 3600000}|34.92500|128.07000'], keys[0]])
    page.reload()
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#logUndoImp').click()")
    page.wait_for_timeout(400)
    ph = pics(page)
    gab = next((f"{r['t']}|{r['lat']:.5f}|{r['lng']:.5f}" for r in log(page) if r['name'] == '갑'), '')
    check('X31c 되돌리기: 뒤에 넣은 기록은 남고, 사본에만 있던 사진도 그 기록에 남음', sorted(r['name'] for r in log(page)) == ['갑', '새 기록', '을'] and gab in ph, [[(r['name'], r['t']) for r in log(page)], list(ph)])
    many = [rec(base - i * 60000, name='많음') for i in range(3000)]
    page.evaluate("l=>localStorage.setItem('fishmap.log.v1',JSON.stringify(l))", many + [rec(base, name='겹침')])
    page.evaluate("localStorage.removeItem('fishmap.log.bak.v1')")
    import time as _t
    t1 = _t.time(); page.reload(); page.wait_for_function("document.querySelector('#fishPage')"); dt = _t.time() - t1
    check('X31d 기록이 3,000건이어도 켜는 데 오래 걸리지 않음(6초 안)', dt < 6 and len({r['t'] for r in log(page)}) == 3001, round(dt, 1))
    page.evaluate("l=>localStorage.setItem('fishmap.log.v1',JSON.stringify(l))", two)
    page.reload()
    page.wait_for_timeout(700)
    bakt = page.evaluate("(()=>{window.AndroidBridge.shareText=()=>{};document.querySelector('#bakOut').click();const mv=document.querySelector('#movePanel');if(!mv.classList.contains('show'))return '';document.querySelector('#moveAll').click();document.querySelector('#moveClose').click();return window.__backup})()")
    big = json.loads(bakt[bakt.index('{'):])
    big['ls'][KEY] = json.dumps([rec(9007199254740992), rec(9007199254740992, memo='또')])
    page.evaluate("t=>{document.querySelector('#bakText').value=t;document.querySelector('#bakApply').click();}", json.dumps(big))
    page.wait_for_timeout(200)
    check('X32 터무니없는 시각이 든 백업에서 멈추지 않고 이유를 말함', page.evaluate('1+1') == 2 and len(log(page)) == 2 and not page.locator('#bakChoices').is_visible(), page.locator('#toast').inner_text())
    page.close()

    page = opened(log=[rec(base)])
    page.locator('[data-main-tab=record]').click()
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', [a, b, c])
    page.evaluate("document.querySelector('#photoManual').click()")
    page.wait_for_timeout(500)
    page.locator('#photoPlace').select_option('map')
    page.locator('#photoSave').click()
    page.wait_for_timeout(500)
    if page.locator('#photoMore').is_visible():
        page.locator('#photoMore').click()
        page.wait_for_timeout(300)
    check('X33 사진 묶음을 읽는 중에 사진 없이 넣기로 바꾸면 그 한 건만 들어가고 창이 닫힘',
          len(log(page)) == 2 and not pics(page) and not page.locator('#photoPanel .pbox').is_visible(), [len(log(page)), len(pics(page))])
    page.evaluate("()=>{window.__oc=URL.createObjectURL;URL.createObjectURL=()=>{throw new Error('x')}}")
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', [a, b])
    page.wait_for_selector('#photoBody:not([hidden])')
    page.wait_for_timeout(300)
    stuck = page.evaluate("[document.querySelector('#photoSave').disabled,document.querySelector('#photoBack').disabled]")
    blank = [page.locator('#photoTime').input_value(), page.locator('#photoPlace').input_value()]
    page.evaluate("()=>{URL.createObjectURL=window.__oc}")
    page.locator('#photoBack').click()
    page.wait_for_timeout(400)
    check('X34b 못 읽은 사진에 앞 사진의 시각·위치가 남지 않음', blank[0] == '' and blank[1] != 'gps', blank)
    check('X34 한 장을 읽다 틀어져도 건너뛰고 다음 장으로', stuck == [False, False] and '2번째' in page.locator('#photoCount').inner_text(), [stuck, page.locator('#photoCount').inner_text()])
    page.locator('#photoClose').click()
    page.close()

    page = opened(log=[rec(base, name='편집중')], now=late)
    page.locator('[data-main-tab=record]').click()
    li = page.locator('#logList>li').first
    edit(li)
    li.locator('[data-e=memo]').fill('쓰다 만 메모')
    page.locator('[data-main-tab=today]').click()
    page.clock.set_fixed_time(late + timedelta(minutes=5))
    page.evaluate("document.activeElement?.blur()")
    with page.expect_navigation():
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_timeout(900)
    page.locator('[data-main-tab=record]').click()
    page.wait_for_timeout(200)
    li = page.locator('#logList>li').first
    check('X35 가려진 편집은 날짜 바뀜을 막지 않고, 쓰던 글은 다시 연 뒤에도 남음', li.locator('[data-e=memo]').is_visible() and li.locator('[data-e=memo]').input_value() == '쓰다 만 메모')
    page.close()
    check('X36 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
