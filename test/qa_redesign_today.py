"""오늘 첫 화면, 기존 도구 연결, 기록 탭, 화면 폭·배율·색 모드 회귀 시험."""
import os
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR


BRIDGE = r"""
window.AndroidBridge = {
  prefs: {onbSeen:'1', theme:'light', tideMode:'hl'},
  getPref(k) { return localStorage.getItem('qa:'+k) ?? this.prefs[k] ?? ''; },
  setPref(k,v) { localStorage.setItem('qa:'+k,v); },
  notifyPrep() { return 'ok'; },
  exactAlarmOk() { return 'yes'; },
  scheduleAlarm(id,at,title) { (window.alarms ??= {})[id]={at,title}; return 'exact'; },
  cancelAlarm(id) { delete window.alarms[id]; },
  cacheGet() { return ''; },
  cachePut() {},
  clearCache() {},
  dropCache() {},
  httpGet(url,id) {
    const q = new URL(url).searchParams, items = [];
    if (url.includes('tideFcstHghLw') && q.get('obsCode')==='DT_0061') {
      const d=q.get('reqDate').replace(/^(....)(..)(..)$/, '$1-$2-$3');
      for(const [time,h,code] of [['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]])
        items.push({obsvtrNm:'삼천포', lat:'34.92', lot:'128.07', predcDt:d+' '+time, predcTdlvVl:h, extrSe:code});
    }
    if (url.includes('getVilageFcst') && !window.noWeather) {
      for(const [category,fcstValue] of [['UUU','4'],['VVV','-3'],['WAV','0.7'],['SKY','1'],['PTY','0']])
        items.push({category,fcstValue,fcstDate:'20261208',fcstTime:'1000'});
    }
    const body=JSON.stringify({response:{header:{resultCode:items.length?'00':'03'},body:{items:{item:items},totalCount:items.length}}});
    const delay=url.includes('tideFcstHghLw')||url.includes('getVilageFcst')?window.forecastDelay:0;
    setTimeout(()=>window.__nativeCb(id,200,body),delay||10);
  }
};
if (KEYED) {
  AndroidBridge.prefs.todayPlaceV1=JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'});
  AndroidBridge.prefs.dataKey='test';
  AndroidBridge.prefs.tideSt2=JSON.stringify([
    {c:'DT_0061',n:'삼천포',la:34.92,lo:128.07},
    {c:'DT_0005',n:'부산',la:35.10,lo:129.03}
  ]);
}
"""

results = []


