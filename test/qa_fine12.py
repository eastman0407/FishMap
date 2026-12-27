# 12m 정밀 칸 시험 (2026-12-18): 줌 17 이상 + 12m 해안선 타일이 있는 곳이면 단계 17로 계산, 경계값은 47m(15) 구역에서 이어받음
import sys, time
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    def until(js,limit=120):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return time.time()-t
            pg.wait_for_timeout(300)
        return None
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    n=until("__QA.FINE.index instanceof Set",20); size=E("__QA.FINE.index&&__QA.FINE.index.size")
    check('F1 12m 타일 목록을 읽음', n is not None and size>500, size)
    go(17,34.9465,128.0395,500)
    check('F2 줌 17·타일 있는 곳이면 단계 17', E("__QA.simLevel()")==17, E("__QA.simLevel()"))
    until("__QA.SIM.view.some(k=>k.startsWith('17:'))",20); t1=until("__QA.SIM.done",240)
    lv=E("__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).map(T=>[T.lv,T.state,!!(T.cur&&T.cur.done)])")
    check('F3 12m 구역 계산이 끝남', t1 is not None and lv and all(x[0]==17 for x in lv), [lv,t1])
    pd=E("__QA.SIM.par.map(k=>{const T=__QA.SIM.tiles.get(k);return T&&[T.lv,T.state,!!(T.cur&&T.cur.done)]})")
    check('F4 부모는 47m(15) 구역이고 먼저 끝남', pd and all(x and x[0]==15 for x in pd) and any(x[2] or x[1]=='skip' for x in pd), pd)
    r=E("""(()=>{let best=null;for(const k of __QA.SIM.view){const T=__QA.SIM.tiles.get(k);if(!T||!T.solid||!(T.cur&&T.cur.done))continue; let s=0;for(let i=0;i<T.solid.length;i++)s+=T.solid[i];
      const f=[T.gx*T.gy,s,T.trapN||0,T.parents&&T.parents.length]; if(!best||s>best[1]&&s<f[0]*0.95)best=f; if(s>100&&s<f[0]*0.95){best=f;break;}} return best;})()""")
    check('F5 12m 마스크: 육지·벽 칸이 있고 갇힌 물 칸이 적음', r and r[1]>100 and r[1]<r[0]*0.95 and r[2]<=r[0]*0.01, r)
    r=E("""(()=>{const k=__QA.SIM.view.find(k=>{const T=__QA.SIM.tiles.get(k);return T&&T.cur&&T.cur.done&&T.parents;});const T=__QA.SIM.tiles.get(k);
      if(!T)return null; const b=__QA.simBC(T,__QA.tH()); if(!b)return null; let n=0,same=0;
      for(let q=0;q<T.bcIdx.length;q+=5){const i=T.bcIdx[q],X=i%T.gx,Y=(i/T.gx)|0,ll=_map.unproject([T.ox+(X+.5)*12,T.oy+(Y+.5)*12],T.lv),v=__QA.nestAt(ll.lat,ll.lng,T.parents);
        if(!v)continue;n++; if(Math.abs(b.bcU[q]/b.scale-v.vE)<1e-3&&Math.abs(-b.bcV[q]/b.scale-v.vN)<1e-3)same++;}
      return [n,same];})()""")
    check('F6 12m 구역 테두리 = 47m 구역 계산 결과', r and r[0]>10 and r[1]==r[0], r)
    r=E("""(()=>{let est=0,nul=0,N=0;const S=_map.getSize();for(let yy=1;yy<8;yy++)for(let xx=1;xx<5;xx++){const x=xx*S.x/5,y=yy*S.y/8,ll=_map.containerPointToLatLng([x,y]),v=__QA.flowAt(ll.lat,ll.lng,__QA.tH());N++;
      if(v&&v.est&&!v.pend&&isFinite(v.vE))est++; else if(!v)nul++;}return [N,est,nul];})()""")
    check('F7 화면에서 추정값이 읽힘(계산 중 흰 선 아님)', r and r[1]>=3, r)
    go(15,34.9465,128.0395,800)
    check('F8 줌 15로 나오면 단계 15', E("__QA.simLevel()")==15, E("__QA.simLevel()"))
    E("__QA.FINE.on=false"); go(17,34.9465,128.0395,800)
    check('F9 12m 끄면 줌 17에서도 단계 15 (예전 방식)', E("__QA.simLevel()")==15, E("__QA.simLevel()"))
    E("__QA.FINE.on=true"); go(17,35.30,129.0,800)
    check('F10 12m 타일이 없는 곳(내륙)이면 단계 15', E("__QA.simLevel()")==15, E("__QA.simLevel()"))
    pg.route('**/coast12/*.bin',lambda r:r.abort()); E("__QA.FINE.tiles.clear();__QA.FINE.loadingT.clear();__QA.FINE.on=true"); go(17,34.898,128.096,500)
    t=until("__QA.FINE.on===false&&__QA.simLevel()==15",60)
    check('F12 12m 타일을 못 읽으면 12m를 끄고 47m(15)로 되돌아감', t is not None, [E("__QA.FINE.on"),E("__QA.simLevel()")])
    t2=until("__QA.SIM.view.length>0&&__QA.SIM.view.every(k=>{const T=__QA.SIM.tiles.get(k);return T&&T.lv==15})",60)
    check('F13 되돌아간 뒤 47m 구역이 구성됨', t2 is not None, E("__QA.SIM.view"))
    pg.unroute('**/coast12/*.bin'); E("__QA.FINE.tiles.clear();__QA.FINE.loadingT.clear();__QA.FINE.on=true"); go(13,37.42,126.47,500)
    t=until("__QA.FINE.tiles.size>0",40); pg.wait_for_timeout(1500)
    r=E("""(()=>{const S=_map.getSize();let tot=0,bad=0,wat=0;const P=_map.project(_map.containerPointToLatLng([0,0]),15),Q=_map.project(_map.containerPointToLatLng([S.x,S.y]),15);
      for(let k=0;k<400;k++){const x=1+Math.random()*(S.x-2),y=1+Math.random()*(S.y-2);const px=P.x+(x/S.x)*(Q.x-P.x),py=P.y+(y/S.y)*(Q.y-P.y);const cx=Math.floor(px/3),cy=Math.floor(py/3);
        const t=__QA.FINE.tiles.get(Math.floor(cx/512)+'_'+Math.floor(cy/512)); if(!t)continue; tot++; const w=__QA.isWater(x,y); if(w)wat++; if(w!==(t[(cy&511)*512+(cx&511)]===0))bad++;}
      return [tot,bad,wat];})()""")
    check('F14 화면 바다 판정이 12m 타일과 같음(영종도, 줌 13)', t is not None and r and r[0]>100 and r[1]<=r[0]*0.03 and r[2]>20, r)
    check('F11 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
