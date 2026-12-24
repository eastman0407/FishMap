# 묶음제외: 흐름선 견줌 그림을 만드는 도구다(MOCK_OUT 환경 변수가 있어야 돈다)
import sys, time, base64
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
OUT=__import__('os').environ['MOCK_OUT']
exec(src+'''
    go(13,34.92,128.07,6000)
    for _ in range(60):
        if not E("__QA.RD.loading"): break
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(3000)
    sets={'before':(180,2.2,1,0.16,0.2,1.8),'after':(300,1.6,0.75,0.12,0.10,1.4)}
    for name,(d,lw,a,tau,zs,zm) in sets.items():
        E(f"Object.assign(__QA.FLOWVIS,{{dens:{d},lw:{lw},a:{a},tau:{tau},zs:{zs},zmax:{zm}}})")
        go(14,34.92,128.07,1500); go(13,34.92,128.07,4500)
        n=E("document.querySelector('#flow').toDataURL('image/png')")
        open(OUT+'/'+name+'.png','wb').write(base64.b64decode(n.split(',')[1]))
        print(name,E("[document.querySelector('#flow').width,document.querySelector('#flow').height]"))
    br.close()
''')
