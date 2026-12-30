# 지도 아래 '유속' 줄: 계산 중일 때와 끝났을 때 높이가 같아야 지도가 밀리지 않는다
from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(1500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra)
    page.evaluate("()=>document.querySelector('[data-main-tab=map]').click()"); page.wait_for_timeout(1200)
    page.evaluate("()=>__QA.pointView('none')"); page.wait_for_timeout(100)   # 카드를 닫으면 고른 자리도 풀린다. 이 줄은 그때만 보인다
    check('카드를 닫으면 바로 화면 가운데 값', page.evaluate("()=>document.querySelector('#mnWhere').textContent") == '화면 가운데')
    for w in (360, 390, 411):
        page.set_viewport_size(dict(width=w, height=800)); page.wait_for_timeout(700)
        r = page.evaluate("""()=>{const h=document.querySelector('.mapTimeHead'), b=document.querySelector('.samplebadge'), st=document.querySelector('#mnState'), keep=b.textContent, out={};
          const one=(name,badge,v,base)=>{h.style.minHeight=''; b.textContent=badge; __QA.mapNowLineWithFlow(v,base); out[name]=[Math.round(h.getBoundingClientRect().height*10)/10,st.textContent];};
          const slow={vE:.06,vN:0}, still={vE:.005,vN:0};
          one('계산 중','⚓ 계산 중 10/12',{pend:true},slow); one('끝남','항내 추정',{...slow,est:true},null);
          one('정조 계산 중','⚓ 계산 중 10/12',{pend:true},still); one('정조 끝남','항내 추정',{...still,est:true},null);
          one('배지가 다를 때','실제',{pend:true},slow); b.textContent=keep; h.style.minHeight=''; return out;}""")
        hs = [r[k][0] for k in ('계산 중', '끝남', '정조 계산 중', '정조 끝남')]
        check(f'{w}px 계산 중에도 유속 줄 높이가 그대로', max(hs) - min(hs) <= 1, r)
        wide = page.evaluate("""()=>{const h=document.querySelector('.mapTimeHead'), b=document.querySelector('.samplebadge'), keep=b.textContent; h.style.minHeight=''; h.style.letterSpacing='.4px'; b.textContent='⚓ 계산 중 10/12';
          __QA.mapNowLineWithFlow({pend:true},{vE:.06,vN:0}); const v=h.getBoundingClientRect().height; h.style.letterSpacing=''; h.style.minHeight=''; b.textContent=keep; return v;}""")
        check(f'{w}px 글자가 굵어 조금 넓어져도 두 줄', wide <= 45, wide)
        check(f'{w}px 배지가 말할 때는 "계산 중"을 되풀이하지 않음', '계산 중' not in r['계산 중'][1] and '예보 값' in r['계산 중'][1] and '계산 중' not in r['정조 계산 중'][1], '')
        check(f'{w}px 배지가 다르면 줄에서 "계산 중"을 말함', '예보 값 · 계산 중' in r['배지가 다를 때'][1], r['배지가 다를 때'][1])
    # 고른 곳이 땅이라 옆 바다 값을 빌려 올 때: 정조여도 어디 값인지 밝히고, 줄은 두 줄을 넘지 않는다
    for w in (360, 390, 411):
        page.set_viewport_size(dict(width=w, height=800)); page.wait_for_timeout(500)
        r = page.evaluate("""()=>{const h=document.querySelector('.mapTimeHead'), b=document.querySelector('.samplebadge'), st=document.querySelector('#mnState'), keep=b.textContent, out=[];
          for(const [badge,f] of [['항내 추정',{est:true}],['⚓ 계산 중 10/12',{wait:true}],['실제',{}]])for(const vE of [.005,.06,.9])for(const nf of [{k:'sea',dir:'북서',m:100},{k:'out'}]){
            h.style.minHeight=''; b.textContent=badge; __QA.mapNowLineNear({...nf,v:{vE,vN:0,...f}}); out.push([Math.round(h.getBoundingClientRect().height*10)/10,st.textContent,document.querySelector('#mnWhere').textContent]);}
          b.textContent=keep; h.style.minHeight=''; return out;}""")
        check(f'{w}px 옆 바다 값도 두 줄 안', max(x[0] for x in r) <= 45, sorted(r, reverse=True)[:4])
        check(f'{w}px 정조여도 어디 값인지 밝힘', {x[2] for x in r} == {'북서쪽 100m', '바깥 바다'}, sorted({x[2] for x in r}))
    line = "()=>getComputedStyle(document.querySelector('#fishingLayerBtn')).borderBottomWidth"
    page.evaluate("()=>document.querySelector('#layersBtn').click()"); page.wait_for_timeout(400)
    off = page.evaluate(line); page.evaluate("()=>document.querySelector('#fishingLayerBtn').click()"); page.wait_for_timeout(400); on = page.evaluate(line)
    check('낚시 자리를 껐을 때는 아래 줄이 없고, 켜면 있음', off == '0px' and on == '1px', [off, on])
    check('오류 없음', not errors, errors[:3])
    print(f'결과 {ok}/{ok + fail}'); browser.close()
raise SystemExit(1 if fail else 0)
