"""12-28 결함 찾기에서 나온 것들: 알림이 비거나 겹치는 경우, 설정에 다녀오기, 돌아갈 화면, 추천 기준, 늦은 검색, 포커스."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_redesign_fishing.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
ALARMS = "()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')"
TOAST = "()=>{const t=document.querySelector('#toast'); return getComputedStyle(t).display==='none'?'':t.innerText;}"
BACK = "()=>document.dispatchEvent(new Event('visibilitychange'))"
WAIT_ROCK = "()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}')['-2']"
ROCK = [[*SPOT, 1, -1.2]]


def armed(browser, errors):
    page = open_page(browser, ROCK, errors)
    start_fishing(page)
    page.evaluate('([a,b])=>gps.move(a,b)', SPOT)
    page.wait_for_function(WAIT_ROCK)
    return page


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    page = armed(browser, errors)
    page.evaluate("window.noTide=true"); page.evaluate('([a,b])=>gps.move(a,b)', [35.10, 129.03]); page.wait_for_timeout(300)
    page.locator('#fishMove').click(); page.wait_for_timeout(1500)
    t = page.locator('#fishPage').inner_text()
    check('A1 옮긴 뒤 남은 알림은 앞 자리 것이라고 말한다', '앞 자리' in t and '먼저 예약한' not in t, [x for x in t.split('\n') if '알림' in x])
    page.close()

    page = armed(browser, errors)
    page.locator('.mainNav [data-main-tab=today]').click(); page.wait_for_timeout(200)
    page.locator('#todayPage').get_by_role('button', name='알림 켜기').first.click()
    page.wait_for_function("()=>Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).some(k=>+k>0)")
    r = page.evaluate(ALARMS)
    texts = [v['title'] for k, v in r.items()]
    check('A2 낚시 중 알림을 켜도 같은 잠김을 두 번 알리지 않는다', '-2' not in r and len(texts) == len(set(texts)), r)
    page.close()

    page = armed(browser, errors)
    page.add_init_script('window.noTide=true'); page.reload(); page.wait_for_timeout(1200)   # 앱을 다시 열어 받아 둔 조석까지 없앤다
    # 예약이 앞으로 1분 뒤, 잠김은 30분 뒤인 상태를 만든다
    page.evaluate("""()=>{const k='qa:'+Object.keys(localStorage).map(x=>x.replace(/^qa:/,'')).find(x=>/fish.*session/i.test(x)), s=JSON.parse(localStorage.getItem(k)), r=s.alarms.find(x=>x.kind==='rock');
      r.at=Date.now()+60000; r.ms=Date.now()+30*60000; localStorage.setItem(k,JSON.stringify(s));}""")
    page.reload(); page.wait_for_timeout(800); at = START.timestamp() + 60
    if not page.locator('#fishEnd').is_visible():
        page.locator('#fishResume').click()
    page.clock.set_fixed_time(datetime.fromtimestamp(at - 5, KST)); page.locator('#fishEnd').click(); page.wait_for_timeout(200)
    gone = '-2' not in page.evaluate(ALARMS)
    page.clock.set_fixed_time(datetime.fromtimestamp(at + 5, KST)); page.locator('#toast .undo').click(); page.wait_for_timeout(400)
    r = page.evaluate(ALARMS)
    check('A3 되돌리는 사이 울릴 시각이 지났으면 곧바로 알린다', gone and r.get('-2', {}).get('at', 0) / 1000 >= at + 5, [gone, r])
    page.close()

    page = open_page(browser, ROCK, errors)
    page.evaluate("()=>{window.notificationPermission='off'; window.opened=0; AndroidBridge.openNotifySettings=()=>{window.opened++;};}")
    on = page.locator('#todayPage').get_by_role('button', name='알림 켜기').first
    on.click(); page.locator('#toast button').first.click(); page.wait_for_timeout(200)
    page.evaluate(BACK); page.wait_for_timeout(400); n0 = len(page.evaluate(ALARMS))
    on.click(); page.locator('#toast button').first.click()
    page.evaluate("()=>{window.notificationPermission='ok';}"); page.evaluate(BACK); page.wait_for_timeout(900)
    n1 = len(page.evaluate(ALARMS))
    check('A4 알림을 허용하고 돌아오면 이어서 켜지고, 허용하지 않으면 그대로', n0 == 0 and n1 >= 1, [n0, n1, page.evaluate('window.opened')])
    page.close()

    page = open_page(browser, ROCK, errors)
    page.evaluate("()=>{window.opened=0; AndroidBridge.exactAlarmOk=()=>'no'; AndroidBridge.openExactAlarmSettings=()=>{window.opened++;};}")
    page.locator('#todayPage').get_by_role('button', name='알림 켜기').first.click(); page.wait_for_timeout(200)
    page.evaluate(BACK); page.wait_for_timeout(500)
    check('A5 설정을 열기 전에 앱을 오가도 멋대로 예약하지 않는다', len(page.evaluate(ALARMS)) == 0 and page.evaluate('window.opened') == 0, page.evaluate(ALARMS))
    page.close()

    page = open_page(browser, ROCK, errors)
    page.evaluate("()=>__QA.saveLog([{t:Date.now()-3*864e5,lat:34.925,lng:128.07,name:'옛 기록',fish:'문어'}])")
    start_fishing(page)
    page.locator('#fishBite').click(); page.wait_for_timeout(300)
    page.locator('#fishNote').click(); page.wait_for_timeout(400)
    cards = page.locator('#logList>li'); first = page.locator('#logList>li.editing').get_attribute('data-t')
    other = page.locator(f'#logList>li:not([data-t="{first}"])').first
    other.locator('.moreBtn').click(); other.locator('[data-edit]').click(); page.wait_for_timeout(200)
    other.get_by_role('button', name='저장', exact=True).click(); page.wait_for_timeout(300)
    mid = page.evaluate('document.body.dataset.main')
    mine = page.locator(f'#logList>li[data-t="{first}"]')
    if 'editing' not in (mine.get_attribute('class') or ''):
        if 'open' not in (mine.get_attribute('class') or ''):
            mine.locator('.moreBtn').click()
        mine.locator('[data-edit]').click()
    mine.get_by_role('button', name='저장', exact=True).click(); page.wait_for_timeout(300)
    end = page.evaluate('document.body.dataset.main')
    check('B1 다른 기록을 먼저 저장해도, 히트한 기록을 저장하면 낚시 화면으로 돌아온다', mid == 'record' and end == 'fish', [mid, end])
    page.close()

    page = open_page(browser, [], errors)
    r = page.evaluate("""()=>{const Q=__QA, T=Date.now(), rec=(i,way)=>({t:T-(i+1)*864e5,lat:34.925,lng:128.07,name:'가',way,sp:.6+i*.01,fish:'문어'});
      Q.setPref('patOn','1'); Q.setPref('fishWay','w'); const q=Q.nowRecQ(), k=()=>Q.nowRecKey(q,1);
      Q.saveLog(Array.from({length:12},(_,i)=>rec(i,'w'))); const a=k(), a2=k(); const l=Q.loadLog(); for(const x of l.slice(0,9))x.way='b'; Q.saveLog(l); const b=k(); return [a===a2,a!==b,a,b];}""")
    check('B2 워킹·선상을 고쳐 내 패턴이 달라지면 오늘 추천을 다시 계산한다', r[0] and r[1], r)
    page.evaluate("()=>{__QA.REC.from={la:33.2,lo:126.5,name:'옛 자리',sel:null};}")
    page.locator('.mainNav [data-main-tab=map]').click(); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#planBtn').click()"); page.wait_for_timeout(300)
    check('B3 추천을 새로 열면 달력에서 가져온 자리가 남지 않는다', page.evaluate('__QA.REC.from') is None and '옛 자리' not in page.locator('#planPanel').inner_text())
    page.close()

    page = open_page(browser, [], errors)
    hold = []
    page.route('**/nominatim.openstreetmap.org/**', lambda route: hold.append(route))
    page.locator('.mainNav [data-main-tab=map]').click(); page.wait_for_timeout(300)
    page.locator('#q').fill('통영'); page.locator('#q').press('Enter')
    page.wait_for_function("()=>document.querySelector('#results').innerText.includes('검색 중')")
    page.locator('#results [data-name]').first.focus()
    name = page.evaluate('document.activeElement.dataset.name')
    for _ in range(40):
        if hold:
            break
        page.wait_for_timeout(100)
    hold[0].fulfill(json=[{'name': '통영시', 'display_name': '통영시, 경상남도', 'lat': '34.85', 'lon': '128.43'}])
    page.wait_for_function("()=>document.querySelector('#results').innerText.includes('지역 검색')")
    check('C1 지역 결과가 늦게 와도 고르던 결과의 포커스가 남는다', name and page.evaluate('document.activeElement.dataset.name') == name, [name, page.evaluate('document.activeElement.tagName')])
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("document.querySelector('#gearBtn,#setBtn,[aria-label=설정]')?.click()"); page.wait_for_timeout(300)
    i = page.locator('.panel.show [data-help]').first
    i.focus(); i.press('Enter'); page.wait_for_timeout(200); opened = page.locator('.panel.show').count()
    page.keyboard.press('Escape'); page.wait_for_timeout(200)
    check('C2 설정 위 도움말을 닫으면 열었던 ⓘ로 돌아온다', opened == 2 and page.evaluate('document.activeElement.dataset.help') is not None, [opened, page.evaluate('document.activeElement.outerHTML.slice(0,80)')])
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("()=>{__QA.saveFavs([{lat:34.9,lng:128.05,name:'가',memo:''},{lat:34.8,lng:128.4,name:'나',memo:'옛 메모'}]); document.querySelector('#mapFavBtn').click();}")
    page.wait_for_timeout(300); row = page.locator('#favList .fav').nth(1)
    row.locator('.favMore').click(); row.get_by_role('button', name='이름·메모 고치기').click()
    was = [page.locator('#favName').input_value(), page.locator('#favMemo').input_value()]
    page.locator('#favName').fill('나 방파제'); page.locator('#favMemo').fill('새 메모'); page.locator('#favSave').click(); page.wait_for_timeout(200)
    r = page.evaluate("()=>[__QA.loadFavs().map(f=>[f.name,f.memo||'',f.lat]),document.querySelector('#favPanel').classList.contains('show'),document.activeElement.className]")
    check('D1 저장한 자리 목록에서 이름과 메모를 고치면 그 자리만 바뀌고 목록에 남는다', was == ['나', '옛 메모'] and r[0] == [['가', '', 34.9], ['나 방파제', '새 메모', 34.8]] and r[1] and 'favMore' in r[2], [was, r])
    lines = row.locator('.fn small').evaluate_all('a=>a.map(e=>e.getBoundingClientRect().top)')
    check('D2 유속·물때·메모가 줄마다 나뉜다', len(lines) >= 2 and len(set(lines)) == len(lines), lines)
    page.close()

    page = open_page(browser, ROCK, errors)
    page.set_viewport_size({'width': 360, 'height': 740}); page.evaluate("document.querySelector('#fontSeg [data-fs=l]').click()")
    page.evaluate("document.querySelector('#onbAgain').click()"); page.wait_for_timeout(300); broken = []; seen = 0
    while page.evaluate("document.querySelector('#onb').classList.contains('show')") and seen < 15:
        r = page.evaluate("()=>{const e=document.querySelector('#onbText'); return [e.textContent,Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight))];}"); seen += 1
        if r[1] != r[0].count('\n') + 1:
            broken.append(r)
        page.locator('#onbNext').click(); page.wait_for_timeout(120)
    check('E1 처음 안내 문장은 360폭 큰 글씨에서도 중간에 꺾이지 않는다', seen >= 8 and not broken, [seen, broken])
    page.close()

    page = open_page(browser, [], errors)
    start_fishing(page); page.evaluate('([a,b])=>gps.move(a,b)', SPOT); page.wait_for_timeout(300)
    manual = "()=>{document.querySelector('#photoAdd').click(); document.querySelector('#photoManual').click();}"
    place = "()=>document.querySelector('#photoPlace').value"
    page.locator('.mainNav [data-main-tab=record]').click(); page.evaluate(manual); page.wait_for_timeout(200)
    a0 = page.evaluate(place); page.locator('#photoTime').fill((START - timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M')); page.locator('#photoTime').blur(); a1 = page.evaluate(place)
    page.locator('#photoTime').fill((START - timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')); page.locator('#photoTime').blur(); a2 = page.evaluate(place)
    page.locator('#photoPlace').select_option('me'); page.locator('#photoTime').fill((START - timedelta(days=4)).strftime('%Y-%m-%dT%H:%M')); page.locator('#photoTime').blur(); a3 = page.evaluate(place)
    check('F1 지난 기록이면 저절로 고른 내 위치만 비우고, 직접 고른 자리는 둔다', [a0, a1, a2, a3] == ['me', 'me', '', 'me'], [a0, a1, a2, a3])
    page.close()

    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
