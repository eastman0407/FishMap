"""3_80~82: 설정 창을 처음 쓰는 사람처럼 눌러 본다. 결과가 보이는지, 말이 맞는지, 쓸모없는 칸이 없는지."""
from pathlib import Path
import json
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
OUT = QA_DIR / 'set2'; OUT.mkdir(exist_ok=True)
ACCT = "window.__ACCT={url:'https://acct.test',key:'anon',providers:['google','kakao'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'};"
SEEN = "q=>{const e=document.querySelector(q), r=e.getBoundingClientRect(), b=e.closest('.pbox').getBoundingClientRect(); return r.height>8&&r.top<Math.min(b.bottom,innerHeight)-8&&r.bottom>b.top+60;}"
WRAP = r"""q=>{const e=document.querySelector(q), g=document.createRange(); g.selectNodeContents(e); const t=[]; for(const r of [...g.getClientRects()].filter(r=>r.width).sort((a,b)=>a.top-b.top))if(!t.some(x=>Math.abs(x-r.top)<10))t.push(r.top); return [t.length,e.innerText.trim().split(/\n+/).length,e.innerText];}"""
S = {'down': True}
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors); ev = page.evaluate; w = page.wait_for_timeout
    H = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*'}
    page.route('https://acct.test/**', lambda r: r.fulfill(status=500 if S['down'] else 200, headers=H, content_type='application/json', body='[]'))
    page.add_init_script(ACCT + "AndroidBridge.clearCache=()=>{};AndroidBridge.shareText=t=>{window.shared=t;return 'text'};"); page.reload(); w(2500)
    page.set_viewport_size({'width': 360, 'height': 740}); shot = lambda n: page.screenshot(path=str(OUT / f'{n}.png'))
    hide = "document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show'))"
    def guard(n, f):
        try: f()
        except Exception as e: check(n + ' (시험이 멈춤)', False, str(e)[:300])
    def openset(*g): ev(hide); ev("document.querySelector('#setBtn').click()"); w(300); [ev("g=>{document.querySelector(g).open=true}", x) for x in g]; w(150)
    def a():
        openset('#grpTest'); page.locator('#diagBtn').click(); w(400); shot('diag')
        check('A1 진단 보내기를 누르면 하고 있다는 말이 보인다', ev(SEEN, '#testOut'), ev("document.querySelector('#testOut').textContent.slice(0,40)"))
        openset('#grpKey'); page.locator('#keyTest').click(); w(1500); shot('keytest')
        check('A2 연결 확인을 누르면 결과가 보인다', ev(SEEN, '#testOut'), ev("document.querySelector('#testOut').textContent.slice(0,60)"))
    guard('A', a)
    acct = lambda o: ev("s=>{document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show')); AndroidBridge.setPref('acct',s?JSON.stringify(s):' '); document.querySelector('#acctEntry').click();}", o)
    U = {'rt': 'r', 'at': 'a', 'exp': 9e15, 'uid': 'u1', 'name': '홍길동', 'via': 'kakao'}
    def b():
        acct(U); w(700); t = page.locator('#acctWait').inner_text(); shot('wait')
        check('B1 서버가 답하지 않으면 확인하고 있다고 하지 않는다', '확인하지 못했어요' in t and '확인하고 있어요' not in t, t)
        page.locator('#acctRetry').click(); w(600); check('B2 다시 눌러도 끝난 뒤에는 못 했다고 한다', '확인하지 못했어요' in page.locator('#acctWait').inner_text())
        S['down'] = False; page.locator('#acctRetry').click(); w(600); check('B3 연결되면 동의 화면으로 간다', page.locator('#acctAgree').is_visible()); S['down'] = True
        link = page.locator('#acctLinks a'); ev(hide); acct(None); w(200); o = [link.nth(i).is_visible() for i in range(link.count())]
        acct({**U, 'ok': 1, 'saved': 1798700000000}); w(300); i = [link.nth(k).is_visible() for k in range(link.count())]; shot('in')
        check('B4 약관·방침을 로그인 전과 뒤 모두 볼 수 있다', o == [True, True] and i == [True, True], [o, i])
        ev("document.querySelector('#fontSeg [data-fs=l]').click()"); w(150); rs = [ev(WRAP, '#acctState')]; shot('in_l')
        ev("AndroidBridge.setPref('acctOwner','other')"); acct({**U, 'ok': 1}); w(200); rs.append(ev(WRAP, '#acctState')); page.locator('#acctSync').click(); w(900); rs.append(ev(WRAP, '#acctState')); shot('in_fail')
        check('B5 큰 글씨에서 저장 상태 글이 문장 중간에 꺾이지 않는다', all(r[0] == r[1] for r in rs), rs)
        ev("AndroidBridge.setPref('acctOwner',' ')"); acct({**U, 'ask': True}); w(200)
        n = ev("[...document.querySelectorAll('#acctAgree th')].map(e=>{const r=document.createRange();r.selectNodeContents(e);return Math.round(r.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight))})"); shot('agree')
        check('B6 동의 표의 이름이 둘로 갈라지지 않는다', n == [1, 1, 1], n)
        check('B7 동의 화면이 옆으로 넘치지 않는다', ev("(()=>{const b=document.querySelector('#acctPanel .pbox');return b.scrollWidth<=b.clientWidth})()"))
        acct(None); ev(hide); ev("document.querySelector('#fontSeg [data-fs=m]').click()")
    guard('B', b)
    def c():
        ev("AndroidBridge.setPref('dataKey',' '); AndroidBridge.setPref('vworldKey',''); AndroidBridge.defaults.dataKey=''; AndroidBridge.setPref('dataKey','')")
        openset('#grpBak'); page.locator('#bakOut').click(); w(300); print('   단추', page.locator('#xferOut').inner_text()); page.locator('#xferOut').click(); w(200); shot('xfer')
        r = [page.locator(q).is_visible() for q in ('#xfKey', '#xfVw', '#xfFav')]; check('C1 인증키가 없으면 인증키 고르기가 안 보인다', r == [False, False, True] and '인증키' not in page.locator('#xferBox').inner_text(), r)
        page.locator('#bakIn').click(); w(200); check('C2 붙여넣기 전에는 인증키 되살리기가 안 보인다', not page.locator('#bakRestoreKeys').is_visible())
        ev("AndroidBridge.setPref('dataKey','k1')"); ev(hide); ev("document.querySelector('#bakOut').click()"); page.locator('#xferOut').click(); w(200)
        r = [page.locator(q).is_visible() for q in ('#xfKey', '#xfVw', '#xfFav')]; check('C3 인증키가 있으면 그 키만 고를 수 있다', r == [True, False, True] and '인증키가 든' in page.locator('#xferBox').inner_text(), r)
        old = json.dumps({'v': 1, 'prefs': {'fontScale': 's', 'theme': 'light', 'dataKey': 'zz', 'todayPlaceV1': json.dumps({'lat': 35.1, 'lng': 129.03, 'name': '부산항'}, ensure_ascii=False)}, 'ls': {'fishmap.favs.v1': '[]'}}, ensure_ascii=False)
        page.locator('#bakIn').click(); page.locator('#bakText').fill('바다흐름지도-백업:' + old); page.locator('#bakApply').click(); w(300); t = page.locator('#bakPreview').inner_text(); ev("document.querySelector('#fontSeg [data-fs=l]').click()"); w(100); g = ev(WRAP, '#bakPreview'); check('C4b 큰 글씨에서 마지막 줄이 안 꺾인다', g[0] <= g[1] + 1, g); ev("document.querySelector('#fontSeg [data-fs=m]').click()"); page.locator('#bakPreview').scroll_into_view_if_needed(); shot('merge')
        check('C4 인증키가 든 백업이면 되살리기를 고를 수 있다', page.locator('#bakRestoreKeys').is_visible() and not page.locator('#bakRestoreKeys').is_checked())
        was = ev("[AndroidBridge.getPref('fontScale'),AndroidBridge.getPref('todayPlaceV1')]"); page.locator('#bakMerge').click(); w(300); now = ev("[AndroidBridge.getPref('fontScale'),AndroidBridge.getPref('todayPlaceV1'),AndroidBridge.getPref('dataKey')]")
        check('C5 합치기가 바꾸는 설정과 오늘 자리를 미리 말한다', was[0] != now[0] and '부산항' in now[1] and '설정·오늘 자리' in t, [was, now, t]); check('C6 고르지 않은 인증키는 안 바뀐다', now[2] == 'k1', now[2]); w(2500)
    guard('C', c)
    def d():
        ev("AndroidBridge.setPref('fontScale','l')"); page.reload(); w(2000); page.set_viewport_size({'width': 360, 'height': 740}); openset('#grpKey', '#grpMap', '#grpDev')
        r = ev(r"""()=>[...document.querySelectorAll('#keyTest,#grpKey .empty,#grpMap small,#grpDev .empty,#setPanel .setSub,#devSave')].filter(e=>e.getClientRects().length).map(e=>{const g=document.createRange(); g.selectNodeContents(e); const t=[]; for(const r of [...g.getClientRects()].filter(r=>r.width))if(!t.some(x=>Math.abs(x-r.top)<10))t.push(r.top); return [t.length,e.innerText.trim().split(/\n+/).length,e.innerText.trim()]}).filter(x=>x[0]>x[1])""")
        shot('large'); check('D1 큰 글씨·360폭에서 설정 글이 문장 중간에 꺾이지 않는다', not r, r)
        page.locator('#f_dir').fill('crdir2')
        if page.locator('#devSave').count(): page.locator('#devSave').click(); w(300); check('D2 개발자 도구에서 바로 저장된다', ev("AndroidBridge.getPref('field_dir')") == 'crdir2')
        else: check('D2 개발자 도구에서 바로 저장된다', False, '저장 단추 없음')
        ev("document.querySelector('#setBtn').click()"); w(200); r = []
        for v in ('9', '0', '0.8'): page.locator('#redKn').fill(v); page.locator('#redKn').blur(); w(200); r.append([v, page.locator('#redKn').input_value(), ev("document.querySelector('#toast').innerText")])
        check('D3 범위를 벗어난 유속은 말하고 바꾼다', r[0][1] == '1.54' and r[1][1] == '0.21' and all('정할 수 있어요' in x[2] for x in r[:2]) and r[2][1] == '0.80' and '부터' in r[2][2], r)
        ev("s=>{document.querySelectorAll('.panel.show').forEach(p=>p.classList.remove('show')); AndroidBridge.setPref('acct',s); document.querySelector('#acctEntry').click(); document.querySelector('#acctDelete').click()}", json.dumps({**U, 'ok': 1})); w(200)
        g = ev(WRAP, '#acctDelete'); shot('delete'); check('D4 탈퇴 확인 글이 문장 중간에 꺾이지 않는다', g[0] == g[1], g); ev("AndroidBridge.setPref('acct',' ')")
        openset('#grpDev'); g = ev("(()=>{const s=document.querySelector('#grpDev .sbody'),c=getComputedStyle(s),R=s.getBoundingClientRect().right-parseFloat(c.paddingRight); return [...s.querySelectorAll('*')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().right>R+1).map(e=>(e.id||e.className||e.tagName)+' '+Math.round(e.getBoundingClientRect().right-R)+' '+getComputedStyle(e).minWidth)})()")
        check('D5 개발자 도구의 칸이 묶음 밖으로 나가지 않는다', not g, g)
    guard('D', d)
    check('오류 없음', not errors, errors); print(f'결과 {sum(results)}/{len(results)}'); browser.close()
