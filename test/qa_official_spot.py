# build-54 시험 (2묶음): U-43 상태창 같은 틀, U-44 시·구 띄어쓰기, U-49 수온 섞기
# 바탕은 qa_b49 (가짜 조석·바람·주소·관측소 응답 + 시험용 지도)
import sys
_c=open('test/qa_b49.py').read()
head=_c.split("    # ── U-10 상태창 ──")[0]
body=r'''
    go(13,34.9257,128.0496,0); pg.wait_for_timeout(1500)
    E("__QA.OFFR.rows=null; __QA.OFFR.load=null")
    E("__QA.select(34.9260,128.0498,null)"); pg.wait_for_timeout(800)
    E("__QA.pointView('sheet')"); pg.wait_for_timeout(1500)
    r=E("(()=>{const e=document.querySelector('#officialSpot'); const R=e.getBoundingClientRect(); return [e.hidden, e.textContent, R.width>0&&R.height>0];})()")
    check('O1 공식 포인트 500m 안이면 상세에 한 줄 + 출처·기준일·현장 확인', r and r[0] is False and '공식 갯바위 포인트' in r[1] and '직선' in r[1] and '2022-12-31' in r[1] and '현장 확인' in r[1] and r[2], r)
    check('O2 가까운 포인트 이름이 삼천포대교 밑', r and '삼천포대교' in r[1], r)
    E("__QA.select(34.70,127.60,null)"); pg.wait_for_timeout(1200)
    r2=E("document.querySelector('#officialSpot').hidden")
    check('O3 500m 안에 공식 포인트가 없으면 줄을 숨김', r2 is True, r2)
    n=E("(()=>{const o=__QA.officialNear(34.9260,128.0498); const f=__QA.officialNear(34.92570,128.04959); return [o&&Math.round(o.m), f&&Math.round(f.m), __QA.OFFR.rows.length];})()")
    check('O4 officialNear: 근처 거리·정확히 겹치면 0m·자료 1,076행', n and n[0] is not None and 0<=n[1]<=3 and n[2]==1076, n)
    sp=E("(()=>{const c={best:{sp:0.4,f:1},rocks:2,rule:0.6,ch:0.1,tc:0.5,tnote:'',kind:'보통',str:'mid',score:0.5,pb:0,pen:0,wav:0.5,wsp:3}; return __QA.scoreParts(c).rows[1].name;})()")
    check('O5 점수 근거 항목 이름은 그대로(점수 불변 확인)', sp=='주변 암초', sp)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
'''
pre,inner=head.split("exec(src+r'''")
exec(pre+"exec(src+r'''"+inner+body+"''')")
