#!/usr/bin/env python3
# 화면·기능 이름표 이미지 생성 (검토 5, build-77~): 앱 HTML을 Chromium으로 띄워 주요 화면을 캡처해
# docs/이름표/*.png 로 저장한다. docs/이름표.md 가 이 이미지를 표와 함께 보여준다(깃허브 인라인 렌더).
# 사용: python3 tools/make_nametags.py (Chromium, Playwright, 로컬 Leaflet 필요)
# NAMETAG_LEAFLET_DIR: 로컬 Leaflet 파일 폴더 (기본 assets/lib), NAMETAG_OUT: 검증용 출력 폴더.
#
# 앱의 렌더러와 단추를 사용한다. 드문 상태는 브라우저에 보내는 사본에만 표본 상태를 넣는다.
import base64
import html
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError, sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'app/src/main/assets')
OUT = os.environ.get('NAMETAG_OUT') or os.path.join(ROOT, 'docs/이름표')
LEAFLET = os.environ.get('NAMETAG_LEAFLET_DIR') or os.path.join(A, 'lib')
if not all(os.path.isfile(os.path.join(LEAFLET, f'leaflet.min.{ext}')) for ext in ('js', 'css')):
    raise SystemExit(f'Leaflet JS/CSS 없음: {LEAFLET} — NAMETAG_LEAFLET_DIR에 설치 폴더를 지정하세요.')
os.makedirs(OUT, exist_ok=True)
SITE = 'https://nametag.test'

# 조석 관측소 몇 곳만 미리 넣어 둔다(앱이 166곳을 하나씩 물어보는 과정을 건너뜀). 좌표는 대략값.
STATIONS = ('[{"c":"DT_0016","la":34.7472,"lo":127.7653,"n":"여수"},'
            '{"c":"DT_0014","la":34.8275,"lo":128.4344,"n":"통영"},'
            '{"c":"DT_0027","la":34.3153,"lo":126.7594,"n":"완도"},'
            '{"c":"DT_0007","la":34.7800,"lo":126.3753,"n":"목포"},'
            '{"c":"DT_0018","la":35.9756,"lo":126.5631,"n":"군산"},'
            '{"c":"DT_0001","la":37.4514,"lo":126.5922,"n":"인천"},'
            '{"c":"DT_0005","la":35.0964,"lo":129.0353,"n":"부산"}]')

