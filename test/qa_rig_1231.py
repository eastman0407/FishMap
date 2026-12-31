"""어종 창: 낮밤 줄과 채비 그림 — 글이 그림 밖으로 안 나가고, 모든 어종에서 깨지지 않는다 (2026-12-31)."""
from pathlib import Path
exec((Path(__file__).parent / 'qa_zz_pick.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
OUT = """()=>[...document.querySelectorAll('.rigSvg')].flatMap(s=>{const w=s.viewBox.baseVal.width, h=s.viewBox.baseVal.height; return [...s.querySelectorAll('text')].filter(t=>{const b=t.getBBox(); return b.x<0||b.x+b.width>w||b.y+b.height>h+1}).map(t=>t.textContent)})"""
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    p = real(browser, errors); p.set_viewport_size({'width': 360, 'height': 780}); p.evaluate("()=>__QA.setPref('onbSeen','1')")
    p.evaluate("()=>__QA.speciesData()"); p.wait_for_timeout(800)
    r = p.evaluate("""()=>{const HIDE=['neungseongeo','jabari'], ids=[...__QA.SPECIES.cards.keys()], bad=[]; let rig=0, when=0; for(const id of ids){__QA.speciesOpen(id,document.body); const c=__QA.SPECIES.cards.get(id); const b=document.querySelectorAll('#speciesRig').length; if(b!==(c.rig&&!HIDE.includes(id)?1:0))bad.push(id+' rig'+b); if(c.rig)rig++; const has=[...document.querySelectorAll('#speciesLines dt')].some(d=>d.textContent==='낮밤'); if(has!==!!c.when)bad.push(id+' when'); if(c.when)when++; if(c.rig&&Object.values(c.rig).some(k=>!__QA.RIGS[k]))bad.push(id+' key');} return {n:ids.length,rig,when,bad}}""")
    print(r); check('R1 어종마다 그림·낮밤 줄이 자료대로', r['n'] == 69 or r['n'] == 70 and not r['bad'], r); check('R1b 어긋남 없음', not r['bad'], r['bad'])
    # 2026-12-31: 능성어·자바리는 자료에 인치쿠의 순서가 없어 메탈지그 그림을 보이지 않는다. 채비 글은 남는다
    r = p.evaluate("""()=>['neungseongeo','jabari'].map(id=>{__QA.speciesOpen(id,document.body); const g=[...document.querySelectorAll('#speciesLines dt')].find(d=>d.textContent==='채비'); return [document.querySelectorAll('#speciesRig,#speciesPanel .rigSvg').length,!!g?.nextElementSibling?.textContent.trim()];})""")
    check('R1c 능성어·자바리는 채비 그림 없이 채비 글만 보인다', r == [[0, True], [0, True]], r)
    p.evaluate("()=>{const d=document.createElement('div'); d.id='all'; d.style.cssText='position:absolute;left:0;top:0;width:1080px;display:grid;grid-template-columns:repeat(4,270px);background:var(--panel);z-index:99999'; d.innerHTML=Object.keys(__QA.RIGS).map(k=>'<figure style=\"margin:6px\"><figcaption style=\"color:var(--text);font-weight:700\">'+__QA.RIGS[k][0]+'</figcaption>'+__QA.rigSvg(k)+'</figure>').join(''); document.body.appendChild(d)}")
    check('R2 그림 안 글이 밖으로 안 나감', not p.evaluate(OUT), p.evaluate(OUT))
    p.close(); p = real(browser, errors); p.evaluate("()=>__QA.setPref('onbSeen','1')"); p.evaluate("()=>__QA.speciesData()"); p.wait_for_timeout(800)
    p.evaluate("()=>{const c=[...__QA.SPECIES.cards.values()].find(c=>c.name==='광어'); __QA.speciesOpen(c.id,document.body); document.querySelector('#speciesPhoto').hidden=true}"); p.wait_for_timeout(1200)
    errors = [e for e in errors if e != 'Failed to fetch']
    check('오류 없음', not errors, errors); browser.close()
