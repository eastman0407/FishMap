# 갯벌 범위 점선 시험 (build-21)
import sys
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    N="__QA.tidalLayer._items.length"
    go(12,37.0562,126.5003,1500)
    n12=E(N); st=E("__QA.tidalLayer._items[0]&&__QA.tidalLayer._items[0].o")
    check('T1 기본 켜짐: 12단계 갯벌 구역(당진·평택) 표시', E("__QA.TIDAL.on") and n12>0, f'{n12}개')
    check('T2 점선·옅은 채움·터치 막지 않음', st and st.get('dashArray') and st.get('fillOpacity',1)<=0.2 and st.get('interactive') is False, st)
    go(10,37.0562,126.5003,800); check('T3 10단계에서는 숨김', E(N)==0, E(N))
    # 2026-12-24 사용자 지시로 사천만 등까지 넓힘. 자료가 없는 곳은 이제 영종도 북쪽(강화)이다
    go(12,37.70,126.40,800); check('T4 자료 없는 곳(강화 남쪽)은 표시 없음', E(N)==0, E(N))
    IN="""(la,lo)=>{const d=__QA.TIDAL.data; return d.some(t=>{let c=false; for(const r of t[4])for(let i=0,j=r.length-2;i<r.length;j=i,i+=2)if((r[i]>la)!==(r[j]>la)&&lo<(r[j+1]-r[i+1])*(la-r[i])/(r[j]-r[i])+r[i+1])c=!c; return c;});}"""
    FLAT=[('사천만 서쪽',35.043,127.985),('순천만',34.865,127.505),('함평만 서쪽',35.100,126.358),('곰소만',35.558,126.585),('곰소만 원본 오류 자리',35.556,126.562),('가로림만',36.93,126.38)]
    SEA=[('사천만 물길',35.00,128.03),('여자만 한가운데',34.78,127.50),('함평만 물길',35.115,126.375),('곰소만 물길',35.582,126.555),('부산 앞',35.05,129.10),('제주 앞',33.20,126.50)]
    for n,la,lo in FLAT+SEA:
        go(12,la,lo,250); want=(n,la,lo) in FLAT; got=E(f"({IN})({la},{lo})")
        check(f'T9 {n}: '+('갯벌' if want else '갯벌 아님'), got is want and (E(N)>0 or not want), [got,E(N)])
    check('T10 공식 구역 112곳 그대로, 추정 구역은 따로 표시됨', E("[__QA.TIDAL.data.filter(t=>t.length<6).length,__QA.TIDAL.data.filter(t=>t[5]===1).length>500]")==[112,True])
    t=E("(()=>{_map._z=11;_map._c={lat:34.95,lng:126.25};const a=performance.now();__QA.drawTidal&&__QA.drawTidal();return [performance.now()-a,__QA.tidalLayer._items.length];})()"); check('T11 가장 많은 곳(신안)도 0.1초 안에 그림', t[0]<100, t)
    go(12,37.0562,126.5003,800)
    E("document.querySelector('#tidalChk').checked=false;document.querySelector('#tidalChk').onchange()"); pg.wait_for_timeout(300)
    check('T5 설정에서 끄면 사라지고 저장', E(N)==0 and E("AndroidBridge.getPref('tidalOn')")=='0')
    E("document.querySelector('#tidalChk').checked=true;document.querySelector('#tidalChk').onchange()"); pg.wait_for_timeout(500)
    check('T6 다시 켜면 표시', E(N)>0, E(N))
    ring=E("__QA.TIDAL.data.find(t=>t[0]<37.06&&t[2]>37.05)")
    check('T7 좌표 변환 위치 확인(당진 해안 위도·경도 범위)', ring and 36.9<ring[0]<37.2 and 126.3<ring[1]<126.9, ring[:4] if ring else None)
    check('T8 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
