"""앱이 꺼졌다 다시 열리거나, 화면이 꺼졌다 켜지거나, 자정·권한·연결이 바뀌는 동안의 동작을 본다."""
import json
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

ROCKS = [[*SPOT, 1, -1.2]]
HIDE = "h=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});document.dispatchEvent(new Event('visibilitychange'))}"
at = lambda **k: START + timedelta(**k)


def again(page):
    """앱을 완전히 닫았다 다시 연 것과 같다(저장된 값만 남는다)."""
    page.goto(APP_URL)
    page.wait_for_timeout(900)


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    # 1. 물 차오름 경고: 미루기·확인이 다시 연 뒤에도 남는다
    page = open_page(browser, ROCKS, errors)
    start_fishing(page)
    page.clock.set_fixed_time(at(minutes=40))
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(400)
    page.evaluate('__QA.riseCheck(%s,%s,true)' % tuple(SPOT))
    check('R1 잠기기 20분 전 경고', visible(page, '#riseWarn'))
    page.locator('#riseLater').click()
    again(page)
    page.wait_for_function('__QA.FOLLOW.on')
    page.clock.set_fixed_time(at(minutes=43))
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(1200)
    page.evaluate('__QA.riseCheck(%s,%s,true)' % tuple(SPOT))
    ev = page.evaluate('!!__QA.RISE.ev')
    check('R2 미룬 뒤 3분 만에 다시 열면 전체 경고 대신 띠로 남는다', ev and not visible(page, '#riseWarn') and (visible(page, '#riseBand') or visible(page, '#risePill')), ev)
    page.clock.set_fixed_time(at(minutes=51))
    page.evaluate('__QA.riseCheck(%s,%s,true)' % tuple(SPOT))
    check('R3 10분이 지나면 다시 경고한다', visible(page, '#riseWarn'))
    page.locator('#riseOk').click()

    # 2. 화면을 1분 넘게 껐다 켜면 앞 자리로 새 경고를 켜거나 기록하지 않는다
    page.close()
    page = open_page(browser, ROCKS, errors)
    start_fishing(page)
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_timeout(300)
    page.evaluate(HIDE, True)
    page.clock.set_fixed_time(at(minutes=35))
    page.evaluate(HIDE, False)
    check('R4 새 위치가 오기 전에는 앞 자리로 판단하지 않는다', page.evaluate('__QA.RISE.pos===null&&!__QA.RISE.ev') and not visible(page, '#riseWarn'))
    tab(page, 'today')
    tab(page, 'record')
    page.evaluate("()=>{document.querySelector('#photoAdd').click();document.querySelector('#photoManual').click()}")
    got = page.evaluate("[document.querySelector('#photoPlace').value,[...document.querySelectorAll('#photoPlace option')].map(o=>o.value)]")
    check("R5 손으로 기록할 때도 오래된 '내 위치'는 고를 수 없다", got[0] != 'me' and 'me' not in got[1], got)
    page.evaluate('__onBack();__onBack()')
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.evaluate("()=>{document.querySelector('#photoAdd').click();document.querySelector('#photoManual').click()}")
    check("R6 새 위치가 오면 다시 '내 위치'를 쓴다", page.evaluate("document.querySelector('#photoPlace').value") == 'me')
    if visible(page, '#riseWarn'):   # 새 위치에서 제대로 뜬 경고는 확인하고 지나간다
        page.locator('#riseOk').click()
    page.evaluate("()=>{document.querySelector('#photoClose')?.click()}")
    page.evaluate("()=>{for(let i=0;i<4&&document.querySelector('#photoPanel').checkVisibility();i++)__onBack()}")

    # 3. 낚시 중 멈춘 지도 이동은 다시 열어도 멈춘 채로
    page.evaluate("document.querySelector('[data-main-tab=map]').click()")
    page.evaluate("__QA.FOLLOW.camFree||_map.fire('dragstart')")
    free = page.evaluate('__QA.FOLLOW.camFree')
    again(page)
    page.wait_for_function('__QA.FOLLOW.on')
    check('R7 멈춘 지도 이동을 지킨다', free and page.evaluate('__QA.FOLLOW.camFree'), free)
    page.close()

    # 4. 휴대폰이 알림을 막으면 켜진 것처럼 보이지 않는다
    page = open_page(browser, ROCKS, errors)
    page.locator('#todayAlert').click()
    page.wait_for_timeout(500)
    on = read(page, '#todayAlert')
    page.evaluate("()=>{window.notificationPermission='off';__safetyNotificationsChanged()}")
    page.wait_for_timeout(500)
    off = read(page, '#todayAlert')
    page.locator('#todayAlert').click()
    page.wait_for_timeout(300)
    kept = page.evaluate("JSON.parse(localStorage.getItem('qa:alertSet')).items.length")
    check("R8 알림이 막히면 '알림 막힘'이고, 눌러도 예약은 지워지지 않는다", on == '알림 끄기' and off == '알림 막힘' and kept > 0 and '폰 설정' in read(page, '#toast'), [on, off, kept])
    page.evaluate("()=>{window.notificationPermission='ok';__safetyNotificationsChanged()}")
    page.wait_for_timeout(500)
    check("R9 다시 허용하면 '알림 끄기'로 돌아온다", read(page, '#todayAlert') == '알림 끄기', read(page, '#todayAlert'))
    page.close()

    # 5. 자정을 넘겨 이어지는 승부시간: 만조 23:30이면 01:00까지다
    page = open_page(browser, ROCKS, errors)
    page.clock.set_fixed_time(START.replace(hour=0, minute=15) + timedelta(days=1))
    page.evaluate("""()=>{const d=new Date();d.setHours(0,0,0,0);const T=__QA.TIDE.cur,b=d.getTime(),t=[],h=[];
      for(let m=-30*60;m<=54*60;m+=10){t.push(b+m*60000);h.push(1.5+1.2*Math.cos((m+30)/(12.4*60)*2*Math.PI));} T.ser={...T.ser,ex:null,unit:1,t,h,at:Date.now()}; T.at=Date.now(); T.la=34.92;T.lo=128.07;}""")
    page.evaluate("()=>{document.querySelector('[data-main-tab=map]').click();document.querySelector('[data-main-tab=today]').click()}")
    page.wait_for_timeout(700)
    hours = [read(page, '#todayBestLabel'), read(page, '#todayHours')]
    check('R10 새벽 0시 15분에도 어젯밤에 시작한 승부시간이 보인다', '어제' in ' '.join(page.locator('#todayPage').inner_text().split('\n')), hours)
    page.close()

    # 6. 뒤로 가기와 자리 고르기
    page = open_page(browser, ROCKS, errors)
    tab(page, 'map')
    page.evaluate("__QA.select(34.92,128.07,'시험 자리')")
    page.wait_for_timeout(500)
    page.evaluate("document.querySelector('[data-timechip]')?.click()")
    mode = page.evaluate("document.querySelector('#timeBack').checkVisibility()")
    page.evaluate('__onBack()')
    page.wait_for_timeout(300)
    check('R11 시각 고르기에서 뒤로 가면 자리 카드로 돌아간다', mode and visible(page, '#fCard'), mode)

    # 7. 대답이 오지 않는 요청은 정한 시간 뒤에 실패로 끝난다
    fails = page.evaluate("""async()=>{const real=window.setTimeout; window.setTimeout=(f,ms,...a)=>real(f,ms===300000?50:ms,...a);
      const get=AndroidBridge.httpGet; AndroidBridge.httpGet=()=>{}; __QA.ROMS.mem.clear(); __QA.RD.have=null; _map.fire('moveend'); await new Promise(k=>real(k,1200)); const busy=__QA.RD.loading;
      await new Promise(k=>real(k,6000)); const r=[busy,__QA.RD.loading,document.querySelector('.samplebadge').textContent];
      AndroidBridge.httpGet=get; window.setTimeout=real; return r;}""")
    check('R12 끝내 대답이 없는 요청도 묶이지 않는다', fails[1] is False and '못 받' in fails[2], fails)

    # 8. 폰이 저장하지 못했다고 하면 오늘 자리를 바꿨다고 하지 않는다
    was = page.evaluate("localStorage.getItem('qa:todayPlaceV1')")
    tab(page, 'today')
    page.evaluate("()=>{const p=AndroidBridge.setPref; AndroidBridge.setPref=()=>false; window.__back=()=>{AndroidBridge.setPref=p};}")
    page.evaluate("()=>{document.querySelector('#todayPlace').click()}")
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel [data-today-place], #todayPlacePanel button').filter(has_text='통영').first.click()
    page.wait_for_timeout(500)
    check('R13 저장하지 못하면 성공이라고 하지 않는다', '저장하지 못했어요' in read(page, '#toast') and page.evaluate("localStorage.getItem('qa:todayPlaceV1')") == was, read(page, '#toast'))
    page.evaluate('__back()')

    # 9. 끊긴 기록 글: 온전한 기록을 건지고 원본·사진을 지킨다
    rows = [{'t': 1765000000000 + i * 3600000, 'lat': 34.92, 'lng': 128.07, 'name': '이름에 } 와 " 가 있는 곳', 'fish': '감성돔'} for i in range(4)]
    text = json.dumps(rows, ensure_ascii=False)[:-30]
    pics = {str(rows[3]['t']): 'data:image/jpeg;base64,AAAA', str(rows[0]['t']): 'data:image/jpeg;base64,BBBB'}
    page.evaluate("([a,b])=>{localStorage.setItem('fishmap.log.v1',a);localStorage.setItem('fishmap.logph.v1',b);localStorage.removeItem('fishmap.log.bak.v1')}", [text, json.dumps(pics)])
    again(page)
    kept = page.evaluate("[JSON.parse(localStorage.getItem('fishmap.log.v1')).length,localStorage.getItem('fishmap.log.broken.v1'),Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1'))).length]")
    check('R14 깨진 기록에서 온전한 3건을 건지고 원본과 사진을 남긴다', kept[0] == 3 and kept[1] == text and kept[2] == 2, [kept[0], kept[2]])
    # 자리가 빠진 기록이 섞여 있어도 새 기록 창이 열리고 그 기록은 남는다
    page.evaluate("r=>localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:1764000000000,name:'자리 없음'},...r]))", rows[:2])
    again(page)
    tab(page, 'record')
    page.evaluate("()=>{document.querySelector('#photoAdd').click();document.querySelector('#photoManual').click()}")
    check('R15 자리가 빠진 기록이 있어도 새 기록 창이 열리고, 그 기록도 남는다', visible(page, '#photoPlace') and page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')).length") == 3)
    # 알림 항목 하나가 깨진 경우
    page.evaluate("()=>localStorage.setItem('qa:alertSet',JSON.stringify({lat:34.92,lng:128.07,name:'x',items:[null,{id:1}]}))")
    again(page)
    check('R16 깨진 알림 항목이 있어도 앱이 열린다', page.evaluate("document.body.dataset.main") == 'today' and visible(page, '#todayPage'))

    # 10. 옛 묶음 꼴이 끊겨도 안쪽 기록을 건지고, 처음 깨진 원본은 덮지 않는다
    first = page.evaluate("localStorage.getItem('fishmap.log.broken.v1')")
    old = json.dumps({'list': rows, 'bak': [{'foo': 1}]}, ensure_ascii=False)[:-5]
    page.evaluate("([a])=>{localStorage.setItem('qa:alertSet','null');localStorage.setItem('fishmap.log.v1',a)}", [old])
    again(page)
    kept = page.evaluate("[JSON.parse(localStorage.getItem('fishmap.log.v1')).length,localStorage.getItem('fishmap.log.broken.v1'),localStorage.getItem('fishmap.log.broken2.v1')]")
    check('R18 끊긴 옛 묶음에서도 4건을 건지고 두 원본을 모두 남긴다', kept[0] == 4 and kept[1] == first and kept[2] == old, kept[0])
    page.evaluate("a=>{const m=JSON.parse(localStorage.getItem('fishmap.logph.v1'));m['1799999999999']='data:image/jpeg;base64,CCCC';localStorage.setItem('fishmap.logph.v1',JSON.stringify(m))}", 0)
    again(page)
    check('R19 어느 기록에도 없는 사진만 지운다', page.evaluate("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1'))).length") == 2)

    # 11. 끝내기 → 잡은 게 있어요 → 기록을 넣으면 낚시도 끝난다. 그냥 닫으면 이어진다
    page.close()
    page = open_page(browser, [], errors)
    start_fishing(page)
    page.locator('#fishBite').click()
    page.wait_for_timeout(300)
    check('R20 히트를 남기면 어느 자리인지 함께 알린다', '삼천포항' in read(page, '#toast'), read(page, '#toast'))
    page.locator('#fishEnd').click()
    page.wait_for_timeout(300)
    page.clock.set_fixed_time(at(minutes=2))   # 다른 낚시로 치게 시작 시각을 달리한다
    start_fishing(page)
    page.clock.set_fixed_time(at(minutes=40))
    page.locator('#fishEnd').click()
    page.locator('#restBite').click()
    page.locator('#photoClose').click()
    page.evaluate("()=>{document.querySelector('#photoAdd').click();document.querySelector('#photoManual').click();document.querySelector('#photoPlace').value='map';document.querySelector('#photoSave').click()}")
    page.wait_for_timeout(400)
    dup = "document.querySelector('#photoDup').checkVisibility()&&[...document.querySelectorAll('#photoDup button')].at(-1).click()"
    page.evaluate(dup)
    go_on = page.evaluate("JSON.parse(localStorage.getItem('qa:fishingSession'))!==null")
    page.evaluate("document.querySelector('#photoPanel').classList.contains('show')&&document.querySelector('#photoClose').click()")
    check('R21 창을 닫은 뒤 따로 넣은 기록은 낚시를 끝내지 않는다', go_on)
    page.evaluate("()=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1'));localStorage.setItem('fishmap.log.v1','[]')}")
    page.evaluate("document.querySelector('[data-main-tab=today]').click()")
    page.evaluate("document.querySelector('#fishResume')?.click()")
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#fishEnd').click()")
    page.locator('#restBite').click()
    page.evaluate("()=>{document.querySelector('#photoManual').click();document.querySelector('#photoPlace').value='map';document.querySelector('#photoSave').click()}")
    page.wait_for_timeout(500)
    done = page.evaluate("[JSON.parse(localStorage.getItem('qa:fishingSession')),JSON.parse(localStorage.getItem('fishmap.log.v1')).length,document.body.dataset.main]")
    check('R22 끝내다가 기록을 넣으면 낚시까지 끝난다', done == [None, 1, 'today'], done)
    check('R23 낚시를 끝낸 것까지 한 번에 알린다', '기록을 넣었어요' in read(page, '#toast') and '낚시도 끝냈어요' in read(page, '#toast'), read(page, '#toast'))

    # 12. 자리 고르기를 그만두면 다음 지도 조작이 오늘 자리를 바꾸지 않는다
    place = "localStorage.getItem('qa:todayPlaceV1')"
    was = page.evaluate(place)
    for how in ('바깥 누름', '뒤로 가기'):
        page.evaluate("document.querySelector('[data-main-tab=today]').click()")
        page.evaluate("document.querySelector('#todayPlace').click()")
        page.locator('#todayPlaceSearch').click()
        page.wait_for_function("document.activeElement.id==='q'")
        page.locator('#q').fill('통영')
        page.locator('#q').press('Enter')
        page.wait_for_selector('#results div[data-lat], .results div[data-lat], div[role=button][data-lat]')
        page.evaluate("document.querySelector('#map').click()" if how == '바깥 누름' else '__onBack()')
        page.locator('#q').fill('통영')
        page.locator('#q').press('Enter')
        page.wait_for_selector('div[role=button][data-lat]')
        page.locator('#results [data-spot]:not([data-spot=""])').first.focus()
        page.keyboard.press('Enter')
        page.wait_for_timeout(500)
        check(f'R24 {how}: 검색을 그만두면 뒤의 검색은 지도에서만 움직인다(글쇠로도 고를 수 있다)', page.evaluate('document.body.dataset.main') == 'map' and page.evaluate(place) == was and '통영' in page.locator('#fishingPanel').inner_text(), [page.evaluate('document.body.dataset.main'), was, page.evaluate(place), page.locator('#fishingPanel').inner_text()[:80], page.locator('#results').inner_text()[:80]])
        page.evaluate('__onBack()')   # 지도에서 고르면 뜨는 자리 설명 창을 닫는다

    # 13. 안 보이는 지도는 그리지 않고, 돌아오면 다시 그린다
    frames = "async()=>{const real=requestAnimationFrame; let n=0; window.requestAnimationFrame=f=>{if(f.name==='loop')n++; return real(f)}; await new Promise(r=>setTimeout(r,1500)); window.requestAnimationFrame=real; return n}"
    on = page.evaluate(frames)
    page.evaluate("document.querySelector('[data-main-tab=record]').click()")
    page.wait_for_timeout(400)
    off = page.evaluate(frames)
    page.evaluate("document.querySelector('[data-main-tab=map]').click()")
    page.wait_for_timeout(400)
    back_on = page.evaluate(frames)
    check('R26 다른 탭에서는 지도를 그리지 않고, 돌아오면 다시 그린다', off <= 8 and on > off * 3 and back_on > off * 3, [on, off, back_on])

    # 14. 다른 탭에 다녀오면 '옮겨 찍기'는 끝난 것으로 본다
    page.evaluate("__QA.SHARE.move='받은 자리'")
    page.evaluate("document.querySelector('[data-main-tab=today]').click()")
    check('R27 지도를 떠나면 옮겨 찍기가 풀린다', page.evaluate('__QA.SHARE.move') is None)

    # 15. 깨진 옛 묶음: 메모에 bak이 있어도 건지고, 사본은 겹쳐 넣지 않는다
    got = page.evaluate('''()=>{const r=(t,memo)=>({t,lat:34.9,lng:128.1,name:'가',memo}), T=Date.now()-864e5, all=JSON.stringify({list:[r(T,'bak'),r(T+1,'a "bak": b')],bak:[r(T+2,'')]});
      return [__QA.logSalvage(all.slice(0,-1)).length,__QA.logSalvage(JSON.stringify([r(T,''),r(T,'')]).slice(0,-1)).length,
        __QA.logSalvage(JSON.stringify({list:[],bak:[r(T,'')]}).slice(0,-2)).length,__QA.logSalvage(JSON.stringify({bak:[r(T,'')]}).slice(0,-1)).length]}''')
    check('R28 메모의 bak은 열쇠로 보지 않고, 똑같은 두 건도 모두 건지고, 빈 목록에 지운 기록을 되살리지 않는다', got == [2, 2, 0, 1], got)

    # 16. 기록 표를 내보냈다 가져와도 진행 중인 낚시의 기록 수가 그대로다
    ses = page.evaluate('''()=>{const T=Date.now()-36e5; localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:T,ses:T-6e5,lat:34.9,lng:128.1,name:'가',fish:'감성돔'}]));
      const was=AndroidBridge.shareText; let csv=''; AndroidBridge.shareText=x=>{csv=x}; const add=HTMLElement.prototype.click; document.querySelector('#logCsv').click(); AndroidBridge.shareText=was;
      csv=csv||window.__shared||''; return csv?[__QA.logParse(csv)[0].ses,T-6e5]:null}''')
    check('R29 기록 표에 낚시 열쇠가 남는다', ses and ses[0] == ses[1], ses)

    # 17. 표를 읽는 사이 창을 닫으면 기록을 바꾸지 않는다
    was = page.evaluate("localStorage.getItem('fishmap.log.v1')")
    page.evaluate("document.querySelector('#dataMove').click()")
    page.evaluate('''()=>{const real=FileReader.prototype.readAsText; FileReader.prototype.readAsText=function(f,e){setTimeout(()=>real.call(this,f,e),400)};
      const d=new DataTransfer(); d.items.add(new File(['날짜,시각,장소,위도,경도\\n2026-12-01,07:00,나,34.8,128.2\\n'],'a.csv')); const i=document.querySelector('#logFile'); i.files=d.files; i.dispatchEvent(new Event('change')); document.querySelector('#moveClose').click();}''')
    page.wait_for_timeout(900)
    check('R30 읽는 사이 창을 닫으면 기록은 그대로다', page.evaluate("localStorage.getItem('fishmap.log.v1')") == was)

    check('R17 스크립트 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
