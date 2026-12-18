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
    sets={'A_현재':(180,2.2,1,0.16),'B_절충':(330,1.7,0.8,0.12),'C_성김':(480,1.5,0.72,0.10),'D_매우성김':(700,1.4,0.65,0.09)}
    for name,(d,lw,a,tau) in sets.items():
        E(f"Object.assign(__QA.FLOWVIS,{{dens:{d},lw:{lw},a:{a},tau:{tau}}})")
        go(14,34.92,128.07,1500); go(13,34.92,128.07,4500)
        n=E("document.querySelector('#flow').toDataURL('image/png')")
        open(OUT+'/'+name+'.png','wb').write(base64.b64decode(n.split(',')[1]))
        print(name,E("[document.querySelector('#flow').width,document.querySelector('#flow').height]"))
    br.close()
''')
