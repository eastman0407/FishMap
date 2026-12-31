"""2026-12-23 QA에서 찾은 결함의 회귀 시험."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
BRIDGE = 'window.alarms={};' + BRIDGE.replace(
    "scheduleAlarm(id,at,title) { (window.alarms ??= {})[id]={at,title}; return 'exact'; },",
    "scheduleAlarm(id,at,title,text,until) { if(window.failAlarm)return 'err'; (window.alarms ??= {})[id]={at,title,until}; return 'exact'; },\n  notifyStatus() { return 'ok'; },")


def open_app(browser, rocks=True):
    page = page_for(browser, True)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:200]))
    if not rocks:
        page.route('**/rocks.json', lambda r: r.fulfill(json=[]))
        page.reload()
    page.wait_for_timeout(1800)
    return page, errors


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)

    page, errors = open_app(browser)
    got = page.evaluate("""async()=>{ const SC=12, D=171*SC, ST=147*SC, out=[];
      const at=async(la,lo)=>{const p=__QA.map.project([la,lo],15), ix=Math.floor(p.x/ST), iy=Math.floor(p.y/ST);
        const T={lv:15,ox:ix*ST,oy:iy*ST,gx:171,gy:171}; const s=await __QA.coastMask(T); if(!s)return null;
        return s[Math.floor((p.y-T.oy)/SC)*171+Math.floor((p.x-T.ox)/SC)];};
      return [await at(34.92075,128.03358), await at(34.9219,128.0327), await at(34.9300,128.0250), await at(34.9150,128.0280)]; }""")
    check('창선대교 물목은 물, 창선도 안쪽은 벽(해안선 자료)', got[:3] == [0, 0, 0] and got[3] == 1, got)
    page.close()


    page, errors = open_app(browser)
    got = page.evaluate("""()=>{ const c=__QA.map.getCenter(); return __QA.riseShoreNoMask(c.lat,c.lng); }""")
    check('S1 바다 판별 자료가 없으면 뭍 방향을 말하지 않는다', got is None, got)

    page.click('#fishStart'); page.wait_for_timeout(800)
    page.click('#fishBite'); page.wait_for_timeout(900)
    page.locator('#toast button').first.click(); page.wait_for_timeout(900)
    got = page.evaluate("""()=>[document.body.dataset.main, document.querySelector('#planPanel').classList.contains('show'),
        !!document.querySelector('#logList li.open'), document.activeElement.matches('#logList li.editing [data-e=fish]'), document.querySelector('#toast').innerText]""")
    check('F1 어종·메모 적기 → 방금 기록의 어종 칸이 바로 열린다', got[:4] == ['record', False, True, True] and '저장 공간' not in got[4], got)
    check('F1 스크립트 오류 없음', not errors, errors[:2])
    page.close()

    page, errors = open_app(browser)
    page.click('#todayAlert'); page.wait_for_timeout(1500)
    first = page.evaluate("Object.keys(window.alarms)")
    until = page.evaluate("Object.values(window.alarms).every(a=>+a.until>=+a.at)")
    check('S5 휴대폰에 위험 시각도 함께 넘긴다', bool(first) and until, first)
    page.evaluate("window.failAlarm=true")
    moved = page.evaluate("""()=>{const a=JSON.parse(AndroidBridge.getPref('alertSet')); a.lat+=0.05; AndroidBridge.setPref('alertSet',JSON.stringify(a)); return 1}""")
    page.evaluate("__QA.renderToday()"); page.click('#todayAlert'); page.wait_for_timeout(1500)
    kept = page.evaluate("Object.keys(window.alarms)")
    check('S4 새 예약이 실패하면 옛 알림이 남는다', kept == first, [first, kept])
    page.close()

    page, errors = open_app(browser, rocks=False)
    visible = page.locator('#todayAlert').is_visible()
    title = page.locator('#todayRockTitle').inner_text()
    check('F2 바위 자료가 없어도 만조 알림 단추가 보인다', visible and '만조' in title, [visible, title])
    if visible:
        page.click('#todayAlert'); page.wait_for_timeout(1500)
    check('F2 누르면 만조 알림이 예약된다', page.evaluate("Object.values(window.alarms).some(a=>a.title.includes('만조'))"))
    page.close()

    page, errors = open_app(browser)
    csv = '"날짜","시각","위도","경도"\n"2026-12-01","09:00","34.9","128.0"\n"2026-12-02","09:00","abc","abc"\n'
    page.evaluate("""()=>{__QA.saveLog([{t:1000,lat:34.9,lng:128,name:'옛'}]); __QA.phSet(__QA.loadLog()[0],'data:image/jpeg;base64,AA')}""")
    page.click('[data-main-tab=record]'); page.wait_for_timeout(500)
    page.evaluate("t=>__QA.logImportText(t)", csv); page.wait_for_timeout(300)
    got = page.evaluate("[__QA.loadLog().length, __QA.loadLog()[0].t, document.querySelector('#toast').innerText]")
    check('S7 못 읽은 줄이 있으면 바꾸기 전에 묻는다', got[1] == 1000 and '못 읽었어요' in got[2], got)
    page.locator('#toast button').first.click(); page.wait_for_timeout(300)
    page.evaluate("__QA.phCleanup()")
    check('S6 되돌리기 사본의 사진은 남는다', page.evaluate("Object.keys(__QA.phLoad()).some(k=>k.split('|')[0]==='1000')"))
    before = len(errors); page.reload(); page.wait_for_timeout(2500)
    check('S8 저장한 기록이 있어도 다시 열 때 오류가 없다', errors[before:] == [] and page.evaluate("typeof window.__QA.loadLog==='function'&&__QA.loadLog().length>0"), errors[before:])
    page.evaluate("()=>{const a=__QA.loadLog(); a.unshift({t:Date.now(),lat:34.9,lng:128,name:'새'}); __QA.saveLog(a); __QA.logUndoImport()}")
    names = page.evaluate("__QA.loadLog().map(r=>r.name)")
    check('9 되돌려도 가져온 뒤 적은 기록은 남는다', names == ['새', '옛'], names)
    page.click('[data-main-tab=record]'); page.wait_for_timeout(500)
    page.evaluate("__QA.renderLog()")
    li = page.locator('#logList>li').nth(1)
    li.locator('[data-more]').click(); li.locator('[data-edit]').click()
    li.locator('[data-phdel]').click(); li.locator('[data-ecancel]').click(); page.wait_for_timeout(300)
    check('F6 편집을 취소하면 지운 사진이 돌아온다', page.evaluate("Object.keys(__QA.phLoad()).some(k=>k.split('|')[0]==='1000')"))
    page.evaluate("()=>{const o=Storage.prototype.setItem; window.block=()=>Storage.prototype.setItem=function(k,v){if(k==='fishmap.log.v1')throw new Error('full'); return o.call(this,k,v)}}")
    li = page.locator('#logList>li').nth(0)
    li.locator('[data-more]').click(); li.locator('[data-edit]').click()
    li.locator('[data-del]').click(); page.wait_for_timeout(300)
    page.evaluate("()=>{window.block()}"); page.locator('#toast button').first.click(); page.wait_for_timeout(300)
    msg = page.locator('#toast').inner_text()
    check('F8 되돌리기 저장이 실패하면 사실대로 알린다', '못했어요' in msg, msg)
    page.close()

    page, errors = open_app(browser)
    two = '"날짜","시각","위도","경도"\n"2026-12-01","09:00","34.9","128.0"\n'
    page.evaluate("()=>__QA.saveLog([{t:1000,lat:34.9,lng:128,name:'옛'}])")
    page.click('[data-main-tab=record]'); page.wait_for_timeout(500)
    for _ in range(2):
        page.evaluate("t=>__QA.logImportText(t)", two); page.wait_for_timeout(300)
        page.locator('#toast button').first.click(); page.wait_for_timeout(300)
    same = page.locator('#toast').inner_text()
    check('F9b 바뀐 것이 없으면 그렇게 알리고 되돌리기를 내지 않는다', '바뀐 기록이 없어요' in same, same)
    page.evaluate("__QA.logUndoImport()")
    names = page.evaluate("__QA.loadLog().map(r=>r.name)")
    check('F9 같은 파일을 두 번 넣어도 처음 기록으로 되돌릴 수 있다', names == ['옛'], names)
    page.evaluate("()=>{__QA.saveLog([{t:2000,lat:34.9,lng:128,name:'메모',memo:'첫 줄\\n둘째 줄'}]); __QA.renderLog()}")
    li = page.locator('#logList>li').nth(0)
    li.locator('[data-more]').click(); li.locator('[data-edit]').click()
    li.locator('[data-esave]').click(); page.wait_for_timeout(300)
    memo = page.evaluate("__QA.loadLog()[0].memo")
    check('F10 메모를 안 고치고 저장하면 줄바꿈이 남는다', memo == '첫 줄\n둘째 줄', repr(memo))
    page.close()

    page, errors = open_app(browser)
    page.click('[data-main-tab=record]'); page.wait_for_timeout(500)
    page.locator('#photoAdd:visible, #photoAdd2:visible').first.click(); page.wait_for_timeout(300)
    page.set_input_files('#photoFile', files=[{'name': 'x.jpg', 'mimeType': 'image/jpeg', 'buffer': b'broken'}]); page.wait_for_timeout(800)
    msg = page.locator('#photoErr').inner_text()
    check('F7 읽지 못한 사진은 바로 알린다', '읽지 못했어요' in msg, msg)
    page.close()

    page, errors = open_app(browser)
    page.click('[data-main-tab=map]'); page.wait_for_timeout(600)
    page.evaluate("()=>{const s=document.querySelector('#recDay'); s.innerHTML=''; __QA.recDayOpts(); s.value='3'}")
    day = page.evaluate("document.querySelector('#recDay').value")
    check('F3 처음 여는 추천에서도 고른 날이 잡힌다', day == '3', day)
    page.close()

    page, errors = open_app(browser)
    page.evaluate("()=>{document.querySelector('#comparePanel').classList.add('show')}"); page.wait_for_timeout(400)
    inside = page.evaluate("document.querySelector('#comparePanel').contains(document.activeElement)")
    page.keyboard.press('Escape'); page.wait_for_timeout(300)
    check('F12 비교 창은 초점이 안에 들고 Esc로 닫힌다', inside and not page.locator('#comparePanel').is_visible(), inside)
    check('스크립트 오류 없음', not errors, errors[:2])
    page.close()

    page, errors = open_app(browser)
    page.click('[data-main-tab=record]'); page.wait_for_timeout(500)
    page.evaluate("()=>{__QA.saveLog([{t:1000,lat:34.9,lng:128,name:'옛'}]); __QA.renderLog()}")
    page.evaluate("t=>__QA.logImportText(t)", '"날짜","시각","위도","경도"\n"2026-12-01","09:00","34.9","128.0"\n')
    page.locator('#toast button').first.click(); page.wait_for_timeout(200)
    page.evaluate("()=>{const a=__QA.loadLog(); a.unshift({t:a[0].t,lat:35.5,lng:129,name:'같은 시각 다른 자리'}); __QA.saveLog(a); __QA.logUndoImport()}")
    got = page.evaluate("__QA.loadLog().map(r=>r.name)")
    check('검토 5 같은 시각의 다른 자리 기록은 되돌려도 남는다', '같은 시각 다른 자리' in got, got)
    page.evaluate("()=>{__QA.renderLog(); window.__safetyPermissionResult(false)}")
    check('스크립트 오류 없음(가져오기)', not errors, errors[:2])
    page.close()

    print(f'결과: {sum(results)}/{len(results)}')
    raise SystemExit(0 if all(results) else 1)
