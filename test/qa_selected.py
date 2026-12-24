"""고른 상태의 통일: 밝게·어둡게·밤 화면에서 고른 단추와 줄의 글자가 읽히고(대비 4.5 이상) 같은 모양인지 본다."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
exec(Path(__file__).with_name('qa_redesign_map.py').read_text(encoding='utf-8').split('def map_geometry')[0])

results = []


def verdict(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:500]}", flush=True)


OLD = [{'t': 1765000000000 + i * 3600000, 'lat': 34.92, 'lng': 128.07, 'name': '삼천포', 'mul': '8물', 'fish': ['감성돔', '우럭'][i % 2], 'sp': .4, 'phase': '들물'} for i in range(6)]
# 겹친 배경을 아래부터 합쳐 실제 글자 대비를 잰다
MEASURE = r"""sel=>{const rgb=c=>{const m=c.match(/[0-9.]+/g).map(Number); if(c.startsWith('color('))for(let i=0;i<3;i++)m[i]*=255; return m.length<4?[...m,1]:m;};
 const bgOf=e=>{const st=[]; for(let x=e;x;x=x.parentElement)st.push(rgb(getComputedStyle(x).backgroundColor)); return st.reverse().reduce((u,c)=>[0,1,2].map(i=>c[i]*c[3]+u[i]*(1-c[3])),[255,255,255]);};
 const L=c=>c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
 const out=[]; for(const e of document.querySelectorAll(sel)){ if(!e.checkVisibility())continue;
  for(const t of [e,...e.querySelectorAll('*')]){ if(![...t.childNodes].some(n=>n.nodeType===3&&n.data.trim())||!t.checkVisibility())continue;
   const a=L(rgb(getComputedStyle(t).color)), b=L(bgOf(t)); out.push([t.textContent.trim().slice(0,10),+((Math.max(a,b)+.05)/(Math.min(a,b)+.05)).toFixed(2),getComputedStyle(e).backgroundColor]);}}
 return out;}"""
TAB = "document.querySelector('[data-main-tab=%s]').click()"
VIEWS = [
    ('통계 필터의 고른 줄', [TAB % 'record', "document.querySelector('[data-fishstat]').click()"], '#fishPick .fpCard.sel'),
    ('설정의 고른 단추', [TAB % 'today', "document.querySelector('#todaySettings').click()"], '.tseg button.on'),
    ('출조 도우미 탭·기준', [TAB % 'map', "document.querySelector('#planBtn').click()"], '.ptabs button.on,#planPanel .seg button.on'),
]
TAGS = "()=>{const b=document.createElement('div'); b.id='tagBox'; b.style.background='var(--panel)'; b.innerHTML=['s','f','e'].map(c=>`<span class=\"tag ${c}\">${c}</span>`).join(''); document.body.append(b);}"
with sync_playwright() as p:
    br = launch_chromium(p)
    for theme in ('dark', 'light', 'night'):
        page = br.new_page(viewport={'width': 360, 'height': 740})
        open_page(page, today_point=True)
        page.evaluate("o=>localStorage.setItem('fishmap.log.v1',JSON.stringify(o))", OLD)
        page.evaluate("t=>{document.documentElement.dataset.theme=t}", theme)
        fills = set()
        for name, steps, sel in VIEWS:
            page.evaluate("()=>{for(let i=0;i<5;i++)__onBack()}")
            for js in steps:
                page.evaluate(js)
                page.wait_for_timeout(350)
            got = page.evaluate(MEASURE, sel)
            verdict(f'{theme} {name}: 글자 대비 4.5 이상', got and all(c >= 4.5 for _, c, _ in got), got)
            if 'button.on' in sel:
                fills |= {b for _, _, b in got}
        verdict(f'{theme} 고른 단추의 바탕색이 하나', len(fills) == 1, fills)
        page.evaluate(TAGS)
        tags = page.evaluate(MEASURE, '#tagBox .tag')
        verdict(f'{theme} 유속 이름표 3색: 글자 대비 4.5 이상', len(tags) == 3 and all(c >= 4.5 for _, c, _ in tags), tags)
        page.close()
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
