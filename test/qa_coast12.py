# 바다·뭍 자료(assets/coast12) 시험 (2026-12-24, 사용자 지적 "육지 위로 유속흐름이 보여"):
# 해안선 위에 떨어진 수심점 하나가 곶·섬을 바다로 만들던 문제. 틀렸던 자리와 전국 무작위 점을 지도 그림에서 읽은 물·뭍과 대조한다.
import json, math, os, sys, time, zlib
sys.argv=sys.argv[:1]
DIR=os.environ.get('COAST12','app/src/main/assets/coast12'); T={}
def cell(la,lo):
    n=256*2**17/12; x=(lo+180)/360*n; s=math.sin(math.radians(la)); y=(0.5-math.log((1+s)/(1-s))/(4*math.pi))*n; k=(int(x)//512,int(y)//512)
    if k not in T:
        p=f'{DIR}/{k[0]}_{k[1]}.bin'; T[k]=zlib.decompress(open(p,'rb').read()) if os.path.exists(p) else None
    return None if T[k] is None else T[k][int(y)%512*512+int(x)%512]
LAND=[('노량 앞 곶',34.9437,127.8915),('비양도',33.4095,126.2265),('완도 남쪽 섬',34.2064,126.6348),('진해만 섬',35.0631,128.6352),('고성 앞 섬',34.8385,128.3403)]
SEA=[('노량 물목',34.9470,127.8840),('비양도 남쪽 물목',33.4000,126.2300),('장봉도 남쪽',37.5200,126.3300),('아산만 안쪽',36.9037,126.8306),('대진 앞바다',38.5050,128.4450),('석모수로',37.7400,126.3412),('교동 남쪽',37.7450,126.2600),('백령도 남쪽',37.8800,124.7000),('연평도 남쪽',37.6400,125.7000),('금능포구',33.3905,126.2281)]
pre=[]
def ck(n,ok,d): pre.append(bool(ok)); print(('✅ ' if ok else '❌ ')+n,d)
v=[(n,cell(a,b)) for n,a,b in LAND]; ck('C1 바다로 잘못 칠했던 곶·섬이 뭍',all(x==1 for _,x in v),v)
v=[(n,cell(a,b)) for n,a,b in SEA]; ck('C2 물목·만 안쪽은 바다',all(x==0 for _,x in v),v)
P=json.load(open('test/tools/coast12_points.json',encoding='utf-8'))['점']; got=[(w,cell(a,b),a,b) for a,b,w in P]; use=[g for g in got if g[1] is not None]
good=sum((c>0)==(w>0) for w,c,_,_ in use); wet=[g[2:] for g in use if g[0]==1 and g[1]==0]
ck('C3 전국 무작위 점이 지도와 98% 넘게 맞음',len(use)>1850 and good>=len(use)*.98,[good,len(use)])
ck('C4 뭍을 바다로 본 곳이 0.6% 아래',len(wet)<=len(use)*.006,[len(wet),wet[:8]])
def wall(pts): return [max(cell(a+i*5e-5,b+j*5e-5) for i in (-1,0,1) for j in (-1,0,1)) for a,b in pts]
v=wall([(34.9260,128.0640),(34.9255,128.0640),(34.9250,128.0640)]); g=[cell(34.92640,128.0640),cell(34.9255,128.0650),cell(34.9255,128.0625)]
ck('C10 삼천포구항 서쪽 둑(한 칸보다 얇고 종류가 방파제가 아님)이 벽이고, 다리 밑 틈과 양쪽은 물',all(x==2 for x in v) and g==[0,0,0],[v,g])
def along(l):   # 선을 약 5m 간격으로 따라간 점
    return [(p[1]+(q[1]-p[1])*i/n,p[0]+(q[0]-p[0])*i/n) for p,q in zip(l,l[1:]) for n in [max(1,int(math.hypot((q[0]-p[0])*90000,(q[1]-p[1])*111000)/5))] for i in range(n+1)]
X=json.load(open('DB/coastal_points/extra_breakwaters.json',encoding='utf-8'))['items']; bad=[]
for it in X:
    c=[(a,b) for a,b in along(it['line']) if cell(a,b) is not None]; m=sum(max((cell(a+i*1e-4,b+j*1e-4) or 0) for i in (-1,0,1) for j in (-1,0,1))==0 for a,b in c)
    if not c or m: bad.append((it['osm'],m,len(c)))
ck('C12 공식 해안선에 없던 방파제(위성사진 확인 55개)가 끊긴 데 없이 벽',len(X)==55 and not bad,bad[:5])
v=[cell(37.4192,129.2160),cell(37.4128,129.2194),cell(36.6765,129.4541)]; g=[cell(35.15472,129.15711),cell(35.1550,129.1600),cell(35.4980,129.4330)]
ck('C13 맹방 방파제·후포 물양장은 물이 아니고, 해운대 수중 구조물과 일산 방파제 안쪽은 물',all(x>0 for x in v) and g==[0,0,0],[v,g])
LOW=zlib.decompress(open('app/src/main/assets/coast-low.bin','rb').read())
def low(la,lo):
    n=2**25/192; X=int((lo+180)/360*n)-147840; s=math.sin(math.radians(la)); Y=int((0.5-math.log((1+s)/(1-s))/(4*math.pi))*n)-67008
    return None if not(0<=X<3584 and 0<=Y<3328) else LOW[(Y*3584+X)>>3]>>(7-(X&7))&1
lu=[(w,low(a,b)) for a,b,w in P]; lu=[g for g in lu if g[1] is not None]; lg=sum((c==0)==(w>0) for w,c in lu); v=[low(35.5,127.6),low(36.5,128.0),low(34.0,127.9),low(36.5,125.6),low(33.38,126.55)]
ck('C8 줄인 바다·뭍 자료가 지도와 94% 넘게 맞고, 내륙·한라산은 뭍, 먼바다는 바다',lg>=len(lu)*.94 and v==[0,0,1,1,0],[lg,len(lu),v])
if DIR!='app/src/main/assets/coast12': print(f"결과: {sum(pre)}/{len(pre)}"); sys.exit()
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+'''
    res[:0]=pre
    def until(js,limit=120):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return time.time()-t
            pg.wait_for_timeout(300)
        return None
    E("document.querySelector('#flowBtn').getAttribute('aria-pressed')==='true'||document.querySelector('#flowBtn').click()")
    for n,(la,lo),(sa,so) in (('노량',(34.9437,127.8915),(34.9470,127.8840)),('비양도',(33.4095,126.2265),(33.4000,126.2300)),('거진 북쪽',(38.4600,128.4500),(38.4650,128.4560))):
        go(14,la,lo,800); until("(()=>{const p=_map.project([%f,%f],15);return __QA.SIM.view.some(k=>{const T=__QA.SIM.tiles.get(k);return T&&T.solid&&p.x>=T.ox&&p.y>=T.oy&&p.x<T.ox+12*T.gx&&p.y<T.oy+12*T.gy;});})()"%(la,lo),30); until("__QA.SIM.done",150); pg.wait_for_timeout(500)
        w="(()=>{const p=_map.latLngToContainerPoint([%f,%f]); return __QA.isWater(p.x,p.y);})()"
        check('C5 '+n+': 흐름선 바다 판정 — 곶·섬은 뭍, 물목은 바다', E(w%(la,lo)) is False and E(w%(sa,so)) is True, [E(w%(la,lo)),E(w%(sa,so))])
        r=E("(()=>{const p=_map.project([%f,%f],15); for(const k of __QA.SIM.view){const T=__QA.SIM.tiles.get(k); if(!T||!T.solid)continue; const i=Math.floor((p.x-T.ox)/12),j=Math.floor((p.y-T.oy)/12); if(i>=0&&j>=0&&i<T.gx&&j<T.gy)return T.solid[j*T.gx+i];} return null;})()"%(la,lo))
        check('C6 '+n+': 유속 계산도 그 자리를 벽으로 봄', r==1, r)
    pg.route('**/tile.openstreetmap.org/**',lambda r:r.abort())   # 지도 그림을 하나도 못 받는 때
    for z,(la,lo),sea in ((8,(35.5,127.6),(34.55,127.95)),(10,(36.35,127.4),None),(11,(33.38,126.55),None),(9,(35.05,127.75),(34.55,127.95))):
        go(z,la+.01,lo+.01,1500); pg.wait_for_timeout(1200)
        w="(()=>{const p=_map.latLngToContainerPoint([%f,%f]); return __QA.isWater(p.x,p.y);})()"
        got=[E(w%(la,lo)),E(w%sea) if sea else None]
        check(f'C9 지도 그림 없이 확대 {z}: 뭍에는 흐름선 없음, 바다에는 있음', got[0] is False and got[1] in (True,None), got)
    go(16,34.9255,128.0650,800); until('__QA.SIM.view.length>0',20)
    W="""(()=>{const f=(la,lo)=>{const p=_map.project([la,lo],15);for(const T of __QA.SIM.tiles.values()){if(T.lv!==15||!T.solid)continue;const i=Math.floor((p.x-T.ox)/12),j=Math.floor((p.y-T.oy)/12);if(i>=0&&j>=0&&i<T.gx&&j<T.gy)return T.solid[j*T.gx+i];}return null;};
      return [f(34.9260,128.0640),f(34.9255,128.0640),f(34.9250,128.0640),f(34.9255,128.0650)];})()"""
    until("("+W+")[3]!==null",40); r=E(W)
    check('C11 유속 계산 지도에서도 둑은 벽이고 항 안은 물', r==[1,1,1,0], r)
    check('C7 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
