"""가로로 돌린 폰(낮은 화면)에서 지도 도구·히트·검색·자리 카드를 모두 누를 수 있는지 본다."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
exec(Path(__file__).with_name('qa_redesign_map.py').read_text(encoding='utf-8').split('def map_geometry')[0])

results = []


def verdict(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:500]}", flush=True)


# 가운데를 눌렀을 때 정말 그 단추가 눌리는지(다른 것에 가려지거나 화면 밖이 아닌지) 본다
HIT = """ids=>ids.map(q=>{const e=document.querySelector(q), r=e.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2, h=document.elementFromPoint(x,y);
 return [q,!!h&&(e===h||e.contains(h)),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]})"""
TOOLS = ['#locBtn', '#layersBtn', '#mapFavBtn', '#planBtn']
with sync_playwright() as p:
    br = launch_chromium(p)
    for w, h in ((640, 320), (740, 340), (915, 400)):
        page = br.new_page(viewport={'width': 360, 'height': 740})
        open_page(page, today_point=True)
        page.evaluate("document.querySelector('[data-main-tab=map]').click()")
        page.wait_for_timeout(500)
        page.set_viewport_size({'width': w, 'height': h})   # 쓰다가 돌린 경우
        page.wait_for_timeout(700)
        got = page.evaluate(HIT, TOOLS + ['#biteFab', '.top input', '.legend'])
        verdict(f'{w}x{h} 지도 도구 4개·히트·검색·범례가 모두 눌린다', all(g[1] for g in got), got)
        verdict(f'{w}x{h} 도구 단추 48 이상', all(g[4] >= 48 and g[5] >= 48 for g in got[:4]), got[:4])
        page.mouse.click(w * .4, 100, button='right')
        page.wait_for_timeout(900)
        card = page.locator('#fCard')
        shown = card.is_visible() and card.evaluate("e=>e.classList.contains('show')")
        got = page.evaluate(HIT, TOOLS + ['#fcClose', '#fcGraph', '#biteFab'])
        verdict(f'{w}x{h} 자리 카드가 열려도 도구·히트와 닫기·상세 보기가 눌린다', shown and all(g[1] for g in got), [shown, got])
        seen = page.evaluate("()=>{const a=document.querySelector('#fcActions').getBoundingClientRect(), c=document.querySelector('#fCard').getBoundingClientRect(); return [...['#fcName','#iSlack','#iSpeed'].map(q=>{const r=document.querySelector(q).getBoundingClientRect(); return r.height>0&&r.top>=c.top&&Math.min(r.bottom,r.top+22)<=a.top+1}),a.bottom<=c.bottom+1]}")
        verdict(f'{w}x{h} 스크롤 없이 자리 이름(첫 줄)·다음 정조·유속이 보이고 단추가 카드 안에 있다', all(seen), seen)
        page.evaluate("document.querySelector('#fcGraph').click()")
        page.wait_for_timeout(700)
        got = page.evaluate(HIT, ['#infoGrip', '#closeInfo', '#starBtn'])
        hidden = page.evaluate("()=>['.side','.top'].map(q=>getComputedStyle(document.querySelector(q)).visibility)")
        verdict(f'{w}x{h} 상세 보기의 손잡이·닫기·별이 가려지지 않는다', all(g[1] for g in got) and hidden == ['hidden'] * 2, [got, hidden])
        page.evaluate("()=>{for(let i=0;i<4;i++)__onBack(); document.querySelector('[data-main-tab=map]').click()}")
        page.wait_for_timeout(500)
        page.locator('.top input').click()
        page.locator('.speciesDirectory button', has_text='종 찾기').click()
        page.wait_for_timeout(500)
        page.evaluate("[...document.querySelectorAll('#fpGrid .fpCard')].find(b=>b.textContent.includes('감성돔')).click()")
        page.wait_for_timeout(700)
        box = page.evaluate("()=>{const n=document.querySelector('#speciesName').getBoundingClientRect(), s=[...document.querySelector('#speciesName').closest('.pbox').querySelectorAll('button')].find(b=>/닫기|목록으로/.test(b.getAttribute('aria-label')||'')).getBoundingClientRect(); return [n.height>0&&n.bottom<=innerHeight,s.height>0&&s.bottom<=innerHeight]}")
        verdict(f'{w}x{h} 어종 카드를 열면 이름과 닫기가 바로 보인다', all(box), box)
        page.set_viewport_size({'width': 360, 'height': 740})
        page.wait_for_timeout(500)
        page.evaluate("()=>{for(let i=0;i<4;i++)__onBack()}")
        page.evaluate("document.querySelector('[data-main-tab=map]').click()")
        page.wait_for_timeout(500)
        side = page.evaluate("()=>{const r=document.querySelector('.side').getBoundingClientRect(); return [r.width,r.height]}")
        verdict(f'{w}x{h} 다시 세로로 돌리면 도구 줄도 세로', side[1] > side[0], side)
        page.close()
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
