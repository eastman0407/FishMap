# build-55 시험: 날씨 그림
import sys
_c=open('test/qa_b49.py').read()
head=_c.split("    # ── U-10 상태창 ──")[0]
body=r'''
    # 2026-12-24: '지금 카드'의 쪽 넘김(#ncPages·#ncSlide·nowView)이 개편 때 없어져 그것만 재던 판정(C1~C4·S1~S4·B1·V1)을 뺐다.
    #   오늘 추천 줄은 qa_b42가, 카드 폭·글자 크기는 qa_b42 K3가 잰다. 여기에는 지금도 쓰는 날씨 그림만 남긴다.
    go(13,34.92,128.07,0); pg.wait_for_timeout(1800)
    # 날씨 그림
    # build-127: 같은 기상 분류에 날씨 SVG가 쓰인다.
    ic=E("""(()=>{const out={}; for(const [k,w] of Object.entries({sun:{sky:1,pty:0},cloud:{sky:3,pty:0},grey:{sky:4,pty:0},rain:{sky:4,pty:1},shower:{sky:3,pty:4},sleet:{sky:4,pty:2},snow:{sky:4,pty:3}})){const r=__QA.wxIcon(w,12); out[k]=[r.e,r.t];} const n=__QA.wxIcon({sky:1,pty:0},23); out.night=[n.e,n.t]; return out;})()""")
    want={'sun':['sun',''],'cloud':['partly-cloud',''],'grey':['cloud',''],'rain':['rain','비'],'shower':['shower','소나기'],'sleet':['sleet','비/눈'],'snow':['snow','눈'],'night':['moon','']}
    check('W1 날씨 그림: 맑음·구름많음·흐림·맑은 밤은 그림만, 비·소나기·비/눈·눈은 그림과 글자', ic==want, ic)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
'''
pre,inner=head.split("exec(src+r'''")
exec(pre+"exec(src+r'''"+inner+body+"''')")
