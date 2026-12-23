# 흐름선 점이 화면 가장자리·해안에 쌓이지 않는지
# 항내 추정 ON/OFF·과속·받기 실패 시험 (build-20). 실제 모양 모의 서버(9098) + 합성 OSM 타일
import sys, os, time, math, statistics as S
sys.argv=sys.argv[:2]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0]
src=src.replace("BRIDGE=r\"\"\"window.AndroidBridge={","BRIDGE=r\"\"\"window.__failN=0;window.__failBox=null;window.AndroidBridge={")
src=src.replace("  if(!url.includes('/roms/'))return reply(200,", """  if(url.includes('/roms/')&&window.__failBox){
    const q=new URL(url).searchParams;
    const lat=(Number(q.get('ymin'))+Number(q.get('ymax')))/2;
    const lon=(Number(q.get('xmin'))+Number(q.get('xmax')))/2;
    const [south,north,west,east]=window.__failBox;
    // 요청 범위에는 블록 밖 여유분이 있으므로 블록 중심으로 고른다.
    if(lat>south&&lat<north&&lon>west&&lon<east){window.__failN++;return reply(-1,'timeout');}
  }
  if(!url.includes('/roms/'))return reply(200,""")
exec(src+'''
    def wait(js,limit):
        t=time.time()
        while time.time()-t<limit:
            if E(js): return round(time.time()-t,1)
            pg.wait_for_timeout(200)
        return None
    pg.click('[data-main-tab=map]'); pg.wait_for_timeout(500)
    E("(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='알겠어요'); if(b)b.click();})()")
    MET="""(()=>{const W=__QA.W(),H=__QA.H(),P=__QA.parts,c={};let edge=0;for(const p of P){if(p.x<3||p.y<3||p.x>W-3||p.y>H-3)edge++;const k=(p.x>>3)+','+(p.y>>3);c[k]=(c[k]||0)+1;}const v=Object.values(c);return {n:P.length,edge,max:Math.max(...v),crowd:v.filter(n=>n>=6).reduce((a,b)=>a+b,0)};})()"""
    for z in (16,17):
        go(z,34.9336,128.0325,6000)
        E("if(document.querySelector('#simBtn').getAttribute('aria-pressed')!=='true'&&!__QA.SIM.on)document.querySelector('#simBtn').click()")
        pg.wait_for_timeout(1500); wait("__QA.SIM.on&&__QA.SIM.done",180)
        best=E("""(()=>{let bt=0,bv=-1;for(let m=0;m<=1440;m+=60){const c=_map.getCenter(),v=__QA.baseAt(c.lat,c.lng,m/60);const s=v?Math.hypot(v.vE,v.vN):0;if(s>bv){bv=s;bt=m;}}return [bt,bv];})()""")
        E(f"const s=document.querySelector('#slider');s.value={best[0]};s.dispatchEvent(new Event('input'))")
        pg.wait_for_timeout(2000); wait("__QA.SIM.done",180)
        if z==17: wait("!__QA.EDDY.job&&__QA.SIM.view.map(k=>__QA.SIM.tiles.get(k)).some(T=>T&&T.cur&&T.cur.eu)",420)
        pg.wait_for_timeout(12000)
        m=[]
        for i in range(3): m.append(E(MET)); pg.wait_for_timeout(1500)
        print(z,best,m)
        pg.screenshot(path=os.environ['QA_DIR']+f'/slide_z{z}.png')
        check(f'S{z}a 화면 가장자리에 점이 쌓이지 않음', max(x['edge']/x['n'] for x in m)<0.05, [x['edge'] for x in m])
        check(f'S{z}b 한곳(8px 칸)에 점이 뭉치지 않음', max(x['crowd']/x['n'] for x in m)<0.03, [(x['max'],x['crowd']) for x in m])
    check('S9 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
