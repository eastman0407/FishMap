# 4단계 시험: 예보 점이 빈 곳을 항내 추정으로 채우고, 먼 곳은 '자료 부족'으로 구분 (build-22)
import sys, time
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    main_tab('map')
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(300)
        return None
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()"); go(13,34.882,128.096,500); wait("__QA.SIM.on&&__QA.SIM.done",180)
    # 섬 남쪽 바다의 예보 점을 반경 약 6km 지워 '예보 모델에 점이 없는 만' 상황을 만듦
    HOLE=(34.875,128.10)
    # 🔴 2026-12-06 고장탐구: 여기서 `RD.pts`만 솎아 내고 있었다. 그런데 **실데이터 경로는 `RD`를 안 본다** —
    #   `baseAt`→`realAt`은 `ROMS.mem`의 구역 꾸러미(`patch.items`)로 자기 격자를 따로 짓는다(index.html:1550).
    #   그래서 구멍을 뚫어도 예보값이 그대로 나왔고 F1·F2·F4가 **있지도 않은 결함을 가리키고 있었다.**
    #   꾸러미까지 같이 솎아 낸다 — 기준은 그대로다.
    E(f"""(()=>{{const R=__QA.RD,keep=R.pts.filter(p=>Math.hypot(p.lat-{HOLE[0]},(p.lon-{HOLE[1]})*0.82)>0.055);__QA.setRealData({{times:R.times,points:keep}},null);
      for(const pa of __QA.ROMS.mem.values()){{if(!pa||!pa.items||!pa.items.length)continue; const F=__QA.ROMS.fields(pa.items[0]);
        pa.items=pa.items.filter(it=>Math.hypot(+it[F.lat]-{HOLE[0]},(+it[F.lon]-{HOLE[1]})*0.82)>0.055); pa.field=null;}}
      __QA.simTimeChanged(true);}})()""")
    wait("__QA.SIM.on&&__QA.SIM.done",180)
    # 구멍을 뚫으면 그 구역을 다시 계산한다 — 값이 올 때까지 기다린다(`pend`는 '아직'이라는 뜻이다).
    wait(f"(()=>{{const v=__QA.flowAt({HOLE[0]},{HOLE[1]},__QA.tH());return v&&!v.pend;}})()",120)
    v=E(f"__QA.flowAt({HOLE[0]},{HOLE[1]},__QA.tH())"); b=E(f"__QA.baseAt({HOLE[0]},{HOLE[1]},__QA.tH())")
    sp=round((v['vE']**2+v['vN']**2)**.5,3) if v and 'vE' in v else None
    check('F1 예보 점이 없는 곳(가운데)도 항내 추정으로 흐름을 채움', b is None and v is not None and v.get('est'), f'예보 {b} → 추정 {sp}kn')
    check('F2 그곳은 "자료 부족"으로 구분', v is not None and v.get('low') is True, v)
    w=E("__QA.flowAt(34.84,128.13,__QA.tH())")
    check('F3 예보 점 가까운 곳은 자료 부족 아님', w is not None and not w.get('low'), w)
    E(f"_map.fire('contextmenu',{{latlng:{{lat:{HOLE[0]},lng:{HOLE[1]}}}}})"); pg.wait_for_timeout(500)
    for _ in range(300):  # U-38(build-52): ⚓ 계산이 덜 끝났으면 '계산 중' → 끝날 때까지 기다림
        if '계산 중' not in pg.inner_text('#iState'): break
        pg.wait_for_timeout(200)
    check('F4 정보카드에 "자료 부족" 표시', '자료 부족' in pg.inner_text('#iState'), pg.inner_text('#iState'))
    check('F5 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
