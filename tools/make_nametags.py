#!/usr/bin/env python3
# 화면·기능 이름표 이미지 생성 (검토 5, build-77~): 앱 HTML을 Chromium으로 띄워 주요 화면을 캡처해
# docs/이름표/*.png 로 저장한다. docs/이름표.md 가 이 이미지를 표와 함께 보여준다(깃허브 인라인 렌더).
# 사용: python3 tools/make_nametags.py   (Chromium 필요, 네트워크 불필요 — 지도 타일은 바다색으로 대체)
# NAMETAG_LEAFLET_DIR: 로컬 Leaflet 파일 폴더 (기본 assets/lib), NAMETAG_OUT: 검증용 출력 폴더.
#
# build-112 (2026-12-04): 두 번 띄운다.
#   1차 — 키 없는 샘플 모드: 2 지도 보기(P1) · 3 설정(P2)
#   2차 — 시험용 표본 조석·유속을 주는 모드: 1 메인 · 4~9 · 12 기록 탭
#   실 공공데이터 키(test/.datakey)는 쓰지 않는다 — 이름표는 화면 구성을 보여주는 그림이라 실 숫자가 필요 없고,
#   공개 저장소에 키가 섞여 들어갈 위험도 없다. 숫자가 실제 예보가 아니라는 점은 이름표.md에 적어 둔다.
#   앱 스크립트 전체가 (function(){…})() 안이라 내부 함수는 밖에서 부를 수 없다 →
#   화면은 전부 '실제로 누르는' 방식으로 띄우고, 지도 이동만 L.map을 가로채 얻은 인스턴스로 한다.
import os, http.server, socketserver, threading, shutil, tempfile, base64, functools, json
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'app/src/main/assets')
OUT = os.environ.get('NAMETAG_OUT') or os.path.join(ROOT, 'docs/이름표')
LEAFLET = os.environ.get('NAMETAG_LEAFLET_DIR') or os.path.join(A, 'lib')
if not all(os.path.isfile(os.path.join(LEAFLET, f'leaflet.min.{ext}')) for ext in ('js', 'css')):
    raise SystemExit(f'Leaflet JS/CSS 없음: {LEAFLET} — NAMETAG_LEAFLET_DIR에 설치 폴더를 지정하세요.')
os.makedirs(OUT, exist_ok=True)
SITE = tempfile.mkdtemp()
for f in os.listdir(A):
    if f.endswith(('.html', '.json')):
        shutil.copy(os.path.join(A, f), SITE)
shutil.copytree(LEAFLET, os.path.join(SITE, 'lib'))

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
# 포트 0 = 비어 있는 포트를 OS가 골라 줌 (윈도우에서 고정 포트가 예약돼 막히는 것 회피)
httpd = socketserver.TCPServer(('127.0.0.1', 0), Handler)
PORT = httpd.server_address[1]
threading.Thread(target=httpd.serve_forever, daemon=True).start()

# 조석 관측소 몇 곳만 미리 넣어 둔다(앱이 166곳을 하나씩 물어보는 과정을 건너뜀). 좌표는 대략값.
STATIONS = ('[{"c":"DT_0016","la":34.7472,"lo":127.7653,"n":"여수"},'
            '{"c":"DT_0014","la":34.8275,"lo":128.4344,"n":"통영"},'
            '{"c":"DT_0027","la":34.3153,"lo":126.7594,"n":"완도"},'
            '{"c":"DT_0007","la":34.7800,"lo":126.3753,"n":"목포"},'
            '{"c":"DT_0018","la":35.9756,"lo":126.5631,"n":"군산"},'
            '{"c":"DT_0001","la":37.4514,"lo":126.5922,"n":"인천"},'
            '{"c":"DT_0005","la":35.0964,"lo":129.0353,"n":"부산"}]')

# 즐겨찾기 표본 (P5용). 앱은 즐겨찾기를 localStorage에 둔다.
FAVS = ('[{"name":"돌산 신기항 방파제","lat":34.72,"lng":127.78,"at":1764800000000},'
        '{"name":"금오도 직포 갯바위","lat":34.5312,"lng":127.7804,"at":1764700000000},'
        '{"name":"백야도 선착장","lat":34.6417,"lng":127.5231,"at":1764600000000}]')

