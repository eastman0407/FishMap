# 물 수지로 푸는 유속(2026-12-27)이 앱 화면 안에서 맞게 도는지: 이웃 구역 이어짐 · 불러온 차례와 무관 · 물가 흐름 · 실패하면 옛 계산
import sys, time
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    def until(js,limit=90):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(300)
        return None
    DONE="__QA.SIM.view.length>0&&__QA.SIM.view.every(k=>{const T=__QA.SIM.tiles.get(k);return T&&(T.state==='skip'||T.nodata||T.cur?.done&&T.cur.t===__QA.sT()&&T.cur.h===T.wantedHash)})"
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    until("__QA.FINE.index instanceof Set",20); go(14,34.93,128.03,500)
    until("__QA.SIM.view.length>=2&&__QA.SIM.view.includes('15:4068,1884')",20); t=until(DONE); TT="__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).filter(T=>T?.state==='ready'&&T.cur?.done)"
    r=E(TT+".map(T=>[T.key,!!T.ext,T.ext?.H])")
    check('P1 화면 구역이 모두 새 계산으로 끝남', t is not None and len(r)>=2 and all(x[1] and x[2]==E("__QA.PROJ.H") for x in r) and not E("__QA.SIM.projBad"), [t,r,E("__QA.SIM.projBad")])
    r=E("(()=>{const L="+TT+""",M=new Map(L.map(T=>[T.ox/12+','+T.oy/12,T]));let s=0,n=0,sp=0;for(const T of L){const O=M.get((T.ox/12+147)+','+T.oy/12)||null,P=M.get(T.ox/12+','+(T.oy/12+147))||null;
      for(const [Q,dx,dy] of [[O,147,0],[P,0,147]]){if(!Q)continue;for(let a=0;a<171;a++)for(let b=8;b<16;b++){const x=dx?b:a,y=dx?a:b,i=y*171+x,j=(y+dy)*171+x+dx;if(Q.solid[i]||T.solid[j]||Q.trapped?.[i]||T.trapped?.[j])continue;
        const f=.5144/T.cur.scale,g=.5144/Q.cur.scale;s+=Math.hypot(T.cur.u[j]*f-Q.cur.u[i]*g,T.cur.v[j]*f-Q.cur.v[i]*g);sp+=Math.hypot(T.cur.u[j]*f,T.cur.v[j]*f);n++;}}}return [n,s/n,sp/n];})()""")
    check('P2 이웃 구역과 겹친 자리의 차이가 평균 0.1m/s 아래', r[0]>100 and r[1]<0.1, r)
    r=E("(()=>{let a=0,n=0,b=0,m=0;for(const T of "+TT+"""){const f=.5144/T.cur.scale,G=171,D=new Float32Array(G*G).fill(99);for(let i=0;i<G*G;i++)if(T.solid[i])D[i]=0;
      for(let r=0;r<12;r++)for(let y=0;y<G;y++)for(let x=0;x<G;x++){const i=y*G+x;D[i]=Math.min(D[i],x?D[i-1]+1:99,x<G-1?D[i+1]+1:99,y?D[i-G]+1:99,y<G-1?D[i+G]+1:99);}
      for(let i=0;i<G*G;i++){const s=Math.hypot(T.cur.u[i],T.cur.v[i])*f;if(D[i]===1){a+=s;n++;}else if(D[i]>=8&&D[i]<=12){b+=s;m++;}}}return [a/n,b/m];})()""")
    check('P3 물가 첫 칸도 400m 바깥의 25% 이상으로 흐름', r[1]>0.01 and r[0]>=0.25*r[1], r)
    H="(()=>{const o={};for(const T of "+TT+"){T.pf=null;const b=__QA.simBC(T,__QA.tH());o[T.key]=b&&__QA.bcHash(b,T);}return o;})()"
    h1=E(H); n1=E("__QA.ROMS.mem.size"); go(14,34.93,128.22,500); until(DONE); go(14,34.80,128.03,500); until(DONE); go(14,34.93,128.03,500); until(DONE); n2=E("__QA.ROMS.mem.size"); h2=E(H)
    check('P4 다른 바다를 먼저 열어도 같은 자리의 입력이 같음', n2>n1 and h1 and all(h2.get(k)==v for k,v in h1.items()), [n1,n2,h1,h2])
    go(17,34.9465,128.0395,500); until("__QA.SIM.view.some(k=>k.startsWith('17:'))",20); t=until(DONE,120)
    r=E("""(()=>{const L=__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).filter(T=>T?.lv===17&&T.cur?.done&&T.ext);let s=0,n=0;for(const T of L){const q=__QA.simBC(T,__QA.tH())?.proj;if(!q)continue;for(let i=0;i<171*171;i+=97){if(T.solid[i])continue;const x=i%171,y=(i/171)|0,ll=_map.unproject([T.ox+(x+.5)*12,T.oy+(y+.5)*12],17),v=__QA.nestAt(ll.lat,ll.lng,T.parents);if(!v)continue;const f=1/T.cur.scale;s+=Math.hypot(T.cur.u[i]*f-v.vE,-T.cur.v[i]*f-v.vN)*.5144;n++;}}return [L.length,n,s/n];})()""")
    check('P5 확대 17의 값이 47m 결과와 평균 0.15m/s 안에서 이어짐', t is not None and r[0]>0 and r[1]>50 and r[2]<0.15, [t,r])
    go(14,34.93,128.03,500); until("__QA.SIM.view.length>0&&__QA.SIM.view.every(k=>k.startsWith('15:'))",20); until(DONE)
    t=until("__QA.PRE.total>0&&__QA.PRE.done>=2",40)
    check('P8 쉬는 동안 다음 시각을 미리 계산해 둠', t is not None and not errs, [t,E("[__QA.PRE.total,__QA.PRE.done]"),errs[:2]])
    k=E("(()=>{const T="+TT+"[0];T.ext.depth=null;T.cur=null;T.pf=null;for(const c of [...__QA.simCache.keys()])if(c.startsWith(T.key))__QA.simCache.delete(c);__QA.SIMDB.get=async()=>null;__QA.simTimeChanged(true);return T.key;})()")
    t=until(f"(()=>{{const T=__QA.SIM.tiles.get('{k}');return T.ext===null&&T.cur?.done&&T.cur.h===T.wantedHash;}})()",120)
    check('P6 새 계산이 실패한 구역은 옛 계산으로 끝남', t is not None, [k,t,E("__QA.SIM.projBad")])
    check('P7 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
