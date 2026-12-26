import json,csv,math,re,statistics,collections
a=6378137.0; f=1/298.257222101; e2=f*(2-f); ep2=e2/(1-e2); k0=0.9996; lat0=math.radians(38); lon0=127.5; FE=1000000; FN=2000000
def M(p): return a*((1-e2/4-3*e2**2/64-5*e2**3/256)*p-(3*e2/8+3*e2**2/32+45*e2**3/1024)*math.sin(2*p)+(15*e2**2/256+45*e2**3/1024)*math.sin(4*p)-(35*e2**3/3072)*math.sin(6*p))
M0=M(lat0)
def inv(x,y):
    M1=M0+(y-FN)/k0; mu=M1/(a*(1-e2/4-3*e2**2/64-5*e2**3/256)); e1=(1-math.sqrt(1-e2))/(1+math.sqrt(1-e2))
    p1=mu+(3*e1/2-27*e1**3/32)*math.sin(2*mu)+(21*e1**2/16-55*e1**4/32)*math.sin(4*mu)+(151*e1**3/96)*math.sin(6*mu)+(1097*e1**4/512)*math.sin(8*mu)
    N1=a/math.sqrt(1-e2*math.sin(p1)**2); T1=math.tan(p1)**2; C1=ep2*math.cos(p1)**2; R1=a*(1-e2)/(1-e2*math.sin(p1)**2)**1.5; D=(x-FE)/(N1*k0)
    lat=p1-(N1*math.tan(p1)/R1)*(D*D/2-(5+3*T1+10*C1-4*C1*C1-9*ep2)*D**4/24+(61+90*T1+298*C1+45*T1*T1-252*ep2-3*C1*C1)*D**6/720)
    lon=math.radians(lon0)+(D-(1+2*T1+C1)*D**3/6+(5-2*C1+28*T1-3*C1*C1+8*ep2+24*T1*T1)*D**5/120)/math.cos(p1)
    return math.degrees(lat),math.degrees(lon)
U='C:/Users/eastm/.claude/uploads/4e969c00-74a5-4db4-b5d2-0aaa7a4ad36f/'
off=[]
for x in csv.DictReader(open(U+'2f163f65-datago_15148580__________20221231_utf8.csv',encoding='utf-8-sig')):
    m=re.search(r'POINT \(([\d.]+) ([\d.]+)\)',x['공간정보']); off.append(inv(float(m.group(1)),float(m.group(2))))
rocks=json.load(open('app/src/main/assets/rocks.json',encoding='utf-8'))
sgg=json.load(open('app/src/main/assets/sgg.json',encoding='utf-8'))
def grid(P):
    g={}
    for r in P: g.setdefault((int(r[0]*100),int(r[1]*100)),[]).append(r)
    return g
G1=grid(rocks); G2=grid(off)
def cnt(G,la,lo,R=300):
    n=0
    for di in(-1,0,1):
        for dj in(-1,0,1):
            for r in G.get((int(la*100)+di,int(lo*100)+dj),[]):
                if math.hypot((la-r[0])*111000,(lo-r[1])*91000)<=R:n+=1
    return n
sc=lambda n:min(n,4)/4*0.2*110
pts=[]
for r in sgg:
    P=r['p']
    for i in range(0,len(P),2): pts.append((P[i],P[i+1]))
print('후보 해안 점',len(pts))
rows=[]
for la,lo in pts:
    c1=cnt(G1,la,lo); c2=cnt(G2,la,lo); rows.append((la,lo,c1,c2))
near=[r for r in rows if r[3]>0]
print('공식 포인트 300m 안에 걸린 후보 점:',len(near),'/',len(rows))
def stat(name,fn):
    d=[fn(r)-sc(r[2]) for r in near]
    print(f'{name}: 평균 +{statistics.mean(d):.1f}점, 중앙 +{statistics.median(d):.1f}, 최대 +{max(d):.1f}, +10점 이상 {sum(1 for x in d if x>=10)}곳')
stat('A 공식 1점=바위 1개',lambda r:sc(r[2]+r[3]))
stat('B 공식 1점=바위 4개(만점)',lambda r:sc(r[2]+4*r[3]))
stat('C 공식 1점=바위 2개',lambda r:sc(r[2]+2*r[3]))
print('현재 갯바위 항목 평균(전체 후보점):',round(statistics.mean(sc(r[2]) for r in rows),1),' 0점인 비율',round(100*sum(1 for r in rows if r[2]==0)/len(rows)),'%')
print('현재 평균(공식 포인트 근처):',round(statistics.mean(sc(r[2]) for r in near),1),' 0점 비율',round(100*sum(1 for r in near if r[2]==0)/len(near)),'%')
# 사천/삼천포 예
for nm,(la,lo) in {'삼천포대교 밑':(34.92570,128.04959),'신수도 남쪽':(34.88936,128.08053),'삼분갑':(34.95882,128.03211)}.items():
    print(nm,'현재',cnt(G1,la,lo),'개 →',round(sc(cnt(G1,la,lo)),1),'점 | 공식 1점 추가 시 A',round(sc(cnt(G1,la,lo)+cnt(G2,la,lo)),1),'B',round(sc(cnt(G1,la,lo)+4*cnt(G2,la,lo)),1))
