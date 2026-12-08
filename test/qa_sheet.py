"""일곱 바닥 시트 터치와 지도 범례를 확인한다."""
from pathlib import Path
source = Path('test/qa_realshape.py').read_text(encoding='utf-8').split('    c0=calls()')[0]
source = source.replace("br.new_page(viewport={'width':411,'height':700})", "br.new_page(viewport={'width':390,'height':780}, has_touch=True, is_mobile=True)")
exec(source + r'''
    cdp=pg.context.new_cdp_session(pg)
    def swipe(x,y,dy,delay):
        cdp.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        for i in range(1,11):
            pg.wait_for_timeout(delay)
            cdp.send('Input.dispatchTouchEvent', {'type':'touchMove','touchPoints':[{'x':x,'y':y+dy*i/10}]})
        cdp.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
        pg.wait_for_timeout(150)
    ids=['layerPanel','fishingPanel','setPanel','tidePanel','planPanel','comparePanel','favPanel']
    for name in ids:
        E("document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show'))")
        E(f"document.getElementById('{name}').classList.add('show')")
        pg.wait_for_timeout(350)
        box=pg.locator('#'+name+' > .pbox')
        box.evaluate("e=>{e.scrollTop=0}")
        rect=box.bounding_box(); x=rect['x']+rect['width']*.5; y=rect['y']+20
        swipe(x,y,rect['height']*.1,60)
        check(name+' 짧은 끌기는 유지',bool(E(f"document.getElementById('{name}').classList.contains('show')")))
        swipe(x,y,min(rect['height']*.4,760-y),35)
        check(name+' 긴 끌기는 닫힘',not E(f"document.getElementById('{name}').classList.contains('show')"))
        E(f"document.getElementById('{name}').classList.add('show')")
        pg.wait_for_timeout(350)
        box.evaluate("e=>{let a=document.createElement('div');a.className='qa-filler';a.style.height='1200px';e.append(a);e.scrollTop=400}")
        rect=box.bounding_box(); before=box.evaluate('e=>e.scrollTop')
        swipe(rect['x']+30,rect['y']+80,100,35)
        after=box.evaluate('e=>e.scrollTop')
        check(name+' 스크롤 우선',bool(before>0 and after<before and E(f"document.getElementById('{name}').classList.contains('show')")),[before,after])
        box.evaluate("e=>e.querySelector('.qa-filler').remove()")
    E("document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show'));document.getElementById('layerPanel').classList.add('show')")
    for ban,risk in [(False,True),(True,False),(False,False),(True,True)]:
        for ident,want in [('banBtn',ban),('banRiskBtn',risk)]:
            if E(f"document.getElementById('{ident}').getAttribute('aria-pressed')") != str(want).lower(): E(f"document.getElementById('{ident}').click()")
        got=E("[...document.querySelectorAll('#banLeg > .bl')].map(e=>!!e.getClientRects().length)")
        check('범례 상태 '+str((ban,risk)),got==[ban,ban,risk] and E("!!document.querySelector('#banLeg').getClientRects().length")==bool(ban or risk),got)
    check('추천 순위는 범례가 아님',not E("document.querySelector('#banLeg').textContent.includes('추천 순위')"))
    for width in [360,390,411]:
        pg.set_viewport_size({'width':width,'height':780})
        for scale in [.9,1,1.7]:
            E(f"document.documentElement.style.setProperty('--fs','{scale}')")
            got=E("""(()=>[...document.querySelectorAll('#banLeg .bl')].filter(e=>e.getClientRects().length).map(e=>{let w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),n,max=1;while(n=w.nextNode()){if(!n.textContent.trim())continue;let r=document.createRange();r.selectNodeContents(n);max=Math.max(max,new Set([...r.getClientRects()].filter(x=>x.width&&x.height).map(x=>Math.round(x.top))).size)}return max}))()""")
            check(f'범례 한 줄 {width} {scale}',bool(got) and all(n==1 for n in got),got)
    print(f'결과: {sum(res)}/{len(res)}')
    br.close()
    if not all(res): raise SystemExit(1)
''')