# build-137: 기록 탭 이름표용 표본. 실제 예보가 아니라 화면 구성을 보여주려고 넣는 값이다.
LOGS = "[{\"t\": 1764800280000, \"lat\": 34.9253, \"lng\": 128.0382, \"name\": \"늑도항\", \"ld\": 26, \"mul\": \"세물\", \"phase\": \"들물\", \"rg\": 2.4, \"sp\": 0.82, \"dir\": \"북동\", \"wind\": 3.2, \"wdir\": \"서풍\", \"fish\": \"갑오징어\", \"memo\": \"에기 3호\", \"wt\": 14.8, \"obsWt\": 14.6, \"pa\": 1016.2, \"dpa\": 1.4, \"wav\": 0.5, \"rain\": 12, \"sky\": \"흐림\", \"st\": \"통영\", \"obsSt\": \"통영\", \"sc\": 71, \"scs\": \"예보\"}, {\"t\": 1764700000000, \"lat\": 34.9266, \"lng\": 128.0654, \"name\": \"신수도 선착장 옆\", \"ld\": 6, \"mul\": \"열셋물\", \"phase\": \"날물\", \"rg\": 3.1, \"sp\": 1.4, \"dir\": \"남서\", \"wind\": 1.4, \"wdir\": \"북풍\", \"fish\": \"문어\", \"memo\": \"\", \"wt\": 15.2, \"pa\": 1008.0, \"dpa\": -2.0, \"wav\": 0.3, \"rain\": 0, \"sky\": \"맑음\", \"st\": \"통영\", \"obsSt\": \"통영\", \"sc\": 58, \"scs\": \"관측\"}]"

# ── 지도 인스턴스 가로채기: L이 window에 붙는 순간 L.map을 감싸 만들어진 지도를 window.__fmMap에 둔다 ──
GRAB_MAP = r"""
(function(){
  var _L;
  try{
    Object.defineProperty(window,'L',{configurable:true,
      get:function(){return _L;},
      set:function(v){
        _L=v;
        if(v && typeof v.map==='function' && !v.__fmPatched){
          var orig=v.map;
          v.map=function(){ var m=orig.apply(this,arguments); window.__fmMap=m; return m; };
          v.__fmPatched=true;
        }
      }});
  }catch(e){}
})();
"""

