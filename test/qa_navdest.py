# build-54 시험 (2묶음): U-43 상태창 같은 틀, U-44 시·구 띄어쓰기, U-49 수온 섞기
# 바탕은 qa_b49 (가짜 조석·바람·주소·관측소 응답 + 시험용 지도)
import sys
_c=open('test/qa_b49.py').read()
head=_c.split("    # ── U-10 상태창 ──")[0]
body=r'''
    go(13,34.823,128.081,0); pg.wait_for_timeout(1500)
    E("""(()=>{const bc=320,br=384,data=new Array(bc*br).fill(10); for(let i=0;i<br;i++)for(let j=55;j<bc;j++)data[i*bc+j]=-9999;
      window.__EMBED=Object.assign(window.__EMBED||{},{'depth/index.json':{glon0:128.0,glat0:34.0,dlon:0.00164,dlat:0.00135,bc,br,land:-9999,tiles:['0_1']},'depth/0_1.json':{bx:0,by:1,data}});
      const D=__QA.DGRID; D.index=undefined; D.indexLoad=null; D.blocks.clear(); D.order.length=0;})()""")
    r=E("(async()=>{const a=await __QA.destOnLand(34.823,128.081); const b=a?await __QA.destOnLand(a.la,a.lo):'x'; const far=await __QA.destOnLand(33.0,129.5); return [a&&Math.round(a.m), b, far];})()")
    check('N1 바다 위 좌표 → 2km 안 육지 칸으로 옮김, 옮긴 점은 이미 땅이라 다시 안 옮김', r and r[0] is not None and 0<r[0]<=2000 and r[1] is None, r)
    check('N2 자료 없는 먼 바다는 옮기지 않고(None) 찍은 좌표 그대로', r and r[2] is None, r)
    E("__QA.select(34.823,128.081,null)"); pg.wait_for_timeout(800)
    E("__QA.pointView('card'); document.querySelector('#fcNav').click()"); pg.wait_for_timeout(300)
    E("window.__navLast=null; document.querySelector('#navDlg [data-nav=kakao]').click()"); pg.wait_for_timeout(1500)
    nl=E("window.__navLast&&window.__navLast.url||''")
    toast=E("document.querySelector('#toast').textContent")
    check('N3 바다 위에서 길 안내 → 옮겼다는 알림 + 주소 좌표가 찍은 곳과 다름', '바다 위라서' in toast and nl.startswith('kakaomap://') and '34.823000,128.081000' not in nl, [toast, nl[:90]])
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
'''
pre,inner=head.split("exec(src+r'''")
exec(pre+"exec(src+r'''"+inner+body+"''')")
