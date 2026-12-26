# 계산 단계 표시 시험 (build-25). build-40(REQ-69): 단계·칸 크기는 배지에서 빼고 진단·simLevelText()로만 → 단계 값은 simLevelText()로 확인, 배지에는 '칸'이 없어야 함
import sys, time, re
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return True
            pg.wait_for_timeout(300)
    B="__QA.simLevelText()"; BG="document.querySelector('.samplebadge').textContent"
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    # build-66: 같은 위도에서는 확대와 관계없이 47m 칸·8.0km 구역을 표시한다.
    fixed='고정(칸 47m·구역 8.0km)'
    go(13,34.882,128.096,0); ready13=wait("__QA.SIM.on&&__QA.SIM.done",240); b13=E(B)
    check('L1 13단계: 고정 격자 크기 표시, 배지에는 상태만', ready13 and b13==fixed and '칸' not in E(BG), [b13,E(BG)])
    go(16,34.882,128.096,0); pg.wait_for_timeout(300); b16now=E(B); ready16=wait("__QA.SIM.sz===15&&__QA.SIM.on&&__QA.SIM.done",240); b16=E(B)
    check('L2 16단계: 바꾼 직후와 계산 완료 뒤에 같은 고정 격자', ready16 and b16now==b16==fixed, [b16now,b16])
    go(11.5,34.882,128.096,0); ready11=wait("__QA.SIM.sz===15",240); b11=E(B)
    check('L3 11.5단계: 축소한 뒤에도 같은 고정 격자', ready11 and b11==fixed, b11)
    E("document.querySelector('#flowBtn').click()"); go(13,34.882,128.096,2500)
    check('L4 OFF면 배지에 단계 표시 없음', '칸 ' not in E(BG), E(BG))
    d=pg.evaluate("__QA.runDiag()"); check('L5 진단에도 단계 표시', '단계' in d)
    check('L6 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
