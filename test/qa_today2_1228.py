"""오늘 추천 줄의 시각·방향, 승부시간 아래 나올 시각, 통계 막대의 기준, 바위 없는 자리의 가이드 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_redesign_fishing.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
ms = lambda d: int(d.timestamp() * 1000)
at = lambda h, m=0, d=0: ms((START + timedelta(days=d)).replace(hour=h, minute=m))
ROWS = "()=>[...document.querySelectorAll('#nowRec .rr small')].map(e=>e.textContent)"
PUT = """([wins,noTide])=>{const q=__QA.nowRecQ(), off=[[-.03,-.03],[.04,0],[0,.001]];
  __QA.REC.today={sg:{n:'사천시',s:'경남',c:'x'},Q:q,noTide,at:Date.now(),day0:0,pick:wins.map((w,i)=>({la:q.la+off[i][0],lo:q.lo+off[i][1],score:.7,dong:'향촌동',isl:'l',best:{w:w?{s:w[0],t:w[1],ms:(w[0]+w[1])/2,hi:true}:{s:0,t:9e15,ms:9e15,hi:null}}}))}; __QA.nowRecRender();}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.locator('.mainNav [data-main-tab=today]').click()
    page.wait_for_function("()=>__QA.REC.today&&!__QA.REC.busy", timeout=60000)
    page.evaluate(PUT, [[[at(10, 45), at(13, 45)], [at(23, 15), at(2, 15, 1)], [at(9), at(12)]], False])
    r = [x.replace("\xa0", " ") for x in page.evaluate(ROWS)]   # 방향·거리는 꺾이지 않는 빈칸으로 잇는다
    check('A1 추천 줄은 승부 시각과 방향을 적고, 가까우면 방향을 뺀다', len(r) == 3 and r[0].startswith('승부 10:45–13:45 · 남서쪽 4.') and '북쪽 4.5 km' in r[1] and r[2].endswith(' · 0.1 km'), r)
    check('A2 자정을 넘기면 내일을 붙이고, 지금이면 끝나는 시각을 적는다', '승부 23:15–내일 02:15' in r[1] and r[2].startswith('지금 승부 · 12:00까지'), r)
    page.evaluate(PUT, [[[at(22), at(1, 0, 1)], None, None], True])
    r = page.evaluate(ROWS)
    check('A3 조석 자료가 없으면 없다고 적는다', r[1].startswith('조석 자료 없음') and 'NaN' not in ''.join(r) and 'undefined' not in ''.join(r), r)

    r = page.evaluate("()=>[document.querySelector('#todayHours').textContent,document.querySelector('#todayRockTitle').textContent,document.querySelector('#todayRockLeave').textContent,document.querySelector('#todayWinLeave').textContent]")
    check('B1 나올 시각은 바위 카드가 한 번만 말하고, 승부시간 아래에서 되풀이하지 않는다', '잠김' in r[1] and '나오세요' in r[2] and '나오세요' not in r[3] and (r[3] == '' if '지금' in r[2] else '잠겨요' in r[3]), r)
    page.evaluate("document.querySelector('#onbAgain').click()"); page.locator('#onbNext').click()
    check('B2 바위가 있으면 가이드는 나올 시각을 말한다', page.locator('#onbTitle').inner_text() == '바위에서 나올 시각')
    page.locator('#onbX').click(); page.close()

    page = open_page(browser, [], errors)
    page.locator('.mainNav [data-main-tab=today]').click(); page.wait_for_function("()=>/만조/.test(document.querySelector('#todayRockTitle').textContent)")
    check('B3 바위가 없으면 나올 시각을 적지 않는다', page.locator('#todayWinLeave').inner_text() == '')
    page.evaluate("document.querySelector('#onbAgain').click()"); page.locator('#onbNext').click()
    r = [page.locator('#onbTitle').inner_text(), page.locator('#onbText').inner_text()]
    check('B4 바위가 없는 자리의 가이드는 만조를 말한다', r[0] == '만조 시각' and '나오세요' not in r[1], r)
    page.locator('#onbX').click()

    logs = [{'t': at(9) - i * 3600000, 'lat': SPOT[0], 'lng': SPOT[1], 'fish': '문어' if i < 3 else '갑오징어', 'mul': '7물' if i < 3 else '8물', 'sp': 1, 'phase': '날물' if i else '들물'} for i in range(4)]
    page.evaluate("a=>localStorage.setItem('fishmap.log.v1',JSON.stringify(a))", logs); page.reload(); page.wait_for_function("()=>window.__QA&&document.querySelector('.mainNav')"); page.wait_for_timeout(1500)
    page.locator('.mainNav [data-main-tab=record]').click(); page.wait_for_timeout(300)
    r = page.evaluate("()=>({fish:[...document.querySelectorAll('#catchStats .fsBar i')].map(e=>e.style.width),bar:[...document.querySelectorAll('#catchStats .csBar u')].slice(0,2).map(e=>e.style.width)})")
    check('C1 통계 막대 길이는 그 묶음의 전체 건수가 기준이다', r['fish'] == ['75%', '25%'] and r['bar'] == ['75%', '25%'], r)
    rows = [{'lat': 34.92, 'lng': 128.07, 'name': '가', 'at': at(10), 'speed': .4, 'dir': '동', 'source': '저장된 예보 · 추정 포함', 'tide': '삼천포 기준 · 들물', 'win': {'s': at(6), 't': at(9), 'ms': at(7, 30), 'hi': True}, 'wx': {'wsp': 5.2, 'wav': .7}, 'safety': ['낚시가 제한될 수 있어요.'], 'sc': None},
            {'lat': 34.93, 'lng': 128.08, 'name': '나', 'at': at(10), 'speed': None, 'dir': '', 'source': '유속 계산 중', 'tide': '삼천포 기준 · 들물', 'win': {'s': at(23), 't': at(2, 0, 1), 'ms': at(0, 30, 1), 'hi': True}, 'wx': {'wsp': None, 'wav': .5}, 'safety': [], 'sc': None}]
    r = page.evaluate("([a,t])=>{const e=__QA.compareView(a,t), o={}; e.querySelectorAll('.cmpRow').forEach(x=>{const c=[...x.children].map(y=>y.textContent); o[c[0]]=c.slice(1);}); return {o,first:e.firstElementChild.className};}", [rows, at(10)])
    o = r['o']
    check('D1 비교는 바람·파도·지난 승부·예보 출처를 적고 제한 안내를 맨 앞에 둔다', r['first'] == 'cmpSafe' and o['바람'] == ['5.2 m/s', '자료 없음'] and o['파도'] == ['0.7 m', '0.5 m'] and '지났어요' in o['승부시간'][0] and o['승부시간'][1] == '23:00–내일 02:00' and '저장된 예보' in o['유속'][0] and o['유속'][1] == '계산 중', r)
    page.locator('.mainNav [data-main-tab=map]').click(); page.locator('#q').click(); page.locator('[data-fishdex]').first.click(); page.wait_for_selector('#fpGrid .fpCard')
    r = page.evaluate("()=>{const out=[]; for(const w of ['w','b'])for(let i=1;i<document.querySelectorAll('[data-fptab]').length;i++){document.querySelector(`[data-fpwb=${w}]`).click(); document.querySelector(`[data-fptab=\"${i}\"]`).click(); const g=document.querySelector('#fpGrid'); out.push(g.children.length>0); const b=g.querySelector('[data-fpall]'); if(b){b.click(); out.push(document.querySelectorAll('#fpGrid .fpCard').length>10);}} return out;}")
    check('D2 도감에서 두 조건을 겹쳐 골라도 빈 화면이 되지 않는다', r and all(r), r)
    r = page.evaluate("[...document.scripts].map(x=>x.textContent).join('').match(/function favRow\\(f,cx\\)\\{[\\s\\S]*?\\n\\}/)?.[0]||''")
    check('F1 저장한 자리 목록은 지도 카드와 같은 유속(flowNow)을 쓴다', 'flowNow(f.lat' in r and 'baseAt(' not in r, r[:200])
    r = page.evaluate("""async()=>{const w=t=>new Promise(r=>setTimeout(r,t)), txt=()=>document.querySelector('#favList .fn')?.innerText||'';
      while(window.__onBack&&window.__onBack()){}
      __QA.saveFavs([{name:'물때 자리',lat:34.92,lng:128.07}]); __QA.TIDE.series.clear(); document.querySelector('#mapFavBtn').click(); const first=txt();
      document.querySelector('#favList .favMore').click(); for(let i=0;i<60&&/불러오는/.test(txt());i++)await w(200);
      const o={first,last:txt(),open:!document.querySelector('#favList .favActions').hidden}; window.__onBack(); __QA.saveFavs([]); return o;}""")
    check('F2 저장한 자리 물때는 받는 중·받은 값·실패를 구분하고, 받은 뒤에도 펼친 단추를 접지 않는다', '없음' not in r['first'].split('유속 예보 없음')[-1] and '불러오는 중' not in r['last'] and ('다음 ' in r['last'] or '받지 못했어요' in r['last']) and r['open'], r)
    page.evaluate("()=>{__QA.saveLog([{t:1000,lat:34.9,lng:128,name:'옛'}]); document.querySelector('#moveAll').click();}"); page.wait_for_timeout(500)
    bak = page.evaluate("window.__backup||''")
    page.evaluate("t=>__QA.logImportText(t)", bak); page.wait_for_timeout(700)
    r = page.evaluate("()=>[document.querySelector('#movePanel').classList.contains('show'),document.querySelector('#bakPreview').textContent,!document.querySelector('#bakChoices').hidden,__QA.loadLog().length]")
    check('M1 모두 옮기기 파일을 파일 가져오기로 열면 합치기·교체를 고른다', bak.startswith('바다흐름지도-백업:') and r[0] and '잡은 기록 1건' in r[1] and r[2] and r[3] == 1, r)
    r = page.evaluate("""()=>{document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show')); __QA.saveLog([]);
      __QA.logImportText('날짜,시각,위도,경도,이름,메모\\n2026-12-01,09:00,34.9,128,자리,바다흐름지도-백업2:메모'); return document.querySelector('#movePanel').classList.contains('show');}""")
    check('M2 표의 메모에 백업 표시와 같은 글자가 있어도 표로 읽는다', r is False, r)
    page.evaluate("()=>{document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show')); document.querySelector('[data-main-tab=map]').click();}")
    page.locator('#q').fill('군내리 방파제'); page.wait_for_timeout(900); page.evaluate("()=>[...document.querySelectorAll('#results [data-spot]')].find(e=>e.dataset.spot).click()"); page.wait_for_selector('#fishingPanel.show'); page.wait_for_timeout(400)
    r = page.evaluate("()=>{const q=s=>document.querySelector(s), a=q('#fishingFacts').textContent, e=q('#fishingEmpty').textContent, c=[...document.querySelectorAll('#fishingHave button')], m=c[0]?.textContent; c[0]?.click(); return [a,e,c.length,q('#fishingMonth').textContent===m,document.querySelectorAll('#fishingSpecies li').length];}")
    check('S1 낚시 자리 창은 화면 가운데 거리를 적지 않고 기록이 있는 달로 바로 간다', '화면 가운데' not in r[0] and '없어요' in r[1] and r[2] > 0 and r[3] and r[4] > 0, r)
    page.locator('#fishingFlow').click(); page.wait_for_timeout(700)
    check('S2 유속·물때 보기는 그 자리 카드를 연다', page.locator('#fCard').is_visible() and '군내리' in page.locator('#fcName').inner_text(), page.locator('#fcName').inner_text())
    page.close()

    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
