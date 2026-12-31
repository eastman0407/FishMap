"""3_70: 자리 빈 기록의 표 왕복, 백업 합치기 뒤 가져오기 되돌리기 (화면을 눌러 확인)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])
import json
LOG = "JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')"
PIC = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
T0 = int(START.timestamp() * 1000)
H = 3600000
def rec(n, h, **k): return {**dict(t=T0 - h * H, lat=34.92, lng=128.07, name=n, fish='감성돔', memo='옛 메모', phase='들물', rg=2.0, sp=0.8, dir='북동', src='manual'), **k}
A, B = rec('가 자리', 30), rec('나 자리', 50, lat=34.95, lng=128.10)
N = rec('위치 없는 기록', 70, lat=None, lng=None, fish='볼락', dir='남서')
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); ev = page.evaluate; w = page.wait_for_timeout
    CAP = "()=>{const B=AndroidBridge; B.sendText=B.shareText=t=>{window.__csv=t; return 'ok'}}"
    def seed(a, ph=None):
        ev("([a,p])=>{for(const k of Object.keys(localStorage))if(/^fishmap\\.(log|gone|favs)/.test(k))localStorage.removeItem(k); localStorage.setItem('fishmap.log.v1',JSON.stringify(a)); if(p)localStorage.setItem('fishmap.logph.v1',JSON.stringify(p));}", [a, ph]); reload()
    def reload(): page.reload(); w(900); ev(CAP); tab(page, 'record'); w(300)
    def mv():
        if not visible(page, '#movePanel'): page.locator('#dataMove').click(); w(250)
    def shut():
        if visible(page, '#movePanel'): page.locator('#moveClose').click(); w(200)
    def out(): mv(); page.locator('#logCsv').click(); w(400); t = ev('window.__csv'); return t
    def put(t, name='a.csv', yes=True):
        mv(); page.set_input_files('#logFile', files=[dict(name=name, mimeType='text/plain', buffer=t.encode())]); w(500)
        s = toast()
        if yes and '바꿀까요' in s or yes and '못 읽었어요' in s: page.locator('#toast .undo').first.click(); w(500)
        return s
    toast = lambda: ev("(()=>{const t=document.querySelector('#toast');return getComputedStyle(t).display==='none'?'':t.innerText})()")
    logs = lambda: ev(LOG)
    show = lambda a=None: [(r['name'], r.get('memo', ''), r.get('lat')) for r in (a or logs())]
    def merge(t, how='#bakMerge'):
        put(t, 'b.json'); seen = visible(page, '#bakMerge'); page.locator(how).click(); w(2600); ev(CAP); tab(page, 'record'); w(300); return seen
    def undo(): mv(); lab = read(page, '#logUndoImp'); page.locator('#logUndoImp').click(); w(500); s = toast(); shut(); return lab, s
    def guard(n, f):
        try: f()
        except Exception as e: check(n + ' (시험이 멈춤)', False, str(e)[:300]); shut()

    def a():
        seed([A, B, N], {f"{N['t']}|0.00000|0.00000": PIC})
        pics = "document.querySelectorAll('#logList li img[src^=\"data:image/png\"]').length"
        check('A0 처음: 자리 없는 기록에 사진이 보인다', ev(pics) == 1, ev(pics))
        c = out(); s = put(c); check('A1 표를 다시 넣으면 세 건 그대로', len(logs()) == 3 or '바뀐 기록' in s, [s, toast(), show()])
        n = [r for r in logs() if r['name'] == '위치 없는 기록']
        check('A2 자리 없는 기록이 남고 자리는 비어 있다', len(n) == 1 and n[0].get('lat') is None, n)
        shut(); check('A3 사진이 그대로 보인다', ev(pics) == 1, [ev(pics), ev("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}'))"), n])
        lab = None
        put('\n'.join([c.split('\n')[0]] + [x for x in c.split('\n')[1:] if '나 자리' not in x])); shut()
        check('A4 두 건만 든 표로 바꾸면 두 건', len(logs()) == 2, show())
        reload(); check('A5 앱을 다시 열어도 사진이 있다', ev(pics) == 1, ev("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}'))"))
    guard('A', a)
    def b():
        seed([N]); c = out(); s = put(c); check('B1 자리 없는 기록만 든 표도 읽는다', '읽지 못했어요' not in s, s); shut()
        seed([A]); put(c); shut(); check('B2 다른 기록이 있어도 바꾼다', show() == [('위치 없는 기록', '옛 메모', None)], show())
        li = page.locator('#logList>li').first; li.locator('[data-more]').click(); w(1200)
        print('  상세', li.inner_text().replace('\n', ' / ')[:500]); page.screenshot(path=str(QA_DIR / 'zz_csv_n.png'))
        q = ev("[...document.querySelectorAll('#logList .sat img')].map(i=>i.src)"); check('B2b 자리 없는 기록에 엉뚱한 위성사진을 받지 않는다', not q, q[:1]); check('B2c 자리가 없어 물높이를 못 낸다고 말한다', '접었다 펴면' not in li.inner_text(), li.inner_text()[-120:])
        go = li.locator('[data-go]'); 
        if go.count(): go.first.click(); w(400); check('B3 지도에서 보기는 자리가 없다고 알린다', '자리가 남아 있지 않아요' in toast(), toast())
        li.locator('[data-edit]').click(); w(300); li.locator('[data-e=memo]').fill('고친 메모'); li.locator('[data-esave]').click(); w(500)
        check('B4 자리 없는 기록도 고쳐진다', logs()[0]['memo'] == '고친 메모' and len(logs()) == 1, show())
        head = '날짜,시각,장소,위도,경도,어종\n'
        s = put(head + '2026-12-20,07:10,손으로 적음,,,볼락\n2026-12-21,07:10,틀림,이십,128,볼락\n2026-12-22,07:10,한쪽만,34.9,,볼락\n2026-12-23,07:10,넘음,134.9,128,볼락\n'); shut()
        check('B5 빈칸은 읽고 틀린 값은 건너뛴다', '2건 읽음' in s and '2건은 못 읽었어요' in s and {r['name'] for r in logs()} == {'손으로 적음', '한쪽만'}, [s, show()]); w(1500)
        x = [r for r in logs() if r['name'] == '손으로 적음'][0]; check('B6 자리 없는 기록에 엉뚱한 곳의 물때를 채우지 않는다', not x.get('st') and not x.get('phase'), x)
        s = put('날짜,시각,장소,어종\n2026-12-20,07:10,칸 없음,볼락\n', yes=False); check('B7 위도 칸이 아예 없으면 못 읽는다', '읽지 못했어요' in s, s); shut()
    guard('B', b)
    def b8():
        seed([{**N}]); w(1500); ev("__QA.logBackfill&&__QA.logBackfill()"); 
        seed([{k: v for k, v in N.items() if k not in ('phase', 'rg')}]); w(500); mv(); shut(); li = page.locator('#logList>li').first; li.locator('[data-more]').click(); w(1500)
        r = logs()[0]; check('B8 앱에 있던 자리 없는 기록에도 엉뚱한 물때를 채우지 않는다', not r.get('st') and not r.get('phase'), r)
    guard('B8', b8)
    def c_():
        new = {**A, 'memo': '새 메모'}
        seed([new, B]); bak = ev('__QA.bakMake()'); seed([B]); cb = out(); shut()
        seed([A, B]); put(cb); shut(); check('C1 가 없는 표로 바꿈', len(logs()) == 1, show())
        check('C2 백업 미리보기 뒤 합치기', merge(bak) and len(logs()) == 2, show())
        lab, s = undo(); check('C3 되돌려도 새 메모가 남는다', sorted(x[:2] for x in show()) == sorted([('가 자리', '새 메모'), ('나 자리', '옛 메모')]), [lab, s, show()])
        extra = rec('다 자리', 90, lat=34.99); seed([new, extra]); bak2 = ev('__QA.bakMake()')
        seed([A, B]); put(cb); shut(); merge(bak2); before = len(logs()); lab, s = undo(); n = len(logs())
        check('C4 백업에만 있던 기록도 되돌린 뒤 남는다', before == 3 and n == 3 and ('가 자리', '새 메모') in [x[:2] for x in show()], [lab, s, show()])
        check('C5 뒤에 넣은 기록이 남았으면 그것도 말한다', '이전 2건' in s and '1건도 남아' in s, [lab, s, n])
        # 가져온 기록을 지운 뒤 백업으로 되살림
        seed([A]); put(cb); shut(); page.locator('#logList>li').first.locator('[data-more]').click(); w(300)
        ev("()=>{const a=JSON.parse(localStorage.getItem('fishmap.log.v1')); localStorage.setItem('fishmap.log.v1',JSON.stringify(a.filter(r=>r.name!=='나 자리')))}"); seed_b = json.dumps(0)
        reload(); ev("()=>0"); bk = bak.replace('새 메모', '새 메모'); merge(bak); undo(); check('C6 지웠다 백업으로 되살린 기록이 되돌린 뒤에도 남는다', {x[0] for x in show()} == {'가 자리', '나 자리'}, show())
    guard('C', c_)
    def d():
        seed([{**N, 'memo': '새 메모'}, B]); bak = ev('__QA.bakMake()'); c0 = out(); shut(); seed([B]); cb = out(); shut()
        seed([N, B]); put(cb); shut(); merge(bak); undo(); check('D1 자리 없는 기록도 새 메모로 하나만 남는다', sorted(x[:2] for x in show()) == sorted([('위치 없는 기록', '새 메모'), ('나 자리', '옛 메모')]), show())
        seed([]); put(c0); shut(); bak3 = ev('__QA.bakMake()')   # 표에서 온 기록으로 만든 백업
        seed([N, B]); put(cb); shut(); merge(bak3); undo(); a = [x[:2] for x in show()]; check('D2 표에서 온 백업을 합쳐도 같은 기록이 둘이 되지 않는다', len(a) == 2 and ('위치 없는 기록', '새 메모') in a, show())
    guard('D', d)
    def e():
        seed([A, B]); bak = ev('__QA.bakMake()'); seed([B]); cb = out(); shut(); seed([A, B]); put(cb); shut()
        merge(bak, '#bakReplace'); mv(); check('E1 교체로 복원하면 되돌리기 단추가 없다', not visible(page, '#logUndoImp') and len(logs()) == 2, show()); shut()
        seed([A, B]); put(cb); shut(); li = page.locator('#logList>li').first; li.locator('[data-more]').click(); w(400); li.locator('[data-edit]').click(); w(300); li.locator('[data-e=memo]').fill('가져온 뒤 고침'); li.locator('[data-esave]').click(); w(500)
        merge(bak); mv(); page.locator('#logUndoImp').click(); w(400); s = toast(); check('E2 가져온 뒤 고친 것이 있으면 합친 뒤에도 먼저 묻는다', '고친 내용은 사라져요' in s, s)
        page.locator('#toast .undo').first.click(); w(400); shut(); check('E3 되돌리면 앞 두 건', len(logs()) == 2, show())
    guard('E', e)
    check('오류 없음', not errors, errors[:3]); print(f'결과: {sum(results)}/{len(results)}'); browser.close()
