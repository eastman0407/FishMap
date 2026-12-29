"""통신이 없는 곳 (2026-12-28): 앞서 받은 바람·파고를 발표 시각과 함께 보이기, 출조 전 예보 받아 두기, 앱을 다시 켜도 그대로."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
# 앱의 저장 방식 흉내: 받은 답을 주소마다 남기고, 끊기면(window 이름 아닌 localStorage) 남은 것만 돌려준다
NET = """()=>{const w=()=>{const B=window.AndroidBridge; if(!B?.httpGet||B._net)return; const get=B.httpGet.bind(B); B._net=1; const M=window.__M=JSON.parse(localStorage.getItem('qa:net')||'{}'), cbs={};
  const old=window.__nativeCb; let cur=old; Object.defineProperty(window,'__nativeCb',{configurable:true,get:()=>(id,c,b)=>{const u=cbs[id]; if(u&&c===200){M[u]=[Date.now(),b]; delete cbs[id];} return cur(id,c,b);},set:f=>{cur=f;}});
  B.httpGet=(u,id,m)=>{const off=localStorage.getItem('qa:off'), h=M[u], age=h?Math.round((Date.now()-h[0])/60000):0;
    if(h&&m>0&&age<m)return setTimeout(()=>cur(id,2000000+age,h[1]),2);
    if(off)return setTimeout(()=>h?cur(id,1000+Math.max(1,age),h[1]):cur(id,-1,'x'),2);
    cbs[id]=u;
    if(u.includes('getVilageFcst')){const item=[], H=3600e3, t=Math.floor(Date.now()/H)*H; for(let k=-1;k<60;k++){const d=new Date(t+k*H+9*H).toISOString(); for(const [category,fcstValue] of [['UUU','4'],['VVV','-3'],['WAV','0.7']])item.push({category,fcstValue,fcstDate:d.slice(0,10).replaceAll('-',''),fcstTime:d.slice(11,13)+'00'});}
      return setTimeout(()=>window.__nativeCb(id,200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item},totalCount:item.length}}})),3);}
    return get(u,id,m);};}; w(); }"""
SAVE = "()=>localStorage.setItem('qa:net',JSON.stringify(window.__M))"

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    page.set_viewport_size({'width': 320, 'height': 760})
    page.add_init_script('(' + NET + ')()'); page.reload(); page.wait_for_selector('#todayCurve polyline')
    page.wait_for_function("()=>/m\\/s/.test(document.querySelector('#todayWind').textContent)")
    wind = read(page, '#todayWind'); wave = read(page, '#todayWave')
    check('A1 새 발표를 받은 동안에는 발표 시각을 덧붙이지 않는다', not visible(page, '#todayWxOld'), [wind, wave])
    page.locator('#todayPrep').click()
    page.wait_for_selector('#todayPrepOut dl', timeout=60000); t = read(page, '#todayPrepOut')
    check('B1 미리 받으면 자료마다 언제까지인지 알려 준다', '조석' in t and __import__('re').search(r'\d+/\d+\(.\) 밤까지', t) and '모레' not in t and '유속' in t and '바람·파도' in t and '못 받았어요' not in t, t)
    r = page.evaluate("()=>{const e=document.querySelector('#todayPrep').getBoundingClientRect(),p=document.querySelector('#todayPrepOut'); return [e.height>=44,p.scrollWidth<=p.clientWidth+1,document.documentElement.scrollWidth<=innerWidth];}")
    check('B2 320px에서도 넘치지 않는다', r == [True, True, True], r)
    page.locator('[data-help=prep]').click(); page.wait_for_timeout(200)
    check('B3 도움말이 지도 그림은 안 보일 수 있다고 말한다', page.get_by_text('지도 그림은 안 보일 수 있어요.').is_visible())
    page.keyboard.press('Escape'); page.wait_for_timeout(200)
    # 일곱 시간 뒤 통신 없이 앱을 새로 켠다: 발표 회차가 두 번 바뀌었다
    page.evaluate(SAVE); page.evaluate("()=>localStorage.setItem('qa:off','1')"); page.context.set_offline(False)
    page.clock.set_fixed_time(START + timedelta(hours=7)); page.reload(); page.wait_for_selector('#todayCurve polyline')
    page.wait_for_timeout(2500); w = read(page, '#todayWind'); o = page.locator('#todayWxOld').inner_text()
    check('C1 통신 없이 다시 켜도 바람·파도가 나온다', 'm/s' in w and ' m' in read(page, '#todayWave'), [w, read(page, '#todayWave')])
    check('C2 언제 나온 예보인지 함께 말한다', '발표예요' in o and visible(page, '#todayWxOld'), o)
    start_fishing(page); page.wait_for_timeout(1500)
    check('C3 낚시 중 화면도 같다', 'm/s' in read(page, '#fishWind') and '발표' in read(page, '#fishWindOld'), [read(page, '#fishWind'), page.locator('#fishWindOld').inner_text()])
    page.locator('#fishEnd').click(); page.wait_for_timeout(300)
    # 늦게 끝난 앞 발표가 기억한 최신 발표를 되감지 않는다
    k = page.evaluate("()=>Object.entries(JSON.parse(localStorage.getItem('qa:windBase')))[0]")
    check('D1 칸마다 마지막으로 받은 발표를 적어 둔다', len(k[1]) == 12 and k[1].endswith('00'), k)
    # 예보가 끝난 뒤(나흘)에는 옛 값을 쓰지 않는다
    page.clock.set_fixed_time(START + timedelta(days=4)); page.reload(); page.wait_for_timeout(3000)
    check('C4 예보가 끝난 뒤에는 옛 바람을 보이지 않는다', 'm/s' not in page.locator('#todayWind').inner_text(), page.locator('#todayWind').inner_text())
    page.locator('#todayPrep').click(); page.wait_for_function("()=>!document.querySelector('#todayPrep').disabled", timeout=60000); t = page.evaluate(TOAST)
    check('C5 통신 없이 누르면 못 받았다고 말한다', '받지 못했어요' in t or '일부만' in t, t)
    check('Z 화면 오류 없음', not errors, errors[:3])
    page.close(); browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
