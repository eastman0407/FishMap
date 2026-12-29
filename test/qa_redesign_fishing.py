"""낚시 중 화면에서 실제 버튼과 위치 콜백으로 출조 흐름을 확인한다."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, MOCK_URL, QA_DIR


KST = timezone(timedelta(hours=9))
START = datetime.now(KST).replace(hour=10, minute=30, second=0, microsecond=0)
SPOT = [34.925, 128.07]
BRIDGE = r"""
window.gps = {watches:0, stops:0, active:new Map(), position:null,
  move(lat,lng) {
    this.position={coords:{latitude:lat,longitude:lng,accuracy:6}};
    for(const {ok} of this.active.values()) ok(this.position);
  },
  deny() { for(const {bad} of this.active.values()) bad({code:1}); }
};
Object.defineProperty(navigator,'geolocation',{value:{
  watchPosition(ok,bad) {
    const id=++gps.watches; gps.active.set(id,{ok,bad}); return id;
  },
  clearWatch(id) { gps.stops++; gps.active.delete(id); },
  getCurrentPosition(ok) { setTimeout(()=>ok(gps.position),0); }
}});
window.AndroidBridge={
  defaults:{onbSeen:'1',theme:'dark',tideMode:'hl',dataKey:'test',
    tideSt2:JSON.stringify([{c:'DT_0061',n:'삼천포',la:34.92,lo:128.07},
                             {c:'DT_0005',n:'부산',la:35.10,lo:129.03}])},
  getPref(key) { return localStorage.getItem('qa:'+key) ?? this.defaults[key] ?? ''; },
  setPref(key,value) { localStorage.setItem('qa:'+key,value); },
  notifyStatus() { return window.notificationPermission || 'ok'; },
  notifyPrep() {
    if(this.notifyStatus()!=='ask')return this.notifyStatus();
    window.permissionRequests=(window.permissionRequests||0)+1;
    return 'asked';
  },
  scheduleAlarm(id,at,title,text) {
    if(id<0&&window.alarmFailure)return 'err';
    const alarms=JSON.parse(localStorage.getItem('qa:alarms')||'{}');
    alarms[id]={at:Number(at),title,text};
    localStorage.setItem('qa:alarms',JSON.stringify(alarms));
    const count=Number(localStorage.getItem('qa:scheduled')||0);
    localStorage.setItem('qa:scheduled',String(count+1));
    return 'exact';
  },
  cancelAlarm(id) {
    const alarms=JSON.parse(localStorage.getItem('qa:alarms')||'{}');
    delete alarms[id];
    localStorage.setItem('qa:alarms',JSON.stringify(alarms));
  },
  torchOk() { return 'flash'; },
  torch(on) { window.flash=on; return 'ok'; },
  vibrate(pattern) { (window.vibrations??=[]).push(pattern); },
  cacheGet() { return ''; },
  cachePut() {},
  dropCache() {},
  httpGet(url,id) {
    const reply=(status,text)=>setTimeout(()=>window.__nativeCb(id,status,text),3);
    if(url.includes('/roms/')){
      fetch(url.replace('https://apis.data.go.kr/1192136/roms/GetRomsApiService','__MOCK__/roms'))
        .then(async response=>reply(response.status,await response.text()));
      return;
    }
    const q=new URL(url).searchParams, item=[];
    if(url.includes('tideFcstHghLw')&&['DT_0061','DT_0005'].includes(q.get('obsCode'))&&!window.noTide){
      const day=q.get('reqDate').replace(/^(....)(..)(..)$/, '$1-$2-$3');
      const busan=q.get('obsCode')==='DT_0005';
      for(const [time,h,code] of [['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]])
        item.push({obsvtrNm:busan?'부산':'삼천포',lat:busan?'35.10':'34.92',lot:busan?'129.03':'128.07',
          predcDt:day+' '+time,predcTdlvVl:busan?h/2:h,extrSe:code});
    }
    if(url.includes('getVilageFcst')){
      const day=new Date(Date.now()+9*3600e3).toISOString().slice(0,10).replaceAll('-','');
      for(const [category,fcstValue] of [['UUU','4'],['VVV','-3'],['WAV','0.7']])
        item.push({category,fcstValue,fcstDate:day,fcstTime:'1000'});
    }
    reply(200,JSON.stringify({response:{header:{resultCode:item.length?'00':'03'},
      body:{items:{item},totalCount:item.length}}}));
  }
};
"""

GEOMETRY = r"""() => {
  const page=document.querySelector('#fishPage'), nav=document.querySelector('.mainNav');
  const shown=[...page.querySelectorAll('button, h1, h2, p, dd, dt, #fishWater span'),...nav.querySelectorAll('button')]
    .filter(el=>el.getClientRects().length);
  const lum=color=>color.match(/[0-9.]+/g).slice(0,3).map(v=>{
    const x=Number(v)/255; return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;
  }).reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
  const contrast=el=>{
    const fg=lum(getComputedStyle(el).color);
    for(let box=el;box;box=box.parentElement){
      const fill=getComputedStyle(box).backgroundColor;
      if(fill.startsWith('rgba'))continue;
      const bg=lum(fill);
      return (Math.max(fg,bg)+0.05)/(Math.min(fg,bg)+0.05);
    }
  };
  return [page.scrollWidth-page.clientWidth,
    Math.max(...shown.map(el=>el.scrollWidth-el.clientWidth)),
    Math.min(...shown.filter(el=>el.tagName==='BUTTON').map(el=>Math.min(el.offsetWidth,el.offsetHeight))),
    Math.min(...shown.map(contrast)),
    nav.getBoundingClientRect().top-document.querySelector('.fishTiming').getBoundingClientRect().bottom];
}"""

results = []


def check(label, condition, detail=''):
    results.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def open_page(browser, rocks, errors):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul',
                            is_mobile=True, device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.set_default_timeout(8000)
    page.clock.set_fixed_time(START)
    page.add_init_script(BRIDGE.replace('__MOCK__', MOCK_URL))
    page.route('**/leaflet.min.js', lambda route: route.fulfill(path=QA_DIR / 'stub.js', content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda route: route.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda route: route.abort())
    page.route('**/rocks.json', lambda route: route.fulfill(json=rocks))
    page.goto(APP_URL)
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.wait_for_selector('#todayCurve polyline')
    return page


def start_fishing(page):
    page.get_by_role('button', name='낚시 시작하기').click()
    page.wait_for_selector('#fishPage')


def visible(page, selector):
    return page.locator(selector).is_visible()


def read(page, selector):
    return page.locator(selector).inner_text()


def tab(page, name):
    page.locator(f'[data-main-tab={name}]').click()


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    start_fishing(page)
    page.evaluate('([lat,lng])=>gps.move(lat,lng)', SPOT)
    check('C1 장소 확정, 따라가기 시작, 바위 예보에서 11:25까지 55분(코사인 곡선으로 계산한 잠김 11:24:12)',
          read(page, '#fishPlace') == '삼천포항'
          and read(page, '#fishTime') == '55분'
          and '11:25' in read(page, '#fishTimeInfo')
          and page.evaluate('__QA.FOLLOW.on && gps.active.size===1'))
    page.wait_for_function("document.querySelector('#fishFlow').textContent.includes('m/s')", timeout=30000)
    check('C2 현재 유속과 바람이 예보에서 표시됨',
          '쪽' in read(page, '#fishFlow') and '5.0m/s' in read(page, '#fishWind'))

    shot_dir = os.environ.get('R02_SHOTS')
    for scale in ('m', 'l'):
        for width in (360, 390, 411):
            page.set_viewport_size({'width':width, 'height':844})
            page.evaluate("(s)=>document.querySelector('#fontSeg [data-fs='+s+']').click()", scale)
            for theme in ('light', 'dark', 'night'):
                page.evaluate('(theme)=>__QA.setTheme(theme)', theme)
                sizes = page.evaluate(GEOMETRY)
                check(f'L{width} {scale} {theme} 넘침 0px, 터치 44px, 대비 4.5:1, 안전 정보 첫 화면',
                      sizes[0:2] == [0, 0] and sizes[2] >= 44 and sizes[3] >= 4.5 and sizes[4] >= 0, sizes)
                if width == 390 and theme == 'dark' and shot_dir:
                    page.screenshot(path=Path(shot_dir) / f"실제_낚시중_{'390' if scale == 'm' else '170'}.png")

    keep = page.viewport_size
    for width, scale in ((320, 'l'), (390, 'm')):
        page.set_viewport_size({'width': width, 'height': 740}); page.evaluate("(s)=>document.querySelector('#fontSeg [data-fs='+s+']').click()", scale)
        page.evaluate("document.querySelector('#fishPage').scrollTop=0"); page.wait_for_timeout(200)
        r = page.evaluate("""()=>{const t=document.querySelector('#fishTorch'), T=t.getBoundingClientRect(), B=document.querySelector('#fishBite').getBoundingClientRect(), bar=document.querySelector('[data-main-tab=today]').getBoundingClientRect(); return [T.width>=48&&T.height>=48, T.left>=B.right, T.right<=innerWidth, T.bottom<=bar.top+1, t.scrollWidth<=t.clientWidth+1, B.width>=150]}""")
        check(f'C2b {width}px 스크롤하지 않아도 히트! 옆에 손전등이 있다', all(r), r)
        if os.environ.get('SHOT_TORCH'): page.screenshot(path=f"{os.environ['SHOT_TORCH']}/torch_{width}.png")
    page.set_viewport_size(keep)
    page.locator('#fishRed').click()
    check('C3 밤낚시 버튼으로 보통 화면 복귀',
          page.locator('#fishRed').get_attribute('aria-pressed') == 'false')
    page.locator('#fishRed').click()
    check('C4 밤낚시 켜기', page.locator('#fishRed').get_attribute('aria-pressed') == 'true'
          and page.evaluate("document.documentElement.dataset.theme==='night'"))
    page.locator('#fishTorch').click()
    check('C5 손전등 켜짐', page.evaluate('flash') and page.locator('#fishTorch').get_attribute('aria-pressed') == 'true')
    page.evaluate('window.__torchOff()')
    check('C6 네이티브 손전등 해제 뒤 상태 동기화', page.locator('#fishTorch').get_attribute('aria-pressed') == 'false')
    page.locator('#fishTorch').click()

    page.evaluate('gps.move(34.927,128.07)')
    # r42: 작은 지도가 생겨 '남은 시간은 시작한 자리 기준' 안내 글은 뺐다. 시각의 기준이 그대로인지와 글이 다시 생기지 않는지를 본다.
    check('C7 100m 밖에서도 남은 시간은 시작한 자리 기준 그대로', '시작한 자리' not in read(page, '#fishLocation')
          and read(page, '#fishPlace') == '삼천포항' and read(page, '#fishTime') == '55분')
    page.locator('#fishBite').click()
    check('C8 100m 밖에서 기록 위치를 물음', visible(page, '#biteAsk')
          and '223m' in read(page, '#biteAskMsg'), read(page, '#biteAskMsg'))
    page.locator('#biteNo').click()
    check('C9 취소하면 저장 없음', not page.evaluate('__QA.loadLog().length'))
    page.locator('#fishBite').click()
    page.locator('#biteMe').click()
    page.evaluate('gps.move(34.925,128.07)')
    page.locator('#fishBite').click()
    check('C10 기존 기록에 GPS 위치와 고정 장소를 각각 저장',
          page.evaluate("__QA.loadLog().map(x=>[x.name,x.lat])") in ([['삼천포항', SPOT[0]], [n, 34.927]] for n in ('사천 선구동 앞바다', '사천 동서동 앞바다')), page.evaluate("__QA.loadLog().map(x=>[x.name,x.lat])"))

    tab(page, 'map')
    check('C11 지도 보기와 돌아가기 띠, 따라가기 유지', visible(page, '#map') and visible(page, '#fishResume')
          and page.evaluate('__QA.FOLLOW.on'))
    tab(page, 'record')
    check('C12 기록 탭에서 저장한 입질과 돌아가기 띠를 사용', visible(page, '#fishResume')
          and '잡은 기록 2건' in read(page, '#logCount'))
    tab(page, 'today')
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click(); page.locator('#todayPlacePanel').get_by_role('button', name='부산 기장 대변항').first.click()
    page.wait_for_function("__QA.TIDE.cur?.st.c==='DT_0005'")
    page.locator('#fishResume').click()
    check('C12a 다른 관측소 지점으로 이동해도 고정 장소의 잠김 예보 유지',
          '삼천포 조석 예보 기준' in read(page, '#fishTimeInfo') and read(page, '#fishTime') == '55분')
    check('C13 돌아가면 같은 장소, 뒤로가기는 출조 유지', read(page, '#fishPlace') == '삼천포항'
          and page.evaluate('window.__onBack()') and visible(page, '#fishResume'))
    page.locator('#fishResume').click()
    # 지도 대역의 panTo는 Leaflet의 moveend를 내보내지 않는다.
    page.evaluate("gps.move(34.925,128.07); _map.fire('moveend')")
    page.wait_for_function("__QA.TIDE.cur?.st.c==='DT_0061'")

    page.clock.set_fixed_time(START + timedelta(minutes=31))
    page.evaluate('gps.move(34.925,128.07)')
    warn = page.locator('#riseWarn')
    warn.wait_for()
    bounds = warn.bounding_box()
    check('C14 GPS 콜백이 M15 전체 창을 낚시 화면 위에 표시하고 긴 진동 호출',
          bounds == {'x':0, 'y':0, 'width':411, 'height':844}
          and page.evaluate("vibrations.includes('700,300,700,300,700')"), bounds)
    page.locator('#riseOk').click()
    check('C15 확인 뒤 낚시 화면 위에서 M15 띠가 보임', visible(page, '#fishAlerts #riseBand'))
    page.locator('#riseFold').click()
    check('C16 접으면 M15 알약으로 바뀜', visible(page, '#fishAlerts #risePill'))
    page.locator('#risePill').click()
    check('C17 알약을 누르면 띠가 다시 열림', visible(page, '#fishAlerts #riseBand'))

    page.clock.set_fixed_time(START + timedelta(minutes=61))
    page.evaluate('gps.move(34.925,128.07)')
    page.wait_for_function("document.querySelector('#fishTime').textContent==='예상 시각 지남'")
    check('C18 잠김 시각을 지나면 기존 경고는 닫히고 지난 값에 안전 안내 표시',
          not visible(page, '#riseBand') and '나오세요' in read(page, '#fishSafety'))
    # 경고를 한 번도 못 본 채 방금 잠긴 바위 옆에서 위치를 잡으면 알린다
    page.evaluate('__QA.RISE.seen.clear(); __QA.RISE.done.clear(); __QA.riseCheck(34.925,128.07,true)')
    check('C18b 못 본 사이 잠긴 바위를 잠겼다고 알리고 분·미루기를 내지 않음',
          page.evaluate("document.querySelector('#riseMin').textContent==='잠겼어요'&&document.querySelector('#riseMin').nextElementSibling.hidden&&document.querySelector('#riseLater').hidden&&!document.querySelector('#riseWarn').hidden"))
    page.screenshot(path=str(QA_DIR / 'shots' / 'rise_sunk.png'))
    page.evaluate('__QA.riseCheck(34.925,128.07,true)')
    check('C18c 30초 뒤 다시 살펴도 남아 있음', page.evaluate("!document.querySelector('#riseWarn').hidden"))
    page.reload()
    page.wait_for_selector('#fishPage')
    page.wait_for_function("document.querySelector('#fishTime').textContent==='예상 시각 지남'")
    check('C19 다시 열면 고정 장소·지난 잠김 시각·따라가기 복원',
          read(page, '#fishPlace') == '삼천포항' and page.evaluate('__QA.FOLLOW.on && gps.watches===1'))
    page.locator('#fishTorch').click()
    page.locator('#fishEnd').click()
    check('C20 끝내면 저장 해제, 시작 전처럼 따라가기 꺼짐, 손전등 해제',
          visible(page, '#fishStart') and not visible(page, '#fishResume')
          and page.evaluate("!__QA.FOLLOW.on && gps.active.size===0 && !flash && localStorage.getItem('qa:fishingSession')==='null'"))
    page.reload()
    check('C21 끝낸 뒤 다시 열면 오늘로 시작', visible(page, '#todayPage') and not visible(page, '#fishPage'))
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    page.wait_for_selector('#todayCurve polyline')
    page.wait_for_selector('#todayRock')
    start_fishing(page)
    check('C21a 이미 잠긴 바위에서 시작하면 다음 주기의 숫자보다 현재 잠김을 표시',
          read(page, '#fishTime') == '바위가 잠겼을 수 있어요' and '나오세요' in read(page, '#fishSafety'))
    page.close()

    page = open_page(browser, [], errors)
    start_fishing(page)
    page.evaluate('gps.deny()')
    check('C22 바위 자료가 없으면 만조까지 4시간 30분만, 없다는 글은 띄우지 않음(r42 결정)',
          read(page, '#fishTimingTitle') == '만조까지' and read(page, '#fishTime') == '4시간 30분'
          and not visible(page, '#fishSafety'))
    check('C23 위치 거부 이유와 경고가 안 뜨는 사실을 글로 표시',
          '위치 권한이 거부' in read(page, '#fishLocation') and '경고가 안 떠요' in read(page, '#fishLocation')
          and not page.evaluate('__QA.FOLLOW.on') and not visible(page, '#riseWarn'))
    page.locator('#fishRetry').click()
    page.evaluate('([lat,lng])=>gps.move(lat,lng)', SPOT)
    check('C24 권한 재시도 후 위치 상태 갱신', page.evaluate('__QA.FOLLOW.on') and not visible(page, '#fishLocationCard'))
    # 2026-12-28: 앱에서는 권한을 막아 두면 다시 물어도 창이 안 뜬다 → 앱 설정으로 보내고, 돌아오면 바로 다시 켠다
    page.evaluate("()=>{AndroidBridge.openAppSettings=()=>{window.__set=(window.__set||0)+1}; gps.deny();}")
    label = read(page, '#fishRetry'); page.locator('#fishRetry').click()
    went = page.evaluate('[window.__set,__QA.FOLLOW.on]')
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    check('C24b 권한이 막히면 [위치 권한 설정]이 앱 설정을 열고, 돌아오면 다시 따라간다', label == '위치 권한 설정' and went == [1, False] and page.evaluate('__QA.FOLLOW.on'), [label, went])
    page.close()

    page = open_page(browser, [], errors)
    page.evaluate("""() => {
      window.noTide=true;
      __QA.TIDE.cur=null;
      __QA.TIDE.series.clear();
    }""")
    start_fishing(page)
    page.wait_for_function("document.querySelector('#fishTimeInfo').textContent.includes('받지 못했어요')")
    check('R05a 조석과 바위가 모두 없으면 조석 실패를 잠김 알림의 이유로 표시',
          '조석 예보' in read(page, '#fishTimeInfo') and '잠김 알림이 없어요' in read(page, '#fishSafety')
          and '바위 자료가 없어' not in read(page, '#fishSafety'))
    page.locator('#fishEnd').click()
    page.evaluate("""() => {
      localStorage.setItem('qa:fishingSession',JSON.stringify({
        lat:35.5,lng:127.6,name:'저장된 내륙 출조',started:Date.now(),wasFollowing:false,rock:null
      }));
      localStorage.setItem('qa:alarms',JSON.stringify({'-1':{at:Date.now()+10000},'3':{at:Date.now()+10000}}));
    }""")
    page.reload()
    page.wait_for_function("document.querySelector('#fishTimeInfo').textContent.includes('해안에서 먼')")
    check('R05b 저장된 내륙 출조는 복원되고 예보가 없는 장소임을 표시',
          read(page, '#fishPlace') == '저장된 내륙 출조' and visible(page, '#fishEnd')
          and '해안에서 먼' in read(page, '#fishFlow') and '해안에서 먼' in read(page, '#fishWind')
          and '바위 자료가 없어' not in read(page, '#fishSafety'))
    page.locator('#fishEnd').click()
    check('R05c 내륙 출조 종료가 저장·따라가기·자동 알림을 정리하고 수동 알림을 보존',
          visible(page, '#fishStart') and '삼천포항' in read(page, '#todayPlace') and not visible(page, '#fishResume')
          and page.evaluate("""localStorage.getItem('qa:fishingSession')==='null' && !__QA.FOLLOW.on
            && Object.keys(JSON.parse(localStorage.getItem('qa:alarms'))).join()==='3'"""))
    page.reload()
    check('R05d 종료 뒤 재실행하면 이전에 고른 해안 장소 표시',
          visible(page, '#todayPage') and not visible(page, '#fishPage')
          and '삼천포항' in read(page, '#todayPlace'))
    page.evaluate("localStorage.setItem('qa:dataKey','')")
    page.reload()
    start_fishing(page)
    check('R05e 해안 출조에서 키가 없으면 항목별 이유와 키 입력 동작 표시',
          '인증키' in read(page, '#fishTimeInfo') and '인증키' in read(page, '#fishFlow')
          and '인증키' in read(page, '#fishWind') and visible(page, '#fishKeyOpen'))
    page.locator('#fishKeyOpen').click()
    check('R05f 낚시 중에도 키 입력 동작은 설정에 연결',
          visible(page, '#setPanel') and page.locator('#keyIn').evaluate('(el)=>el===document.activeElement'))
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    page.clock.set_fixed_time(START + timedelta(minutes=31))
    page.evaluate("""() => {
      window.noTide=true;
      __QA.TIDE.cur.ser.at=__QA.TIDE.cur.ser.got=Date.now()-7*3600e3;
    }""")
    start_fishing(page)
    page.evaluate('gps.move(34.925,128.07)')
    check('C25 현재 시각을 포함해도 오래된 조석 자료로 안전 시간을 보여주지 않음',
          read(page, '#fishTime') == '—' and '오래됐어요' in read(page, '#fishTimeInfo')
          and '잠김 알림이 없어요' in read(page, '#fishSafety')
          and '경고가 안 떠요' not in read(page, '#fishLocation'))
    # 2026-12-24: 물 차오름 경고는 오래된 예보로도 뜬다(천문 계산이라 값이 같다). 받은 때를 함께 적는다.
    check('C25b 신호가 없어 예보가 오래돼도 물 차오름 경고는 뜨고 받은 때를 적음',
          visible(page, '#riseWarn') and '7시간 전에 받은' in read(page, '#riseEst'))
    page.locator('#riseOk').click()
    page.evaluate('__QA.TIDE.cur=null')
    tab(page, 'today')
    page.locator('#fishResume').click()
    page.wait_for_function("document.querySelector('#fishTimeInfo').textContent.includes('받지 못했어요')")
    check('C26 조석 예보가 없으면 바위 자료가 있어도 잠김 시각 없음 표시',
          read(page, '#fishTime') == '—' and '조석 예보를 받지 못했어요' in read(page, '#fishTimeInfo')
          and '잠김 알림이 없어요' in read(page, '#fishSafety'))
    check('A1 조석이 없으면 휴대폰 알림 실패와 이유를 표시',
          '폰 알림이 안 울려요' in read(page, '#fishAlertStatus')
          and '조석 예보를 받지 못했어요' in read(page, '#fishAlertStatus'))
    page.locator('#fishEnd').click()
    tab(page, 'map')
    page.evaluate('gps.position={coords:{latitude:34.925,longitude:128.07,accuracy:6}}')
    page.locator('#locBtn').click()
    if not page.evaluate('__QA.FOLLOW.on'):
        page.wait_for_function("__QA.sel()?.name==='내 위치'")
        page.locator('#locBtn').click()
    watch = page.evaluate('__QA.FOLLOW.watch')
    tab(page, 'today')
    start_fishing(page)
    page.locator('#fishEnd').click()
    check('C27 시작 전부터 켜져 있던 따라가기는 출조 종료 후에도 유지',
          watch is not None and page.evaluate(
              '(id)=>__QA.FOLLOW.on && __QA.FOLLOW.watch===id && gps.active.size===1', watch))
    page.close()

    page = open_page(browser, [[*SPOT, 1, -1.2]], errors)
    manual = "JSON.parse(localStorage.getItem('qa:alertSet')||'null')"
    alarms = "JSON.parse(localStorage.getItem('qa:alarms')||'{}')"
    schedule_count = "Number(localStorage.getItem('qa:scheduled'))"
    page.locator('#todayAlert').click()
    page.wait_for_function(manual)
    same_place_manual = page.evaluate(manual)
    page.evaluate("window.notificationPermission='ask'")
    start_fishing(page)
    check('A2 시작 시 한 번 권한을 묻고 거부하면 이유와 알림 없음 표시',
          page.evaluate('permissionRequests') == 1
          and '폰 알림이 안 울려요' in read(page, '#fishAlertStatus')
          and '알림을 허용' in read(page, '#fishAlertStatus')
          and all(int(key) >= 0 for key in page.evaluate(alarms)))
    page.evaluate("notificationPermission='ok'; window.__safetyNotificationsChanged()")
    page.wait_for_function("!document.querySelector('#fishAlertStatus').textContent")
    check('A2b 같은 자리에 직접 켠 같은 시각 알림이 있으면 자동 알림을 겹쳐 걸지 않음',
          page.evaluate(manual) == same_place_manual and all(int(key) >= 0 for key in page.evaluate(alarms)))
    # 자동 예약의 실패·성공은 직접 켠 알림이 없는 상태에서 본다
    tab(page, 'today')
    page.locator('#todayAlert').click()
    check('A2c 직접 켠 알림을 끄면 그 예약만 사라짐', page.evaluate(manual) is None)
    page.evaluate("window.alarmFailure=true; localStorage.setItem('qa:alarms','{}')")
    page.locator('#fishResume').click()
    page.evaluate("window.__safetyNotificationsChanged()")
    same_place_manual = None
    page.wait_for_function("document.querySelector('#fishAlertStatus').textContent.includes('예약하지 못했어요')")
    check('A3 예약 실패 이유를 표시하고 직접 예약을 보존', page.evaluate(manual) == same_place_manual)
    page.evaluate("window.alarmFailure=false; window.__safetyNotificationsChanged()")
    page.wait_for_function(f"{alarms}[-1] && {alarms}[-2]")
    check('A4 권한 허용 뒤 고정한 장소의 만조·바위 알림을 별도 번호로 예약',
          page.evaluate(manual) == same_place_manual
          and '삼천포' in page.evaluate(f"{alarms}[-1].text")
          and not visible(page, '#fishAlertStatus'))
    for lead, expected in [(30, '10:55까지 나오세요.'), (60, '바위 위라면 지금 나오세요.'),
                           (120, '바위 위라면 지금 나오세요.')]:
        page.evaluate("""lead=>{
            const select=document.querySelector('#alertLead');
            select.value=String(lead); select.dispatchEvent(new Event('change'));
        }""", lead)
        page.wait_for_function("""lead=>{
            const rock=JSON.parse(localStorage.getItem('qa:fishingSession')).alarms?.find(x=>x.kind==='rock');
            return rock && rock.ms-rock.deadline===lead*60000;
        }""", arg=lead)
        rock = page.evaluate(f"{alarms}[-2]")
        fish_text = read(page, '#fishSafety')
        tab(page, 'today')
        page.wait_for_function("text=>document.querySelector('#todayRock').textContent.includes(text)",
                               arg=expected)
        today_text = read(page, '#todayRockInfo') + read(page, '#todayRockLeave')
        delay = (rock['at'] - START.timestamp() * 1000) / 1000
        check(f'A{5 + [30, 60, 120].index(lead)} {lead}분 설정에서 안내 문구와 휴대폰 예약 일치',
              expected == fish_text and expected in today_text and expected in rock['text']
              and delay == (1500 if lead == 30 else 5), [fish_text, today_text, delay])
        page.locator('#fishResume').click()
    count_before_reload = page.evaluate(schedule_count)
    page.reload()
    page.wait_for_selector('#fishPage')
    page.wait_for_function("!document.querySelector('#fishAlertStatus').textContent")
    check('A8 앱을 다시 열어도 출조의 같은 알림을 한 번 더 예약하지 않음',
          page.evaluate(schedule_count) == count_before_reload)
    page.evaluate("__QA.select(34.93,128.08,'별도 장소'); (()=>{const t=__QA.sel(),cur=__QA.TIDE.cur,ns=cur&&t?__QA.nearestStation(t.lat,t.lng):null,same=cur&&ns&&cur.st&&cur.st.n===ns.n;return __QA.toggleAlert(t,same?cur:null,()=>__QA.sel()===t);})()")
    page.wait_for_function(f"{manual}?.name==='별도 장소'")
    other_place_manual = page.evaluate(manual)
    page.locator('#fishEnd').click()
    check('A9 끝내면 자동 예약 두 건만 취소하고 다른 장소에서 직접 켠 알림은 보존',
          page.evaluate(manual) == other_place_manual and
          sorted(map(int, page.evaluate(alarms))) == sorted(x['id'] for x in other_place_manual['items']))
    page.close()

    page = browser.new_page(viewport={'width':390, 'height':844})
    downloads = []
    page.on('download', lambda download: downloads.append(download.suggested_filename))
    page.add_init_script("localStorage.setItem('onbSeen','1')")
    page.route('**/leaflet.min.js', lambda route: route.fulfill(path=QA_DIR / 'stub.js',
                                                               content_type='text/javascript'))
    page.goto(APP_URL)
    page.locator('#todayPlace, #todayChoose').filter(visible=True).first.click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.locator('#todayPlacePanel').get_by_role('button', name='삼천포항').first.click()
    start_fishing(page)
    check('A10 웹에서 직접 알림 켜기 안내를 표시하고 일정 파일을 자동으로 받지 않음',
          '예약할 수 없어요' in read(page, '#fishAlertStatus') and not downloads)
    page.close()
    check('Z 페이지 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
