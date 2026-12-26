# A-01 (build-121): 갇힌 물칸 — 바깥 바다와 길이 끊겨 유속이 0.00으로 수렴하는 칸
# 왜 시험으로 남기나: 이 고침은 "모델이 계산해 낸 0을 믿지 않는다"는 판단이다.
#   잘못 쓰면 **진짜로 흐르는 칸을 갇혔다고 지워 버린다** — 그쪽이 0.00보다 나쁘다.
#   그래서 A2·A3이 시험 쪽에서 **따로 다시 번져 나가** 앱이 고른 칸과 맞는지 본다.
#   앱의 답을 그대로 베끼면 틀려도 같이 틀린다.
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

    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    go(15,34.924,128.045,1500)   # 사천 동서동 앞 — 0.00 m/s 신고가 온 자리
    ok=wait("(()=>{const s=__QA.SIM;return s.view.some(k=>{const T=s.tiles.get(k);return T&&T.solid&&T.trapped})})()",90)

    v=E("(()=>{const s=__QA.SIM,o=[];for(const k of s.view){const T=s.tiles.get(k);"
        "if(T&&T.solid&&T.trapped)o.push([k,T.gx,T.gy,T.trapped.length,T.trapN]);}return o})()")
    check('A1 화면 구역마다 갇힌 물칸 표가 실린다 (길이가 격자와 같다)',
          bool(ok) and len(v)>0 and all(x[3]==x[1]*x[2] and x[4]>=0 for x in v), v)
    KEY=v[0][0]

    # ---- A2·A3 시험이 따로 번져 나가 다시 센다 ----
    grid=E("(()=>{const T=__QA.SIM.tiles.get('%s');"
           "return {gx:T.gx,gy:T.gy,solid:Array.from(T.solid),trapped:Array.from(T.trapped)}})()" % KEY)
    gx,gy=grid['gx'],grid['gy']; solid=grid['solid']; trapped=grid['trapped']
    reach=bytearray(gx*gy); stack=[]
    for i in range(gx*gy):
        if solid[i]: continue
        X,Y=i%gx,i//gx
        if X==0 or Y==0 or X==gx-1 or Y==gy-1:
            reach[i]=1; stack.append(i)
    while stack:
        c=stack.pop(); X,Y=c%gx,c//gx
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if not dx and not dy: continue
                bx,by=X+dx,Y+dy
                if bx<0 or by<0 or bx>=gx or by>=gy: continue
                j=by*gx+bx
                if solid[j] or reach[j]: continue
                reach[j]=1; stack.append(j)
    mine={i for i in range(gx*gy) if not solid[i] and not reach[i]}
    theirs={i for i in range(gx*gy) if trapped[i]}
    check('A2 앱이 갇혔다고 한 칸은 시험이 따로 세어도 갇혀 있다 (헛되이 지우지 않는다)',
          theirs<=mine, {'앱':len(theirs),'시험':len(mine),'앱에만':sorted(theirs-mine)[:8]})
    check('A3 갇힌 칸을 하나도 빠뜨리지 않았다',
          mine<=theirs, {'시험에만':sorted(mine-theirs)[:8]})

    # ---- A4 갇힌 칸은 여덟 방향 어디로도 바깥에 못 닿는다 (뜻 자체를 본다) ----
    bad=[]
    for i in list(theirs)[:400]:
        X,Y=i%gx,i//gx
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                if not dx and not dy: continue
                bx,by=X+dx,Y+dy
                if bx<0 or by<0 or bx>=gx or by>=gy: continue
                j=by*gx+bx
                if not solid[j] and reach[j]: bad.append((i,j))
    check('A4 갇힌 칸 옆에 바깥과 이어진 물칸이 없다 (있으면 갇힌 게 아니다)', bad==[], bad[:5])

    # ---- A5 읽는 쪽이 갇힌 칸을 뺀다 ----
    # 계산이 끝난 구역에서 '바깥과 이어진' 물칸 하나를 고른 뒤, 그 칸을 갇혔다고 세워 보고
    # 읽는 쪽이 정말 값을 안 내주는지 본다. (SC=12 — 구역 171칸 × 12px)
    ready=wait("(()=>{const T=__QA.SIM.tiles.get('%s');return !!(T&&T.cur&&T.cur.done)})()" % KEY,120)
    spot=E("""(()=>{const T=__QA.SIM.tiles.get('%s');if(!T||!T.cur||!T.cur.done)return null;
      for(let Y=30;Y<T.gy-30;Y++)for(let X=30;X<T.gx-30;X++){const i=Y*T.gx+X;
        if(!T.solid[i]&&!T.trapped[i]){const x=T.ox+(X+0.5)*12,y=T.oy+(Y+0.5)*12;
          const ll=__QA.map.unproject([x,y],T.lv);return {i:i,x:x,y:y,lat:ll.lat,lng:ll.lng};}}
      return null})()""" % KEY)
    rd=lambda: E("(()=>{const v=__QA.currentAtWorld(%r,%r,%r,%r,__QA.tH());return v?[!!v.est,!!v.pend]:'없음'})()"
                 % (spot['x'],spot['y'],spot['lat'],spot['lng'])) if spot else None
    before=rd()
    E("(()=>{for(const k of __QA.SIM.view){const T=__QA.SIM.tiles.get(k);if(T&&T.trapped){T._bak=T.trapped;T.trapped=new Uint8Array(T.trapped.length).fill(1);}}return 1})()")
    pg.wait_for_timeout(150)
    after=rd()
    E("(()=>{for(const k of __QA.SIM.view){const T=__QA.SIM.tiles.get(k);if(T&&T._bak){T.trapped=T._bak;delete T._bak;}}return 1})()")
    back=rd()
    check('A5 갇혔다고 세운 칸에서는 항내 추정을 안 내준다 (되돌리면 다시 나온다)',
          bool(ready) and before==[True,False] and after=='없음' and back==[True,False],
          {'전':before,'갇힘':after,'되돌림':back})

    # ---- A7·A8 손으로 만든 격자로 판별 자체를 잰다 ----
    # 왜 필요한가: 가짜 지도에는 물주머니가 하나도 없어서 A1~A4가 **빈 집합끼리 비교**하고
    #   통과한다(trapN이 어느 구역이나 0이다). 그러면 "안 틀렸다"만 보이고 "맞다"는 안 보인다.
    #   그래서 갇힌 칸이 있는 격자를 손으로 세워 `simTrapped`를 직접 부른다.
    #   격자는 10×10, 1은 벽이다. 가운데 못(3,3)~(4,4)은 벽으로 둘러 갇혔고,
    #   왼쪽 아래 만(0,8)~(1,9)은 타일 가장자리에 닿아 바깥 바다다.
    g=[
      "0000000000",
      "0000000000",
      "0011110000",
      "0010010000",
      "0010010000",
      "0011110000",
      "0000000000",
      "0111111111",   # 만을 가로막는 벽 — 다만 왼쪽 끝이 열려 가장자리로 이어진다
      "0000000000",
      "0000000000",
    ]
    solid2=[1 if ch=='1' else 0 for row in g for ch in row]
    out=E("(()=>{const s=new Uint8Array(%s);return Array.from(__QA.simTrapped(s,10,10))})()"
          % repr(solid2).replace(' ',''))
    got={i for i,x in enumerate(out) if x}
    want={3*10+3,3*10+4,4*10+3,4*10+4}   # 못 네 칸만 갇혔다
    check('A7 벽으로 둘러싼 못 네 칸만 갇혔다고 센다 (가장자리로 이어진 곳은 안 센다)',
          got==want, {'센 칸':sorted(got),'기대':sorted(want)})

    # 대각선으로만 이어진 칸은 **갇힌 게 아니다** — 풀개가 D2Q9라 대각선으로 흐른다.
    #   네 방향으로 세는 코드였다면 이 시험이 떨어진다. 그게 이 시험의 목적이다.
    # (2,2)의 네 이웃은 모두 벽이다. 다만 대각선 (3,1)이 물이고, 그 칸은 오른쪽 가장자리로 이어진다.
    g2=[
      "00000",
      "01100",   # X3이 비었다 — 여기가 대각선 통로다
      "01010",   # 가운데 (2,2) — 위·아래·좌·우가 다 벽
      "01110",
      "00000",
    ]
    solid3=[1 if ch=='1' else 0 for row in g2 for ch in row]
    out2=E("(()=>{const s=new Uint8Array(%s);return Array.from(__QA.simTrapped(s,5,5))})()"
           % repr(solid3).replace(' ',''))
    check('A8 대각선으로 트인 칸은 갇혔다고 안 센다 (네 방향으로 셌다면 여기서 떨어진다)',
          sum(out2)==0, {'갇혔다고 센 칸':[i for i,x in enumerate(out2) if x]})

    # A6은 안 만든다 — ⚙️ 진단은 실제 API를 두드려서 시험에 넣으면 그물이 아니라 날씨가 된다.
    #   진단 줄(`갇힌 물칸: N칸 …`)은 사람이 폰에서 읽는 용도다. docs/실기기점검.md에 적어 둔다.

    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
    print(f'결과 {sum(res)}/{len(res)}')
''')
