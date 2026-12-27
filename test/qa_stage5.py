# 5단계 시험: 낚시 기준 고정 색 + 확대 시 계산 줄이기(멈춘 뒤 시작·대략 표시·이어서 계산·폰 저장) (build-23)
import sys, time, statistics as S
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py',encoding='utf-8').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    main_tab('map')
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None
    # 이전 단위로 바꿔도 색 경계는 같은 물리량을 가리킨다.
    check('기본 표시 단위 m/s', E("document.querySelector('#legendTicks').textContent.endsWith('1.03+')"))
    def choose_unit(unit):
        pg.eval_on_selector('#currentDisplayUnit', "(select,unit)=>{select.value=unit;select.dispatchEvent(new Event('change'))}", unit)
    choose_unit('km/h')
    check('km/h로 전환해도 같은 2노트 경계', E("document.querySelector('#redKn').value==='3.7' && __QA.bucket(2)===6"))
    choose_unit('kn')
    # ── 색 ──
    b=E("[__QA.bucket(0.29),__QA.bucket(0.59),__QA.bucket(0.99),__QA.bucket(1.39),__QA.bucket(1.69),__QA.bucket(1.99),__QA.bucket(2.0),__QA.bucket(3.5)]")
    check('K1 고정 7단계, 2.0노트부터 빨강(마지막 색)', b==[0,1,2,3,4,5,6,6], b)
    # 2026-12-07 build-131: 큰 글씨에서 접히던 범례를 제목과 색 설명 두 줄로 나눴다.
    pg.locator('#legendToggle').click()
    legends={}
    for theme in ('dark','night'):
        pg.evaluate("theme=>__QA.setTheme(theme)", theme)
        legends[theme]=E("""(() => {
            const title=document.querySelector('#legendTitle'), hint=document.querySelector('#legendHint');
            const ticks=[...document.querySelectorAll('#legendTicks > span')];
            const bands=[...document.querySelectorAll('#legendBar > span')];
            const visible=e=>!!e && e.checkVisibility({visibilityProperty:true,opacityProperty:true})
                && e.getBoundingClientRect().width>0 && e.getBoundingClientRect().height>0;
            return {title:title?.textContent, hint:hint?.textContent, ticks:ticks.map(e=>e.textContent),
                    visible:[title,hint,...ticks,...bands].every(visible), bands:bands.length,
                    // 마지막 눈금 글자에 띠 색을 입히던 것은 T-R07에서 뺐다(글자가 흐려 보임). 띠는 일곱 칸이 모두 다른 색이고 마지막 눈금은 '이상(+)'이어야 한다
                    match:new Set(bands.map(e=>getComputedStyle(e).backgroundColor)).size===7 && /\+$/.test(ticks.at(-1)?.textContent||'')};
        })()""")
    E("__QA.setTheme('dark')")
    check('K2 노트 제목·네 눈금·모드별 색 설명·마지막 띠가 함께 보임',
          all(v['title']=='유속 노트' and v['ticks']==['0','0.6','1','2+'] and v['visible']
              and v['bands']==7 and v['match'] and v['hint']==hint
              for v,hint in [(legends['dark'],'오른쪽일수록 빨라요. 맨 끝은 낚시하기 어려운 유속이에요.'),
                             (legends['night'],'오른쪽일수록 빨라요. 맨 끝은 낚시하기 어려운 유속이에요.')]), legends)
    go(12,34.80,128.30,6000); t1=E("document.querySelector('#legendTicks').textContent"); go(15,34.86,128.2,5000)
    check('K3 화면을 옮기거나 확대해도 색 범위 그대로', t1==E("document.querySelector('#legendTicks').textContent"), t1)
    E("document.querySelector('#redKn').value='1.5';document.querySelector('#redKn').onchange()")
    check('K4 설정에서 빨강 기준 1.5로 바꾸면 반영·저장', E("__QA.bucket(1.5)")==6 and E("__QA.bucket(1.49)")==5 and E("AndroidBridge.getPref('redKn')")=='1.5')
    E("document.querySelector('#redKn').value='2.0';document.querySelector('#redKn').onchange()")
    # ── 확대 중 헛계산 없음 ──
    # 13단계의 출발값부터 두 Z3 표본까지 예보 시각의 자동 갱신을 끈다.
    follow, minute=E("(() => {const follow=__QA.NOWF.on; __QA.NOWF.on=false; return [follow,__QA.tMin()];})()")
    E("document.querySelector('#flowBtn').click()")  # 2026-12-26: 흐름선+항내 추정은 기본 켜짐 → 끈 상태에서 시작
    # 새 계산은 앞 단계에서 이미 끝나 있거나 0.2초 간격으로 보기 전에 끝난다. 결과를 비우고 일꾼에게 일을 1.5초 늦게 건네 계산 중 화면을 본다
    E("var __w=0;window.__pm=Worker.prototype.postMessage;Worker.prototype.postMessage=function(m){m&&m.type==='proj'?setTimeout(()=>window.__pm.call(this,m),1500):window.__pm.call(this,m);};window.__sg=__QA.SIMDB.get;window.__sn=__QA.SIMDB.near;__QA.SIMDB.get=__QA.SIMDB.near=async()=>null;__QA.SIM.tiles.clear();__QA.simCache.clear();0")
    E("document.querySelector('#flowBtn').click()"); go(10,34.882,128.096,300)
    for z in (11,12,13,14):
        E(f"_map._z={z};_map.fire('movestart');_map.fire('moveend')"); pg.wait_for_timeout(250)
    go(13,34.882,128.096,0)
    # 고정 격자는 확대해도 재사용하므로 첫 계산에서 실제 캔버스의 흰 선을 확인한다.
    white_frame="""(() => {
        const s=__QA.SIM, c=document.querySelector('#flow');
        if(!s.on||s.done||!s.job||!c.width||!c.height||
           !c.checkVisibility({visibilityProperty:true,opacityProperty:true}))return false;
        const p=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
        for(let i=0;i<p.length;i+=4)
            if(p[i]===255&&p[i+1]===255&&p[i+2]===255&&p[i+3]>=64)return true;
        return false;
    })()"""
    white=None
    finished=False
    start=time.monotonic()
    while time.monotonic()-start<240:
        if E("__QA.SIM.on&&__QA.SIM.done"):
            finished=True
            break
        if white is None and E(white_frame):
            white=round(time.monotonic()-start,1)
        pg.wait_for_timeout(200)
    E("Worker.prototype.postMessage=window.__pm;__QA.SIMDB.get=window.__sg;__QA.SIMDB.near=window.__sn;0")
    lv=E("[...new Set([...__QA.SIM.tiles.values()].map(t=>t.lv))]")
    check('Z1 두 손가락 확대처럼 빠르게 지나간 단계(11·12)는 계산하지 않음', 11 not in lv and 12 not in lv, f'계산한 단계 {lv}')
    v=E("__QA.flowAt(34.875,128.10,__QA.tH())"); bd=E("document.querySelector('.samplebadge').textContent")
    check('Z2 계산 중 흰 예보선을 그리고 완료 후 항내 추정으로 전환',
          white is not None and finished and bd=='항내 추정' and v and v.get('est') and not v.get('pend'),
          f'흰 선 관측 {white}초, 배지="{bd}"' if white is not None else f'계산 중 흰 선 미관측, 배지="{bd}"')
    go(16,34.882,128.096,0); pg.wait_for_timeout(1500)
    # 16단계의 좁은 화면에선 동쪽 표본의 보간에 필요한 이웃 구역이 계산 대상에 들지 않는다.
    viewport=pg.viewport_size
    pg.set_viewport_size({'width':1440,'height':1500})
    go(16,34.882,128.096,0)
    PT="""[[34.885,128.09],[34.878,128.10],[34.889,128.085],[34.870,128.11]].map(([a,o])=>{
        const v=__QA.flowAt(a,o,__QA.tH());
        return v&&!v.pend&&Number.isFinite(v.vE)&&Number.isFinite(v.vN)?[v.vE,v.vN]:null;
    })"""
    ready=f"__QA.SIM.on&&__QA.SIM.done&&!__QA.SIM.rough&&({PT}).every(v=>v!==null)"
    sample=f"[__QA.tMin(),__QA.ROMS.run,{PT}]"
    t_seed=wait(ready,240)
    minute_a, run_a, A=E(sample)
    # 같은 계산을 출발값 없이 (비교용)
    E("__QA.SIM.tiles.clear();__QA.simCache.clear();__QA.SIM.lastTile=null;__QA.SIMDB.ok=false;__QA.SIMDB.db=null");
    j0=E("__QA.SIM.jobsRun||0"); E("__QA.SIM.done=false;__QA.SIM.ready=false"); go(16,34.8821,128.0961,0)
    t_cold=wait(f"(__QA.SIM.jobsRun||0)>{j0}&&{ready}",240)
    minute_b, run_b, B=E(sample)
    E("__QA.SIMDB.ok=true")
    pg.set_viewport_size(viewport)
    pg.evaluate("follow => {__QA.NOWF.on=follow;}", follow)
    complete=t_seed is not None and t_cold is not None and all(A) and all(B)
    delta=max(math.dist(a,b) for a,b in zip(A,B)) if complete else None
    same_forecast=minute_a==minute_b==minute and run_a==run_b and run_a>0
    forecast=f'시각(분) {minute_a}/{minute_b}, 예보 회차 {run_a}/{run_b}'
    check('Z3 13단계에서 확대해 온 경우와 처음부터 계산한 경우 같은 곳 값 동일 (출발값 고정)',
          same_forecast and delta is not None and delta<1e-6,
          f'최대 차이 {delta}, 확대 후 표본 {t_seed}초 / 처음부터 {t_cold}초, {forecast}' if complete else f'표본 준비 실패: 확대 {t_seed}초 {A} / 처음부터 {t_cold}초 {B}, {forecast}')
    # ── 다시 켜기 ──
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    # 같은 시각과 화면에서 채운 IndexedDB를 새 페이지에서 읽는다.
    # 표시용 계산만 계측하기 위해 Z5의 두 페이지에서 미리 계산을 끈다.
    storage_limit_ms=150
    forecast_limit_ms=10_000

    def open_z5():
        started=time.monotonic()
        pg.reload()
        pg.wait_for_timeout(1500)
        pg.evaluate("""minute => {
            const {CONF, PRE, SIMDB, RD}=__QA;
            CONF.realData=true;
            PRE.on=false;
            // 2026-12-26: 항내 추정이 기본 → 측정 장치를 달기 전에 끄고 메모리 결과를 비운다(visit_z5가 다시 켠다)
            if(__QA.SIMMODE.on)document.querySelector('#flowBtn').click();
            __QA.SIM.tiles.clear(); __QA.simCache.clear(); __QA.SIM.jobsRun=0;
            const slider=document.querySelector('#slider');
            slider.value=minute;
            slider.dispatchEvent(new Event('input'));
            const timing=window.z5Timing={reads:[], forecastStart:null, forecastEnd:null};
            const get=SIMDB.get;
            SIMDB.get=async function(key){
                const start=performance.now();
                const result=await get.call(this,key);
                timing.reads.push({key, hit:!!result?.u, ms:performance.now()-start});
                return result;
            };
            let loading=RD.loading;
            Object.defineProperty(RD,'loading',{
                get:()=>loading,
                set(value){
                    if(value && timing.forecastStart===null) timing.forecastStart=performance.now();
                    if(!value && loading && timing.forecastStart!==null) timing.forecastEnd=performance.now();
                    loading=value;
                }
            });
        }""", minute)
        return started

    def z5_store(clear=False):
        return pg.evaluate("""async clear => {
            const db=await __QA.SIMDB.open();
            if(!db) return null;
            return new Promise((resolve,reject)=>{
                const tx=db.transaction('res',clear?'readwrite':'readonly');
                const store=tx.objectStore('res');
                if(clear) store.clear();
                const keys=store.getAllKeys();
                tx.oncomplete=()=>resolve(keys.result);
                tx.onabort=()=>reject(tx.error);
            });
        }""", clear)

    def visit_z5(limit):
        started=time.monotonic()
        go(16,34.882,128.096,0)
        E("document.querySelector('#flowBtn').classList.contains('on')||document.querySelector('#flowBtn').click()")
        try:
            pg.wait_for_function("""() => {
                const {RD,SIM}=__QA;
                // 둘레까지 미리 받아 두어 옮긴 뒤 새로 받을 예보가 없을 수 있다(forecastStart가 비어 있음)
                return (window.z5Timing.forecastEnd!==null || window.z5Timing.forecastStart===null) && !RD.loading
                    && RD.have?.size && SIM.on && SIM.done && !SIM.rough;
            }""", timeout=limit*1000)
            ready=time.monotonic()-started
        except PlaywrightTimeoutError:
            ready=None
        return ready, E("""(() => {
            const {SIM}=__QA, {forecastStart,forecastEnd,reads}=window.z5Timing;
            const visible=SIM.view.map(key=>SIM.tiles.get(key)).filter(tile=>tile?.cur?.done);
            const current=reads.filter(r=>visible.some(({key,cur})=>
                r.key.split('|')[1]===key && r.key.endsWith('|'+cur.h)));
            return {forecast:forecastStart===null?0:forecastEnd===null?null:forecastEnd-forecastStart,
                    current, tiles:visible.length, steps:SIM.jobsRun||0};
        })()""")

    open_z5()
    empty=z5_store(clear=True)==[]
    seeded, seed=visit_z5(240)
    committed=z5_store()
    keys={r['key'] for r in seed['current']}
    seeded_ok=(empty and seeded is not None and seed['steps']>0 and
               bool(keys) and len(keys)==seed['tiles'] and
               committed is not None and keys.issubset(committed))

    restarted=open_z5()
    ready_after_move, reload=visit_z5(120)
    total=time.monotonic()-restarted if ready_after_move is not None else None
    hits={r['key'] for r in reload['current'] if r['hit']}
    storage=max((r['ms'] for r in reload['current'] if r['hit']),default=None)
    steps=reload['steps']
    forecast=reload['forecast']
    reused=(seeded_ok and ready_after_move is not None and hits==keys and
            len(hits)==reload['tiles'] and steps==0 and
            storage is not None and storage<=storage_limit_ms)
    forecast_ok=forecast is not None and forecast<=forecast_limit_ms

    def elapsed(value,unit):
        return '미관측' if value is None else f'{value:.1f}{unit}'

    check(f'Z5 다시 열기 (저장 조회 {storage_limit_ms}ms 이하, 계산 0회, '
          f'예보 대기 {forecast_limit_ms/1000:g}초 이하)',
          reused and forecast_ok,
          f'저장 조회 {elapsed(storage,"ms")}, 예보 대기 {elapsed(forecast/1000 if forecast is not None else None,"초")}, '
          f'이동부터 준비 {elapsed(ready_after_move,"초")}, 다시 열기부터 준비 {elapsed(total,"초")}, '
          f'시드 저장 확인 {seeded_ok}, 빈 저장소 계산 {seed["steps"]}회, '
          f'저장 적중 {len(hits)}/{len(keys)}개, 다시 열기 계산 {steps}회')
    check('Z6 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