# ── 가짜 다리: 앱은 모든 통신을 AndroidBridge.httpGet으로 한다 ──
# 조석 고·저조와 ROMS에 표본 값을 주고 나머지는 빈 응답.
# 표본 조석: 반주기 6.2103시간마다 만조·간조가 번갈아 오고, 조차는 14.765일(사리↔조금)로 커졌다 작아진다.
BRIDGE_TMPL = r"""
window.__fmST = __STATIONS__;
(function(){
  var T0 = Date.UTC(2026,0,1,0,0) - 9*3600e3;   // KST 2026-01-01 00:00
  var HALF = 6.2103*3600e3;                      // 만조→간조 간격
  var p2 = function(n){ return String(n).padStart(2,'0'); };
  window.__fmTide = function(code, d){
    if(!/^\d{8}$/.test(d)) return {};
    var st = window.__fmST.find(function(s){return s.c===code;});
    if(!st) return {response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'}}};
    var y=+d.slice(0,4), m=+d.slice(4,6), dd=+d.slice(6,8);
    var a = Date.UTC(y,m-1,dd) - 9*3600e3, b = a + 86400e3;
    var k0 = Math.floor((a-T0)/HALF) - 1, items=[];
    for(var k=k0; k<k0+7; k++){
      var ms = T0 + k*HALF;
      if(ms < a || ms >= b) continue;
      var hi = ((k%2)+2)%2 === 0;
      var amp = 115 + 105*Math.abs(Math.cos(Math.PI*(ms-T0)/(14.765*86400e3)));
      var kst = new Date(ms + 9*3600e3);
      items.push({
        predcDt: kst.getUTCFullYear()+'-'+p2(kst.getUTCMonth()+1)+'-'+p2(kst.getUTCDate())+' '+p2(kst.getUTCHours())+':'+p2(kst.getUTCMinutes()),
        predcTdlvVl: String(Math.round(320 + (hi?amp:-amp))),
        extrSe: hi?'1':'2',
        lat: String(st.la), lot: String(st.lo), obsvtrNm: st.n
      });
    }
    return {response:{header:{resultCode:'00',resultMsg:'NORMAL SERVICE'},body:{items:{item:items}}}};
  };
  window.__fmFake = function(u){
    if(u.includes('/roms/')){
      const q = new URL(u).searchParams, items = [];
      const start = new Date();
      start.setUTCHours(0,0,0,0);
      for(const lat of [34.705,34.725,34.745]){
        for(const lot of [127.785,127.805,127.825]){
          if(lat < +q.get('ymin') || lat > +q.get('ymax') || lot < +q.get('xmin') || lot > +q.get('xmax')) continue;
          for(let h=-24;h<=72;h++){
            items.push({lat,lot,predcDt:new Date(+start+h*3600e3).toISOString(),crdir:80,crsp:0.31});
          }
        }
      }
      const rows = +q.get('numOfRows'), offset = (+q.get('pageNo')-1)*rows;
      return JSON.stringify({response:{header:{resultCode:'00'},body:{
        totalCount:items.length,items:{item:items.slice(offset,offset+rows)}
      }}});
    }
    if(u.indexOf('tideFcstHghLw') >= 0){
      var c = /obsCode=([^&]+)/.exec(u), r = /reqDate=(\d{8})/.exec(u);
      var tide = window.__fmTide(c?decodeURIComponent(c[1]):'', r?r[1]:'');
      var rows = tide.response?.body?.items?.item;
      var stats = window.__fmTideStats;
      stats.requests++;
      if(rows?.length) stats.nonempty++;
      return JSON.stringify(tide);
    }
    return '{}';
  };
  window.__fmTideStats = {requests:0, nonempty:0};
  window.AndroidBridge = {
    _p: __PREFS__,
    getPref: function(k){ return this._p[k] || ''; },
    setPref: function(k,v){ this._p[k] = v; },
    dropCache: function(){}, clearCache: function(){}, shareText: function(){},
    httpGet: function(u,id){ var b = window.__fmFake(u); setTimeout(function(){ window.__nativeCb(id,200,b); },4); }
  };
  if(__FAVS_ON__){ try{ localStorage.setItem('fishmap.favs.v1', __FAVS__); }catch(e){} }
})();
"""


def bridge(prefs, favs_on):
    return (BRIDGE_TMPL
            .replace('__STATIONS__', STATIONS)
            .replace('__PREFS__', json.dumps(prefs))
            .replace('__FAVS_ON__', 'true' if favs_on else 'false')
            .replace('__FAVS__', FAVS))


# 1차: 키 없음(샘플 모드) · 2차: 키 있음 + 예전 관측소 방식 + 관측소 목록 미리 넣기
PREFS_SAMPLE = {}
# 실제 AndroidBridge.getPref와 같이 JSON으로 저장된 설정도 문자열로 돌려준다.
PREFS_REAL = {'dataKey': 'nametag-sample', 'tideMode': 'hl', 'tideSt2': STATIONS}

TILE = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')


def route(r):
    u = r.request.url
    if u.startswith(f'http://127.0.0.1:{PORT}'):
        return r.continue_()
    if any(u.endswith(e) for e in ('.png', '.jpg', '.jpeg')) or any(s in u for s in ('tile', 'vworld', 'arcgis')):
        return r.fulfill(body=TILE, content_type='image/png', headers={'Access-Control-Allow-Origin': '*'})
    return r.abort()


