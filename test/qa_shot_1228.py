"""히트 뒤 사진을 바로 찍어 그 기록에 붙이기 (2026-12-28)."""
import base64, os
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
PH = "()=>Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}')).length"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    for w, big in ((390, False), (320, True)):
        page = open_page(browser, [], errors); page.set_viewport_size({'width': w, 'height': 800})
        if big: page.evaluate("()=>document.querySelector('#fontSeg [data-fs=l]').click()")
        start_fishing(page)
        check(f'A1[{w}] 히트 전에는 사진 단추가 없다', not visible(page, '#fishShot'))
        page.locator('#fishBite').click(); page.wait_for_timeout(400)
        r = page.evaluate("()=>{const p=document.querySelector('#fishPage'); return [document.querySelector('#fishShot').textContent,document.querySelector('#fishShot').getBoundingClientRect().height>=44,p.scrollWidth<=p.clientWidth];}")
        check(f'A2[{w}] 히트 뒤에 사진 찍기가 나오고 넘치지 않는다', r == ['사진 찍기', True, True], r)
        if not big: page.locator('#fishShot').scroll_into_view_if_needed(); page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'shot.png'))
        with page.expect_file_chooser() as fc: page.locator('#fishShot').click()
        page.clock.set_fixed_time(START + timedelta(minutes=3)); page.locator('#fishBite').click(); page.wait_for_timeout(300)   # 찍는 사이 한 마리 더
        fc.value.set_files({'name': 'a.png', 'mimeType': 'image/png', 'buffer': PNG}); page.wait_for_timeout(700)
        k = page.evaluate("()=>{const l=__QA.loadLog(), m=__QA.phLoad(); return [l.length,Object.keys(m).length,Object.keys(m)[0]?.includes(String(l[1].t))];}")
        check(f'B1[{w}] 카메라를 연 때의 기록에 붙는다', k == [2, 1, True], k)
        check(f'B2[{w}] 어느 히트에 넣었는지 말한다', '10:30 히트에 사진을 넣었어요' in page.evaluate(TOAST), page.evaluate(TOAST))
        page.locator('#toast .undo').click(); page.wait_for_timeout(300)
        check(f'B3[{w}] 되돌리면 사진만 빠진다', page.evaluate(PH) == 0 and page.evaluate("()=>__QA.loadLog().length") == 2)
        page.close()
    # 선명한 보기: 1600x1200 사진을 넣고 기록에서 열면 1280px로 보인다. 다시 켜도, 지웠다 되돌려도 같다
    import io
    from PIL import Image
    buf = io.BytesIO(); im = Image.new('RGB', (1600, 1200)); im.putdata([((x * 7) % 256, (x // 1600) % 256, 90) for x in range(1600 * 1200)]); im.save(buf, 'JPEG'); JPG = buf.getvalue()
    page = open_page(browser, [], errors); start_fishing(page); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    with page.expect_file_chooser() as fc: page.locator('#fishShot').click()
    fc.value.set_files({'name': 'b.jpg', 'mimeType': 'image/jpeg', 'buffer': JPG}); page.wait_for_function(PH); page.wait_for_timeout(600)
    WIDE = "()=>document.querySelector('#phViewImg').naturalWidth"
    def view():
        page.locator('.mainNav [data-main-tab=record]').click(); page.wait_for_timeout(300)
        page.evaluate("()=>document.querySelector('#logList [data-ph]').click()"); page.wait_for_timeout(500); w = page.evaluate(WIDE), visible(page, '#phViewSmall'); page.locator('#phViewClose').click(); return w
    page.locator('.mainNav [data-main-tab=record]').click(); page.wait_for_timeout(300); page.evaluate("()=>{window.__sent=[]; AndroidBridge.sendPhoto=(b,n)=>{window.__sent.push([b,n]); return 'ok';}; document.querySelector('#logList [data-ph]').click();}"); page.wait_for_timeout(500)
    page.screenshot(path=str(Path(os.environ.get('QA_DIR', '.')) / 'phview.png')); page.locator('#phViewSend').click(); page.wait_for_timeout(500)
    s = page.evaluate("()=>window.__sent"); raw = base64.b64decode(s[0][0]) if s else b''; name = s[0][1] if s else ''
    check('E1 사진 보내기는 선명한 JPEG 한 장만 넘긴다(위치 정보·자리 이름 없음)', len(s) == 1 and Image.open(io.BytesIO(raw)).size == (1280, 960) and b'Exif' not in raw and name.startswith('조과_') and '삼천포' not in name, [len(s), name, len(raw)])
    page.locator('#phViewClose').click()
    r = view(); check('C1 크게 보면 선명한 사진이 나온다', r == (1280, False), r)
    page.reload(); page.wait_for_selector('#fishPage'); r = view(); check('C2 앱을 다시 켜도 같다', r == (1280, False), r)
    page.evaluate("()=>new Promise(r=>{const q=indexedDB.databases().then(async l=>{for(const d of l)if(d.name.includes('photo')){const o=indexedDB.open(d.name); o.onsuccess=()=>{const t=o.result.transaction('p','readwrite'); t.objectStore('p').clear(); t.oncomplete=()=>r(1);};}});})")
    r = view(); check('C3 보기용이 없으면 작은 사진을 보이고 그렇다고 말한다', r == (160, True), r)
    page.close()
    # 카메라가 열린 사이 앱이 정리됨 → 다시 켜서 '이어서 넣기' → 그 히트에 붙는다
    page = open_page(browser, [], errors); start_fishing(page); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    with page.expect_file_chooser() as fc: page.locator('#fishShot').click()
    page.reload(); page.wait_for_selector('#fishPage'); page.wait_for_timeout(500)
    page.evaluate("()=>{const cv=document.createElement('canvas'); cv.width=cv.height=40; const b=cv.toDataURL('image/jpeg').split(',')[1]; AndroidBridge.lostPhoto=()=>b; AndroidBridge.lostPhotoDone=()=>{window.__done=1;}; let l='cam'; AndroidBridge.takePickLost=()=>{const w=l; l=''; return w;}; window.__pickLost(); document.querySelector('#toast button').click();}")
    page.wait_for_timeout(600)
    r = page.evaluate("()=>[__QA.loadLog().length,Object.keys(__QA.phLoad()).length,document.querySelector('#photoPanel').classList.contains('show'),window.__done||0]")
    check('D1 앱이 정리됐다 다시 켜져도 찍던 히트에 붙는다', r == [1, 1, False, 1], r)
    page.close()
    # 사진을 다루는 사이 그 히트를 지움 → 되돌리기가 남고, 되돌리면 사진도 있다
    page = open_page(browser, [], errors); start_fishing(page); page.locator('#fishBite').click(); page.wait_for_timeout(300)
    with page.expect_file_chooser() as fc: page.locator('#fishShot').click()
    page.locator('#fishRecentList .frDel').click(); page.wait_for_timeout(200)
    fc.value.set_files({'name': 'a.png', 'mimeType': 'image/png', 'buffer': PNG}); page.wait_for_timeout(700)
    r = page.evaluate(TOAST); check('D2 지운 뒤 늦게 온 사진이 되돌리기를 덮지 않는다', '지웠어요' in r, r)
    page.locator('#toast .undo').click(); page.wait_for_timeout(300)
    r = page.evaluate("()=>[__QA.loadLog().length,Object.keys(__QA.phLoad()).length]"); check('D3 되돌리면 사진도 있다', r == [1, 1], r)
    page.close()
    # 앨범 여러 장: 위치 없는 다음 사진은 앞에서 고른 자리를 미리 골라 둔다
    page = open_page(browser, [], errors); page.locator('.mainNav [data-main-tab=record]').click(); page.evaluate("()=>document.querySelector('#photoAdd').click()"); page.wait_for_timeout(300)
    page.locator('#photoFile').set_input_files([{'name': f'{i}.png', 'mimeType': 'image/png', 'buffer': PNG if i else base64.b64decode(base64.b64encode(buf.getvalue()))} for i in range(2)]); page.wait_for_timeout(900)
    page.locator('#photoTime').fill((START - timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')); page.locator('#photoPlace').select_option('p0'); nm = page.locator('#photoName').input_value(); page.locator('#photoSave').click(); page.wait_for_timeout(900)
    r = page.evaluate("()=>[document.querySelector('#photoCount').textContent,document.querySelector('#photoPlace').selectedOptions[0].textContent,document.querySelector('#photoName').value,document.querySelector('#photoTimeMsg').textContent]")
    check('F1 두 번째 사진은 앞 사진의 자리가 골라져 있고 그렇다고 말한다', '2번째' in r[0] and nm and r[1] == nm and r[2] == nm and '앞 사진과 같게' in r[3], [nm, r])
    page.locator('#photoTime').fill((START - timedelta(days=2, hours=1)).strftime('%Y-%m-%dT%H:%M')); page.locator('#photoSave').click(); page.wait_for_timeout(700)
    r = page.evaluate("()=>__QA.loadLog().map(x=>[x.lat,x.lng])"); check('F2 두 기록의 자리가 같다', len(r) == 2 and r[0] == r[1], r)
    page.close()
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
