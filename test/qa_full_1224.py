"""저장 공간이 꽉 찼을 때 기능마다 사실대로 말하고 이전 자료를 지키는지."""
import json
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('GEOMETRY =')[0])
from PIL import Image

results = []


def check(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


T = int(START.timestamp() * 1000)
rec = lambda i, **k: {**dict(t=T - i * 7200000, lat=34.925, lng=128.07, name=f'자리{i}', ld=1, mul='5물', phase='들물', st='삼천포', rg=2, sp=.5, dir='북',
                             wind=3, wdir='남풍', fish='', memo='', wt=14, wav=.5, sky='맑음', rain=0, sc=None, scs=''), **k}
FULL = """()=>{window.__set=window.__set||Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.startsWith('fishmap.'))throw new DOMException('full','QuotaExceededError');return window.__set.call(this,k,v);}}"""
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    br = launch_chromium(pw)
    errs = []
    page = br.new_page(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, timezone_id='Asia/Seoul', locale='ko-KR')
    page.set_default_timeout(8000)
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.clock.set_fixed_time(START)
    page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL) + "localStorage.setItem('qa:fishTarget','galchi');")
    page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
    page.route('**/leaflet.min.js', lambda r: r.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.goto(APP_URL)
    page.evaluate("l=>{localStorage.setItem('fishmap.log.v1',JSON.stringify(l));localStorage.setItem('fishmap.rest.v1',JSON.stringify([{...l[0],rest:1,why:[]}]));}", [rec(1), rec(2)])
    page.reload()
    page.wait_for_timeout(700)
    page.locator('#todayChoose').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    raw = lambda k: page.evaluate("k=>localStorage.getItem(k)", k)
    toast = lambda: page.locator('#toast').inner_text()
    before = raw('fishmap.log.v1'), raw('fishmap.rest.v1')
    same = lambda: (raw('fishmap.log.v1'), raw('fishmap.rest.v1')) == before
    page.locator('#fishStart').click()
    page.wait_for_timeout(500)
    page.evaluate(FULL)
    page.locator('#fishBite').click()
    check('Q1 입질 저장 실패를 알리고 기록은 그대로', '저장하지 못했어요' in toast() and same(), toast())
    page.locator('#depthSonar').fill('30')
    page.locator('#depthSonar').press('Enter')
    check('Q2 바닥 값은 이번 낚시에 쓰고, 다음 낚시용으로 못 남긴 것을 알림', '30 m' in page.locator('#depthSrc').inner_text() and '바닥 값을 저장하지 못했어요' in toast(), toast())
    page.clock.set_fixed_time(START + timedelta(minutes=30))
    page.locator('#fishEnd').click()
    page.locator('#restSave').click()
    check('Q3 쉬어간 날 저장 실패: 알리고 창과 낚시를 그대로 둠', '저장하지 못했어요' in toast() and page.locator('#restPanel .pbox').is_visible() and same()
          and page.evaluate('document.body.dataset.main') == 'fish', toast())
    page.locator('#restSkip').click()
    page.wait_for_timeout(300)
    page.locator('[data-main-tab=record]').click()
    pic = os.path.join(tmp, 'a.jpg')
    Image.new('RGB', (320, 240), (30, 90, 60)).save(pic)
    page.locator('#photoAdd').click()
    page.set_input_files('#photoFile', [pic, pic])
    page.wait_for_selector('#photoBody:not([hidden])')
    page.locator('#photoTime').fill((START - timedelta(days=3)).strftime('%Y-%m-%dT%H:%M'))
    page.locator('#photoPlace').select_option('map')
    page.locator('#photoSave').click()
    check('Q4 사진 기록 저장 실패: 이유를 알리고 그 사진에 머묾', '저장하지 못했어요' in page.locator('#photoErr').inner_text() and '1번째' in page.locator('#photoCount').inner_text() and same())
    page.locator('#photoClose').click()
    li = page.locator('#logList>li').first
    li.locator('[data-more]').click(); li.locator('[data-edit]').click()   # 2026-12-28: 편집은 펼친 기록 안에 있다
    li.locator('[data-e=memo]').fill('고친 메모')
    li.locator('[data-esave]').click()
    check('Q5 편집 저장 실패: 쓰던 글이 남음', '저장하지 못했어요' in li.locator('.eErr').inner_text() and li.locator('[data-e=memo]').input_value() == '고친 메모' and same())
    li.locator('[data-del]').click()
    check('Q6 지우기 실패: 목록이 그대로', '지우지 못했어요' in toast() and same() and page.locator('#logList>li').count() == 2, toast())
    page.locator('#toast').evaluate("e=>e.textContent=''")
    page.locator('#restList [data-rest-del]').click()
    page.wait_for_timeout(100)
    check('Q7 쉬어간 날 지우기 실패도 알림', '지우지 못했어요' in toast() and same() and page.locator('#restList li').count() == 1, toast())
    check('Q8 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
