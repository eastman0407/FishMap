# 회원 로그인·저장 (로그인 시안): 흉내 낸 계정 서버로 입구 숨김·로그인·올리기·다른 폰 것 합치기·로그아웃·탈퇴를 본다
import json, sys, urllib.parse as up
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import QA_DIR, APP_URL

PAGE = APP_URL
SRV = 'https://acct.test'
db = {'row': None, 'consent': None, 'deleted': False, 'seen': [], 'down': False}
res = []


def ok(name, cond):
    res.append(bool(cond)); print(('통과' if cond else '실패'), name)


def serve(route):
    q = route.request; u = up.urlsplit(q.url); body = json.loads(q.post_data) if q.post_data else None
    db['seen'].append((q.method, u.path))
    H = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}
    reply = lambda o, s=200: route.fulfill(status=s, headers=H, content_type='application/json', body='' if o is None else json.dumps(o))
    if q.method == 'OPTIONS': return reply(None, 204)
    if u.path == '/auth/v1/authorize':
        a = dict(up.parse_qsl(u.query)); db['auth'] = a
        return route.fulfill(status=302, headers={'location': a['redirect_to'] + db.get('back', '?code=c1')})
    if u.path == '/auth/v1/token':
        return reply({'access_token': 'a', 'refresh_token': 'r', 'expires_in': 3600,
                      'user': {'id': 'u1', 'user_metadata': {'name': '홍길동'}, 'app_metadata': {'provider': 'kakao'}}})
    if u.path == '/rest/v1/consents':
        if db['down']: return reply(None, 500)
        if q.method == 'GET': return reply([db['consent']] if db['consent'] else [])
        db['consent'] = body; return reply(None, 201)
    if u.path == '/rest/v1/backups':
        if q.method == 'GET': return reply([db['row']] if db['row'] else [])
        if q.method == 'PATCH' and dict(up.parse_qsl(u.query))['rev'] != f"eq.{db['row']['rev']}": return reply([])
        db['row'] = body; return reply([body], 201 if q.method == 'POST' else 200)
    if u.path == '/rest/v1/rpc/delete_me': db['deleted'] = True; db['consent'] = None; return reply(None, 204)
    return reply(None, 204)


