# 조류 예보를 하나도 못 받았을 때 지도 딱지가 초록 '실제'로 남지 않는지, 다시 받으면 '실제'로 돌아오는지 본다
import sys
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py',encoding='utf-8').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
MARK="  if(!url.includes('/roms/'))return reply("
assert src.count(MARK)==1
src=src.replace(MARK,"  if(url.includes('/roms/')&&window.__romsDown)return reply(500,'down');\n"+MARK)
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__romsDown=true;')
exec(src+'''
    BADGE="[document.querySelector('.samplebadge').textContent,getComputedStyle(document.querySelector('.samplebadge')).backgroundColor,__QA.RD.pts.length,__QA.RD.loading]"
    def wait(ok,limit=40):
        import time
        t=time.time()
        while time.time()-t<limit:
            b=E(BADGE)
            if ok(b): return b
            pg.wait_for_timeout(300)
        return E(BADGE)
    go(13,34.92,128.07,0)
    bad=wait(lambda b:'못 받' in b[0])
    check("G1 하나도 못 받으면 '예보 못 받음'", bad[0]=='예보 못 받음' and bad[2]==0, bad)
    E("window.__romsDown=false; _map.panBy([40,0],{animate:false})")
    good=wait(lambda b:b[2]>0 and not b[3] and '계산 중' not in b[0],120)
    check("G2 다시 받으면 '실제'로 돌아오고 색도 바뀐다", good[0] in ('실제','항내 추정') and good[1]!=bad[1], good)
    print(f"결과: {sum(res)}/{len(res)}"); br.close()
    sys.exit(0 if all(res) else 1)
''')
