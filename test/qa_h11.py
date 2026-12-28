# H-11 시험 (build-50): 다시 켜도 항내 계산을 저장에서 꺼내 씀 — 94m 결과를 줄여 저장해 23m 열쇠가 바뀌던 문제
# H-11 시험: 낚시 기준 고정 색 + 확대 시 계산 줄이기(멈춘 뒤 시작·대략 표시·이어서 계산·폰 저장) (build-23)
import sys, time, statistics as S
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None

    SPY="(()=>{const D=__QA.SIMDB;if(D.__spy)return;D.__spy=1;window.__put=[];window.__get=[];const p=D.put.bind(D),g=D.get.bind(D);D.put=(k,v)=>{__put.push(k);return p(k,v)};D.get=k=>g(k).then(r=>{__get.push([k,!!(r&&r.u)]);return r})})()"
    E("document.querySelector('#flowBtn').click()")  # 2026-12-26: 흐름선+항내 추정은 기본 켜짐 → 끈 상태에서 시작
    E("document.querySelector('#flowBtn').click()"); E(SPY)
    go(16,34.882,128.096,0); wait("__QA.SIM.on&&__QA.SIM.done",240); pg.wait_for_timeout(1500)
    P1=E("__put")
    # build-66: 화면 계산을 끝낸 고정 격자에서 기대하는 저장 열쇠를 따로 기록한다.
    KEYS="__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).filter(t=>t?.cur?.done).map(t=>__QA.simKey(t,t.cur.t,t.cur.h))"
    wait(KEYS+".length>0",30)   # 다시 그리는 순간에는 잠깐 비어 있다
    keys=E(KEYS); P1=E("__put")
    pg.reload(); pg.wait_for_timeout(1500); E("__QA.CONF.realData=true"); E(SPY)
    # 어느 구역을 계산했는지 적는다. 켜자마자 보이는 첫 화면 구역(저장된 적 없음)의 계산은 저장 재사용과 관계없다
    E("(()=>{let v=__QA.SIM.lastTile;window.__jobs=[];Object.defineProperty(__QA.SIM,'lastTile',{configurable:true,get:()=>v,set:k=>{v=k;if(k)__jobs.push(k)}})})()")
    E("document.querySelector('#flowBtn').classList.contains('on')||document.querySelector('#flowBtn').click()")
    go(16,34.882,128.096,0); t_re=wait("__QA.SIM.on&&__QA.SIM.done",120); steps=E("__jobs.filter(k=>__QA.SIM.view.includes(k)).length")
    # (build-51) 다시 켠 뒤 저장 열쇠 조회가 감시 설치보다 먼저 일어날 수 있어, 처음 열쇠들을 지금 직접 조회해 저장소에 남아 있는지 확인
    stored=pg.evaluate("keys=>Promise.all(keys.map(k=>__QA.SIMDB.get(k).then(r=>!!(r?.u?.length&&r?.v?.length))))", keys)
    check('H1 계산이 끝나면 화면의 고정 격자 결과가 폰에 저장됨', bool(keys) and set(keys)<=set(P1) and all(k.split('|')[1].startswith('15:') for k in keys), [keys,P1])
    check('H2 앱을 다시 켜면 저장된 고정 격자 결과를 모두 찾음 (열쇠 동일)', bool(stored) and all(stored), [keys,stored])
    check('H3 다시 켠 뒤 계산 0회·3초 이내 (H-11)', steps==0 and t_re is not None and t_re<3, f'{t_re}초, 계산 {steps}회')
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
