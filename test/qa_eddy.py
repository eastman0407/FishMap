# 확대 17+ 와류 흐름선(숫자는 평균 그대로)
# 항내 추정 ON/OFF·과속·받기 실패 시험 (build-20). 실제 모양 모의 서버(9098) + 합성 OSM 타일
import sys, time, math, statistics as S
sys.argv=sys.argv[:2]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0]
src=src.replace("BRIDGE=r\"\"\"window.AndroidBridge={","BRIDGE=r\"\"\"window.__failN=0;window.__failBox=null;window.AndroidBridge={")
src=src.replace("  if(!url.includes('/roms/'))return reply(200,", """  if(url.includes('/roms/')&&window.__failBox){
    const q=new URL(url).searchParams;
    const lat=(Number(q.get('ymin'))+Number(q.get('ymax')))/2;
    const lon=(Number(q.get('xmin'))+Number(q.get('xmax')))/2;
    const [south,north,west,east]=window.__failBox;
    // 요청 범위에는 블록 밖 여유분이 있으므로 블록 중심으로 고른다.
    if(lat>south&&lat<north&&lon>west&&lon<east){window.__failN++;return reply(-1,'timeout');}
  }
  if(!url.includes('/roms/'))return reply(200,""")
exec(src+'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None
    pg.click('[data-main-tab=map]'); pg.wait_for_timeout(500)
    go(17,34.9336,128.0325,6000)
    E("if(document.querySelector('#simBtn').getAttribute('aria-pressed')!=='true'&&!__QA.SIM.on)document.querySelector('#simBtn').click()")
    pg.wait_for_timeout(1500)
    t=wait("__QA.SIM.on&&__QA.SIM.done",180)
    check('E1 확대 17: 12m 평균 계산이 끝남', t is not None and E("__QA.simLevel()===__QA.FINE_LV"), [t,E("__QA.simLevel()")])
    PTS="""(()=>{const th=__QA.tH(),o=[];for(let yy=1;yy<20;yy++)for(let xx=1;xx<10;xx++){const x=xx*__QA.W()/10,y=yy*__QA.H()/20;if(!__QA.isWater(x,y))continue;const ll=_map.containerPointToLatLng([x,y]);const a=__QA.flowAt(ll.lat,ll.lng,th),d=__QA.flowDraw(x,y,th);o.push([a&&!a.pend?[a.vE,a.vN]:null,d?[d.vE,d.vN]:null]);}return o;})()"""
    E("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")
    best=E("""(()=>{let bt=0,bv=-1;for(let m=0;m<=1440;m+=60){const c=_map.getCenter(),v=__QA.baseAt(c.lat,c.lng,m/60);const s=v?Math.hypot(v.vE,v.vN):0;if(s>bv){bv=s;bt=m;}}return [bt,bv];})()""")
    E(f"const s=document.querySelector('#slider');s.value={best[0]};s.dispatchEvent(new Event('input'))"); print('시각', best)
    pg.wait_for_timeout(2000); wait("__QA.SIM.done",180)
    pg.wait_for_timeout(900); before=E(PTS); t0=time.time()
    w=wait("(()=>{const V=__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).filter(T=>T&&T.cur);return !__QA.EDDY.job&&V.some(T=>T.cur.eu)})()",420)
    print('와류 계산(초)', round(time.time()-t0,1)); pg.wait_for_timeout(1500)
    after=E(PTS)
    check('E2 와류 계산이 끝남', w is not None, w)
    nums=[p[0] for p in before]==[p[0] for p in after]
    check('E3 숫자(평균 유속)는 그대로', nums, sum(1 for a,b in zip(before,after) if a[0]!=b[0]))
    d=[math.hypot(a[1][0]-b[1][0],a[1][1]-b[1][1]) for a,b in zip(before,after) if a[1] and b[1]]
    check('E4 흐름선 값은 와류 계산값으로 바뀜', d and max(d)>0.05, [len(d), round(max(d or [0]),3), round(S.median(d or [0]),3)])
    pg.wait_for_timeout(5000)
    E("__QA.EDDY.on=false"); pg.wait_for_timeout(600); off=E(PTS); E("__QA.EDDY.on=true")
    check('E5 끄면 평균값 흐름선으로 돌아옴', all((a[1] is None)==(b[1] is None) and (a[1] is None or math.hypot(a[1][0]-b[1][0],a[1][1]-b[1][1])<1e-6) for a,b in zip(before,off)))
    check('E6 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