# 즐겨찾기 표본 (P5용). 앱은 즐겨찾기를 localStorage에 둔다.
FAVS = ('[{"name":"돌산 신기항 방파제","lat":34.72,"lng":127.78,"at":1764800000000,"memo":"썰물 때 돌 사이 문어"},'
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
    const response = items => JSON.stringify({response:{header:{resultCode:'00'},body:{
      totalCount:items.length,items:{item:items}
    }}});
    if(u.includes('getVilageFcst')){
      const items=[];
      const values={UUU:3.2,VVV:-1.1,WAV:1.7,PCP:'강수없음',SKY:3,PTY:0};
      for(let h=-12;h<65;h++){
        const d=new Date(Date.now()+(h+9)*3600e3).toISOString();
        for(const [category,fcstValue] of Object.entries(values))
          items.push({category,fcstValue,fcstDate:d.slice(0,10).replace(/-/g,''),fcstTime:d.slice(11,13)+'00'});
      }
      return response(items);
    }
    if(u.includes('getWthrDataList'))return response([{rn:12}]);
    if(u.includes('/req/search') && decodeURIComponent(u).includes('돌산 표본'))
      return JSON.stringify({response:{status:'OK',result:{items:[{point:{y:34.72,x:127.805}}]}}});
    if(u.includes('/req/address') && u.includes('request=getAddress'))return JSON.stringify({response:{status:'OK',result:[
      {type:'road',text:'전남 여수시 돌산읍 (표본 주소)'},{type:'parcel',text:'돌산읍 (표본 지번)'}]}});
    if(u.includes('jplMURSST41.json') && !window.__fmSstError){
      const bounds=[...decodeURIComponent(u).matchAll(/\((-?\d+\.\d+)\)/g)].map(m=>+m[1]);
      const [s,n,w,e]=bounds, rows=[];
      for(let y=0;y<15;y++)for(let x=0;x<15;x++)rows.push(['2026-12-06T00:00:00Z',s+(n-s)*y/14,w+(e-w)*x/14,13+y/7+x/12]);
      return JSON.stringify({table:{columnNames:['time','latitude','longitude','analysed_sst'],rows}});
    }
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
    notifyPrep: function(){return window.__fmPermission || 'ok';},
    exactAlarmOk: function(){return window.__fmExact || 'yes';},
    openExactAlarmSettings: function(){}, scheduleAlarm: function(){return 'exact';}, cancelAlarm: function(){},
    torch: function(){return 'ok';}, torchOk: function(){return true;},
    httpGet: function(u,id){
      const send=()=>{
        if(window.__fmRomsError && u.includes('/roms/'))window.__nativeCb(id,-1,'표본 연결 오류');
        else window.__nativeCb(id,200,window.__fmFake(u));
      };
      if(window.__fmHoldRoms && u.includes('/roms/')) window.__fmHoldRoms.push(send);
      else setTimeout(send, 4);
    }
  };
  if(__FAVS_ON__){ try{ localStorage.setItem('fishmap.favs.v1', __FAVS__); }catch(e){} }
})();
"""


def bridge(prefs, favs_on):
    return (BRIDGE_TMPL
            .replace('__STATIONS__', STATIONS)
            .replace('__PREFS__', json.dumps(prefs))
            .replace('__FAVS_ON__', 'true' if favs_on else 'false')
            .replace('__FAVS__', json.dumps(FAVS)))


# 1차: 키 없음(샘플 모드) · 2차: 키 있음 + 예전 관측소 방식 + 관측소 목록 미리 넣기
PREFS_SAMPLE = {}
# 실제 AndroidBridge.getPref와 같이 JSON으로 저장된 설정도 문자열로 돌려준다.
PREFS_REAL = {'dataKey': 'nametag-sample', 'vworldKey': 'nametag-map', 'tideMode': 'hl', 'tideSt2': STATIONS}

TILE = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')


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

CAPTURE_HOOKS = r"""
window.__nt = {
  select, toast, shareIn, openComparison, loadOv, recRender, recSubText, nowRecRender,
  setT, updateBadge, updateUI, riseShow, riseHide, fishingData, fishingChoose, fishingOpen,
  currentStations: () => {
    const st={c:'sample',n:'표본 지점',la:34.73,lo:127.791}; CF.st=[st];
    CF.ser.set(st.c,{t:[Date.now()-3600e3,Date.now()+3600e3],vE:[.6,.6],vN:[.3,.3],at:Date.now()});
    cfDraw();
  },
  withoutTide: (fn) => {const old=TIDE.cur; TIDE.cur=null; try{fn();}finally{TIDE.cur=old;} },
  recommendationState: (result) => {
    const compute=recArea; recArea=async (...args)=>{
      recArea=compute;
      return {...result, Q:args[0], kinds:new Set('l')};
    };
  },
  setLocation: (busy) => { LOCQ.busy=busy; $('#locBtn').classList.toggle('locating',busy); },
  planState: (on) => {
    const load=tideExAt;
    if(on)tideExAt=()=>new Promise(resolve=>window.__ntFinishPlan=()=>{
      tideExAt=load; resolve({st:{n:'표본'},ex:[]});
    });
  },
  compareHold: () => {
    const load=pointSnapshot;
    pointSnapshot=(...args)=>new Promise(resolve=>{
      (window.__ntCompareQueue ||= []).push(()=>resolve(load(...args)));
      window.__ntFinishCompare=()=>{pointSnapshot=load;window.__ntCompareQueue.splice(0).forEach(done=>done());};
    });
  },
  layers: {rocks: () => drawRocks(), ban: () => drawBan(), tidal: () => drawTidal()},
  mapAnchor: (id, lat, lon) => {
    document.getElementById(id)?.remove();
    const p=map.latLngToContainerPoint([lat,lon]), root=$('#map'), dot=document.createElement('i');
    dot.id=id;
    dot.style.cssText='position:absolute;pointer-events:none;width:16px;height:16px;left:'+p.x+'px;top:'+p.y+'px';
    root.append(dot);
  },
  point: () => sel, rec: REC, forecast: RD, sim: SIM, rise: RISE,
  tide: TIDE, today: nowRecQ, todayKey: nowRecKey,
  backup: bakMake, transfer: xferMake,
  compareFailure: () => { comparePoints.splice(0, comparePoints.length,
    {get lat(){throw new Error('표본 읽기 실패');}, lng:127.8, name:'표본 A'},
    {lat:34.7, lng:127.8, name:'표본 B'}); },
  compareClear: () => { comparePoints.length=0; },
  provisional: (mins) => {
    SIM.view.push('nametag');
    SIM.tiles.set('nametag',{cur:{done:true,prov:mins}});
    updateBadge();
    SIM.tiles.delete('nametag'); SIM.view.pop();
  },
  offlineCoast: async () => {
    const rows = await loadAsset('sgg.json');
    const pane=map.createPane('nametagCoast'); pane.style.zIndex='225'; pane.style.pointerEvents='none';
    const coast=L.layerGroup().addTo(map);
    const renderer=L.canvas({pane:'nametagCoast'});
    function draw(){
      const b=map.getBounds().pad(.1);
      coast.clearLayers();
      for(const row of rows){
        if(row.b[2]<b.getSouth() || row.b[0]>b.getNorth() || row.b[3]<b.getWest() || row.b[1]>b.getEast())continue;
        for(let i=0;i<row.p.length;i+=2){
          const p=[row.p[i],row.p[i+1]];
          if(b.contains(p))L.circleMarker(p,{renderer,radius:map.getZoom()<10?2:3.5,weight:0,fillColor:'#83948a',fillOpacity:.65,interactive:false}).addTo(coast);
        }
      }
    }
    draw(); map.on('moveend',draw);
  }
};
"""

ASSETS = Path(A)
HTML = (ASSETS / 'index.html').read_text(encoding='utf-8')
END = '})();\n</script>\n</body>'
if HTML.count(END) != 1:
    raise SystemExit('앱 스크립트 끝을 찾지 못했습니다.')
APP = HTML.replace(END, CAPTURE_HOOKS + END)
TILE_BASE = '''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256">
<path fill="{color}" d="M0 0h256v256H0z"/>
<path fill="none" stroke="{line}" opacity=".55" d="M.5 256V.5H256M128 122v12m-6-6h12"/>
</svg>'''


def route_request(r):
    url = urlsplit(r.request.url)
    cors = {'Access-Control-Allow-Origin': '*'}
    if url.hostname == 'nametag.test':
        if url.path == '/index.html':
            return r.fulfill(body=APP, content_type='text/html; charset=utf-8')
        if url.path in ('/lib/leaflet.min.js', '/lib/leaflet.min.css'):
            mime = 'text/javascript' if url.path.endswith('.js') else 'text/css'
            return r.fulfill(path=Path(LEAFLET) / Path(url.path).name, content_type=mime)
        if re.fullmatch(r'/[\w-]+\.json', url.path) and (ASSETS / url.path[1:]).is_file():
            return r.fulfill(path=ASSETS / url.path[1:], content_type='application/json')
        if re.fullmatch(r'/species/[\w-]+\.jpg', url.path) and (ASSETS / url.path[1:]).is_file():
            return r.fulfill(path=ASSETS / url.path[1:], content_type='image/jpeg')
        return r.fulfill(status=404)
    if url.hostname == 'nominatim.openstreetmap.org':
        if 'nt-search-error' in url.query:
            return r.abort()
        return r.fulfill(json=[], headers=cors)
    if re.search(r'/tile/|/wmts/|tile\.openstreetmap', r.request.url):
        if '/Hybrid/' in url.path or '/World_Boundaries_and_Places/' in url.path:
            return r.fulfill(body=TILE, content_type='image/png', headers=cors)
        street = '/Base/' in url.path or 'openstreetmap' in url.hostname
        tile = TILE_BASE.format(color='#446472' if street else '#284b5c', line='#67868e')
        return r.fulfill(body=tile, content_type='image/svg+xml', headers=cors)
    return r.abort()


MARKS = r"""
(groups) => {
  document.querySelector('#ntLabels')?.remove();
  const host=document.createElement('div'); host.id='ntLabels';
  host.style.cssText='position:fixed;inset:0;z-index:2147483647;pointer-events:none';
  document.body.append(host);
  const placed=[];
  for(const [number,query] of groups){
    const el=[...document.querySelectorAll(query)].find(e=>{
      const r=e.getBoundingClientRect();
      return r.width>0 && r.height>0 && r.x<innerWidth && r.right>0 &&
        r.y<innerHeight && r.bottom>0 && !e.closest('[hidden]') &&
        getComputedStyle(e).visibility==='visible';
    });
    if(!el)continue;
    const r=el.getBoundingClientRect(), d=18;
    const x=Math.min(innerWidth-d-3,Math.max(3,r.right-d-2));
    let y=Math.min(innerHeight-d-3,Math.max(3,r.top+2));
    for(const [px,py] of placed)if(Math.abs(px-x)<d&&Math.abs(py-y)<d)y=Math.min(innerHeight-d-3,py+d+1);
    placed.push([x,y]);
    const badge=document.createElement('span');
    badge.style.cssText='position:absolute;display:grid;place-items:center;width:16px;height:16px;'
      +'background:#ffcd42;color:#10202b;border:1px solid #10202b;border-radius:50%;'
      +'font:bold 10px system-ui;box-shadow:0 0 0 1px white;left:'+x+'px;top:'+y+'px';
    badge.textContent=number; host.append(badge);
  }
}
"""

MAIN = {
    1:'#sform', 2:'#locBtn', 3:'#planBtn', 4:'#layersBtn', 5:'#nowCard', 6:'#dataModeBadge',
    7:'#ncNext', 8:'.crosshair', 9:'.legend', 10:'#biteFab', 11:'.zoomb', 12:'#mapNow',
    13:'#timeControls', 14:'.leaflet-control-attribution', 15:'#torchBtn', 16:'#warnChip',
}
LAYER = {1:'#layerBtn',2:'#nightBtn',3:'#flowBtn',4:'#windBtn',5:'#simBtn',6:'#sstBtn',
         7:'#fishingLayerBtn',8:'#rockBtn',9:'#banBtn',10:'#banRiskBtn',11:'#cfChk',
         12:'#tidalChk',13:'#banLeg',14:'#setBtn',15:'#layerClose'}
SET = {1:'#currentDisplayUnit',2:'#redKn',3:'#alertLead',4:'#hapChk',5:'#themeSeg',6:'#fontSeg',
       7:'#mulSeg',8:'#grpKey summary',9:'#grpBak summary',10:'#grpMap summary',
       11:'#grpTest summary',12:'#setClose',13:'#keyIn',14:'#vwIn',15:'#nifsIn',
       16:'#keySave',17:'#keyTest',18:'#bakOut',19:'#bakIn',20:'#bakPreview, #bakText',
       21:'#xferOut',22:'#xferMake',23:'#tbChk',24:'#depthChk',25:'#preChk',26:'#divfChk',
       27:'#diagBtn',28:'#tbTest',29:'#sstTest',30:'#shTest',31:'#scBtn',
       32:'#grpTest details summary',33:'#tbOut, #testOut',34:'#scOut',35:'#bakChoices'}
REC_MARK = {1:'.ptabs',2:'#favBtn',3:'#recBasis',4:'#recKm, #recSido',5:'.kindbox',
            6:'#recDay',7:'#recSort',8:'#recGo',9:'#recClear',10:'#recSub',
            11:'#recList li',12:'#recShow',13:'#planClose'}
PLAN_MARK = {1:'.ptabs',2:'#favBtn',3:'#planBase',4:'#planSub',5:'.plg',6:'#planCal',
             7:'.pday h4',8:'.pday .win, .pday .sub',9:'.pday .chips',10:'#pdMap',
             11:'#pdRec',12:'#tabPlan details summary',13:'#planClose'}
LOG_MARK = {1:'.ptabs',2:'#favBtn',3:'#logPinRow',4:'#logPat',5:'#tabLog details summary',
            6:'#logSum',7:'#logList .l2',8:'#logList [data-f="fish"]',9:'#logList [data-f="memo"]',
            10:'#logList [data-go]',11:'#logList [data-del]',12:'#logCsv',13:'#logImp',
            14:'#logPasteWrap summary',15:'#logUndoImp',16:'#planClose'}
FAV_MARK = {1:'#favList .fav, #favList .empty',2:'.favMore',3:'#favList [data-del]',4:'#favExport',
            5:'#favImportOpen',6:'#favImportText',7:'#favImport',8:'#favClose',9:'#toast .undo'}
CARD = {1:'#fcName',2:'#fcStar',3:'#fcClose',4:'#iBan',5:'#iSlack',6:'#iSpeed',
        7:'#iNear',8:'#fcTide',9:'#fcGraph',10:'#fcNav',11:'#fcNearRec',12:'#fcNavs',
        13:'#fcGrip span',14:'#fcSetToday'}
PIN = {1:'.pp-h .nm',2:'#pinPop [data-a=fav]',3:'#pinPop [data-a=x]',4:'.pp-ban',
       5:'#pinPop .pointMetrics',6:'.pp-meta',7:'.pp-addr',8:'#pinPop [data-a=copy]',
       9:'#pinPop [data-a=sel]',10:'#pinPop [data-a=navs]',11:'#pinPop [data-a=near]',
       12:'#pinPop .navs'}
DETAIL = {1:'.ihead .nm',2:'#starBtn',3:'#closeInfo',4:'#iSum',5:'#detailBan',
          6:'#pointDataStatus',7:'#pointTime',8:'#iWind',9:'#iMore',10:'#biteBtn',
          11:'#alertBtn',12:'#compareAdd',13:'#infoDown',16:'#infoGrip'}
FISH = {1:'#fishingKind',2:'#fishingGuide',3:'#fishingPrev',4:'#fishingNext',5:'#fishingSpecies, #fishingEmpty',
        6:'#fishingYears',7:'#fishingChoices',8:'#fishingClose'}

SHOTS = set()


def coverage(name, page, selector='body'):
    path = Path(OUT) / f'{name}.png'
    if name in SHOTS:
        raise ValueError(f'중복 그림: {name}')
    page.locator(selector).first.screenshot(path=path, animations='disabled', timeout=5000)
    SHOTS.add(name)
    print(' -', path.name, flush=True)


def capture(page, name, target='body', marks=None):
    element = page.locator(target).first
    element.wait_for(state='visible', timeout=5000)
    expanded = target.endswith('.pbox') or target in ('#info', '#fCard', '#pinPop')
    floating = target in ('#toast', '#xferAsk > div')
    expansion = None
    if floating:
        # 원래 자리 그대로 따로 보여 준다. WebView의 지도 레이어가 시트 뒤에 놓이는 경우를 포함한다.
        element.evaluate("""el => {
          const node=el.closest('#xferAsk') || el;
          const box=node.getBoundingClientRect(), previous=node.getAttribute('style');
          const marker=document.createComment('그림용 원래 자리');
          node.before(marker); document.body.append(node); node._ntFloat=[marker,previous];
          node.style.setProperty('position','fixed','important');
          node.style.setProperty('z-index','2147483646','important');
          Object.assign(node.style,{inset:'auto',margin:'0',transform:'none',boxSizing:'border-box',
            left:Math.max(0,box.x)+'px',top:Math.max(0,Math.min(box.y,innerHeight-box.height))+'px',
            width:box.width+'px',height:box.height+'px'});
        }""")
    if expanded:
        # 화면 폭과 버튼 양식은 유지하고 시트의 스크롤 높이만 풀어 끝까지 담는다.
        expansion = page.add_style_tag(content=f"""
          {target}, {target} .infoBody, {target} .cardBody {{max-height:none !important}}
          {target} .infoBody, {target} .cardBody {{overflow:visible !important}}
        """)
        element.evaluate("""el => {
          el.scrollTop=0;
          const body=el.querySelector('.infoBody,.cardBody'); if(body)body.scrollTop=0;
        }""")
        height = element.evaluate('el => Math.ceil(el.getBoundingClientRect().height)')
        old_viewport = page.viewport_size
        if height + 12 > old_viewport['height']:
            page.set_viewport_size({'width': old_viewport['width'], 'height': height + 12})
            page.wait_for_timeout(100)
    else:
        old_viewport = page.viewport_size
    try:
        if marks:
            page.evaluate(MARKS, list(marks.items()))
        coverage(name, page, target)
    finally:
        page.evaluate("document.querySelector('#ntLabels')?.remove()")
        if floating:
            element.evaluate("""el => {
              const node=el.closest('#xferAsk') || el;
              if(!node._ntFloat)return;
              const [marker,previous]=node._ntFloat;
              marker.replaceWith(node); delete node._ntFloat;
              if(previous===null)node.removeAttribute('style');else node.setAttribute('style',previous);
            }""")
        if expansion:
            expansion.evaluate('el => el.remove()')
        if page.viewport_size != old_viewport:
            page.set_viewport_size(old_viewport)


def click(page, selector):
    # 화면 밖으로 스크롤되는 시트도 같은 앱의 이벤트를 실행한다.
    page.locator(selector).first.evaluate('el => el.click()')


def close(page):
    page.evaluate('window.__onBack()')
    page.wait_for_timeout(330)


def new_page(browser, prefs, *, favs=False, center=None, first=False):
    ctx = browser.new_context(viewport={'width': 411, 'height': 844}, device_scale_factor=2,
                              color_scheme='dark', timezone_id='Asia/Seoul',
                              geolocation={'latitude':34.735,'longitude':127.793},
                              permissions=['geolocation'], reduced_motion='reduce')
    page = ctx.new_page()
    page.set_default_timeout(6000)
    page.clock.set_fixed_time('2026-12-08T10:00:00+09:00')
    page.add_init_script(GRAB_MAP)
    page.add_init_script(bridge({**prefs, 'onbSeen': '' if first else '1'}, favs))
    page.route('**/*', route_request)
    page.goto(f'{SITE}/index.html', wait_until='domcontentloaded')
    page.wait_for_function('!!window.__nt')
    if center:
        set_view(page, *center)
    page.evaluate('window.__nt.offlineCoast()')
    return ctx, page


def set_view(page, lat, lng, zoom):
    page.evaluate('v => { window.__fmMap.setView([v[0],v[1]],v[2],{animate:false}); }', [lat, lng, zoom])


def wait_real(page):
    try:
        page.wait_for_function("""() => window.__nt.forecast.pts.length>0 && !window.__nt.forecast.loading
             && document.querySelector('#tideChip .ncstn')?.textContent.trim()
             && document.querySelector('#dataModeBadge').textContent === '실제'""", timeout=20000)
    except PlaywrightTimeoutError as exc:
        state = page.evaluate("""() => ({
            chip: document.querySelector('#tideChip')?.textContent.trim(),
            badge: document.querySelector('#dataModeBadge')?.textContent.trim(),
            tide: window.__fmTideStats
        })""")
        raise RuntimeError(f'표본 조석·유속 화면을 준비하지 못했습니다: {state}') from exc


def quiet(page):
    page.evaluate("""() => {const t=document.querySelector('#toast');
      clearTimeout(t._h); t.style.display='none'; t.removeAttribute('data-fav-undo');}""")


def search(page, value, expected):
    page.locator('#q').fill(value)
    click(page, '#sform .go')
    page.locator('#results').get_by_text(expected, exact=False).first.wait_for()


def write_local(page, key, value):
    page.evaluate('v => localStorage.setItem(v[0],v[1])', [key, value])


def open_settings(page):
    click(page, '#layersBtn')
    click(page, '#setBtn')
    quiet(page)


def open_tab(page, tab):
    click(page, '#planBtn')
    click(page, f'.ptabs [data-tab={tab}]')


def sample_screens(browser):
    ctx, page = new_page(browser, PREFS_SAMPLE, first=True, center=(34.8, 127.9, 10))
    capture(page, 'M14_처음안내', marks={1:'#onb .onbB',2:'#onbX'})
    click(page, '#onbX')
    capture(page, 'M3_샘플', marks=MAIN)
    page.locator('#q').focus()
    capture(page, 'M1_검색기본', '#results', {1:'#results .hd',2:'#results [data-lat]'})
    search(page, '감성돔', '감성돔 자리')
    capture(page, 'M1_어종검색', '#results', {1:'#results .hd',2:'#results [data-spot]'})
    search(page, 'nt-no-result', '결과가 없어요')
    capture(page, 'M1_검색결과없음', '#results', {3:'#results .hd'})
    search(page, 'nt-search-error', '지역 검색에 실패했어요')
    capture(page, 'M1_검색실패', '#results', {3:'#results .hd'})
    close(page)
    click(page, '#nowSeg [data-v=rec]')
    capture(page, 'M3_오늘추천키필요', '#nowCard', {5:'#nowSeg',6:'#dataModeBadge',17:'#nowRec'})
    click(page, '#nowSegNow')
    click(page, '#layersBtn')
    capture(page, '2_지도보기시트', '#layerPanel .pbox', LAYER)
    close(page)
    open_settings(page)
    page.locator('#grpKey').evaluate('el => el.open=false')
    capture(page, '3_설정', '#setPanel .pbox', SET)
    click(page, '#grpKey summary')
    capture(page, 'P2_키연결', '#setPanel .pbox', SET)
    click(page, '#keyTest')
    page.wait_for_function("document.querySelector('#testOut').textContent.trim().length>0")
    capture(page, 'P2_연결시험입력없음', '#setPanel .pbox', SET)
    close(page)
    open_tab(page, 'plan')
    capture(page, 'P4-2_키필요', '#planPanel .pbox', PLAN_MARK)
    click(page, '.ptabs [data-tab=log]')
    capture(page, 'P4-3_기록없음', '#planPanel .pbox', LOG_MARK)
    click(page, '#favBtn')
    capture(page, 'P5_즐겨찾기없음', '#favPanel .pbox', FAV_MARK)
    close(page)
    click(page, '#biteFab')
    capture(page, 'M7_기록위치없음', '#toast', {1:'#toast'})
    quiet(page)
    page.locator('#q').fill('')
    page.evaluate("window.dispatchEvent(new Event('offline'))")
    capture(page, 'F30_오프라인', marks={1:'#offBar'})
    page.evaluate("window.dispatchEvent(new Event('online'))")
    capture(page, 'F30_재연결', '#toast', {1:'#toast'})
    ctx.close()


POINT = (34.72, 127.805, 11)
REC_FIXTURE = r"""
() => {
  const nt=window.__nt, q=nt.today(), t=Date.now()+2*3600e3;
  const sg=q?.sg || {n:'여수시',c:'36030'};
  const pick=[
    {la:34.72,lo:127.805,dong:'돌산읍',isl:'b',ring:'표본-돌산',rocks:3,gan:1,ch:.5,T:14.8,score:.696},
    {la:34.735,lo:127.793,dong:'우두리',isl:'l',rocks:2,T:14.6,score:.592},
    {la:34.708,lo:127.823,dong:'평사리',isl:'l',rocks:1,score:.488}
  ];
  for(const c of pick)c.best={w:{s:t-5400000,t:t+5400000,ms:t,hi:true},sp:.60,f:1,st:'여수'};
  return {sg,pick,Q:q||{type:'area',sg,label:'여수'},kinds:new Set('lb'),kindSrc:'pre',
    day0:new Date().setHours(0,0,0,0),cov:8,n:12,str:'mid'};
}
"""


def real_base(page):
    set_view(page, *POINT)
    wait_real(page)
    quiet(page)


def choose_point(page, lat=34.72, lng=127.805, name='돌산 앞바다'):
    page.evaluate('p => window.__nt.select(...p)', [lat, lng, name])
    page.locator('#fCard').wait_for(state='visible')
    page.wait_for_timeout(250)


def wait_text(page, selector, text):
    page.locator(selector).filter(has_text=text).first.wait_for()


def main_screens(page):
    click(page, '#nowBtn')
    page.evaluate('window.__nt.updateUI()')
    page.wait_for_function("document.querySelector('#mnSpd').textContent.includes('0.31')")
    capture(page, '1_메인화면', marks=MAIN)
    page.locator('#ncSlide > #ncPg2').wait_for(state='attached')
    click(page, '#layersBtn')
    click(page, '#windBtn')
    close(page)
    page.locator('#ncSlide > #ncPgW').wait_for(state='attached')
    click(page, '#ncNext')
    page.wait_for_timeout(270)
    capture(page, 'M3_바람밀림', '#nowCard', MAIN)
    click(page, '#ncNext')
    page.wait_for_timeout(270)
    capture(page, 'M3_날씨경고', '#nowCard', MAIN)
    click(page, '#ncNext')
    page.wait_for_timeout(270)
    capture(page, 'M3_하늘', '#nowCard', MAIN)
    page.evaluate('window.__nt.setT(950)')
    capture(page, 'M9_예보시간', '#mapTime', MAIN)
    click(page, '#play')
    capture(page, 'M9_재생', '#mapTime', MAIN)
    click(page, '#play')
    click(page, '#nowBtn')
    click(page, '.leaflet-control-attribution')
    capture(page, 'M13_지도출처', '#toast', {1:'#toast'})
    quiet(page)

    click(page, '#layersBtn')
    click(page, '#layerBtn')
    capture(page, 'P1_Esri', '#layerPanel .pbox', LAYER)
    click(page, '#layerBtn')
    capture(page, 'P1_일반지도', '#layerPanel .pbox', LAYER)
    click(page, '#layerBtn')
    click(page, '#nightBtn')
    click(page, '#banBtn')
    click(page, '#banRiskBtn')
    page.wait_for_timeout(350)
    capture(page, 'P1_밤낚시와안전켜짐', '#layerPanel .pbox', LAYER)
    close(page)
    click(page, '#torchBtn')
    quiet(page)
    capture(page, 'M2_밤낚시손전등', marks=MAIN)
    click(page, '#torchBtn')
    capture(page, 'M2_밤낚시손전등끔', '.mapbox', MAIN)
    click(page, '#layersBtn')
    click(page, '#nightBtn')
    click(page, '#sstBtn')
    close(page)
    wait_text(page, '#sstLegT', '12/6 기준')
    quiet(page)
    capture(page, 'L13_위성수온', marks=MAIN)
    click(page, '#layersBtn')
    click(page, '#sstBtn')
    page.evaluate('window.__fmSstError=true')
    click(page, '#sstBtn')
    close(page)
    wait_text(page, '#toast', '위성 수온을 못 받았어요')
    capture(page, 'L13_위성수온오류', marks={1:'#sstLeg',2:'#toast'})
    page.evaluate('window.__fmSstError=false')
    click(page, '#layersBtn')
    click(page, '#sstBtn')
    click(page, '#windBtn')
    close(page)
    quiet(page)

    click(page, '#tideChip')
    capture(page, '4_오늘조석', '#tidePanel .pbox',
            {1:'#tideTitle',2:'#tideSub',3:'#tideList li',4:'#tidePanel .pbox > div:last-child',5:'#tideClose'})
    close(page)
    page.evaluate("window.__nt.withoutTide(() => document.querySelector('#tideChip').click())")
    capture(page, 'P3_조석예보없음', '#toast', {1:'#toast'})
    quiet(page)
    set_view(page, 34.72, 127.805, 8)
    capture(page, 'M3_확대필요', marks=MAIN)
    set_view(page, 35.65, 126.12, 11)
    wait_text(page, '#dataModeBadge', '예보 없음')
    page.evaluate('window.__nt.updateUI()')
    capture(page, 'M3_예보없음', marks=MAIN)
    page.evaluate('window.__fmHoldRoms=[]')
    set_view(page, 35.12, 128.17, 11)
    wait_text(page, '#dataModeBadge', '받는 중')
    capture(page, 'M3_받는중', marks=MAIN)
    page.evaluate("""() => {
      const pending=window.__fmHoldRoms;window.__fmHoldRoms=null;window.__fmRomsError=true;
      pending.forEach(send=>send());
    }""")
    wait_text(page, '#toast', re.compile('조류.*못 (?:받았어요|불러왔어요)'))
    capture(page, 'M3_예보오류', marks={6:'#dataModeBadge',12:'#mapNow',18:'#toast'})
    page.evaluate('window.__fmRomsError=false')
    real_base(page)
    page.evaluate('window.__nt.provisional(10)')
    capture(page, 'M3_저장흐름갱신', '#nowCard', {6:'#dataModeBadge'})
    page.evaluate("""() => {const rd=window.__nt.forecast; rd.staleMin=23;
      window.__nt.updateBadge()}""")
    capture(page, 'M3_저장예보', '#nowCard', {6:'#dataModeBadge'})
    page.evaluate("window.__nt.forecast.staleMin=0;window.__nt.updateBadge()")
    page.evaluate("""() => {
      const nt=window.__nt; nt.sim.on=true; nt.sim.done=false;
      nt.sim.view.push('nametag'); nt.sim.tiles.set('nametag',{state:'ready'});
      nt.updateBadge();nt.sim.tiles.delete('nametag');nt.sim.view.pop();nt.sim.on=false;
    }""")
    capture(page, 'M3_정밀계산', '#nowCard', {6:'#dataModeBadge'})
    page.evaluate("""() => {const nt=window.__nt; nt.sim.on=true; nt.sim.done=true; nt.updateBadge();nt.sim.on=false;}""")
    capture(page, 'M3_항내추정', '#nowCard', {6:'#dataModeBadge'})
    page.evaluate('window.__nt.updateBadge()')
    page.evaluate('window.__nt.currentStations()')
    capture(page, 'L3_L4_조류조석지점', marks={1:'.cfst',2:'.tidest'})
    quiet(page)


def setting_screens(page):
    target = '#setPanel .pbox'
    open_settings(page)
    click(page, '#themeSeg [data-t=light]')
    click(page, '#fontSeg [data-fs=l]')
    capture(page, 'P2_밝게큰글씨', target, SET)
    click(page, '#themeSeg [data-t=dark]')
    click(page, '#fontSeg [data-fs=m]')
    click(page, '#grpKey summary')
    click(page, '[data-eye=keyIn]')
    capture(page, 'P2_키보기', target, SET)
    click(page, '[data-eye=keyIn]')
    click(page, '#keyTest')
    page.wait_for_function("document.querySelector('#testOut').textContent.trim().length>4")
    page.wait_for_timeout(400)
    capture(page, 'P2_연결시험', target, SET)
    click(page, '#grpKey summary')

    click(page, '#grpBak summary')
    capture(page, 'P2_백업', target, SET)
    click(page, '#bakIn')
    capture(page, 'P2_백업붙여넣기', target, SET)
    page.locator('#bakText').fill('깨진 표본')
    click(page, '#bakApply')
    wait_text(page, '#toast', '문제가 생겼어요')
    capture(page, 'P2_백업오류', '#toast', {20:'#toast'})
    quiet(page)
    page.locator('#bakText').fill(page.evaluate('window.__nt.backup()'))
    click(page, '#bakApply')
    capture(page, 'P2_백업미리보기', target, SET)
    click(page, '#bakCancel')
    click(page, '#xferOut')
    capture(page, 'P2_옮기기보내기', target, SET)
    page.locator('#bakText').fill(page.evaluate('window.__nt.transfer({key:true, fav:true})'))
    click(page, '#bakApply')
    capture(page, 'F26_설정받기', '#xferAsk > div', {1:'#xferMsg',2:'#xferNo',3:'#xferYes'})
    click(page, '#xferNo')
    quiet(page)
    click(page, '#grpBak summary')

    click(page, '#grpMap summary')
    capture(page, 'P2_계산보정', target, SET)
    click(page, '#grpMap summary')
    click(page, '#grpTest summary')
    click(page, '#grpTest details summary')
    click(page, '#scBtn')
    capture(page, 'P2_진단고급', target, SET)
    page.locator('#shTestIn').fill('표본 공유 글')
    click(page, '#shTest')
    page.locator('#tbOut').wait_for(state='visible')
    capture(page, 'P2_진단출력', target, SET)
    close(page)
    quiet(page)


def recommendation_screens(page):
    target = '#planPanel .pbox'
    open_tab(page, 'rec')
    page.wait_for_function("document.querySelector('#recSgg').options.length>0")
    click(page, '#recBasis [data-b=area]')
    capture(page, 'P4-1_지역', target, REC_MARK)
    page.evaluate("window.__nt.recommendationState({err:'조석 예보를 받지 못했어요 (인터넷 확인)'})")
    click(page, '#recGo')
    wait_text(page, '#recSub', '받지 못했어요')
    capture(page, 'P4-1_추천오류', target, REC_MARK)
    page.evaluate("""window.__nt.recommendationState({sg:{n:'여수시'},pick:[],day0:new Date().setHours(0,0,0,0),
        cov:0,n:12,str:'mid',kindSrc:'pre'})""")
    click(page, '#recGo')
    wait_text(page, '#recSub', '추천 0곳')
    capture(page, 'P4-1_추천없음', target, REC_MARK)
    click(page, '#recBasis [data-b=pt]')
    capture(page, 'P4-1_반경', target, REC_MARK)
    click(page, '#recGo')
    wait_text(page, '#recSub', '자리를 먼저 찍어 주세요')
    capture(page, 'P4-1_자리필요', target, REC_MARK)
    click(page, '#recBasis [data-b=area]')
    page.evaluate(f"""() => {{
      const fixture={REC_FIXTURE}; const nt=window.__nt;
      const r=fixture(); nt.rec.res=r; nt.recSubText(r); nt.recRender(document.querySelector('#recList'),r);
    }}""")
    capture(page, 'P4-1_추천결과', target, REC_MARK)
    click(page, '#recClear')
    capture(page, 'P4-1_핀숨김', target, REC_MARK)
    click(page, '#recClear')
    quiet(page)
    close(page)
    page.evaluate("""() => {
      const nt=window.__nt; nt.rec.ovOn=true; nt.rec.ovMsg='조석'; nt.loadOv();
    }""")
    capture(page, 'M10_추천검색중', marks={1:'#loadTx',2:'#loadSub'})
    page.evaluate('window.__nt.rec.ovOn=false;window.__nt.loadOv()')
    capture(page, 'M10_추천완료', marks={3:'#loadTx'})
    page.wait_for_timeout(750)

    page.evaluate(f"""() => {{
      const fixture={REC_FIXTURE}; const nt=window.__nt;
      nt.rec.today=fixture(); nt.rec.todayKey=nt.todayKey(nt.today());
    }}""")
    click(page, '#nowSeg [data-v=rec]')
    page.locator('#nowRec .rr').first.wait_for()
    capture(page, 'M3_오늘추천', marks={**MAIN,17:'#nowRec .rchips',18:'#nowRec .rr',
              19:'#nowRec [data-go]',20:'#nowRec [data-fit-today]'})

    click(page, '#nowRec .rr')
    page.wait_for_function("document.querySelector('#ppAddr')?.textContent.includes('표본 주소')")
    capture(page, '11_추천핀팝업', '#pinPop', PIN)
    click(page, '#pinPop [data-a=navs]')
    capture(page, 'P6_길안내', '#pinPop', PIN)
    click(page, '#pinPop [data-a=fav]')
    quiet(page)
    capture(page, 'P6_즐겨찾기저장', '#pinPop', PIN)
    click(page, '#pinPop [data-a=x]')
    page.evaluate(f"""() => {{
      const fixture={REC_FIXTURE}; const nt=window.__nt;
      nt.rec.today={{err:'조석 예보를 받지 못했어요 (인터넷 확인)'}}; nt.nowRecRender();
    }}""")
    wait_text(page, '#nowRec', '조석 예보를 받지 못했어요')
    capture(page, 'M3_오늘추천오류', '#nowCard', {**MAIN,17:'#nowRec'})
    page.evaluate("window.__nt.rec.today=null;window.__nt.nowRecRender()")
    wait_text(page, '#nowRec', '계산 중')
    capture(page, 'M3_오늘추천계산중', '#nowCard', {**MAIN,17:'#nowRec'})
    click(page, '#nowSegNow')
    real_base(page)


def plan_and_logs(page):
    target = '#planPanel .pbox'
    open_tab(page, 'plan')
    page.locator('#planCal .pc').first.wait_for(timeout=25000)
    capture(page, '5_출조도우미', target, PLAN_MARK)
    page.locator('#planCal .pc.nf:not([disabled])').last.evaluate('el => el.click()')
    page.locator('#pdRec:disabled').wait_for()
    capture(page, 'P4-2_예보전날짜', target, PLAN_MARK)
    click(page, '#tabPlan details summary')
    capture(page, 'P4-2_출조요약없음', target, PLAN_MARK)
    write_local(page, 'fishmap.log.v1', LOGS)
    click(page, '.ptabs [data-tab=log]')
    capture(page, '12_기록탭', target, LOG_MARK)
    click(page, '#tabLog > details summary')
    click(page, '#logImp')
    capture(page, 'P4-3_통계와가져오기', target, LOG_MARK)
    page.locator('#logPasteBox').fill('잘못된 표본')
    click(page, '#logPaste')
    wait_text(page, '#toast', '표를 읽지 못했어요')
    capture(page, 'P4-3_가져오기오류', '#toast', {14:'#toast'})
    quiet(page)
    page.evaluate("""() => {const bridge=window.AndroidBridge;
      bridge.shareText=text=>window.__ntCsv=text;}""")
    click(page, '#logCsv')
    page.locator('#logPasteBox').fill(page.evaluate('window.__ntCsv'))
    click(page, '#logPaste')
    page.locator('#logUndoImp').wait_for()
    capture(page, 'P4-3_가져오기되돌리기', target, LOG_MARK)
    click(page, '#logUndoImp')
    quiet(page)
    click(page, '#logList [data-del]')
    capture(page, 'M7_기록지우기되돌리기', '#toast', {1:'#toast',2:'#toast .undo'})
    click(page, '#toast .undo')
    page.evaluate("""() => {const rows=JSON.parse(localStorage.getItem('fishmap.log.v1'));
      const a=Array.from({length:10},(_,i)=>({...rows[i%rows.length],t:Date.now()-i*86400000}));
      localStorage.setItem('fishmap.log.v1',JSON.stringify(a));}""")
    click(page, '.ptabs [data-tab=rec]')
    click(page, '.ptabs [data-tab=log]')
    capture(page, 'P4-3_내입질패턴', '#logPat', {4:'#logPat h4',17:'#patChk'})
    write_local(page, 'fishmap.log.v1', LOGS)
    click(page, '.ptabs [data-tab=rec]')
    click(page, '.ptabs [data-tab=log]')
    click(page, '#logPinRow')
    close(page)
    set_view(page, 34.9253, 128.0382, 12)
    capture(page, 'L7_기록핀', marks={1:'.logpin, .leaflet-marker-icon[title*=입질]'})
    real_base(page)


def extra_states(page):
    target = '#planPanel .pbox'
    page.evaluate('window.__nt.planState(true)')
    open_tab(page, 'plan')
    wait_text(page, '#planSub', '확인 중')
    capture(page, 'P4-2_조석확인중', target, PLAN_MARK)
    page.evaluate('window.__ntFinishPlan()')
    wait_text(page, '#planSub', '받지 못했어요')
    capture(page, 'P4-2_조석오류', target, PLAN_MARK)
    close(page)
    real_base(page)


def favorite_screens(page):
    open_tab(page, 'rec')
    click(page, '#favBtn')
    target = '#favPanel .pbox'
    capture(page, '6_즐겨찾기', target, FAV_MARK)
    click(page, '.favMore')
    capture(page, 'P5_더보기', target, FAV_MARK)
    click(page, '#favList [data-del]')
    capture(page, 'P5_지우기되돌리기', 'body', FAV_MARK)
    click(page, '#toast .undo')
    click(page, '#favImportOpen')
    capture(page, 'P5_백업넣기', target, FAV_MARK)
    close(page)
    quiet(page)


def point_dialog_screens(page):
    click(page, '#starBtn')
    target = '#pointDlg form'
    capture(page, 'M8_즐겨찾기이름', target)
    page.locator('#favMemo').fill('썰물 때 돌 사이 문어. 주차는 선착장 앞.')
    click(page, '#favSave')
    click(page, '#starBtn')
    capture(page, 'P5_나의포인트수정', target)
    close(page)


def detail_screens(page):
    choose_point(page, lat=34.725)
    capture(page, '7_자리카드', '#fCard', CARD)
    click(page, '#fcGrip')
    click(page, '#fcNav')
    page.wait_for_timeout(350)
    capture(page, 'F28_물높이길안내', '#fCard', CARD)
    click(page, '#fcGraph')
    page.locator('#info').wait_for()
    capture(page, 'M8_상세보기', '#info', DETAIL)
    point_dialog_screens(page)
    quiet(page)
    click(page, '#alertBtn')
    page.wait_for_function("document.querySelector('#alertBtn').getAttribute('aria-pressed')==='true'")
    capture(page, 'M8_안전알림켜짐', '#info', DETAIL)
    click(page, '#alertBtn')
    quiet(page)
    click(page, '#compareAdd')
    capture(page, 'M7_비교한곳담기', '#toast', {1:'#toast'})
    click(page, '#compareAdd')
    capture(page, 'P8_비교한곳', '#comparePanel .pbox', {1:'#compareResults',2:'#compareClose'})
    close(page)
    close(page)
    close(page)
    choose_point(page, 34.745, 127.805, '돌산 북쪽 앞바다')
    click(page, '#fcGrip')
    click(page, '#fcGraph')
    page.evaluate('window.__nt.compareHold()')
    click(page, '#compareAdd')
    wait_text(page, '#compareResults', '자료를 확인 중')
    capture(page, 'P8_비교확인중', '#comparePanel .pbox', {1:'#compareResults',2:'#compareClose'})
    page.evaluate('window.__ntFinishCompare()')
    page.locator('#compareResults .pointMetric').first.wait_for()
    capture(page, 'P8_두자리비교', '#comparePanel .pbox', {1:'#compareResults',2:'#compareClose'})
    close(page)

    page.evaluate("""() => {
      const nt=window.__nt; nt.compareFailure(); nt.openComparison();
    }""")
    wait_text(page, '#compareResults', '비교 자료를 확인하지 못했어요')
    capture(page, 'P8_비교오류', '#comparePanel .pbox', {1:'#compareResults',2:'#compareClose'})
    page.evaluate('window.__nt.compareClear()')
    close(page)
    close(page)
    close(page)
    open_tab(page, 'plan')
    page.locator('#planCal .pc').first.wait_for()
    if not page.locator('#tabPlan details').evaluate('el => el.open'):
        click(page, '#tabPlan details summary')
    capture(page, 'P4-2_저장한출조요약', '#planPanel .pbox', PLAN_MARK)
    close(page)
    real_base(page)
    set_view(page, 35.65, 126.12, 11)
    wait_text(page, '#dataModeBadge', '예보 없음')
    choose_point(page, 35.65, 126.12, '표본 예보 범위 밖')
    wait_text(page, '#iState', '자료 없음')
    capture(page, 'F28_예보값없음', '#fCard', CARD)
    close(page)
    real_base(page)


def local_map_screens(page):
    page.evaluate("() => {window.__nt.setLocation(true);window.__nt.toast('현위치 찾는 중…',8000);}")
    capture(page, 'M2_현위치찾는중', marks={2:'#locBtn',3:'#toast'})
    page.evaluate('window.__nt.setLocation(false)')
    click(page, '#locBtn')
    page.wait_for_function("document.querySelector('#locBtn').classList.contains('on')")
    page.wait_for_timeout(1000)
    quiet(page)
    capture(page, 'M2_현위치', marks={2:'#locBtn',1:'.leaflet-marker-icon .medot, .leaflet-pane .leaflet-interactive'})
    click(page, '#locBtn')
    page.wait_for_function("document.querySelector('#locBtn').classList.contains('follow')")
    quiet(page)
    capture(page, 'M2_따라가기', marks={2:'#locBtn',1:'.leaflet-pane .leaflet-interactive'})
    click(page, '#locBtn')
    quiet(page)
    close(page)
    real_base(page)
    choose_point(page)
    click(page, '#biteFab')
    capture(page, 'F29_입질위치', '#biteAsk > div', {1:'#biteAskMsg',2:'#biteP',3:'#biteMe',4:'#biteNo'})
    click(page, '#biteP')
    capture(page, 'F17_입질기록완료', '#toast', {1:'#toast',2:'#toast .undo'})
    quiet(page)
    close(page)
    page.evaluate("""() => {
      const nt=window.__nt;
      nt.rise.ev={ms:Date.now()+18*60000,key:'nametag',shore:{m:65,dir:'북서'}};
      nt.riseShow();
    }""")
    capture(page, 'M15_물차오름경고', '#riseWarn', {1:'#riseMin',2:'#riseTide',3:'#riseShore',
                                                    4:'#riseEst',5:'#riseOk',6:'#riseLater'})
    click(page, '#riseOk')
    capture(page, 'M15_물차오름띠', '#riseBand', {1:'#riseBandT',3:'#riseBandS',7:'#riseFold'})
    click(page, '#riseFold')
    capture(page, 'M15_물차오름알약', '#risePill', {8:'#risePill'})
    page.evaluate('window.__nt.rise.ev=null;window.__nt.riseHide()')
    page.evaluate("window.__nt.shareIn('카카오맵 돌산 표본')")
    page.locator('#toast .undo').wait_for()
    capture(page, 'F31_공유위치받기', '#toast', {1:'#toast',2:'#toast .undo'})
    click(page, '#toast .undo')
    capture(page, 'F31_옮겨찍기', marks={1:'#toast',3:'.crosshair'})
    page.evaluate("() => { window.__fmMap.fire('click',{latlng:L.latLng(34.725,127.811)}); }")
    click(page, '#fcClose')
    page.evaluate("window.__nt.shareIn('좌표 없는 표본')")
    wait_text(page, '#toast', '자리를 못 찾았어요')
    capture(page, 'F31_받은위치없음', '#toast', {1:'#toast'})


def fishing_screens(page):
    target = '#fishingPanel .pbox'
    data = page.evaluate("""async () => {
      const d=await window.__nt.fishingData();
      const candidates=d.spots.filter(s=>s.targets?.length&&d.catches.some(c=>c.spot===s.id));
      const spot=candidates[0] || d.spots.find(s=>d.catches.some(c=>c.spot===s.id));
      return {spot, month:Number(d.catches.find(c=>c.spot===spot.id).month.slice(-2))};
    }""")
    spot = data['spot']
    set_view(page, spot['lat'], spot['lng'], 15)
    click(page, '#layersBtn')
    click(page, '#fishingLayerBtn')
    page.locator('.fishingPin').first.wait_for()
    capture(page, 'L14_낚시자리핀', marks={1:'.fishingPin'})
    page.evaluate("""async s => {const nt=window.__nt,d=await nt.fishingData();
      const points=[s,...d.spots.filter(p=>p.id!==s.id).slice(0,2)]; nt.fishingChoose(points,{});
    }""", spot)
    capture(page, 'P7_낚시자리묶음', target, FISH)
    click(page, '#fishingChoices button')
    for _ in range(12):
        if page.locator('#fishingMonth').inner_text() == f"{data['month']}월":
            break
        click(page, '#fishingNext')
    page.locator('#fishingSpecies li').first.wait_for()
    capture(page, 'P7_월별조과', target, FISH)
    for _ in range(12):
        if page.locator('#fishingEmpty').is_visible():
            break
        click(page, '#fishingNext')
    page.locator('#fishingEmpty').wait_for()
    capture(page, 'P7_월별조과없음', target, FISH)
    close(page)

    click(page, '#layersBtn')
    click(page, '#fishingLayerBtn')
    set_view(page, 36.72, 125.8, 14)
    click(page, '#fishingLayerBtn')
    wait_text(page, '#toast', '등록된 낚시 자리가 없어요')
    capture(page, 'P7_화면에낚시자리없음', '#toast', {1:'#toast'})


def species_screens(page):
    click(page, '[data-main-tab=map]')
    page.locator('#q').click()
    page.locator('.speciesDirectory .speciesChip').last.wait_for()
    capture(page, 'B16_어종도감입구', '#results',
            {1:'#speciesDirectoryTitle', 2:'.speciesDirectory .speciesChip'})
    page.locator('#q').fill('풀치')
    page.locator('#q').press('Enter')
    page.locator('.speciesResult').wait_for()
    capture(page, 'B15_어종검색결과', '#results', {1:'.speciesResult'})
    click(page, '.speciesResult')
    page.wait_for_function("document.querySelector('#speciesPhoto img')?.naturalWidth > 0")
    capture(page, 'B14_어종카드', '#speciesSheet .pbox',
            {2:'#speciesLines', 3:'#speciesSourcesToggle', 4:'#speciesClose', 6:'#speciesPhoto img', 7:'#speciesPhotoInfo'})
    click(page, '#speciesPhotoInfo')
    capture(page, 'B14_사진출처띠', '#speciesPhoto', {9:'#speciesPhotoCredit'})
    page.locator('#speciesPhotoCredit').wait_for(state='hidden')
    click(page, '#speciesSourcesToggle')
    page.locator('#speciesAttribution').scroll_into_view_if_needed()
    capture(page, 'B14_근거자료', '#speciesSheet .pbox',
            {3:'#speciesSourcesToggle', 5:'#speciesSources a', 8:'#speciesAttribution'})


def safety_map_screens(page):
    click(page, '#layersBtn')
    for toggle in ('#banBtn', '#banRiskBtn'):
        if page.locator(toggle).get_attribute('aria-pressed') != 'true':
            click(page, toggle)
    close(page)
    examples = [
        ('L15_해상금지', 35.40061, 129.39304, 13, 1),
        ('L15_항만제한', 34.92161, 128.08796, 14, 2),
        ('L15_사고위험', 35.08318, 129.00466, 15, 3),
    ]
    quiet(page)
    for name, lat, lon, zoom, idx in examples:
        set_view(page, lat, lon, zoom)
        page.evaluate('window.__nt.layers.ban()')
        page.evaluate('([lat,lon]) => window.__nt.mapAnchor("ntZone",lat,lon)', [lat,lon])
        capture(page, name, marks={idx:'#ntZone'})
    page.evaluate("document.querySelector('#ntZone').remove()")
    page.evaluate("""async () => {
      const data=await fetch('banzones.json').then(r=>r.json());
      const z=data.zones.find(z=>z.p?.length>3 && /여수/.test(z.n||'') && !/위험/.test(z.k||''));
      if(!z)return;
      const p=z.p.reduce((a,x)=>[a[0]+x[0]/z.p.length,a[1]+x[1]/z.p.length],[0,0]);
      window.__fmMap.setView(p,14,{animate:false}); window.__nt.select(...p,z.n);
    }""")
    page.locator('#iBan').wait_for(state='visible')
    capture(page, 'F28_통제구역', '#fCard', CARD)
    close(page)
    click(page, '#layersBtn')
    click(page, '#rockBtn')
    close(page)
    set_view(page, 34.8298, 128.5938, 14)
    page.evaluate('window.__nt.layers.tidal()')
    page.evaluate('window.__nt.layers.rocks()')
    page.evaluate("window.__nt.mapAnchor('ntTidal',34.8298,128.5938)")
    page.evaluate("""async () => {
      const rocks=await fetch('rocks.json').then(r=>r.json()), c=window.__fmMap.getCenter();
      const best=rocks.filter(r=>window.__fmMap.getBounds().pad(-.15).contains(r.slice(0,2)))
        .sort((a,b)=>c.distanceTo(a.slice(0,2))-c.distanceTo(b.slice(0,2)))[0];
      if(best)window.__nt.mapAnchor('ntRock',best[0],best[1]);
    }""")
    quiet(page)
    capture(page, 'L5_바위와갯벌', marks={1:'#ntRock',2:'#ntTidal'})
    page.evaluate("document.querySelector('#ntRock')?.remove();document.querySelector('#ntTidal').remove()")
    real_base(page)
    for name, script in [('8_기능아이콘', ICON_SHEET), ('9_유속색띠', SPEED_RAMP)]:
        page.evaluate(script)
        capture(page, name, '#iconSheet' if script == ICON_SHEET else '#rampSheet')
        page.evaluate("document.querySelector('#iconSheet, #rampSheet')?.remove()")


def native_screens(browser):
    page = browser.new_page(viewport={'width':411,'height':640}, device_scale_factor=2)
    resources = Path(ROOT) / 'app/src/main/res'
    android = '{http://schemas.android.com/apk/res/android}'
    path = ElementTree.parse(resources / 'drawable/ic_fg.xml').getroot().find('path').attrib
    app_bg = ElementTree.parse(resources / 'values/colors.xml').find("./color[@name='bg']").text
    page.set_content(f"""<html lang="ko"><style>body{{margin:0;background:{app_bg};display:grid;place-items:center;height:100vh}}</style>
      <svg width="108" height="108" viewBox="0 0 108 108"><path fill="none"
        stroke="{path[android+'strokeColor']}" stroke-width="{path[android+'strokeWidth']}"
        stroke-linecap="round" stroke-linejoin="round" d="{path[android+'pathData']}"/></svg></html>""")
    capture(page, 'M16_시작화면', marks={1:'svg'})
    examples = [
        ('P9_위치권한', '기기 위치 접근', ['정확한 위치 / 대략적인 위치', '사용 중에만 허용 / 이번만 / 허용 안 함']),
        ('P9_알림권한', '안전 알림 권한', ['알림을 허용할까요?', '허용 / 허용 안 함']),
        ('P9_정확한알람', '알람 및 리마인더', ['바다흐름지도', '정확한 시각 알람 허용 설정']),
        ('P9_공유대상', '안드로이드 공유', ['즐겨찾기 백업 보내기', '기기에 설치된 공유 대상 / 취소']),
        ('P9_안전알림', '안전 알림 (만조·바위 잠김)', [
            '만조 13:20 — 나오는 길 확인', '기준 조위·시각·물높이와 안전 안내 · 누르면 앱 열기',
            '바위 잠김 14:10 — 고립 주의', '간출암까지 거리·잠기는 시각과 대피 안내']),
        ('P9_외부길안내', '길 안내 앱과 스토어', ['설치됨 → TMAP / 카카오맵 / 네이버지도', '없음 → Play 스토어의 해당 앱 페이지']),
        ('P9_웹파일달력', '웹 브라우저와 달력', ['기록 CSV / 백업 파일 선택', '안전 알림 .ics를 열어 달력에 저장']),
        ('P9_외부공유받기', '지도 앱에서 위치 공유', ['지도 앱 공유 → 바다흐름지도', '받은 글에서 좌표·주소·이름 찾기']),
    ]
    for name, title, rows in examples:
        items = ''.join(f'<li>{html.escape(row)}</li>' for row in rows)
        page.set_content(f"""<html lang="ko"><meta charset="utf-8"><style>
          body{{margin:0;background:#142535;color:#182c39;font:16px/1.55 system-ui}}
          article{{margin:28px 18px;padding:20px;background:#eef4f5;border-radius:16px}}
          p{{margin:0;color:#33576b;font-size:13px}}h1{{font-size:22px;margin:6px 0 14px}}
          ol{{list-style:none;margin:0;padding:0}}li{{padding:9px 8px;border-top:1px solid #cbdcdf}}
          </style><article><p>시스템 동작 도식 · 실제 화면은 기기와 앱에 따라 달라진다</p>
          <h1>{html.escape(title)}</h1><ol>{items}</ol></article></html>""")
        capture(page, name, 'article', {i+1:f'li:nth-child({i+1})' for i in range(len(rows))})
    page.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome_path(), args=['--no-sandbox'])
        if sys.argv[1:] == ['--species']:
            ctx, page = new_page(browser, PREFS_REAL)
            species_screens(page)
            ctx.close()
            browser.close()
            return
        sample_screens(browser)
        ctx, page = new_page(browser, PREFS_REAL, favs=True, center=POINT)
        real_base(page)
        main_screens(page)
        recommendation_screens(page)
        plan_and_logs(page)
        favorite_screens(page)
        detail_screens(page)
        local_map_screens(page)
        fishing_screens(page)
        safety_map_screens(page)
        ctx.close()
        ctx, page = new_page(browser, PREFS_REAL, favs=True, center=POINT)
        extra_states(page)
        setting_screens(page)
        ctx.close()
        ctx, page = new_page(browser, PREFS_REAL)
        species_screens(page)
        ctx.close()
        native_screens(browser)
        browser.close()
    doc = (Path(ROOT) / 'docs/이름표.md').read_text(encoding='utf-8').split('## 변경 이력', 1)[0]
    expected = set(re.findall(r'\]\(이름표/([^/)]+)\.png\)', doc))
    if SHOTS != expected:
        raise SystemExit(f'그림 목록 불일치: 누락 {sorted(expected - SHOTS)}, 문서에 빠짐 {sorted(SHOTS - expected)}')
    print(f'이름표 이미지 {len(SHOTS)}장 생성: {OUT}')


if __name__ == '__main__':
    main()