with sync_playwright() as p:
    br = launch_chromium(p)
    errs = []

    def page(conf):
        pg = br.new_page(viewport={'width': 390, 'height': 800}, device_scale_factor=2)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.route(SRV + '/**', serve)
        pg.route('**/leaflet*.js', lambda r: r.fulfill(path=str(QA_DIR / 'stub.js')))
        init = "if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('onbSeen','1');localStorage.setItem('fishmap.favs.v1',JSON.stringify([{name:'갯바위',lat:34.9,lng:128.0,at:1}]));}"
        if conf: init += f"window.__ACCT={{url:'{SRV}',key:'anon',providers:['google','kakao','custom:naver'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'}};"
        if conf is None: init += f"window.__ACCT={{url:'{SRV}',key:'anon',providers:['google','kakao'],terms:'',privacy:''}};"
        pg.add_init_script(init)
        pg.goto(PAGE); pg.wait_for_timeout(1500)
        return pg

    pg = page(None)
    ok('약관 주소가 비면 내 계정 입구가 없다', pg.eval_on_selector('#acctEntry', 'e=>e.hidden'))
    pg.close()

    pg = page(False)   # 앱에 든 실제 설정값 (로그인 단추는 누르지 않는다)
    pg.evaluate("document.querySelector('#setBtn').click()"); pg.wait_for_timeout(500); pg.click('#acctEntry'); pg.wait_for_timeout(600)
    ok('실제 설정: Google·카카오만 보이고 등록 안 된 네이버는 숨긴다',
       [pg.is_visible(f'[data-p="{v}"]') for v in ('google', 'kakao', 'custom:naver')] == [True, True, False])
    ok('실제 설정: 약관·방침은 공개 사이트의 두 쪽',
       [pg.get_attribute(q, 'href') for q in ('#agTermsLink', '#agPrivacyLink')] == ['https://sites.google.com/view/badaflow-privacy/' + v for v in ('terms', 'privacy')])
    ok('동의 표의 이메일은 Google·카카오', '이메일(Google·카카오)' in pg.text_content('#acctAgree') and '이메일·프로필' not in pg.text_content('#acctAgree'))
    pg.close()

    pg = page(True)
    E = pg.evaluate
    open_acct = lambda: (E("document.querySelector('#setBtn').click()"), pg.wait_for_timeout(500), pg.click('#acctEntry'), pg.wait_for_timeout(600))
    E("document.querySelector('#setBtn').click()"); pg.wait_for_timeout(700); pg.screenshot(path=str(QA_DIR / 'shots' / 'account_entry.png')); pg.click('#setClose'); pg.wait_for_timeout(500)
    open_acct()
    ok('로그인 창: 카카오·네이버·구글이 모두 보인다',
       all(pg.is_visible(f'[data-p="{v}"]') for v in ('kakao', 'custom:naver', 'google')))
    pg.screenshot(path=str(QA_DIR / 'shots' / 'account_out.png'))
    for name, back, want, no in (('취소', '?error=access_denied&error_description=x', '로그인을 취소했어요', '오류 이름'),
                                 ('서버 오류', '?error=server_error&error_code=unexpected_failure&error_description=Unable', '오류 이름 unexpected_failure', '취소'),
                                 ('가입 막힘', '?error=access_denied&error_code=signup_disabled', '오류 이름 signup_disabled', '취소')):
        db['back'] = back; pg.click('[data-p=kakao]'); pg.wait_for_timeout(2000); t = pg.inner_text('#toast')
        ok(f'로그인 실패 알림이 까닭을 가른다: {name}', want in t and no not in t and not (E("localStorage.getItem('acct')") or '').strip()); open_acct()
    db['back'] = '?code=c1'
    pg.click('[data-p=kakao]'); pg.wait_for_timeout(2500)
    ok('PKCE로 요청', db.get('auth', {}).get('code_challenge_method') == 's256' and db['auth']['provider'] == 'kakao')
    ok('돌아온 주소에서 code를 지운다', 'code=' not in pg.url)
    ok('동의 전에는 아무것도 올리지 않는다', db['row'] is None and pg.is_visible('#acctAgree') and pg.is_disabled('#agGo'))
    pg.check('#agAge'); pg.check('#agTerms')
    ok('필수가 하나라도 빠지면 시작할 수 없다', pg.is_disabled('#agGo'))
    pg.screenshot(path=str(QA_DIR / 'shots' / 'account_agree.png'))
    ok('나가기 단추까지 첫 화면에 보인다', E("document.querySelector('#agNo').getBoundingClientRect().bottom<=innerHeight"))
    pg.click('#agNo'); pg.wait_for_timeout(700)
    ok('동의하지 않고 나가면 계정을 지우고 로그아웃', db['deleted'] and db['row'] is None and not (E("localStorage.getItem('acct')") or '').strip())
    db['deleted'] = False
    open_acct(); pg.click('[data-p=kakao]'); pg.wait_for_timeout(2500)
    pg.check('#agAll')
    ok('모두 동의를 누르면 셋 다 체크', all(pg.is_checked(x) for x in ('#agAge', '#agTerms', '#agPrivacy')))
    h = E("[...document.querySelectorAll('#acctAgree label, #acctAgree a, #acctAgree button')].map(b=>b.getBoundingClientRect().height)")
    ok('동의 화면 누르는 높이 48 이상', min(h) >= 48)
    pg.click('#agGo'); pg.wait_for_timeout(1500)
    ok('동의를 서버에 남긴다', db['consent'] == {'user_id': 'u1', 'version': 1})
    ok('첫 로그인에 자리를 올린다', db['row'] and '갯바위' in db['row']['data']['ls']['fishmap.favs.v1'])
    ok('사진과 API 키는 올리지 않는다', db['row']['data']['ph'] == {} and 'dataKey' not in db['row']['data']['prefs'])

    # 다른 폰이 자리를 하나 더 올린 상황
    other = json.loads(json.dumps(db['row']))
    other['rev'] += 1
    other['data']['ls']['fishmap.favs.v1'] = json.dumps([{'name': '방파제', 'lat': 35.0, 'lng': 128.1, 'at': 2}])
    db['row'] = other
    open_acct(); pg.click('#acctSync'); pg.wait_for_timeout(3000)
    names = E("JSON.parse(localStorage.getItem('fishmap.favs.v1')).map(x=>x.name)")
    ok('다른 폰 것과 합치고 이 폰 것은 남는다', sorted(names) == ['갯바위', '방파제'])
    ok('합친 것을 다시 올린다', '갯바위' in db['row']['data']['ls']['fishmap.favs.v1'] and db['row']['rev'] == other['rev'] + 1)

    # 직접 지운 것은 다른 폰이 아직 갖고 있어도 되살아나지 않는다
    favs = lambda: sorted(x['name'] for x in E("JSON.parse(localStorage.getItem('fishmap.favs.v1'))"))
    srv = lambda: sorted(x['name'] for x in json.loads(db['row']['data']['ls']['fishmap.favs.v1']))
    stale = json.loads(json.dumps(db['row']))
    E("__QA.saveFavs(__QA.loadFavs().filter(f=>f.name!=='방파제'))")
    db['row'] = json.loads(json.dumps(stale)); db['row']['rev'] += 1; db['row']['data'].pop('gone', None)
    open_acct(); pg.click('#acctSync'); pg.wait_for_timeout(3000)
    ok('지운 자리는 다른 폰 자료와 합쳐도 안 돌아온다', favs() == ['갯바위'] and srv() == ['갯바위'])
    # 다른 폰에서 지운 것은 이 폰에서도 빠진다
    db['row'] = json.loads(json.dumps(db['row'])); db['row']['rev'] += 1
    db['row']['data']['ls']['fishmap.favs.v1'] = '[]'
    db['row']['data']['gone'] = {'fishmap.favs.v1:34.90000:128.00000:': [9999999999999, 1]}
    open_acct(); pg.click('#acctSync'); pg.wait_for_timeout(3000)
    ok('다른 폰에서 지운 자리는 이 폰에서도 빠진다', favs() == [] and srv() == [])
    # 지운 뒤 다시 저장하면 산다
    E("localStorage.removeItem('fishmap.gone.v1'); __QA.saveFavs([{name:'갯바위',lat:34.9,lng:128,at:1},{name:'방파제',lat:35,lng:128.1,at:2}]); __QA.saveFavs(__QA.loadFavs().filter(f=>f.name!=='방파제')); __QA.saveFavs([{name:'방파제',lat:35,lng:128.1,at:3},...__QA.loadFavs()])")
    db['row'] = json.loads(json.dumps(db['row'])); db['row']['rev'] += 1; db['row']['data']['gone'] = {}
    open_acct(); pg.click('#acctSync'); pg.wait_for_timeout(3000)
    ok('지웠다가 다시 저장한 자리는 남는다', favs() == ['갯바위', '방파제'] and srv() == ['갯바위', '방파제'])
    # 백업을 직접 가져오면 지웠던 것도 돌아온다
    back = E("(()=>{const t=__QA.bakMake(); __QA.saveFavs(__QA.loadFavs().filter(f=>f.name!=='방파제')); __QA.bakApply(__QA.bakRead(t),'합치기'); return __QA.goneLoad()['fishmap.favs.v1:35.00000:128.10000:'][1];})()")
    ok('직접 가져온 백업은 지운 표시를 푼다', back == 0 and favs() == ['갯바위', '방파제'])

    open_acct()
    ok('로그인 뒤 화면: 이름·자리 수', pg.inner_text('#acctName') == '홍길동' and pg.inner_text('#acctFavs') == '2곳')
    pg.screenshot(path=str(QA_DIR / 'shots' / 'account_in.png'))
    h = E("[...document.querySelectorAll('#acctPanel button')].filter(b=>b.offsetParent).map(b=>b.getBoundingClientRect().height)")
    ok('단추 높이 48 이상', min(h) >= 48)

    pg.click('#acctLogout'); pg.wait_for_timeout(600)
    ok('로그아웃해도 폰 자료는 그대로', not (E("localStorage.getItem('acct')") or '').strip() and len(json.loads(E("localStorage.getItem('fishmap.favs.v1')"))) == 2)
    open_acct(); pg.click('[data-p="custom:naver"]'); pg.wait_for_timeout(2500)
    open_acct()
    ok('네이버로 로그인: custom:naver로 요청하고 화면에 네이버로 적힌다', db['auth']['provider'] == 'custom:naver' and pg.inner_text('#acctVia') == '네이버로 로그인 중')
    pg.click('#acctLogout'); pg.wait_for_timeout(600)

    shown = lambda: E("document.querySelector('#acctPanel').classList.contains('show')")
    E("localStorage.setItem('acctOwner','other')"); db['row']['rev'] += 5; n = db['row']['rev']
    open_acct(); pg.click('[data-p=google]'); pg.wait_for_timeout(2500)
    pg.reload(); pg.wait_for_timeout(5000)
    ok('다른 계정 자료가 있는 폰: 앱을 다시 열어도 저절로 올리지 않는다', db['row']['rev'] == n)
    open_acct()
    ok('그 안내가 남아 있다', '다른 계정' in pg.inner_text('#acctState'))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(700)
    ok('Esc로 닫히고 설정이 열리지 않는다', not shown() and not E("document.querySelector('#setPanel').classList.contains('show')"))
    open_acct(); pg.click('#acctDelete'); pg.wait_for_timeout(300)
    ok('탈퇴는 한 번 눌러서는 안 지운다', not db['deleted'])
    pg.click('#acctDelete'); pg.wait_for_timeout(600)
    ok('두 번 누르면 계정을 지운다', db['deleted'])
    db['consent'] = {'user_id': 'u1', 'version': 1}; db['deleted'] = False; db['down'] = True
    open_acct(); pg.click('[data-p=kakao]'); pg.wait_for_timeout(2500)
    ok('동의 확인이 안 되면 나가기(삭제)를 보이지 않는다', pg.is_visible('#acctWait') and not pg.is_visible('#agNo') and not db['deleted'])
    db['down'] = False; pg.click('#acctRetry'); pg.wait_for_timeout(1500)
    ok('다시 확인하면 가입한 회원은 바로 내 계정', pg.is_visible('#acctIn') and not pg.is_visible('#agNo'))
    E("(()=>{const s=JSON.parse(localStorage.getItem('acct'));s.ok=0;s.ask=true;localStorage.setItem('acct',JSON.stringify(s))})()")
    db['consent'] = {'user_id': 'u1', 'version': 0}
    pg.click('#acctClose'); pg.wait_for_timeout(500); open_acct()
    pg.click('#agNo'); pg.wait_for_timeout(900)
    ok('전에 동의한 회원이 거절하면 지우지 않고 로그아웃만', not db['deleted'] and not (E("localStorage.getItem('acct')") or '').strip())
    ok('화면 오류 없음', not errs); errs and print(errs[:3])
    br.close()

print(f'{sum(res)}/{len(res)}')
sys.exit(0 if all(res) else 1)
