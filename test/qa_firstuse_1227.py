"""처음 쓰는 사람의 순서에서 막히던 곳: 검색·조석 다시 받기·GPS·연타·끝내기·백업·알림 (2026-12-27 Codex 검토)."""
import base64
import gzip
import json
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    r = page.evaluate("""async()=>{const f=window.fetch, st=window.setTimeout; window.fetch=(u,o)=>String(u).includes('nominatim')?new Promise((_,no)=>o.signal.addEventListener('abort',()=>no(new Error('abort')))):f(u,o); window.setTimeout=(g,ms,...a)=>st(g,ms===15000?200:ms,...a);
      const q=document.querySelector('#q'); __QA.showMain('map'); q.value='없는동네이름'; document.querySelector('#sform').dispatchEvent(new Event('submit',{cancelable:true}));
      const end=performance.now()+6000; let t=''; do{await new Promise(r=>st(r,100)); t=document.querySelector('#results').textContent;}while(!t.includes('실패')&&performance.now()<end); window.fetch=f; window.setTimeout=st; q.value=''; __QA.showResults(''); return t;}""")
    check('U1 지역 검색의 답이 안 오면 실패를 알리고 할 일을 말한다', '검색 중' not in r and '다시 검색해 주세요' in r, r[-80:])

    page.evaluate("()=>__QA.showMain('today')")
    r = page.evaluate("""()=>{const T=__QA.TIDE; T.fail.set('시험',{n:3,until:Date.now()+9e5}); const c=T.cur; T.cur=null; const d=__QA.todayData, dt=d.tide; d.tide=null; document.querySelector('#todayTide').click(); const n=T.fail.size; T.cur=c; d.tide=dt; return n;}""")
    check('U2 물때를 눌러 다시 받을 때는 쉬는 시간을 기다리지 않는다', r == 0, r)

    start_fishing(page)
    r = page.evaluate("""()=>{const F=__QA.FOLLOW, fix=F.fix, w=F.weak; F.on=true; F.error=''; F.fix=null; F.weak=false; __QA.renderFishLocation(); const a=document.querySelector('#fishLocation').textContent; F.weak=true; __QA.renderFishLocation(); const b=document.querySelector('#fishLocation').textContent; F.fix=fix; F.weak=w; __QA.renderFishLocation(); return [a,b];}""")
    check('U3 GPS가 안 잡히면 이유와 할 일을 말하고 경고가 안 뜬다는 말도 남긴다', '찾고 있어요' in r[0] and '하늘이 트인 곳' in r[1] and '물 차오름 경고' in r[1], r)

    r = page.evaluate("""()=>{const n=__QA.loadLog().length; for(let i=0;i<3;i++)document.querySelector('#depthBox [data-step="1"]')?.click(); const b=document.querySelector('#depthBite'); b.click(); b.click(); return __QA.loadLog().length-n;}""")
    check("U4 '이 층에서 히트'를 연달아 눌러도 한 건만 남는다", r == 1, r)

    page.wait_for_timeout(500)
    before = page.evaluate("[JSON.parse(AndroidBridge.getPref('fishingSession')).started, Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length]")
    page.locator('#fishEnd').click()
    page.wait_for_timeout(300)
    ended = page.evaluate("[document.body.dataset.main, AndroidBridge.getPref('fishingSession'), Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length]")
    back = page.evaluate("()=>{const B=window.AndroidBridge, n=B.notifyStatus; const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide; T.cur=null; d.tide=null; document.querySelector('#toast .undo:not([data-endrec])').click(); const k=Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length; T.cur=c; d.tide=t; return k;}")
    page.wait_for_timeout(1500)
    after = page.evaluate("[JSON.parse(AndroidBridge.getPref('fishingSession')).started, Object.keys(JSON.parse(localStorage.getItem('qa:alarms')||'{}')).length, document.body.dataset.main]")
    check('U5 잘못 끝낸 낚시는 되돌리면 안전 알림까지 그대로 이어진다', ended == ['today', 'null', 0] and before[1] > 0 and back == before[1] and after == [before[0], before[1], 'fish'], [before, ended, back, after])

    r = page.evaluate("""()=>{const B=window.AndroidBridge, s=B.setPref, k=B.getPref('vworldKey'); B.setPref=(n,v)=>n==='vworldKey'?false:s.call(B,n,v); const a=__QA.xferApply({p:{vworldKey:'시험'}}); B.setPref=s; const b=__QA.xferApply({p:{vworldKey:'시험'}}); B.setPref('vworldKey',k||''); return [a,b];}""")
    check('U5b 옮긴 설정을 저장하지 못했으면 성공으로 세지 않는다', r == [{'keys': 0, 'favs': 0, 'miss': 1}, {'keys': 1, 'favs': 0}], r)

    # 2026-12-31: 파일은 '파일 가져오기'(#logFile) 하나로 읽는다. 실제 파일을 넣어 본다
    def put(pg, name, body):
        pg.set_input_files('#logFile', files=[{'name': name, 'mimeType': 'text/plain', 'buffer': body.encode('utf-8')}])
        pg.wait_for_timeout(400)
    LEFT = "[document.querySelector('#bakText').value, document.querySelector('#bakPreview').textContent, document.querySelector('#bakChoices').hidden, document.querySelector('#toast').innerText]"
    page.evaluate("()=>{document.querySelector('#dataMove').click(); document.querySelector('#bakIn').click(); document.querySelector('#bakText').value='앞서 넣은 글'; const P=FileReader.prototype; window.__realRead=P.readAsArrayBuffer; P.readAsArrayBuffer=function(){setTimeout(()=>this.onerror(new Event('error')),0);};}")
    put(page, 'x.json', '못 읽는 파일'); r = page.evaluate(LEFT)
    page.evaluate("()=>{FileReader.prototype.readAsArrayBuffer=window.__realRead;}")
    check('U6 백업 파일을 못 읽으면 알리고 앞서 넣은 글을 비운다', r[0] == '' and '파일을 읽지 못했어요' in r[3], r)
    put(page, '앞 백업.json', page.evaluate('__QA.bakMake()')); one = page.evaluate(LEFT)
    put(page, '다른 파일.txt', '아무 글'); r = page.evaluate(LEFT)
    check("U6a 다음 파일을 못 읽으면 앞 백업의 '합치기·교체'가 남지 않는다", one[2] is False and '저장한 자리' in one[1] and r[:3] == ['', '', True] and '읽지 못했어요' in r[3], [one[1:], r])
    page.evaluate("document.querySelector('#moveClose').click()")

    r = page.evaluate("""async()=>{const B=window.AndroidBridge, s=B.scheduleAlarm; let n=0; B.scheduleAlarm=function(){return ++n===1?'err':s.apply(B,arguments);}; const p=__QA.fishSession(), H=36e5, now=Date.now(), t0=now-now%6e5-30*H, T=[...Array(500)].map((_,i)=>t0+i*6e5), tide={k:0,st:{n:'시험',km:1},ser:{at:now,got:now,t:T,h:T.map(t=>150+100*Math.cos((t-now)/H*2*Math.PI/12.4-3)),unit:.01}}; p.rock={ms:now+3*H,dm:20,d:-1};
      AndroidBridge.setPref('alertSet','null'); await __QA.toggleAlert(p,tide,()=>true); B.scheduleAlarm=s; const out=[n,document.querySelector('#toast').textContent]; if(__QA.loadAlert())await __QA.toggleAlert(p,tide,()=>true); return out;}""")
    check('U7 알림 일부를 예약하지 못하면 빠진 알림을 이름으로 알린다', r[0] >= 2 and '예약하지 못했어요' in r[1] and '→' in r[1], r)
    r = page.evaluate("""()=>{const now=Date.now(), s=__QA.fishSession(), a={id:-1,kind:'hi',ms:now+6e5,at:now+3000,deadline:__QA.safetyTime(now+6e5),title:'시험',text:'시험'}; const T=__QA.TIDE, c=T.cur, d=__QA.todayData, t=d.tide; const al=()=>JSON.parse(localStorage.getItem('qa:alarms')||'{}');
      const go=()=>{__QA.fishSession().alarms=[{...a}]; document.querySelector('#fishEnd').click(); T.cur=null; d.tide=null; document.querySelector('#toast .undo:not([data-endrec])').click(); T.cur=c; d.tide=t; return al()['-1'];};
      const one=go(), was=AndroidBridge.getPref('alertSet'); AndroidBridge.setPref('alertSet',JSON.stringify({lat:s.lat,lng:s.lng,name:'시험',items:[{...a,id:777}]})); const two=go(); AndroidBridge.setPref('alertSet',was||'null'); return [one?.at===a.at,two===undefined];}""")
    check('U5c 되살린 알림은 걸어 둔 시각 그대로이고, 직접 켠 같은 알림과 겹치지 않는다', r == [True, True], r)
    page.evaluate("document.querySelector('#fishEnd').click()")

    # 파일 하나로 백업·설정 링크·기록 표를 모두 읽는다. 고르기 전에는 아무것도 바뀌지 않는다
    page.close(); page = open_page(browser, [], errors)
    MEMO = '바다흐름지도-백업2: {"v":1} #cfg-abc'   # 메모에 적힌 표시에 속지 않는지도 본다
    page.evaluate("""m=>{localStorage.setItem('fishmap.favs.v1',JSON.stringify([{name:'파일 자리',lat:34.9,lng:128.1,at:1,memo:m}])); localStorage.setItem('fishmap.log.v1',JSON.stringify([{t:Date.now()-36e5,lat:34.92,lng:128.07,name:'파일 기록',fish:'감성돔',memo:m,src:'manual'}])); __QA.renderLog(); document.querySelector('#logCsv').click();}""", MEMO)
    bak, link, table = page.evaluate("[__QA.bakMake(), __QA.xferMake({fav:true}), window.__shared]")
    raw = json.loads(bak[bak.index('{'):]); packed = '바다흐름지도-백업2:' + base64.urlsafe_b64encode(gzip.compress(bak.encode('utf-8'))).decode().rstrip('=') + '.끝'
    KEYS = ['fishmap.favs.v1', 'fishmap.log.v1']
    kept = lambda: page.evaluate("ks=>ks.map(k=>JSON.parse(localStorage.getItem(k)||'[]'))", KEYS)
    was = kept(); empty = "()=>{for(const k of ['fishmap.favs.v1','fishmap.log.v1'])localStorage.setItem(k,'[]'); __QA.renderLog();}"
    def give(name, body):
        page.evaluate("()=>{const t=document.querySelector('#toast'); t.textContent=''; document.querySelector('#xferAsk').style.display='none'; document.querySelector('#dataMove').click(); document.querySelector('#bakCancel').click();}")
        put(page, name, body)
        return page.evaluate("[!document.querySelector('#bakChoices').hidden&&document.querySelector('#bakChoices').getClientRects().length>0, document.querySelector('#bakPreview').textContent, getComputedStyle(document.querySelector('#xferAsk')).display==='flex', document.querySelector('#toast').innerText]")
    page.evaluate(empty); got = {}
    for name, body in {'모두 옮기기.json': bak, '표시 글자 있음.json': '\ufeff' + bak, '줄인 글.txt': packed, '머리 없음.json': json.dumps(raw, ensure_ascii=False, indent=2),
                       '순서 다름.json': json.dumps({k: raw[k] for k in reversed(raw)}, ensure_ascii=False), '앞뒤에 말.txt': '친구가 보냄: 안녕, 하세요\n' + bak + '\n끝'}.items():
        got[name] = give(name, body)
    check('U6b 백업 파일은 꼴이 달라도 읽어 무엇이 들었는지 보이고, 고르기 전에는 바꾸지 않는다', all(g[0] and '저장한 자리 1곳 · 잡은 기록 1건' in g[1] and not g[2] for g in got.values()) and kept() == [[], []], got)
    got = {n: give(n, b) for n, b in {'링크만.txt': link, '보낸 글 그대로.txt': f'바다흐름지도 설정 옮기기 링크예요 (7일 동안만 쓸 수 있어요):\n{link}'}.items()}
    ask = page.locator('#xferMsg').inner_text()
    check('U6c 설정 링크가 든 파일은 무엇을 옮길지 먼저 묻는다', all(g[2] and not g[0] for g in got.values()) and '저장한 자리 1곳' in ask and kept() == [[], []], [got, ask])
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('#xferYes').click()
    page.wait_for_function('!!window.__QA'); r = kept()
    check('U6d 저장을 누르면 링크 파일의 자리가 메모까지 들어온다', [(f['name'], f['lat'], f['lng'], f.get('memo')) for f in r[0]] == [('파일 자리', 34.9, 128.1, MEMO)] and r[1] == [], r)
    page.evaluate(empty); give('모두 옮기기.json', bak)
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('#bakReplace').click()
    page.wait_for_function('!!window.__QA'); r = kept()
    check("U6e 백업 파일에서 '교체'를 누르면 자리와 기록이 그대로 돌아온다", r == was, [r, was])
    page.evaluate(empty); r = give('기록 표.csv', table); now = kept()
    check('U6f 메모에 백업·링크 표시가 적힌 기록 표도 표로 읽는다', not r[0] and not r[2] and [(x['name'], x['memo']) for x in now[1]] == [('파일 기록', MEMO)], [r, now])
    was = kept(); got = {n: give(n, b) for n, b in {'잘린 백업.json': bak[:len(bak) // 2], '잘린 줄인 글.txt': packed[:60], '깨진 링크.txt': link[:-9] + '!!', '다른 글.txt': '아무 글', '다른 앱.json': '{"a":1}', '빈 파일.txt': ''}.items()}
    check('U6g 못 읽는 파일은 까닭을 말하고 아무것도 바꾸지 않는다', all(not g[0] and not g[2] and g[3].strip() for g in got.values()) and '잘렸어요' in got['잘린 백업.json'][3] and '링크가 깨졌어요' in got['깨진 링크.txt'][3] and kept() == was, got)
    check('U8 화면 오류 없음', not errors, errors)
    browser.close()
