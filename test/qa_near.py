# A-01(build-125) 시험: 이 자리에 유속 예보가 없어 **옆 칸 값을 빌려 왔을 때**,
#   어디서 빌렸는지를 딱지가 말하는가.
#   전에는 `(바로 앞바다)`라고만 해서 50m인지 100m인지, 어느 쪽인지 알 수 없었다.
#   물골에서는 50m와 100m가 뜻이 다르다 — 빌린 값이면 얼마나 가까운지가 값의 믿음도다.
import pathlib
src=pathlib.Path('test/qa_realshape.py').read_text(encoding='utf-8').split("    c0=calls()")[0]
exec(src + r'''
    import re as _re
    go(15,34.92,128.07)
    # 육지 칸(위쪽 띠)을 찍으면 이 자리엔 예보가 없고 옆 바다 칸에서 빌려 온다.
    # 앱이 "이 자리엔 없고 옆에는 있다"고 보는 칸을 앱에게 직접 물어 찾는다.
    spot=E("""(()=>{const th=__QA.tH();
      for(let i=0;i<4000;i++){const la=34.90+(i%80)*0.0008, lo=128.03+((i/80)|0)*0.0008;
        if(__QA.flowAt(la,lo,th))continue; const n=__QA.nearFlow(la,lo,th);
        if(n&&n.k==='sea')return [la,lo];}
      return null})()""")
    found=None
    if spot:
        E(f"__QA.select({spot[0]},{spot[1]},'시험 자리')"); pg.wait_for_timeout(700)
        s=E("[document.querySelector('#iNear').textContent, getComputedStyle(document.querySelector('#iNear')).display]")
        if s[0] and s[1]!='none': found=(spot,s)
    check('N0 빌려 온 자리를 하나 찾았다 (못 찾으면 아래를 잴 수 없다)', found is not None, found)
    if found:
        txt=found[1][0]
        m=_re.match(r'^(북|북북동|북동|동북동|동|동남동|남동|남남동|남|남남서|남서|서남서|서|서북서|북서|북북서) (50|75|100)m 앞바다 값$', txt)
        check('N1 딱지가 **어느 쪽 몇 m**에서 빌렸는지 말한다 (예: `북서 75m 앞바다 값`)', bool(m) or txt=='(바깥 바다 예보)', txt)
        # 상세 시트의 같은 줄도 같은 글이어야 한다 — 두 군데가 다르면 어느 쪽을 믿을지 알 수 없다.
        d=E("[document.querySelector('#detailNear').textContent, document.querySelector('#detailNear').hidden]")
        check('N2 상세 시트의 같은 줄도 글자까지 같다', d[0]==txt and d[1] is False, d)
    # nearFlow가 돌려주는 값 자체를 본다 — 글만 바꾸고 값이 안 따라오면 거짓말이 된다.
    nf=E("(()=>{const n=__QA.nearFlow(34.928,128.07,__QA.tH()); return n&&{k:n.k,m:n.m,dir:n.dir}})()")
    check('N3 바다 쪽에서 빌렸으면 거리(m)와 방향(dir)이 같이 온다',
          nf is None or nf['k']!='sea' or bool(nf['m'] in (50,75,100) and nf['dir']), nf)
    check('N4 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