def chrome_path():
    """Chromium 실행 파일 찾기 — 리눅스/윈도우/맥 공통. 없으면 playwright 기본 브라우저."""
    cands = ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
             r'C:\Program Files\Google\Chrome\Application\chrome.exe',
             r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    for c in cands:
        if os.path.exists(c):
            return c
    return None


# 기능 아이콘 한 판: 화면에 있는 SVG 아이콘을 그대로 모아 이름을 붙인다 (손으로 그린 그림이 아니라 실제 아이콘).
# C-05-2 (build-118): 유속 색 띠를 세 모드 나란히 한 판에.
#   화면 모드 단추를 실제로 눌러 모드를 바꾸고, 그때마다 진짜 범례(#legendBar)에서 색을 읽는다 —
#   값을 여기에 베껴 두면 앱이 바뀌어도 그림은 안 바뀌어 이름표가 거짓말을 하게 된다.
#   마지막에 원래 모드로 돌려놓는다(뒤에 오는 캡처에 영향이 없게).
SPEED_RAMP = r"""
() => {
  const old = document.getElementById('rampSheet'); if(old) old.remove();
  const was = document.documentElement.dataset.theme || 'dark';
  const modes = [['dark','어둡게'],['light','밝게'],['night','밤낚시']];
  const rows = modes.map(([t,ko]) => {
    const b = document.querySelector('#themeSeg button[data-t="'+t+'"]'); if(b) b.click();
    const cols = [...document.querySelectorAll('#legendBar span')].map(s => getComputedStyle(s).backgroundColor);
    const title = (document.querySelector('#legendTitle')||{}).textContent || '';
    return {ko, cols, tail: title.split('·').pop().trim()};
  });
  const b0 = document.querySelector('#themeSeg button[data-t="'+was+'"]'); if(b0) b0.click();
  const names = ['거의 정조','약함','적당','조금 셈','셈','매우 셈','낚시 어려움'];
  const d = document.createElement('div'); d.id = 'rampSheet';
  d.style.cssText = 'position:fixed;left:8px;top:8px;z-index:99999;background:#fff;color:#111;'
    + 'padding:14px 16px;border-radius:10px;border:1px solid #c7ced6;'
    + 'font:13px/1.5 system-ui,-apple-system,sans-serif;width:380px';
  d.innerHTML = '<div style="font-weight:700;margin-bottom:2px">유속 색 띠 (M5 범례)</div>'
    + '<div style="color:#555;margin-bottom:10px">왼쪽이 느림, 오른쪽이 셈 · 모드마다 다르다</div>'
    + '<div style="display:flex;font-size:10px;color:#555;margin-bottom:3px">'
    +   '<span style="width:54px"></span>'
    +   names.map(n => '<span style="flex:1;text-align:center;line-height:1.15">'+n.replace(' ','<br>')+'</span>').join('')
    + '</div>'
    + rows.map(r =>
        '<div style="display:flex;align-items:center;margin-bottom:6px">'
        + '<span style="width:54px;color:#333">'+r.ko+'</span>'
        + r.cols.map(c => '<span style="flex:1;height:18px;background:'+c+'"></span>').join('')
        + '</div>'
        + '<div style="margin:0 0 10px 54px;font-size:11px;color:#555">'+r.tail+'</div>').join('');
  document.body.appendChild(d);
  const q = d.getBoundingClientRect();
  return {x: Math.ceil(q.x), y: Math.ceil(q.y), w: Math.floor(q.width), h: Math.floor(q.height)};
}
"""

