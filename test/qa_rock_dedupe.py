# build-54 시험 (2묶음): U-43 상태창 같은 틀, U-44 시·구 띄어쓰기, U-49 수온 섞기
# 바탕은 qa_b49 (가짜 조석·바람·주소·관측소 응답 + 시험용 지도)
import sys
_c=open('test/qa_b49.py').read()
head=_c.split("    # ── U-10 상태창 ──")[0]
body=r'''
    go(13,35.30055,129.26012,0); pg.wait_for_timeout(1500)
    E("__QA.rockEnsure()"); pg.wait_for_timeout(2500)
    r=E("(()=>[__QA.rockCount(35.30055,129.26012),__QA.rockCount(34.77362,127.74713),__QA.ROCK.data.length])()")
    check('D1 실제 자료: 기장 칠암 300m 안 4행 → 2곳', r and r[0]['rocks']==2, r)
    check('D2 실제 자료: 여수 만성리 2행 → 1곳', r and r[1]['rocks']==1, r)
    check('D3 자료 자체는 그대로(9,762행)', r and r[2]==9762, r)
    m=E("(()=>{__QA.ROCK.data=[[35,129,1],[35,129,0],[35.0004,129,1],[35.0007,129.0005,0],[35.0007,129.0005,0],[36,130,1]]; return [__QA.rockCount(35,129),__QA.rockCount(36,130),__QA.rockCount(37,131)];})()")
    check('D4 같은 좌표(간출+노출)는 1곳, 가까워도 다른 좌표는 따로: 6행 안 4행→3곳(간출 2)', m and m[0]['rocks']==3 and m[0]['gan']==2, m)
    check('D5 암초 1개·없음', m and m[1]['rocks']==1 and m[2]['rocks']==0, m)
    k=E("(()=>{const d=[]; for(let i=0;i<8;i++){d.push([35,129+Math.floor(i/2)*0.0008,i%2]);} __QA.ROCK.data=d; const n=__QA.rockCount(35,129).rocks; return [n, 22*Math.min(n,4)/4];})()")
    check('D6 8행(좌표 4곳) → 4곳 → 암초 항목 22점 만점 유지', k and k[0]==4 and k[1]==22, k)
    k2=E("(()=>{const d=[]; for(let i=0;i<8;i++){d.push([35,129+Math.floor(i/4)*0.0008,i%2]);} __QA.ROCK.data=d; const n=__QA.rockCount(35,129).rocks; return [n, 22*Math.min(n,4)/4];})()")
    check('D7 8행(좌표 2곳) → 2곳 → 11점으로 내려감(지금은 만점)', k2 and k2[0]==2 and k2[1]==11, k2)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
'''
pre,inner=head.split("exec(src+r'''")
exec(pre+"exec(src+r'''"+inner+body+"''')")
