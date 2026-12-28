"""받는 사이 새 유속 예보가 나온 때: 버려진 옛 칸을 다시 받아 추천이 '유속 예보가 없어요'로 남지 않게 (2026-12-28)."""
from pathlib import Path

src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
RUN = """async mode=>{const R=__QA.ROMS, A=1798329600000, B=A+86400000, w=ms=>new Promise(r=>setTimeout(r,ms));
  const keep={f:R.fetchCell,k:R.key,m:R.mem,r:R.run,t:R.runOf}, asked={}; let out=false;
  R.mem=new Map(); R.run=A; R.key=()=>'x'; R.runOf=i=>i[0].run;
  R.fetchCell=async b=>{const k=b.w; asked[k]=(asked[k]||0)+1; const late=k===3; if(late)await w(60);
    if(late)out=true; if(out&&!late){if(mode==='down')throw new Error('끊김');}
    if(mode==='other'&&out&&!late){setTimeout(()=>R.mem.set('c'+k,{at:Date.now(),ttl:6e5,items:[{run:B,k}],run:B}),k===1?20:9e5); await w(k===1?5:60); throw new Error('끊김');}
    return {all:[{run:out?B:A,k}],total:1,pages:1,cached:false,ageMin:0,urls:[],mixed:false};};
  const cells=[1,2,3].map(k=>({key:'c'+k,b:{w:k},pages:1})); let r,err='';
  try{r=await R.load(cells);}catch(e){err=String(e);}
  const res={runs:r&&r.items.map(i=>(i.run-A)/86400000),failed:r&&r.failed,mem:cells.map(c=>R.mem.has(c.key)),asked,err};
  Object.assign(R,{fetchCell:keep.f,key:keep.k,mem:keep.m,run:keep.r,runOf:keep.t}); return res;}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)
    r = page.evaluate(RUN, 'ok')
    check('A1 받는 사이 새 예보가 나오면 먼저 받은 칸도 새 예보로 다시 받는다', r['runs'] == [1, 1, 1] and all(r['mem']) and r['failed'] == [], r)
    check('A2 새 예보로 받은 칸은 다시 묻지 않는다', r['asked']['3'] == 1, r['asked'])
    r = page.evaluate(RUN, 'down')
    check('A3 다시 받지 못하면 못 받은 칸이라고 알린다', sorted(r['failed'] or []) == ['c1', 'c2'] and r['runs'] == [1], r)
    r = page.evaluate(RUN, 'other')
    check('A4 그사이 다른 요청이 받아 둔 칸은 못 받은 칸으로 세지 않는다', r['failed'] == ['c2'] and r['runs'] == [1, 1], r)
    errors = [e for e in errors if '칸 이름을 못 찾음: run, k' not in e]   # 위의 가짜 칸을 화면이 읽은 것
    check('Z 화면 오류 없음', not errors, errors[:3])
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