ICON_SHEET = r"""
() => {
  const old = document.getElementById('iconSheet'); if(old) old.remove();
  const seen = new Set(), rows = [];
  document.querySelectorAll('svg.navIcon, svg.fishmapIcon').forEach(sv => {
    const b = sv.closest('button'); if(!b || b.matches('.pc, #risePill')) return;
    const lab = (b.title || b.dataset.name || b.getAttribute('aria-label') || '').split(' (')[0].trim();
    if(!lab || seen.has(lab)) return; seen.add(lab);
    rows.push([sv.cloneNode(true), lab]);
  });
  document.querySelectorAll('#banLeg svg.banico').forEach(sv => {
    // build-117: 범례 아이콘이 <span data-banico>에 담겨 들어간다 → 이름표는 그 span 다음 글자
    const own = sv.closest('[data-banico]') || sv;
    const nb = own.nextElementSibling;
    rows.push([sv.cloneNode(true), (nb ? nb.textContent : '').trim() + ' 구역']);
  });
  const extra = [['#riseBand svg','물 차오름 경고'],['.tidest svg','조위 관측소'],
                 ['#setPanel [data-symbol="clock"]','안전 알림 시각'],
                 ['.ptabs [data-symbol="date"]','날짜별'],['#planSunLegend svg','해뜰·해질녘 겹침']];
  for(const [selector, label] of extra){
    const icon=document.querySelector(selector);
    if(icon) rows.push([icon.cloneNode(true),label]);
  }
  const host = document.createElement('div');
  host.id = 'iconSheet';
  host.setAttribute('style','position:fixed;left:0;top:0;z-index:99999;width:411px;box-sizing:border-box;'
    + 'background:#fff;color:#14181d;padding:14px 14px 18px;font:13px/1.35 system-ui,-apple-system,sans-serif;'
    + 'display:grid;grid-template-columns:1fr 1fr;gap:9px 10px;align-content:start');
  const head = document.createElement('div');
  head.setAttribute('style','grid-column:1/-1;font-weight:700;font-size:15px;border-bottom:1px solid #d8dde3;padding-bottom:6px');
  head.textContent = '기능 아이콘';
  host.appendChild(head);
  const cell = (node, label) => {
    const d = document.createElement('div');
    d.setAttribute('style','display:flex;align-items:center;gap:8px;min-height:28px');
    const ic = document.createElement('span');
    ic.setAttribute('style','flex:none;width:26px;height:26px;display:grid;place-items:center;font-size:17px');
    ic.appendChild(node);
    const t = document.createElement('span'); t.textContent = label;
    d.append(ic, t); host.appendChild(d);
  };
  for(const [sv, lab] of rows){ sv.style.width='24px'; sv.style.height='24px'; cell(sv, lab); }
  document.body.appendChild(host);
  const r = host.getBoundingClientRect();
  return {n: rows.length, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.floor(r.height)};
}
"""

HIDE_ONB = "{const o=document.getElementById('onb'); if(o&&!o.hidden){o.hidden=true;}}"
EXPECTED_SHOTS = {
    '1_메인화면.png', '2_지도보기시트.png', '3_설정.png', '4_오늘조석.png',
    '5_출조도우미.png', '6_즐겨찾기.png', '7_자리카드.png', '8_기능아이콘.png',
    '9_유속색띠.png', '12_기록탭.png',
}
shots = []


def new_page(br, prefs, favs_on, center=None):
    ctx = br.new_context(viewport={'width': 411, 'height': 760}, device_scale_factor=2,
                         timezone_id='Asia/Seoul')
    pg = ctx.new_page()
    # 두 화면과 표본 조석·유속이 같은 날짜를 보도록 브라우저 시각만 고정한다.
    pg.clock.set_fixed_time('2026-12-08T10:00:00+09:00')
    pg.add_init_script(GRAB_MAP)
    pg.add_init_script(bridge(prefs, favs_on))
    pg.route('**/*', route)
    pg.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='domcontentloaded')
    pg.wait_for_function("!!window.__fmMap", timeout=8000)
    if center:
        # 조석을 받기 '전에' 옮겨야 한다. 받은 뒤에 옮기면 관측소까지 거리가 처음 자리 기준으로 남는다.
        pg.evaluate("c => window.__fmMap.setView([c[0],c[1]],c[2])", center)
    pg.wait_for_timeout(1800)
    pg.evaluate(HIDE_ONB)
    pg.wait_for_timeout(300)
    return ctx, pg


