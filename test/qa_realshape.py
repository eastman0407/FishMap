# 실데이터 모양(mock_roms_real.js) 기준 회귀 시험: 확대·축소해도 바다 전체에 흐름이 있는지, 호출 수가 적당한지
import re, io, math, json, sys, urllib.request
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import APP_URL, MOCK_URL, QA_DIR
APP=sys.argv[1] if len(sys.argv)>1 else APP_URL
def proj(lat,lng,z):
    s=256*2**z; return ((lng+180)/360*s,(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*s)
CX,CY=proj(34.92,128.07,15)
def tile(z,x,y):  # 위쪽 육지 띠 + 오른쪽 아래 섬, 나머지 바다
    k=2**(15-z); im=Image.new('RGB',(256,256),(170,211,223)); d=ImageDraw.Draw(im)
    P=lambda gx,gy:((gx/k)-x*256,(gy/k)-y*256)
    d.rectangle([P(CX-40000,CY-40000),P(CX+40000,CY-1500)],fill=(242,239,233))
    d.ellipse([P(CX+300,CY+400),P(CX+900,CY+900)],fill=(242,239,233))
    b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()
stub=(QA_DIR / 'stub.js').read_text(encoding='utf-8')
BRIDGE=r"""window.AndroidBridge={_p:{dataKey:'K',onbSeen:'1'},getPref(k){return this._p[k]||''},setPref(k,v){this._p[k]=v},dropCache(){},clearCache(){},shareText(t){window.__shared=t},
 httpGet(url,id,m){const reply=(c,b)=>setTimeout(()=>window.__nativeCb(id,c,b),3);
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));
  fetch(url.replace('https://apis.data.go.kr/1192136/roms/GetRomsApiService','__QA_MOCK_URL__/roms')).then(r=>r.text().then(t=>reply(r.status,t)));}};"""
calls=lambda:int(urllib.request.urlopen(MOCK_URL+'/calls').read())
urllib.request.urlopen(MOCK_URL+'/reset')
res=[]
def check(n,c,d=''):
    res.append(c); print(('✅' if c else '❌'),n,('— '+str(d)) if d!='' else '')
COV="""(()=>{let w=0,h=0;const th=__QA.tMin()/60;for(let yy=0;yy<10;yy++)for(let xx=0;xx<6;xx++){const x=(xx+.5)*__QA.W()/6,y=(yy+.5)*__QA.H()/10;
  if(!__QA.isWater(x,y))continue;w++;const ll=_map.containerPointToLatLng([x,y]);if(__QA.baseAt(ll.lat,ll.lng,th))h++;}return [h,w];})()"""
with sync_playwright() as p:
    br=launch_chromium(p)
    pg=br.new_page(viewport={'width':411,'height':700}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    # 🔴 E-AE (2026-12-07): 시각을 **오늘 오전 10시**로 고정한다. 페이지를 열기 전에 해야 한다 —
    #   앱의 카드는 `Date.now()`가 아니라 `vNow()`(= 자정 t0 + 시간 막대 tMin)를 보는데
    #   `t0`가 **페이지가 열릴 때 한 번** 정해지기 때문이다(index.html:2102·2112).
    #   · 왜 10시인가: 오늘 승부 시간이 아직 남아 있고(저녁에 추천이 비어 묶음이 멈추던 까닭),
    #     해가 떠 있어 밤낚시 분기에도 안 걸린다.
    #   · 왜 `install()`이 아닌가: `install()`은 타이머까지 가짜로 만들어 흐름선·재생·
    #     ResizeObserver가 멈춘다. **시각만** 고정한다.
    #   · 왜 날짜는 안 박는가: 날짜까지 박으면 음력·물때가 영영 한자리에 멈춰
    #     사리/조금으로 갈리는 판정(qa_rec R5·R11)이 **한쪽만 돌게** 된다. 문제는 날짜가 아니라
    #     **하루 중 시각**이었으므로 오늘 날짜는 그대로 두고 시각만 맞춘다.
    _fix = __import__('datetime').datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
    pg.clock.set_fixed_time(_fix)
    pg.add_init_script(BRIDGE.replace('__QA_MOCK_URL__',MOCK_URL))
    pg.route('**/leaflet.min.js',lambda r:r.fulfill(body=stub,content_type='text/javascript'))
    pg.route('**/lib/leaflet.min.css',lambda r:r.fulfill(body='',content_type='text/css'))
    def ht(r):
        m=re.search(r'/(\d+)/(\d+)/(\d+)\.png',r.request.url)
        if not m: return r.abort()
        r.fulfill(body=tile(*map(int,m.groups())),content_type='image/png',headers={'Access-Control-Allow-Origin':'*'})
    pg.route('**/tile.openstreetmap.org/**',ht)
    pg.goto(APP); pg.wait_for_timeout(1500)
    E=lambda js:pg.evaluate(js)
    def main_tab(tab):
        pg.locator(f'[data-main-tab={tab}]').click()
    def go(z,lat,lng,wait=9000):
        # 안 보이는 지도는 물살을 그리지 않는다(2026-12-25). 사용자가 보는 상태로 재려고 지도 탭을 연다
        if E("document.body.dataset.main")!='map': main_tab('map')
        E(f"_map._z={z};_map._c={{lat:{lat},lng:{lng}}};_map.fire('movestart');_map.fire('moveend')"); pg.wait_for_timeout(wait)
    c0=calls(); go(9,34.85,128.1,15000)
    # 2026-12-06: 15초 **고정 대기**라 예보가 덜 온 채로 재어 28/36 · 34/36 · 26/36으로 흔들렸다.
    #   바닥선(80%)은 그대로 두고, **예보 받기가 끝날 때까지** 기다린 뒤에 잰다.
    for _ in range(60):
        if not E("__QA.RD.loading"): break
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(1000)
    h,w=E(COV); c1=calls()
    check('R1 넓은 화면(9단계) 바다 80% 이상에 흐름', w and h/w>=0.8, f'{h}/{w}곳, 호출 {c1-c0}회')
    check('R2 넓은 화면 호출 수 1,100회 이하', c1-c0<=1100,
          f'{c1-c0}회. 시간 필터 없이 지점별 178시간을 300행씩 받으므로 구조적 바닥은 약 854회다. 실측 1,071회에 약 3%를 뒀다.')
    request_area_ratio=E("""(() => {
        const b=_map.getBounds();
        const cells=__QA.ROMS.plan({s:b.getSouth(),n:b.getNorth(),w:b.getWest(),e:b.getEast()});
        return cells.length ? Math.max(...cells.map(({b}) => (b.e-b.w)*(b.n-b.s)/(0.1**2))) : null;
    })()""")
    check('R9 예보 요청 상자 넓이가 0.1° 칸의 1.2배 이하',
          request_area_ratio is not None and 0<request_area_ratio<=1.2,
          f'{request_area_ratio:.2f}배' if request_area_ratio is not None else '요청 칸 없음')
    go(15,34.86,128.15); h,w=E(COV); c2=calls()
    check('R3 넓게 본 뒤 15단계로 확대해도 바다 90% 이상에 흐름 (실기기 결함 재현)', w and h/w>=0.9, f'{h}/{w}곳, 추가 호출 {c2-c1}회')
    go(12,34.8,128.0); h,w=E(COV); c3=calls()
    check('R4 12단계 바다 90% 이상에 흐름 (띠 모양 잘림 없음)', w and h/w>=0.9, f'{h}/{w}곳, 추가 호출 {c3-c2}회')
    E("_map.panBy(40,30)"); pg.wait_for_timeout(4000); c4=calls()
    check('R5 조금 움직이면 다시 받지 않음(저장 재사용)', c4-c3<=4, f'추가 호출 {c4-c3}회')
    go(15,34.86,128.15,5000); c5=calls()
    check('R6 이미 본 곳 다시 가면 호출 거의 없음', c5-c4<=4, f'추가 호출 {c5-c4}회')
    # R8: 항내 추정 계산이 끝난 곳을 떠났다가 돌아오면 바로 보여야 함 (실기기 지연 보고 11-14)
    import time
    def wait_sim(limit):
        t=time.time()
        while time.time()-t<limit:
            if E("__QA.SIM.on&&__QA.SIM.ready&&__QA.SIM.done"): return time.time()-t
            pg.wait_for_timeout(100)
        return None
    # 2026-12-06: 새 시험 페이지는 항내 추정이 꺼진 채 뜬다. 안 켜고 `SIM.done`을 기다리면 **영원히 안 온다** —
    #   알려진 실패로 등록할 일이 아니라 켜 주면 되는 것이었다(다른 묶음은 전부 켜고 시작한다).
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    go(16,34.898,128.096,500); t1=wait_sim(90)
    go(16,34.918,128.20,500); wait_sim(90)
    go(16,34.898,128.096,0); t0=time.time(); pg.wait_for_timeout(2500)  # 예보 다시 맞춘 뒤까지 포함
    while E("__QA.RD.loading") and time.time()-t0<30: pg.wait_for_timeout(100)
    r=wait_sim(30); t3=None if r is None else r  # 예보 맞춘 뒤 다시 계산하느라 기다린 시간
    check('R8 계산 끝난 곳에 돌아오면 3초 안에 표시 (다시 계산 안 함)', t3 is not None and t3<3, f'처음 {t1 and round(t1,1)}초 → 돌아왔을 때 {t3 and round(t3,1)}초')
    check('R7 스크립트 오류 없음', not errs, errs[:2])
    print(f'총 호출 {calls()}회 (하루 한도 10,000)')
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
