# D-05·D-06 (build-120): 저장된 가까운 칸을 먼저 그리고 뒤에서 갈아 끼운다
# 왜 시험으로 남기나: 이 한 수는 "묵은 값을 그려도 된다"고 허락한 것이다.
#   허락에는 울타리가 둘 붙어 있다 — (1) 한 칸(10분)까지만, (2) 그리는 동안 배지가 그렇게 말한다.
#   울타리가 조용히 풀리면 앱이 묵은 유속을 새 것처럼 보여 준다. 그 순간을 잡는 시험이다.
#   그리고 (3) 임시로 그렸다고 해서 진짜 계산을 멈추면 영영 묵은 채로 남는다 — P5가 본다.
import sys, time
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py',encoding='utf-8').read().split("    c0=calls()")[0]
exec(src+r'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return True
            pg.wait_for_timeout(250)
        return False

    # ---- 준비: 항내 추정을 켜고 진짜 결과 한 칸을 얻는다 (배열 길이를 알아야 가짜를 만든다) ----
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    go(15,34.882,128.096,1500)
    ready=wait("(()=>{const s=__QA.SIM;return s.view.some(k=>{const T=s.tiles.get(k);return T&&T.cur&&T.cur.done&&T.cur.u&&T.cur.u.length})})()",90)
    info=E("(()=>{const s=__QA.SIM;for(const k of s.view){const T=s.tiles.get(k);"
           "if(T&&T.cur&&T.cur.done&&T.cur.u&&T.cur.u.length)return {key:k,n:T.cur.u.length,t:T.cur.t};}return null})()")
    check('P0 준비 — 항내 추정이 한 칸이라도 계산을 끝냈다 (여기서 배열 길이를 얻는다)', bool(ready and info), info)
    KEY=info['key']; NN=info['n']; TS=info['t']

    PUT=("const put=(k,ms,h,n)=>{const u=new Int16Array(n),v=new Int16Array(n);"
         "for(let i=0;i<n;i++){u[i]=1200;v[i]=-800;}"
         "return __QA.SIMDB.put(k,{u,v,scale:1,at:Date.now()});};")

    # ---- P1 가까운 칸을 고른다 ----
    v=E("(async()=>{"+PUT+
        "const F={key:'qatest'};"
        "const base=+__QA.simKey(F,%d,'x').split('|')[2];"
        "await put('v73|qatest|'+(base-20*60000)+'|a',0,0,4);"
        "await put('v73|qatest|'+(base-10*60000)+'|b',0,0,4);"
        "await put('v73|qatest|'+(base+30*60000)+'|c',0,0,4);"
        "const r=await __QA.SIMDB.near(F,base,__QA.PROV_MAX_MIN*60000);"
        "return r?[r.offMin,r.ms-base]:null})()" % TS)
    check('P1 같은 구역의 가장 가까운 시각을 고른다 (-20·-10·+30 중 -10)', v==[10,-600000], v)

    # ---- P2 한 칸(10분)을 넘으면 안 쓴다 ----
    v=E("(async()=>{const F={key:'qatest'};"
        "const base=+__QA.simKey(F,%d,'x').split('|')[2];"
        "return [await __QA.SIMDB.near(F,base,5*60000), __QA.PROV_MAX_MIN]})()" % TS)
    check('P2 한 칸 밖은 안 받는다 (울타리가 조용히 넓어지면 여기서 걸린다)', v[0] is None and v[1]==10, v)

    # ---- P3a 같은 시각 저장이 있으면 그것을 쓴다 (0분 — 묵지 않았다) ----
    # P0에서 계산을 끝내며 SIMDB에 같은 시각 결과를 넣어 뒀다. 그 길이 먼저 살아 있어야 한다.
    E("(()=>{const T=__QA.SIM.tiles.get('%s');T.cur=null;__QA.simProvision([T],%d);return 1})()" % (KEY,TS))
    pg.wait_for_timeout(1200)
    v=E("(()=>{const T=__QA.SIM.tiles.get('%s');return T.cur?[T.cur.done,T.cur.prov,T.cur.h,T.cur.t,T.cur.u&&T.cur.u.length]:null})()" % KEY)
    check('P3a 같은 시각 저장이 있으면 그걸 쓴다 (0분 — 묵지 않았다)',
          v is not None and v[0] is True and v[1]==0 and v[2]=='prov' and v[3]==TS and v[4]==NN, v)

    # ---- P3b 시각 칸을 넘기면 한 칸 떨어진 저장을 쓴다 (D-05의 바로 그 장면) ----
    # 980분에 저장하고 990분에 열면 키가 달라져 13.8초를 다시 계산하던 자리다.
    E("(()=>{const T=__QA.SIM.tiles.get('%s');T.cur=null;__QA.simProvision([T],%d);return 1})()" % (KEY,TS+10))
    pg.wait_for_timeout(1200)
    v=E("(()=>{const T=__QA.SIM.tiles.get('%s');return T.cur?[T.cur.done,T.cur.prov,T.cur.h,T.cur.t]:null})()" % KEY)
    check('P3b 시각 칸을 넘겨도 한 칸 떨어진 저장을 먼저 그린다 (10분 묵은 값)',
          v is not None and v[0] is True and v[1]==10 and v[2]=='prov' and v[3]==TS+10, v)

    # ---- P4 배지가 묵었다고 말한다 ----
    E("__QA.updateBadge()"); pg.wait_for_timeout(120)
    v=E("[document.querySelector('.samplebadge').textContent, __QA.provTiles().length]")
    check('P4 그리는 동안 배지가 그렇게 말한다 (색만 바뀌고 글이 그대로면 거짓말이다)',
          '저장된 흐름' in v[0] and '10분' in v[0] and '갱신' in v[0] and v[1]>=1, v)

    # ---- P5 임시로 그렸어도 진짜 계산은 계속한다 ----
    E("__QA.simTimeChanged(true)"); pg.wait_for_timeout(900)
    v=E("(()=>{const T=__QA.SIM.tiles.get('%s');const q=__QA.SIM.queue.some(x=>x.tile===T);"
        "return [q, T.wantedHash!=='prov', __QA.SIM.job&&__QA.SIM.job.tile===T,"
        "!!(T.cur&&T.cur.done&&!T.cur.prov&&T.cur.h!=='prov'&&T.cur.h===T.wantedHash&&T.cur.t===__QA.SIM.wantT),"
        "T.cur&&[T.cur.h,T.cur.prov,T.cur.t,T.cur.done],T.wantedHash,__QA.SIM.wantT,T.state]})()" % KEY)
    check('P5 임시로 그려도 계산을 멈추지 않는다 (안 그러면 영영 묵은 채로 남는다)',
          (v[0] or v[2] or v[3]) and v[1], v)   # v[3]: 이미 진짜 결과로 갈아 끼웠다(빠른 PC·캐시). 임시 값에 머물면 h가 'prov'라 걸린다

    # ---- P6 진짜 결과 위에 묵은 값을 덮지 않는다 ----
    E(("(()=>{const T=__QA.SIM.tiles.get('%s');"
       "T.cur={u:new Float32Array(%d),v:new Float32Array(%d),scale:1,t:%d,h:T.wantedHash,done:true};return 1})()") % (KEY,NN,NN,TS))
    E("(()=>{const T=__QA.SIM.tiles.get('%s');__QA.simProvision([T],%d);return 1})()" % (KEY,TS))
    pg.wait_for_timeout(900)
    v=E("(()=>{const T=__QA.SIM.tiles.get('%s');return [T.cur.prov==null,T.cur.done]})()" % KEY)
    check('P6 맞는 값이 이미 있으면 묵은 값으로 덮지 않는다 (순서가 뒤집히면 여기서 걸린다)',
          v==[True,True], v)

    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
    print(f'결과 {sum(res)}/{len(res)}')
''')