def wait_for_sample_tide(pg):
    try:
        pg.wait_for_function("""() => document.querySelector('#tideChip .ncstn')?.textContent.trim()
            && document.querySelector('#dataModeBadge').textContent === '실제'""", timeout=25000)
    except PlaywrightTimeoutError as exc:
        state = pg.evaluate("""() => ({
            chip: document.querySelector('#tideChip')?.textContent.trim(),
            nextTide: document.querySelector('#tideChip .ncstn')?.textContent.trim(),
            badge: document.querySelector('#dataModeBadge')?.textContent.trim(),
            tide: window.__fmTideStats
        })""")
        raise SystemExit(f'표본 조석·유속 화면 준비 실패: {state}') from exc


with sync_playwright() as p:
    br = p.chromium.launch(executable_path=chrome_path(), args=['--no-sandbox'])

    # ───────── 1차: 샘플 모드 ─────────
    ctx, pg = new_page(br, PREFS_SAMPLE, False)
    # 2) 지도 보기 시트 (P1): 지도 종류·레이어 토글
    pg.set_viewport_size({'width': 411, 'height': 1000})
    pg.evaluate("document.getElementById('layersBtn').click()")
    pg.wait_for_timeout(500)
    # 시트 요소 전체를 찍어 제목·지도 종류 줄까지 들어가게 한다 (build-112: 토글이 3묶음으로 늘어 고정 clip으론 잘림)
    # build-120: C-06-9(build-119)로 .lsheet가 .pbox에 합쳐졌다. 바꾸지 않아 그림 생성이 조용히 깨져 있었다.
    pg.locator('#layerPanel .pbox').screenshot(path=os.path.join(OUT, '2_지도보기시트.png'))
    shots.append('2_지도보기시트.png')
    pg.evaluate("window.__onBack&&window.__onBack()")
    pg.set_viewport_size({'width': 411, 'height': 760})
    pg.wait_for_timeout(300)
    # 3) 설정 (P2): 글자 크기·화면 모드·물때 등
    pg.evaluate("document.getElementById('layersBtn').click()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('setBtn').click()")
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT, '3_설정.png'), full_page=False)
    shots.append('3_설정.png')
    ctx.close()

    # ───────── 2차: 표본 조석 모드 ─────────
    # 바다 쪽(여수 돌산 앞)에서 띄운다 → 앱이 스스로 가까운 조위 관측소를 찾아 조석을 받는다
    ctx, pg = new_page(br, PREFS_REAL, True, center=[34.72, 127.805, 11])
    wait_for_sample_tide(pg)
    pg.evaluate("document.getElementById('nowBtn').click()")
    pg.wait_for_function("""() => document.querySelector('#mnSpd').textContent.trim() === '0.31 m/s'
        && document.querySelector('#mnState').textContent.trim()
        && document.querySelector('#mnWhere').textContent === '화면 가운데'""", timeout=5000)
    # 1) 메인 화면 전체: 위쪽 지금 카드와 아래쪽 유속 줄·시간 막대를 함께 담는다.
    pg.locator('#slider').wait_for(state='visible')
    pg.screenshot(path=os.path.join(OUT, '1_메인화면.png'))
    shots.insert(0, '1_메인화면.png')
    # 4) 오늘 조석 (P3) — 지금 카드의 조석 칩을 눌러서 연다
    pg.evaluate("document.getElementById('tideChip').click()")
    pg.wait_for_timeout(700)
    pg.locator('#tidePanel .pbox').screenshot(path=os.path.join(OUT, '4_오늘조석.png'))
    shots.append('4_오늘조석.png')
    pg.evaluate("document.getElementById('tideClose').click()")
    pg.wait_for_timeout(300)
    # 5) 출조 도우미 (P4) — 📅 날짜별(3주 달력). 탭 세 개가 머리에 보인다
    # 창이 화면보다 길어 그대로 찍으면 아래가 잘린다 → 이 한 장만 창을 길게 잡고 찍는다
    pg.set_viewport_size({'width': 411, 'height': 1500})
    pg.evaluate("document.getElementById('planBtn').click()")
    pg.wait_for_function("document.querySelectorAll('#planCal .pc').length>0", timeout=40000)
    pg.wait_for_timeout(1200)
    pg.locator('#planPanel .pbox').screenshot(path=os.path.join(OUT, '5_출조도우미.png'))
    shots.append('5_출조도우미.png')
    # 5-2) 출조 도우미 — 📓 기록 탭 (build-137 개편: 이름/값 격자 · 기압을 말로 · 기록 관리)
    #   기록이 없으면 빈 화면이라 화면 구성이 안 보인다 → 표본 두 건을 심고 탭을 눌러 다시 그린다.
    pg.evaluate("v => localStorage.setItem('fishmap.log.v1', v)", LOGS)
    pg.evaluate("document.querySelector('.ptabs [data-tab=\"log\"]').click()")
    pg.wait_for_timeout(900)
    pg.locator('#planPanel .pbox').screenshot(path=os.path.join(OUT, '12_기록탭.png'))
    shots.append('12_기록탭.png')
    pg.evaluate("document.querySelector('.ptabs [data-tab=\"plan\"]').click()")
    pg.wait_for_timeout(400)
    pg.set_viewport_size({'width': 411, 'height': 760})
    pg.wait_for_timeout(500)
    # 6) 즐겨찾기 (P5) — 출조 도우미 안에서 연다 (목록은 열 때마다 저장소에서 다시 읽는다)
    pg.evaluate("f => localStorage.setItem('fishmap.favs.v1', f)", FAVS)
    pg.locator('#planPanel #favBtn').click()
    pg.wait_for_timeout(600)
    pg.locator('#favPanel .pbox').screenshot(path=os.path.join(OUT, '6_즐겨찾기.png'))
    shots.append('6_즐겨찾기.png')
    pg.evaluate("document.getElementById('favClose').click()")
    pg.wait_for_timeout(300)
    # 7) 자리 카드 (F28) — 지도를 실제로 눌러 자리를 고른다
    pg.mouse.click(205, 470)
    pg.wait_for_timeout(1800)
    if pg.locator('#fCard').count() and pg.locator('#fCard').is_visible():
        pg.locator('#fCard').screenshot(path=os.path.join(OUT, '7_자리카드.png'))
        shots.append('7_자리카드.png')
    else:
        print('※ 자리 카드가 안 떠서 7번은 건너뜀')
    # 8) 기능 아이콘 한 판
    r = pg.evaluate(ICON_SHEET)
    pg.wait_for_timeout(300)
    # 요소 캡처는 테두리가 소수점이라 아래에 한 줄이 비어 나온다 → 좌표를 내림해서 직접 자른다
    pg.screenshot(path=os.path.join(OUT, '8_기능아이콘.png'),
                  clip={'x': r['x'], 'y': r['y'], 'width': r['w'], 'height': r['h']})
    shots.append('8_기능아이콘.png')
    print('아이콘 모은 개수:', r['n'])
    # 9) 유속 색 띠 한 판 (C-05-2, build-118) — 띠는 모드마다 다르다. 글로는 전해지지 않는 것이라 그림으로 모은다.
    #    메인 화면(그림 1)과 별도로 세 화면 모드의 범례를 비교한다.
    #    8번 아이콘판과 같은 방식: 화면의 진짜 범례에서 색을 읽어 와 판을 짜고 그 판을 찍는다.
    r2 = pg.evaluate(SPEED_RAMP)
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, '9_유속색띠.png'),
                  clip={'x': r2['x'], 'y': r2['y'], 'width': r2['w'], 'height': r2['h']})
    shots.append('9_유속색띠.png')
    ctx.close()
    br.close()
httpd.shutdown()
missing = EXPECTED_SHOTS - set(shots)
unexpected = set(shots) - EXPECTED_SHOTS
if missing or unexpected or len(shots) != len(EXPECTED_SHOTS):
    raise SystemExit(f'이름표 이미지 목록 불일치: 누락 {sorted(missing)}, 예상 밖 {sorted(unexpected)}, '
                     f'캡처 {len(shots)}/{len(EXPECTED_SHOTS)}장')
print('이름표 이미지 생성:', OUT)
for s in shots:
    print(' -', s)
