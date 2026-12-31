"""워킹/선상 값 하나: 기록이 사라진 것처럼 보이지 않는지, 새로 남기거나 고친 바로 뒤, 복원·동기화 뒤 (2026-12-31 점검 3)"""
from pathlib import Path
import json
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
res = []
def ok(n, c, x=''):
    res.append(bool(c)); print('✅' if c else 'FAIL ❌', n, '' if c else x, flush=True)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors); ev = page.evaluate; w = page.wait_for_timeout
    now = ev("Date.now()"); DAY = 864e5
    def guard(n, f):
        try: f()
        except Exception as e: ok(n + ' (시험이 멈춤)', False, str(e)[:300])
    rec = lambda d, way=None, fish='감성돔', h=0: {'t': int(now - d * DAY - h * 36e5), 'lat': 34.92, 'lng': 128.07, 'name': '삼천포', 'fish': fish, 'mul': '7물', 'phase': '들물', **({'way': way} if way else {})}
    tab = lambda t: (page.locator(f'[data-main-tab={t}]').click(), w(500))
    st = lambda: ev("""()=>{const v=s=>{const e=document.querySelector(s); return !!e&&!!e.getClientRects().length}; const T=s=>v(s)?document.querySelector(s).innerText.replace(/\\s+/g,' ').trim():'';
      const on=s=>[...document.querySelectorAll(s+' [aria-pressed=true]')].map(b=>b.innerText.trim())[0]||'';
      return {n:document.querySelectorAll('#logList>li[data-t]').length,ts:[...document.querySelectorAll('#logList>li[data-t]')].map(x=>+x.dataset.t),cnt:document.querySelector('#logCount').innerText,flt:T('#wayFlt'),on:on('#wayFlt'),today:on('#todayWay'),empty:T('#wayEmpty'),fnone:T('#fishFltNone'),pat:T('#logPat'),stat:T('#catchStats'),toast:document.querySelector('#toast').style.display==='none'?'':document.querySelector('#toast').innerText,page:T('#recordPage')}}""")
    def seed(log, way='', flt='', reload=False, **kw):
        ev("""([log,way,flt,kw])=>{if(__QA.EV&&0)0; for(const k of Object.keys(localStorage))if(/flt|statf|sf\./i.test(k)&&!/fishWay/.test(k))localStorage.removeItem(k); localStorage.setItem('fishmap.log.v1',JSON.stringify(log)); AndroidBridge.setPref('fishWay',way); AndroidBridge.setPref('fishWayFlt',flt); for(const k in kw)localStorage.setItem(k,kw[k]);}""", [log, way, flt, kw])
        page.goto(APP_URL); page.wait_for_function('window.__QA'); w(1200)
    LOG = lambda: ev("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')")
    old = [rec(i + 1) for i in range(6)]

    def A():
        seed(old, 'w'); tab('record'); s = st(); print('   옛 기록만 있고 워킹', s['cnt'], '|', s['flt'], '|', s['page'][:260])
        ok('A1 옛 기록만 있을 때 빈 목록에 까닭이 적힘', s['n'] > 0 or '적은 기록이 없어요' in s['page'], s)
        page.locator('#insTabStat').click(); w(300); s = st(); ok('A2 통계도 까닭을 말함', '적은 기록이 없어요' in s['stat'] or s['n'], s['stat'])
        page.screenshot(path=str(QA_DIR / 'way1_A.png'))
    guard('A', A)
    def B():
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); ev("AndroidBridge.setPref('logPins','1')"); tab('map'); w(300)
        ev("()=>__QA.biteSave(34.92,128.07,'삼천포')"); w(600); r = LOG()[0]; tab('record'); s = st()
        ok('B1 지도에서 누른 히트가 목록에 바로 보임', r['t'] in s['ts'], [r.get('way'), s['cnt'], s['flt']])
        ok('B2 그 기록에 고른 방법이 적힘', r.get('way') == 'w', r.get('way'))
        seed([rec(1, 'w')], ''); ev("()=>__QA.biteSave(34.92,128.07,'삼천포')"); w(400); r = LOG()[0]; tab('record'); s = st(); ok('B4 안 골랐으면 비워 두고 보임', 'way' not in r and s['n'] == 2, [r.get('way'), s['n']])
    guard('B', B)
    def manual(way=None, fish='볼락'):
        ev("()=>{__QA.photoOpen(); document.querySelector('#photoManual').click();}"); w(400)
        shown = ev("()=>document.querySelector('#photoWayV').value")
        if way is not None: page.locator(f'#photoWay [data-way="{way}"]').click()
        ev("f=>{const p=document.querySelector('#photoPlace'); p.value=[...p.options].map(o=>o.value).find(v=>/^p\\d|map/.test(v)); p.dispatchEvent(new Event('change',{bubbles:true})); document.querySelector('#photoFish').value=f;}", fish)
        page.locator('#photoSave').click(); w(700)
        if ev("()=>!document.querySelector('#photoDup').hidden&&document.querySelector('#photoPanel').classList.contains('show')"): page.locator('#photoMore').click(); w(700)
        return shown
    def C():
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); tab('record'); d = manual(); r = max(LOG(), key=lambda x: x['t']); s = st()
        ok('C1 기록 남기기 바로 뒤 보임(손대지 않고 저장)', r['t'] in s['ts'], [d, r.get('way'), s['cnt'], s['toast']])
        ok('C2 남기기 칸에 고른 방법이 미리 골라짐', d == 'w', d)
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); tab('record'); manual('b'); r = max(LOG(), key=lambda x: x['t']); s = st(); ok('C3 선상으로 남겨도 바로 보임', r.get('way') == 'b' and r['t'] in s['ts'], [r.get('way'), s['cnt'], s['on']])
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); tab('record'); manual(''); r = max(LOG(), key=lambda x: x['t']); s = st(); ok('C4 안 적음으로 남겨도 바로 보임', 'way' not in r and r['t'] in s['ts'], [r.get('way'), s['cnt'], s['on']])
        ok('C5 오늘 고른 방법은 그대로', ev("AndroidBridge.getPref('fishWay')") == 'w')
    guard('C', C)
    def edit(i, way):
        li = page.locator('#logList>li[data-t]').nth(i); t = int(li.get_attribute('data-t'))
        if not li.locator('[data-edit]').is_visible(): li.locator('[data-more]').click()
        li.locator('[data-edit]').click(); w(200); li.locator(f'.edt [data-way="{way}"]').click(); li.locator('[data-esave]').click(); w(500); return t
    def D():
        seed([rec(1, 'w'), rec(2, 'w'), rec(3, 'b')], 'w'); tab('record'); t = edit(0, 'b'); s = st()
        ok('D1 워킹 목록에서 선상으로 고친 기록이 남아 보임', t in s['ts'], [s['cnt'], s['toast'], s['on']])
        seed([rec(1, 'w'), rec(2, 'w'), rec(3, 'b')], 'w'); tab('record'); t = edit(0, ''); s = st(); ok('D2 안 적음으로 고쳐도 남아 보임', t in s['ts'], [s['cnt'], s['toast']])
        seed(old[:3] + [rec(9, 'b')], 'w', 'n'); tab('record'); t = edit(0, 'w'); s = st(); print('   안 적음 목록에서 고친 뒤', s['cnt'], s['on'], s['toast'])
        ok('D3 안 적음 목록을 채우면 목록은 그대로 이어지고 어디로 갔는지 말함', s['n'] == 2 and '워킹' in s['toast'], [s['n'], s['toast']])
        edit(0, 'w'); edit(0, 'b'); s = st(); print('   모두 채운 뒤', s['cnt'], s['on'], s['page'][:200]); ok('D4 다 채우면 빈 목록에 까닭이나 남은 기록', s['n'] > 0 or '기록이 없어요' in s['page'], s['page'][:240])
    guard('D', D)
    def E():
        seed([rec(1, 'w')], 'w'); csv = ev("""l=>{const was=localStorage.getItem('fishmap.log.v1'); localStorage.setItem('fishmap.log.v1',JSON.stringify(l)); let o=''; const s=AndroidBridge.shareText; AndroidBridge.shareText=x=>{o=x}; document.querySelector('#logCsv').click(); AndroidBridge.shareText=s; localStorage.setItem('fishmap.log.v1',was); return o}""", old)
        tab('record'); ev("c=>__QA.logImportApply(__QA.logParse(c))", csv); w(500); s = st(); ok('E1 옛 표를 가져온 바로 뒤 목록이 비지 않음', s['n'] == 6, [s['cnt'], s['toast'], s['flt']])
        ev("()=>__QA.logUndoImport()"); w(300); s = st(); ok('E2 되돌리면 그 기록이 보임', s['n'] == 1, s['cnt'])
    guard('E', E)
    def restore(log, way, mode, sync=False):
        b = json.dumps({'v': 1, 'prefs': {'fishWay': way} if way else {}, 'ls': {'fishmap.log.v1': json.dumps(log, ensure_ascii=False)}}, ensure_ascii=False)
        ev("([b,m,s])=>__QA.bakApply(__QA.bakRead(b),m,false,s)", [b, mode, sync]); page.goto(APP_URL); page.wait_for_function('window.__QA'); w(1200); tab('record'); return st()
    def F():
        seed([], ''); s = restore(old + [rec(8, 'b')], 'b', '합치기'); ok('F1 새 폰에 복원: 옛 기록까지 모두 보임', s['n'] == 7, [s['cnt'], s['flt'], s['on']])
        seed([], ''); s = restore(old, 'b', '교체'); ok('F2 교체도 같음', s['n'] == 6, [s['cnt'], s['flt']])
        seed([rec(1, 'w')], 'w'); s = restore(old, '', '합치기', True); ok('F3 계정에서 합친 기록이 보임', s['n'] == 6, [s['cnt'], s['flt']])
        seed(old, ''); s = restore([], 'w', '합치기', True); ok('F4 다른 폰의 방법만 들어와도 있던 기록이 숨지 않음', s['n'] == 6, [s['cnt'], s['flt']])
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); s = restore([rec(3, 'w')], 'w', '합치기', True); ok('F5 숨는 것이 새로 없으면 고른 방법 그대로', s['on'] == '워킹' and s['n'] == 2, [s['on'], s['n']])
    guard('F', F)
    def G():
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); tab('today'); start_fishing(page); ev('([a,b])=>gps.move(a,b)', SPOT); w(300)
        page.locator('#fishBite').click(); w(700); page.locator('#fishWayPick [data-way=b]').click(); w(600); page.clock.set_fixed_time(START + timedelta(minutes=3)); page.locator('#fishBite').click(); w(700)
        l = LOG(); ok('G1 바꾸기 전 히트는 워킹, 뒤는 선상', [r.get('way') for r in l[:2]] == ['b', 'w'], [r.get('way') for r in l])
        ok('G2 낚시 화면의 최근 기록에 둘 다', ev("document.querySelectorAll('#fishRecentList li').length") == 2)
        tab('record'); s = st(); ok('G3 기록 목록은 지금 방법, 방금 히트가 보임', s['on'] == '선상' and l[0]['t'] in s['ts'], [s['on'], s['ts']])
        page.locator('#wayFlt [data-way=w]').click(); w(300); s = st(); ok('G4 낚시 중 기록에서 워킹을 눌러도 낚시 방법은 선상', s['on'] == '워킹' and ev("JSON.parse(AndroidBridge.getPref('fishSession')||AndroidBridge.getPref('fishmap.fish.v1')||'{}').way||AndroidBridge.getPref('fishWay')") == 'b', s['on'])
        ev("()=>__QA.fishFinish()"); w(600); tab('record'); s = st(); tab('today'); t = st()['today']; ok('G5 낚시를 끝내면 기록과 오늘의 방법이 같음', s['on'] in (t, '전체'), [s['on'], t])
    guard('G', G)
    def H():
        ev("()=>{try{__QA.fishFinish()}catch(e){}}"); seed(old[:2] + [rec(5, 'w')], 'w', 'n'); ev("()=>__QA.biteSave(34.92,128.07,'삼천포')"); w(400); r = LOG()[0]; tab('record'); s = st(); ok('H1 안 적음 보기로 두고 나중에 히트해도 바로 보임', r['t'] in s['ts'], [r.get('way'), s['on'], s['cnt']])
    guard('H', H)
    def I():
        seed([rec(1, 'w'), rec(2, 'b', '문어')], 'b', **{'fishmap.statfish.v1': '"감성돔"'}); ev("()=>{const k=Object.keys(localStorage); return k}")
        tab('record'); page.locator('#insTabStat').click(); w(300); page.locator('[data-fishstat]').click(); w(400); print('   통계 어종 창', ev("document.querySelector('#fpGrid').innerText.replace(/\\s+/g,' ')"))
        page.locator('#fpGrid [data-fpname="문어"]').click(); page.locator('#fpApply').click(); w(300); page.locator('#wayFlt [data-way=w]').click(); w(300); s = st()
        page.screenshot(path=str(QA_DIR / 'way1_I.png')); ok('I1 어종+방법에 맞는 기록이 없을 때 통계가 까닭을 말함', '모여요' not in s['stat'] and s['stat'], s['stat'])
        page.locator('#insTabPat').click(); w(500); s = st(); ok('I2 잘 잡힌 때도 비어 있지 않음', s['pat'], s['pat'])
    guard('I', I)
    def K():
        seed([rec(1, 'w'), rec(2, 'b')], 'w'); ev("AndroidBridge.setPref('logPins','1')"); tab('map'); ev("t=>__QA.recCardOpen(t)", rec(1)['t']); w(300); page.locator('#recCard .rcGo').click(); w(500); s = st(); ok('K1 기록 카드→기록에서 보기', rec(1)['t'] in s['ts'] and s['on'] == '워킹', s['on'])
        ev("t=>__QA.logReveal(t)", rec(2)['t']); w(400); s = st(); ok('K2 다른 방법 기록을 찾아가면 전체로', rec(2)['t'] in s['ts'] and s['on'] == '전체', s['on'])
        page.locator('#logList li.open [data-go]').click(); w(900); ok('K3 지도에서 보기', ev("document.body.dataset.main") == 'map' and ev("!!__QA.sel()"))
        tab('today'); page.locator('#todayWay [data-way=b]').click(); w(300); tab('record'); s = st(); ok('K4 오늘에서 고르면 다시 따라감', s['on'] == '선상' and s['n'] == 1, s['on'])
        page.locator('#logList>li [data-more]').first.click(); page.locator('#logList li.open [data-edit]').click(); page.locator('#logList li.editing [data-del]').click(); w(400); s = st(); print('   마지막 선상 기록을 지운 뒤', s['cnt'], '|', s['page'][:200]); ok('K5 지운 뒤 빈 목록에 까닭', '적은 기록이 없어요' in s['page'], s['page'][:200])
        page.locator('#wayFlt [data-way=w]').click(); w(300); page.locator('#toast .undo').click(); w(500); s = st(); ok('K6 방법을 바꾼 뒤 되돌려도 되살아난 기록이 보임', rec(2)['t'] in s['ts'], [s['on'], s['ts']])
    guard('K', K)
    def L():
        seed(old + [rec(9, 'w')], 'w'); ev("AndroidBridge.setPref('wayOne','')"); page.goto(APP_URL); page.wait_for_function('window.__QA'); w(1200); tab('record'); s = st(); ok('L1 앞 판에서 올라와 처음 열면 옛 기록이 모두 보임', s['n'] == 7 and s['on'] == '전체', [s['cnt'], s['on']])
        page.locator('#wayFlt [data-way=w]').click(); w(300); page.goto(APP_URL); page.wait_for_function('window.__QA'); w(1200); tab('record'); s = st(); ok('L2 그 뒤 고르면 다시 열어도 고른 대로', s['n'] == 1 and s['on'] == '워킹', [s['cnt'], s['on']])
    guard('L', L)
    def M():
        seed([rec(1, 'w'), rec(2, 'w', '문어')], 'w'); tab('record'); ev("()=>__QA.fltSet(['감성돔'])"); w(200); manual('w', '볼락'); r = max(LOG(), key=lambda x: x['t']); s = st(); ok('M1 어종을 골라 본 채 다른 어종을 남겨도 바로 보임', r['t'] in s['ts'], [s['cnt'], s['n']])
        ev("()=>{__QA.photoOpen(); document.querySelector('#photoManual').click();}"); w(400); page.screenshot(path=str(QA_DIR / 'way1_M.png'))
    guard('M', M)
    ok('Z 오류 없음', not errors, errors[:3]); browser.close()
print(f'결과: {sum(res)}/{len(res)}')
