# 확대 단계별 유속 표시 (2026-12-05 사용자 보고 "지도를 확대했을때 어느시점에서만 유속이 안보여"의 고장탐구에서 나왔다)
#
# 왜 이 시험이 있나: 유속이 안 보이는 확대 단계를 찾으려고 6~19단계를 한 칸씩 훑고,
#   핀치처럼 중간을 건너뛰는 경우도 쟀다. 헤드리스에서는 재현되지 않았다(아래 기록).
#   재현은 못 했지만 훑개 자체는 남긴다 — 확대에 걸린 상수가 여럿이라(REAL_MIN_ZOOM 8 ·
#   ROMS.DETAIL_ZOOM 11 · TIDAL.MIN 11 · CF.MIN 10 · ROCK_ZOOM 12 · FIELD_LEVEL 15 ·
#   buildMaskNow의 5~17 자르기) 누가 하나를 건드리면 특정 단계만 조용히 빈다.
#   그 순간을 잡는 시험이다.
#
# 2026-12-05 계측값 (가짜 지도·가짜 예보, 411x590):
#   z6  바다칸 88 · 예보 0   · 알갱이 1347 · 칠해진픽셀    16   <- 설계대로. 배지가 '확대하면 실제 조류'
#   z7  바다칸 78 · 예보 0   · 알갱이 1347 · 칠해진픽셀    66   <- 같음
#   z8  바다칸 48 · 예보 12  · 알갱이 1347 · 칠해진픽셀  4210   <- 실제 자료 받기 시작(REAL_MIN_ZOOM)
#   z9  바다칸 48 · 예보 46  · 알갱이 1347 · 칠해진픽셀 10236
#   z10~19 예보가 바다칸과 같음(100%) · 알갱이 1347~2425 · 칠해진픽셀 11299~19180
#   건너뛰기 13->17 · 9->16 · 17->10 · 6->15 · 11->19 모두 정상
from qa_paths import shot
import sys
sys.argv = sys.argv[:1]
src = open('test/qa_realshape.py').read().split("    c0=calls()")[0]
exec(src + r'''
    LAT, LNG = 34.92, 128.07
    go(13, LAT, LNG, 9000)

    PROBE = r"""(()=>{
      const th=__QA.tMin()/60, W=__QA.W(), H=__QA.H();
      let water=0, fore=0, flow=0;
      for(let yy=0;yy<12;yy++)for(let xx=0;xx<8;xx++){
        const x=(xx+.5)*W/8, y=(yy+.5)*H/12;
        if(!__QA.isWater(x,y))continue; water++;
        const ll=_map.containerPointToLatLng([x,y]);
        if(__QA.baseAt(ll.lat,ll.lng,th))fore++;
        const f=__QA.flowAt(ll.lat,ll.lng,th); if(f&&(Math.abs(f.vE)>1e-6||Math.abs(f.vN)>1e-6))flow++;
      }
      const ps=__QA.parts()||[];
      let painted=-1;
      const cv=document.querySelector('#flow');
      if(cv&&cv.width){ try{
        const g=cv.getContext('2d'), d=g.getImageData(0,0,cv.width,cv.height).data;
        painted=0; for(let i=3;i<d.length;i+=4*7) if(d[i]>8) painted++;
      }catch(e){ painted=-2; } }
      const b=document.querySelector('#dataModeBadge');
      return {z:_map.getZoom(), water, fore, flow, parts:ps.length, painted,
              badge:b?b.textContent.trim():''};
    })()"""

    def settle():
        for _ in range(40):
            if not E("!!(__QA.RD&&__QA.RD.loading)"):
                break
            pg.wait_for_timeout(500)
        pg.wait_for_timeout(1800)   # 알갱이가 자리를 잡을 시간

    rows = []
    for z in range(6, 20):
        go(z, LAT, LNG, 2500)
        settle()
        r = E(PROBE)
        rows.append(r)
        print("z=%2d  바다칸 %3d  예보있음 %3d  유속있음 %3d  알갱이 %4d  칠해진픽셀 %6d  배지 %s"
              % (r['z'], r['water'], r['fore'], r['flow'], r['parts'], r['painted'], r['badge']), flush=True)
        if z in (7, 8, 11, 15, 19):
            pg.screenshot(path=shot('shot_z%d.png' % z))

    # Z1: 실제 자료를 받는 9단계 이상에서는 바다칸의 80% 이상에 예보가 있어야 한다
    #     (8단계는 받기 시작하는 단계라 비율이 낮다 — qa_realshape R1이 9단계를 기준으로 삼은 것과 같다)
    thin = [(r['z'], r['fore'], r['water']) for r in rows
            if r['z'] >= 9 and r['water'] and r['fore'] / r['water'] < 0.8]
    check('Z1 9단계 이상에서 바다칸 80% 이상에 예보가 있다', not thin,
          thin or [(r['z'], r['fore'], r['water']) for r in rows if r['z'] >= 9])

    # Z2: 8단계 이상에서는 흐름선이 실제로 칠해져야 한다 (알갱이도 있어야 한다)
    blank = [(r['z'], r['parts'], r['painted']) for r in rows
             if r['z'] >= 8 and r['water'] and (r['parts'] == 0 or r['painted'] < 500)]
    check('Z2 8단계 이상 모든 단계에서 흐름선이 그려진다', not blank,
          blank or [(r['z'], r['parts'], r['painted']) for r in rows if r['z'] >= 8])

    # Z3: 8단계 아래는 안 그리는 것이 설계다 — 대신 왜 없는지 배지가 말해야 한다
    low = [r for r in rows if r['z'] < 8]
    # 2026-12-06: '확대하면 실제 조류' → '확대 필요'(한 줄 규칙). 재는 뜻은 그대로다 —
    #   **왜 안 그리는지 딱지가 말하는가.** 누르면 설명이 뜬다(index.html:1742).
    check('Z3 8단계 아래는 배지가 왜 없는지 말한다 ("확대 필요")',
          bool(low) and all('확대' in r['badge'] for r in low), [(r['z'], r['badge']) for r in low])

    # Z4: 핀치처럼 중간을 건너뛰어도 비지 않는다
    print()
    jumps = []
    for a, b in [(13, 17), (9, 16), (17, 10), (6, 15), (11, 19)]:
        go(a, LAT, LNG, 2500)
        go(b, LAT, LNG, 2500)   # 중간 단계를 거치지 않고 한 번에
        settle()
        r = E(PROBE)
        jumps.append((a, b, r))
        print("  %d -> %d: z=%d 바다칸 %d 예보 %d 유속 %d 알갱이 %d 픽셀 %d"
              % (a, b, r['z'], r['water'], r['fore'], r['flow'], r['parts'], r['painted']), flush=True)
    jbad = [(a, b, r['z'], r['parts'], r['painted']) for a, b, r in jumps
            if r['z'] >= 8 and r['water'] and (r['parts'] == 0 or r['painted'] < 500)]
    check('Z4 핀치처럼 건너뛰어도 흐름선이 그려진다', not jbad,
          jbad or [(a, b, r['painted']) for a, b, r in jumps])

    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]") == [], E("window.__qaErrors||[]"))
    print(f'결과 {sum(res)}/{len(res)}')
''')
