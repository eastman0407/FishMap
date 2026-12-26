"""T-W18 E-1. 날짜 글자와 해뜰참 기호의 실제 화면 겹침을 잰다."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import sys

from qa_paths import shot

source = Path('test/qa_realshape.py').read_text(encoding='utf-8').split('    c0=calls()')[0]
fixed_time = datetime(2026, 12, 6, 12, tzinfo=timezone(timedelta(hours=9)))
source = source.replace("br.new_page(viewport=", "br.new_page(timezone_id='Asia/Seoul', viewport=")
source = source.replace("    pg.goto(APP)", "    pg.clock.set_fixed_time(fixed_time)\n    pg.goto(APP)")
exec(source + r'''
    E("""() => {
        document.querySelector('#planPanel').classList.add('show');
        document.querySelector('.ptabs [data-tab=plan]').click();
        const marked=new Set([8,12,13,15,16,20,23]);
        const days=Array.from({length:21},(_,i)=>{
            const date=6+i, d=new Date(2026,11,date).getTime();
            const rise=d+7*3600e3;
            return {d,md:{name:i%2?'열네물':'조금',ld:1},str:'사리 쪽',rg:2,
                    sun:{rise,set:d+17*3600e3},
                    ex:[{ms:rise+(marked.has(date)?0:3600e3),hi:true}],wins:[]};
        });
        __QA.PLAN.res={base:{la:34.92,lo:128.07},st:{n:'삼천포',km:1},days};
        __QA.renderPlan();
    }""")
    E("Promise.all(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{}))).then(()=>0)")   # 창이 올라오는 동안에는 크기가 어긋난다
    for width in (360,390,411):
        pg.set_viewport_size({'width':width,'height':860})
        for scale in (1,1.7):
            pg.locator('html').evaluate("(root,scale)=>root.style.setProperty('--fs',scale)",scale)
            rows=pg.locator('#planCal .pc:has(.sunIcon)').evaluate_all("""cells=>cells.map(cell=>{
                const date=cell.querySelector('.dn'), range=document.createRange();
                range.selectNodeContents(date);
                const a=range.getBoundingClientRect(), b=cell.querySelector('.sunIcon').getBoundingClientRect();
                const ml=cell.querySelector('.ml').getBoundingClientRect();
                const bar=cell.querySelector('.bar').getBoundingClientRect();
                const overlap=Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))
                             *Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));
                return {day:Number(date.textContent),overlap,ordered:ml.bottom<=b.top&&b.bottom<=bar.top,
                        width:b.width,height:b.height,text:a.width};
            })""")
            check(f'C {width}px · {scale:.0%}: 7일 모두 겹침 0px², 물때 아래 16px 해',
                  [r['day'] for r in rows]==[8,12,13,15,16,20,23] and
                  all(r['overlap']==0 and r['ordered'] and r['width']==r['height']==16 and r['text']>0 for r in rows),
                  {r['day']:r['overlap'] for r in rows})
    pg.locator('#planCal').screenshot(path=shot('t-w18-cal-411-160.png'))
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과 {sum(res)}/{len(res)}')
sys.exit(0 if all(res) else 1)
''')
