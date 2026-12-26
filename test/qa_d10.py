# 묶음제외: D-10 먼바다 오차 재기, 일회성
# D-10 고장탐구: 먼바다에서 "예보 그대로"와 "풀개가 계산한 값"이 얼마나 벌어지나 (2026-12-05)
#   앱은 장애물이 하나도 없는 칸(water===N)을 건너뛰고 예보값을 그대로 쓴다(index.html:2302).
#   명세 F02는 "화면 바다 전체가 추정"이라고 적혀 있다. 어느 쪽이 맞는지를 정하려면
#   **두 값이 실제로 얼마나 다른지**를 알아야 한다. 같으면 계산이 낭비고, 다르면 명세가 맞다.
#   재는 법: 같은 자리에서 (1) 지금 앱의 값(=예보)과 (2) 건너뛰기를 끈 앱의 값(=풀개 계산)을 견준다.
import sys, time, math, statistics as S
from qa_paths import shot
sys.argv=sys.argv[:2]
src=open('test/qa_realshape.py', encoding='utf-8').read().split("    c0=calls()")[0]
exec(src+r'''
    # 시험이 여는 것은 app/의 원본이 아니라 __QA를 붙여 QA_DIR에 복사해 둔 쪽이다(mkqa.py)
    HTML=(QA_DIR / 'index.html').read_text(encoding='utf-8')
    PATCH=HTML.replace("if(water<N*0.05||water===N)","if(water<N*0.05)")
    assert PATCH!=HTML, "건너뛰기 줄을 못 찾았다"
    # 고친 문서를 가로채기(route)로 넣으면 앱이 띄우는 fetch가 깨진다 — 같은 폴더에 임시 파일로 두고 그 주소를 연다
    import atexit
    TMP=QA_DIR / 'index_d10tmp.html'
    TMP.write_text(PATCH,encoding='utf-8'); atexit.register(lambda: TMP.unlink(missing_ok=True))
    APP2=APP.replace('index.html','index_d10tmp.html')

    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None

    STATES="""(()=>{const o={};for(const k of __QA.SIM.view){const T=__QA.SIM.tiles.get(k);
      const s=T?(T.state||'?'):'none'; o[s]=(o[s]||0)+1;}return o;})()"""
    def run_sim(minute,reload=False):
        # go()는 가짜 지도를 옮길 뿐 문서를 다시 받지 않는다 — 고친 문서를 쓰려면 직접 다시 연다
        if reload:
            pg.goto(APP2); pg.wait_for_timeout(2500)
            print('  다시 연 뒤 __QA', E("typeof __QA"), '· _map', E("typeof _map"),
                  '· 문서 길이', E("document.documentElement.outerHTML.length"), '· 오류', errs)
        go(13,34.882,128.096,6000)
        E(f"const s=document.querySelector('#slider');s.value={minute};s.dispatchEvent(new Event('input'))")
        pg.wait_for_timeout(800)
        E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
        # 다시 연 직후에는 지난 판의 done이 아직 참일 수 있다 — 한 번 거짓이 되는 것을 보고 나서 센다
        t=time.time()
        while time.time()-t<20:
            if not E("__QA.SIM.done"): break
            pg.wait_for_timeout(200)
        w=wait("__QA.SIM.on&&__QA.SIM.done",180)
        print('  칸 상태',E(STATES),'· 건너뛰기 줄',
              '있음' if E("document.documentElement.outerHTML.includes('water===N')") else '없음')
        return w

    # 유속이 가장 센 시각에 잰다 — 정조에 재면 둘 다 0이라 차이가 안 보인다
    go(13,34.882,128.096,6000)
    best=E("""(()=>{let bt=0,bv=-1;for(let m=0;m<=1440;m+=60){const th=m/60;let s=0,n=0;
      for(const p of __QA.RD.pts.slice(0,40)){const v=__QA.baseAt(p.lat,p.lon,th);if(v){s+=Math.hypot(v.vE,v.vN);n++;}}
      if(n&&s/n>bv){bv=s/n;bt=m;}}return [bt,bv];})()""")
    MIN=best[0]; print('시험 시각(분)',best)

    # ── 1차: 지금 앱. 건너뛴 자리(est가 아닌 자리)를 모은다 ──
    t1=run_sim(MIN)
    skips=E("""(()=>{const th=__QA.tH(),o=[];
      for(let yy=0;yy<14;yy++)for(let xx=0;xx<8;xx++){const x=(xx+.5)*__QA.W()/8,y=(yy+.5)*__QA.H()/14;
        if(!__QA.isWater(x,y))continue;const ll=_map.containerPointToLatLng([x,y]);
        const v=__QA.flowAt(ll.lat,ll.lng,th), b=__QA.baseAt(ll.lat,ll.lng,th);
        if(!v||!b)continue;
        o.push({lat:ll.lat,lng:ll.lng,est:!!v.est,bE:b.vE,bN:b.vN,aE:v.vE,aN:v.vN});}
      return o;})()""")
    sk=[p for p in skips if not p['est']]
    check('P1 건너뛴 먼바다 자리가 실제로 있다', len(sk)>0, f'{len(sk)}/{len(skips)}곳이 예보 그대로')
    check('P2 건너뛴 자리의 값은 예보값과 같다(그대로 쓰는지 확인)',
          all(abs(p['aE']-p['bE'])<1e-9 and abs(p['aN']-p['bN'])<1e-9 for p in sk) if sk else False,
          f'{len(sk)}곳')

    # ── 2차: 건너뛰기를 끈 앱. 같은 자리에서 풀개가 계산한 값을 읽는다 ──
    t2=run_sim(MIN,reload=True)
    pts=[{'lat':p['lat'],'lng':p['lng']} for p in sk]
    E2=E("""(pts=>{const th=__QA.tH();return pts.map(p=>{const v=__QA.flowAt(p.lat,p.lng,th);
      return v?{est:!!v.est,vE:v.vE,vN:v.vN}:null;});})""" + "(" + repr(pts).replace("'",'"') + ")")
    paired=[(a,b) for a,b in zip(sk,E2) if b and b['est']]
    check('P3 건너뛰기를 끄면 그 자리도 추정값이 된다', len(paired)>=len(sk)*0.8,
          f'{len(paired)}/{len(sk)}곳, 계산 {t1}초 → {t2}초')

    if paired:
        rows=[]
        for a,b in paired:
            bs=math.hypot(a['bE'],a['bN']); es=math.hypot(b['vE'],b['vN'])
            d=math.degrees(math.atan2(b['vE'],b['vN'])-math.atan2(a['bE'],a['bN']))
            while d>180: d-=360
            while d<-180: d+=360
            rows.append((bs,es,es-bs,(es/bs if bs>0.02 else None),abs(d)))
        spd=[r[2] for r in rows]; rat=[r[3] for r in rows if r[3] is not None]; ang=[r[4] for r in rows]
        spd_s=sorted(abs(x) for x in spd); rat_s=sorted(rat); ang_s=sorted(ang)
        print('── D-10 측정 ──')
        print(f'표본 {len(rows)}곳 · 예보 유속 중앙값 {S.median([r[0] for r in rows]):.3f} m/s')
        print(f'속도 차이 |추정-예보| : 중앙값 {S.median(spd_s):.3f} m/s · 90% {spd_s[int(len(spd_s)*0.9)-1]:.3f} m/s · 최대 {spd_s[-1]:.3f} m/s')
        if rat_s:
            print(f'속도비 추정/예보     : 중앙값 {S.median(rat_s):.3f} · 10~90% {rat_s[len(rat_s)//10]:.3f}~{rat_s[-max(1,len(rat_s)//10)]:.3f}')
        print(f'방향 차이            : 중앙값 {S.median(ang_s):.1f}° · 90% {ang_s[int(len(ang_s)*0.9)-1]:.1f}° · 최대 {ang_s[-1]:.1f}°')
        check('P4 먼바다에서 추정과 예보가 사실상 같다(|차이| 중앙값 0.05 m/s 미만 · 방향 10° 미만)',
              S.median(spd_s)<0.05 and S.median(ang_s)<10,
              f'{S.median(spd_s):.3f} m/s, {S.median(ang_s):.1f}°')
    check('P5 오류 없음', not errs, errs[:2])
    pg.screenshot(path=str(shot('d10.png')))
    print('결과:',sum(res),'/',len(res))
''')