def check(label, condition, detail=''):
    results.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def page_for(browser, keyed, fresh=False):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul',
                            is_mobile=True, device_scale_factor=1, has_touch=True, reduced_motion='reduce')
    page.set_default_timeout(6000)
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-08T10:00:00+09:00'))
    page.add_init_script(BRIDGE.replace('KEYED', 'true' if keyed else 'false'))
    stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
    if fresh:
        stub = stub.replace('_z:16,_c:{lat:34.92,lng:128.07}', '_z:7,_c:{lat:35.5,lng:127.6}')
        page.add_init_script("""Object.defineProperty(navigator,'geolocation',{value:{
          getCurrentPosition(ok) { ok({coords:{latitude:34.925,longitude:128.07,accuracy:6}}); }
        }});""")
    page.route('**/leaflet.min.js', lambda r: r.fulfill(body=stub, content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.route('**/rocks.json', lambda r: r.fulfill(json=[[34.92, 128.07, 1, -1.2]]))
    page.goto(APP_URL)
    return page


def back(page):
    return page.evaluate('window.__onBack()')


def active(page):
    return page.locator('.mainNav [aria-current=page]').inner_text()


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = page_for(browser, False, fresh=True)
    check('E1 저장한 포인트가 없는 새 설치는 장소 찾기 표시',
          page.get_by_role('heading', name='낚시할 곳을 골라 주세요').is_visible()
          and page.locator('#todayChoose').is_visible() and not page.locator('#fishStart').is_visible()
          and not page.locator('#todayForecast').is_visible())
    page.locator('#fishStart').evaluate('(button)=>button.click()')
    check('E2 포인트가 없으면 시작을 호출해도 출조 저장과 낚시 화면 진입을 막음',
          active(page) == '오늘' and page.evaluate("localStorage.getItem('qa:fishingSession')") is None)
    for scale in ('m', 'l'):
        for width in (360, 390, 411):
            page.set_viewport_size({'width': width, 'height': 844})
            page.locator('#todaySettings').click()
            page.locator(f'#fontSeg [data-fs={scale}]').evaluate('(button)=>button.click()')
            back(page)
            for theme in ('light', 'dark', 'night'):
                page.evaluate('(theme)=>__QA.setTheme(theme)', theme)
                sizes = page.evaluate("""() => {
                  const page=document.querySelector('#todayPage');
                  const buttons=[...page.querySelectorAll('button')].filter(el=>el.getClientRects().length);
                  return [page.scrollWidth-page.clientWidth, Math.min(...buttons.map(e=>e.offsetHeight)),
                    Math.max(...buttons.map(e=>e.scrollWidth-e.clientWidth)),
                    document.querySelector('.mainNav').getBoundingClientRect().top-page.getBoundingClientRect().bottom];
                }""")
                check(f'E{width} {scale} {theme} 넘침·탭 겹침 없음, 터치 44px',
                      sizes[0] == sizes[2] == sizes[3] == 0 and sizes[1] >= 44, sizes)
    page.locator('#todayKeyOpen').click()
    check('E3 인증키 안내에서 연결 설정을 열고 바로 입력칸에 초점',
          page.locator('#todayKey').get_by_text('인증키를 넣어야 예보가 나와요', exact=True).is_visible()
          and page.locator('#grpKey').get_attribute('open') is not None
          and page.locator('#keyIn').evaluate('(el)=>el===document.activeElement') and back(page))
    page.locator('#todayChoose').click()
    check('E4 첫 화면의 자리 고르기와 뒤로가기 초점 복귀', page.locator('#todayPlacePanel').is_visible()
          and back(page) and page.locator('#todayChoose').evaluate('(el)=>el===document.activeElement'))
    page.locator('#todayChoose').click()
    page.locator('#todayPlaceSearch').click()
    page.wait_for_function("document.activeElement.id==='q'")
    check('E5 지역 이름 찾기는 기존 지도 검색으로 연결', active(page) == '지도')
    page.locator('[data-main-tab=today]').click()
    page.locator('#todayChoose').click()
    page.locator('#todayPlaces').get_by_role('button', name='내 위치로', exact=True).click()
    page.wait_for_function("__QA.sel()?.name==='내 위치'")
    page.locator('[data-main-tab=today]').click()
    check('E6 내 위치로 찾은 해안 장소를 다음 실행에도 복원',
          '앞바다' in page.locator('#todayPlace').inner_text()
          and page.evaluate("JSON.parse(localStorage.getItem('qa:todayPlaceV1')).lat") == 34.925)
    page.reload()
    page.evaluate('_map.flyTo([34.9251,128.0701],12)')
    page.wait_for_function("document.querySelector('#todayKey') && !document.querySelector('#todayKey').hidden")  # 제목 옆 '조석 예보' 딱지가 '이번 주 보기' 단추로 바뀌어, 키 없음 안내 줄이 보일 때까지 기다린다
    check('E6a 다시 켠 뒤 지도 가운데가 달라도 저장한 장소 이름 유지',
          '앞바다' in page.locator('#todayPlace').inner_text())
    check('A1 시작 탭은 오늘, 탭 순서와 지도 숨김', active(page) == '오늘'
          and page.locator('.mainNav button').all_inner_texts() == ['오늘', '지도', '기록']
          and not page.locator('.app').is_visible()
          and page.locator('#nowRec').is_visible())
    check('A2 키 없이 이유가 보이고 예시 숫자가 없으며 낚시 시작 가능',
          '공공데이터 키' in page.locator('#todayWhy').inner_text()
          and not page.locator('#todayHours').is_visible()
          and not page.locator('#todayWinScore').is_visible()
          and page.get_by_role('button', name='낚시 시작하기').is_visible())
    page.locator('#todayTide').click()
    check('A3 키 없는 조석 줄에서 설정을 열고 뒤로 닫음', page.locator('#setPanel').is_visible()
          and back(page) and not page.locator('#setPanel').is_visible() and active(page) == '오늘')
    page.close()

    page = page_for(browser, True)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.wait_for_selector('#todayCurve polyline')
    page.wait_for_function("document.querySelector('#todayWave').textContent==='0.7 m'")
    page.evaluate("""() => {
      const {lat,lng}=__QA.map.getCenter();
      __QA.setRealData({times:[Date.now(),Date.now()+3600000],points:[
        {lat,lon:lng,u:[0,0],v:[0,0],w:[16.3,16.3]},
        {lat:lat+0.001,lon:lng,u:[0,0],v:[0,0],w:[16.3,16.3]}
      ]});
      __QA.setT(600);
    }""")
    page.wait_for_function("document.querySelector('#todayTemp').textContent==='16.3 ℃'")
    check('A4 첫 남은 시간과 오늘 극치가 원자료 시각·높이와 일치',
          page.get_by_role('heading', name='오늘의 승부시간', level=1, exact=True).is_visible()
          and page.locator('.todayHero h1').all_inner_texts() == ['오늘의 승부시간']
          and page.locator('#todayHours').inner_text() == '07:30–10:30'
          and '바위 높이' in page.locator('#todayCurve figcaption').inner_text()
          and page.locator('#todayCurve .bandText, #todayCurve .bandHatch').count() == 2
          and page.locator('.todayExtremes strong').all_inner_texts() == [
              '만조 03:00', '간조 09:00', '만조 15:00', '간조 21:00']
          and page.locator('.todayExtremes .todayNote').all_inner_texts() == [
              '3.00 m', '0.30 m', '2.90 m', '0.40 m'])
    check('A4a 유속 자료가 없으면 점수 대신 자료 상태 표시',
          page.locator('#todayWinScore').is_visible()
          and '유속 예보' in page.locator('#todayWinScore').inner_text()
          and '점' not in page.locator('#todayWinScore').inner_text())
    faint = page.evaluate("()=>{let o=1; for(let x=document.querySelector('#todayWinScoreText');x;x=x.parentElement)o*=+getComputedStyle(x).opacity; return o}")
    check('유속 예보를 못 받았다는 글은 못 눌러도 흐리지 않다', faint == 1, faint)
    badge = page.evaluate("()=>{const e=document.querySelector('.samplebadge'), good=document.createElement('i'); good.style.color='var(--status-good)'; document.body.append(good); const r=[e.textContent,getComputedStyle(e).color,getComputedStyle(good).color]; good.remove(); return r}")
    check('지도 딱지는 실제 값이 없으면 초록이 아니다', badge[0] == '실제' or badge[1] != badge[2], badge)
    page.wait_for_selector('#todayRock')
    set_win_forecast = """speeds => {
      const {map,ROMS,setT} = __QA, {lat,lng:lon} = map.getCenter();
      const items = ['08:15','09:00','09:45'].map((time,i)=>({
        lat,lon,dir:90,speed:speeds[i]/1.9438,time:'2026-12-08T'+time+':00+09:00'
      }));
      const b = {s:lat-0.01,n:lat+0.01,w:lon-0.01,e:lon+0.01};
      const key = 'p66_'+Math.floor(lon/0.1)+'_'+Math.floor(lat/0.1);
      ROMS.mem.set(key,{items,b,run:ROMS.run});
      setT(600);
    }"""
    score_badge = page.locator('#todayWinScore')
    # r27: 점수 배율 125→110, 중간 물때·약한 유속 보정으로 값이 바뀜(27→16, 49→43, 31→27)
    for speeds, score in [([0, 0, 0], 16), ([0.15, 0.225, 0.3], 43)]:
        page.evaluate(set_win_forecast, speeds)
        expect(score_badge).to_have_text(f'이 자리 {score}점' + ('' if any(speeds) else ' · 물 멈춤'))
        check(f'A4b 승부시간의 이 자리 {score}점과 조석 구간 표시',
              score_badge.is_visible() and page.locator('#todayHours').inner_text() == '07:30–10:30')
    page.evaluate("() => {__QA.WX.data.wav.fill(2.6); __QA.setT(600);}")
    expect(score_badge).to_have_text('이 자리 27점')
    check('A4c 이 자리는 같은 유속에서 파고 감점 반영', score_badge.is_visible())
    # 2026-12-10 점수 근거(초안 3): 딱지를 누르면 다섯 항목·감점이 펼쳐지고, 합이 보이는 점수와 같다.
    score_badge.click()
    box = page.locator('#todayScoreBox')
    expect(box).to_be_visible()
    parts = page.evaluate("""() => {
      const box=document.querySelector('#todayScoreBox'), btn=document.querySelector('#todayWinScore');
      const rows=[...box.querySelectorAll('.scoreRow')].map(r=>[r.querySelector('b').textContent,
        r.querySelector('.pt').textContent.trim()]);
      const r=btn.getBoundingClientRect(), hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
      return {rows, expanded:btn.getAttribute('aria-expanded'), text:btn.textContent,
        overflow:box.scrollWidth-box.clientWidth, hit:btn.contains(hit)};
    }""")
    names=[n for n,_ in parts['rows']]
    words=[v for _,v in parts['rows']]
    check('A4c2 점수 딱지를 누르면 항목별 근거가 숫자 없이 5단계 말(나쁨~아주 좋음)로 보임, 합계는 점수 딱지에 그대로',
          names[:5]==['유속이 알맞음','주변 암초','오늘 물때와 맞음','물골','수온'] and '파도·바람·비 감점' in names
          and all(w in ('나쁨','아쉬움','보통','좋음','아주 좋음','도움','없음') for w in words)
          and parts['expanded']=='true' and '이 자리 27점' in parts['text']
          and parts['overflow']==0 and parts['hit'], parts)
    score_badge.click()
    expect(box).to_be_hidden()
    check('A4c3 다시 누르면 접힘', score_badge.get_attribute('aria-expanded')=='false')
    page.evaluate("() => {__QA.WX.data.wav.fill(0.7); __QA.setT(600);}")
    expect(score_badge).to_have_text('이 자리 43점')
    check('A4c1 일부 점수만 있어도 진행 중인 승부를 표시',
          page.locator('#todayBestLabel').inner_text() == '지금 승부')
    # r28: 감점이 없고 날씨 자료가 있으면 점수 근거에 '파도·바람·비 양호' 한 줄(점수 합에는 안 들어감)
    score_badge.click()
    expect(box).to_be_visible()
    wx_line = page.locator('#todayScoreBox .wxLine')
    check('A4c4 감점 없고 날씨 자료가 있으면 점수 근거에 "파도·바람·비 양호" 한 줄',
          wx_line.count() == 1 and '파도·바람·비' in wx_line.inner_text() and '양호' in wx_line.inner_text(), wx_line.all_inner_texts())
    score_badge.click()
    page.evaluate("""() => {
      const {map, ROMS, setT}=__QA, {lat,lng:lon}=map.getCenter();
      const key='p66_'+Math.floor(lon/0.1)+'_'+Math.floor(lat/0.1);
      const tile=ROMS.mem.get(key);
      const make=(time,speed)=>({lat,lon,dir:90,speed:speed/1.9438,time:'2026-12-08T'+time+':00+09:00'});
      tile.items=[...['02:15','03:00','03:45'].map(t=>make(t,0.65)),...tile.items,
        ...['14:15','15:00','15:45'].map(t=>make(t,0.26)),...['20:15','21:00','21:45'].map(t=>make(t,0))];
      delete tile.field;
      setT(600);
    }""")
    expect(page.locator('#todayHours')).to_have_text('13:30–16:30')
    expect(page.locator('#todayBestLabel')).to_have_text('남은 시간 중 최고 점수')
    check('A4d 지난 고득점은 제외하고 남은 최고점을 강조, 지난 구간은 맨 아래',
          page.locator('#todayOptions li strong').all_inner_texts() == [
              '07:30–10:30', '19:30–22:30', '01:30–04:30']
          and int(page.locator('#todayOptions li > span:last-child').last.inner_text().rstrip('점'))
              > int(re.search(r'(\d+)점',score_badge.inner_text()).group(1))
          and page.locator('#todayOptions li .todayNote').all_inner_texts() == [
              '간조 전후', '간조 전후', '만조 전후 · 지남'])
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-08T23:00:00+09:00'))
    page.evaluate('__QA.setT(600)')
    expect(page.locator('#todayWhy')).to_have_text('오늘 승부시간이 모두 지났어요.')
    check('A4e 모든 구간이 지나면 강조와 점수 배지를 숨기고 구간 목록을 유지',
          not page.locator('#todayHours').is_visible() and not score_badge.is_visible()
          and not page.locator('#todayBestLabel').is_visible()
          and page.locator('#todayOptions li').count()==4)
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-08T10:00:00+09:00'))
    page.evaluate('__QA.setT(600)')
    expect(page.locator('#todayHours')).to_have_text('13:30–16:30')
    check('A5 바람·파도·수온에 기존 자료가 표시됨',
          '5.0m/s' in page.locator('#todayWind').inner_text()
          and page.locator('#todayWave').inner_text() == '0.7 m'
          and page.locator('#todayTemp').inner_text() == '16.3 ℃'
          and page.locator('#todayCurve + .todayWeather').count()==1 and page.locator('.todayHero + #todayOptions').count()==1)
    page.locator('#todayTide').click()
    check('A6 기존 조석표가 같은 관측소와 다음 만조를 열고 뒤로 닫힘',
          page.locator('#todayNext').inner_text() == '삼천포 기준'
          and '삼천포' in page.locator('#tideTitle').inner_text()
          and '만조 15:00' in page.locator('#tideList .next').inner_text()
          and back(page) and not page.locator('#tidePanel').is_visible())
    page.wait_for_selector('#todayRock')
    page.locator('#todayAlert').click()
    page.wait_for_function("document.querySelector('#todayAlert').getAttribute('aria-pressed')==='true'")
    check('A7 기존 안전 알림이 만조와 바위 잠김을 예약', page.evaluate(
        "Object.values(alarms).some(a=>a.title.includes('바위 잠김')) && Object.values(alarms).some(a=>a.title.includes('만조'))"))
    page.locator('#todayAlert').click()
    check('A8 같은 버튼으로 예약을 취소', page.evaluate('Object.keys(alarms).length===0'))
    page.locator('#todayPlan').click()
    check('A9 다른 날은 기존 날짜별과 같은 기준을 열고 뒤로 닫힘',
          page.locator('.ptabs [data-tab=plan]').get_attribute('aria-selected') == 'true'
          and page.locator('#planBase').input_value() == 'today' and back(page))
    plan=page.locator('#todayPlan')
    check('A10 출조 도우미 버튼이 오늘 추천 제목 옆에 있고 3주 달력 버튼·자세히 버튼은 없음',
          plan.inner_text().startswith('출조 도우미')
          and plan.evaluate('e=>e.previousElementSibling.id==="todayRecTitle"&&e.getBoundingClientRect().height>=44')
          and page.locator('#todayRec,#nowSeg,#forecastContext,#nowRec [data-go],#nowRec [data-fit-today],.todayActions #todayPlan').count()==0)
    check('A10a 지도 보기는 이번 주 보기 왼쪽, 지금 물때는 제목줄 아래 한 줄',
          page.locator('#todayOpenMap').inner_text()=='지도 보기'
          and page.evaluate("document.querySelector('#todayOpenMap').nextElementSibling.id==='todayWeek'")
          and page.locator('#todayTide').inner_text().startswith('지금 물때:'))

    page.locator('[data-main-tab=map]').click()
    page.evaluate("""() => {
      _map.flyTo([35.62,129.45],12);
      const grid=__QA.kmaGrid(35.62,129.45);
      __QA.WX.data={grid,times:[Date.now()],wav:[2.8],pcp:[0],sky:[1],pty:[0]};
      __QA.TIDE.cur=null;
    }""")
    page.locator('[data-main-tab=today]').click()
    expect(page.locator('#todayNext')).to_have_text('삼천포 기준')
    expect(page.locator('#todayWave')).to_have_text('0.7 m')
    check('A10b 지도 밖에서도 저장 포인트의 조석·파고·바위·추천을 확인',
          page.locator('#todayRock').is_visible() and not page.locator('#todayWxWarning').is_visible()
          and page.evaluate("__QA.nowRecQ().la===34.92&&__QA.map.getCenter().lat>35"))
    page.locator('#todayOpenMap').click()
    page.locator('[data-main-tab=today]').click()

    shot_dir = os.environ.get('R01_SHOTS')
    for scale in ('m', 'l'):
        for width in (360, 390, 411):
            page.set_viewport_size({'width': width, 'height': 844})
            page.locator('#todaySettings').click()
            page.locator(f'#fontSeg [data-fs={scale}]').evaluate('(button)=>button.click()')
            back(page)
            for theme in ('light', 'dark', 'night'):
                page.evaluate('(theme)=>__QA.setTheme(theme)', theme)
                sizes = page.evaluate(r"""() => {
                  const page=document.querySelector('#todayPage');
                  const nav=document.querySelector('.mainNav');
                  const nodes=[...page.querySelectorAll('button, .todayWeather dd, .todayExtremes li, #todayHours, #todayWinScore'),...nav.querySelectorAll('button')];
                  const shown=nodes.filter(el=>el.getClientRects().length);
                  const canvas=document.createElement('canvas');
                  canvas.width=canvas.height=1;
                  const ctx=canvas.getContext('2d',{willReadFrequently:true});
                  const luminance=()=>[...ctx.getImageData(0,0,1,1).data].slice(0,3).map(v=>{
                    const x=v/255;
                    return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;
                  }).reduce((sum,v,i)=>sum+v*[0.2126,0.7152,0.0722][i],0);
                  const contrast=el=>{
                    const fills=[];
                    for(let box=el;box;box=box.parentElement)fills.push(getComputedStyle(box).backgroundColor);
                    for(const fill of ['#fff',...fills.reverse()]){
                      ctx.fillStyle=fill;
                      ctx.fillRect(0,0,1,1);
                    }
                    const bg=luminance();
                    ctx.fillStyle=getComputedStyle(el).color;
                    ctx.fillRect(0,0,1,1);
                    const fg=luminance();
                    return [(Math.max(fg,bg)+0.05)/(Math.min(fg,bg)+0.05),
                      el.id||el.className||el.tagName,el.textContent.trim().slice(0,25)];
                  };
                  const text=[page,nav].flatMap(root=>{
                    const nodes=document.createTreeWalker(root,NodeFilter.SHOW_TEXT), parents=new Set();
                    for(let n;n=nodes.nextNode();){
                      const el=n.parentElement;
                      if(n.textContent.trim()&&!el.closest('svg,.srOnly')&&el.getClientRects().length
                          &&el.checkVisibility({visibilityProperty:true}))parents.add(el);
                    }
                    return [...parents];
                  });
                  const worst=text.map(contrast).sort((a,b)=>a[0]-b[0])[0];
                  return [page.scrollWidth-page.clientWidth,
                    Math.max(...shown.map(el=>el.scrollWidth-el.clientWidth)),
                    Math.min(...shown.filter(el=>el.tagName==='BUTTON').map(el=>Math.min(el.offsetWidth,el.offsetHeight))),
                    nav.getBoundingClientRect().top-page.getBoundingClientRect().bottom,
                    document.documentElement.dataset.theme, worst,
                    Number(getComputedStyle(document.documentElement).getPropertyValue('--fs'))];
                }""")
                check(f'L{width} {scale} {theme} 가로 넘침·탭 겹침 없음, 터치 44px, 글자 대비 4.5:1',
                      sizes[0] == 0 and sizes[1] == 0 and sizes[2] >= 44 and sizes[3] == 0
                      and sizes[4] == theme and sizes[5][0] >= 4.5
                      and sizes[6] == (1.3 if scale=='l' else 1), sizes)
                row_fit = page.evaluate("""() => {
                  const t=document.querySelector('#todayTitle').getBoundingClientRect(),
                    m=document.querySelector('#todayOpenMap').getBoundingClientRect(),
                    w=document.querySelector('#todayWeek').getBoundingClientRect(),
                    tide=document.querySelector('#todayTide').getBoundingClientRect();
                  const one=Math.abs((t.top+t.bottom)/2-(m.top+m.bottom)/2)<=3&&Math.abs(m.top-w.top)<1;
                  return [one, m.right<=w.left, tide.top-Math.max(m.bottom,w.bottom), tide.height];
                }""")
                check(f'G{width} {scale} {theme} 제목·지도 보기·이번 주 보기 한 줄, 물때 줄 아래 간격 일정',
                      (row_fit[0] or scale == 'l') and row_fit[1] and 0 < row_fit[2] <= 16 and row_fit[3] >= 44, row_fit)
                viewport = page.evaluate("""() => {
                  const page=document.querySelector('#todayPage');
                  page.scrollTop=0;
                  return [document.querySelector('#todayRock').getBoundingClientRect().bottom,
                          document.querySelector('.mainNav').getBoundingClientRect().top];
                }""")
                check(f'S{width} {scale} {theme} 바위 잠김 카드와 알림 버튼이 첫 화면에 보임',
                      0 < viewport[0] <= viewport[1], viewport)
                if shot_dir and width == 390 and theme == 'light':
                    page.locator('#todayPage').evaluate('(el)=>el.scrollTop=0')
                    page.evaluate("document.querySelector('#toast').style.display='none'")
                    page.screenshot(path=Path(shot_dir) / ('실제_오늘_390.png' if scale == 'm' else '실제_오늘_130.png'))

    page.locator('#todayPlace').click()
    check('A11 장소 목록과 뒤로가기 뒤 초점 복귀',
          page.get_by_text('주요 항구 20곳', exact=True).is_visible()
          and not page.get_by_role('button', name='부산 기장 대변항').is_visible() and back(page)
          and page.locator('#todayPlace').evaluate('(el)=>el===document.activeElement'))
    page.evaluate('window.noWeather=true; window.forecastDelay=700')
    page.locator('#todayPlace').click()
    page.get_by_text('주요 항구 20곳', exact=True).click()
    page.get_by_role('button', name='부산 기장 대변항').click()
    page.wait_for_function("document.querySelector('#todayPlace').textContent.includes('부산')")
    check('A12 새 장소에 이전 조석·날씨·바위 수치가 남지 않음',
          '시각' in page.locator('#todayRock').inner_text() and not re.search(r'\d', page.locator('#todayRock').inner_text())
          and not page.locator('#todayCurve polyline').is_visible()
          and not page.locator('#todayWinScore').is_visible()
          and '0.7' not in page.locator('#todayWave').inner_text()
          and '삼천포' not in page.locator('#todayNext').inner_text())
    page.wait_for_function("document.querySelector('#todayWind').textContent==='확인 중'")
    check('E8 조석·바람 요청을 기다리는 동안 받는 중으로 표시',
          '받는 중' in page.locator('#todayNext').inner_text())
    page.wait_for_function("""document.querySelector('#todayNext').textContent.includes('받지 못함')
        && document.querySelector('#todayWind').textContent==='못 받음'""")
    check('E9 조석·바람 요청이 끝나면 받지 못한 이유 표시',
          '받지 못했어요' in page.locator('#todayWhy').inner_text())
    rec_visible = page.locator('#nowRec').is_visible()
    page.locator('[data-main-tab=map]').click()
    check('A13 오늘 추천에서 지도로 이동해도 선택한 자리 유지',
          rec_visible and active(page) == '지도'
          and '부산 기장 대변항' in page.locator('#fcName').inner_text())
    check('A14 지도 뒤로가기는 자리부터 닫고 오늘로 이동',
          back(page) and active(page) == '지도' and back(page) and active(page) == '오늘' and not back(page))
    page.locator('[data-main-tab=map]').click()
    page.evaluate('_map.flyTo([35.5,127.6],12)')
    page.locator('[data-main-tab=today]').click()
    check('E7 지도가 내륙이어도 저장한 해안 포인트에서 시작 가능',
          page.locator('#todayPlaceName').inner_text() == '부산 기장 대변항' and page.locator('#fishStart').is_visible()
          and not page.locator('#todayFind').is_visible()
          and page.evaluate("JSON.parse(localStorage.getItem('qa:todayPlaceV1')).name") == '부산 기장 대변항')

    page.evaluate("""__QA.saveLog([{t:Date.now(),lat:34.92,lng:128.07,name:'기록한 자리'}])""")
    page.locator('[data-main-tab=record]').click()
    check('A15 기록 탭에서 기존 기록, 통계, 내보내기·가져오기를 사용',
          active(page) == '기록' and page.locator('#recordPage #logList').get_by_text('기록한 자리', exact=False).is_visible()
          and page.locator('#dataMove').is_visible() and not page.locator('#recordPage #logMng').count()
          and page.locator('#recordPage #catchStats').count() == 1)
    page.locator('#dataMove').click()
    check('A15b 데이터 옮기기 시트에서 저장하기·불러오기 사용',
          page.locator('#movePanel #logCsv').is_visible() and page.locator('#movePanel #logImp').is_visible())
    page.locator('#moveClose').click()
    page.locator('#logList>li [data-more]').click()
    page.locator('#logList [data-go]').click()
    card_title = page.locator('#fcName .fc-title')
    expect(card_title).to_be_visible()
    expect(card_title).to_have_text('기록한 자리')
    from_log_tab, from_log_name = active(page), card_title.inner_text()
    from_log = from_log_tab == '지도' and '기록한 자리' in from_log_name
    page.locator('[data-main-tab=record]').click()
    returned=back(page)
    check('A16 기록 자리에서 지도로 이동하고 뒤로 기록 탭을 닫을 수 있음',
          from_log and returned and active(page) == '오늘', [from_log_tab,from_log_name,returned,active(page)])
    check('A17 페이지 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
