# 2026-12-31 태블릿 실기에서 찾은 것: 히트 알림의 글과 단추 간격, 숫자 없는 조석 보정 글, 날짜별 안내, 칩 줄 맞춤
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
    page.evaluate("()=>{document.querySelector('[data-main-tab=map]').click(); __QA.select(34.927,128.071,'삼천포항');}"); page.wait_for_timeout(500)
    for w in (360, 800):
        page.set_viewport_size(dict(width=w, height=900)); page.wait_for_timeout(200)
        page.evaluate("()=>__QA.biteDo()"); page.wait_for_timeout(500)
        r = page.evaluate("""()=>{const t=document.querySelector('#toast'), w=document.createTreeWalker(t,NodeFilter.SHOW_TEXT), q=document.createRange(), a={bottom:0}; for(let n;n=w.nextNode();)if(n.textContent.trim()&&!n.parentElement.closest('button')){q.selectNodeContents(n); a.bottom=Math.max(a.bottom,q.getBoundingClientRect().bottom);}
          const b=[...t.querySelectorAll('.undo')].map(e=>e.getBoundingClientRect()); return {text:t.innerText, gap:Math.min(...b.map(x=>x.top))-a.bottom, tops:b.map(x=>x.top), n:b.length, inside:b.every(x=>x.right<=innerWidth)};}""")
        check(f'{w}px 히트 알림: 글과 단추가 떨어지고 두 단추가 나란함', r['n'] == 2 and r['gap'] >= 5 and abs(r['tops'][0] - r['tops'][1]) < 1 and r['inside'], r)
        page.evaluate("()=>[...document.querySelectorAll('#toast .undo')].find(b=>b.textContent==='되돌리기').click()"); page.wait_for_timeout(500)
    check('되돌리기도 그대로 됨', page.evaluate("()=>__QA.loadLog().length") == 0)
    r = page.evaluate("""()=>{const T=__QA.TIDE.cur, out={}; for(const [k,j,g] of [['빈 시간','+',1.02],['시간 있음','+ 0:05',1.02],['둘 다 없음','',NaN]]){__QA.openTidePanel({ser:T.ser,st:{...T.st,bed:true,n:'삼천포',josi:j,jogo:g}}); out[k]=document.querySelector('#tideSub').textContent.split('\\n')[1];} document.querySelector('#tidePanel').classList.remove('show'); return out;}""")
    check('조석 창 보정 글: 숫자가 없으면 시간은 빼고 적음', r == {'빈 시간': '기준항 삼천포 값을 이 자리에 맞게 보정 (높이 ×1.02)', '시간 있음': '기준항 삼천포 값을 이 자리에 맞게 보정 (시간 + 0:05·높이 ×1.02)', '둘 다 없음': '기준항 삼천포 값을 이 자리에 맞게 보정'}, r)
    check('날짜별 안내: 바람 10일까지', '바람 10일까지' in page.evaluate("()=>document.querySelector('[data-plannote]').textContent"))
    page.evaluate("()=>{document.querySelector('#planBtn').click();}"); page.wait_for_function("()=>__QA.PLAN.res", timeout=9000)
    page.evaluate("()=>document.querySelector('.ptabs [data-tab=plan]').click()"); page.wait_for_timeout(500)
    r = page.evaluate("""()=>{const mid=e=>{const q=document.createRange(); q.selectNodeContents(e); const b=q.getBoundingClientRect(); return b.top+b.height/2;}, rows={};
      for(const c of document.querySelectorAll('#planDay .chip')){const k=Math.round(c.getBoundingClientRect().top/12); (rows[k]||=[]).push(mid(c));} return Object.values(rows).map(a=>Math.round((Math.max(...a)-Math.min(...a))*10)/10);}""")
    check('날짜별 칩의 글 높이가 나란함', r and max(r) <= 1.5, r)
    # 이번 주 보기 카드 제목: 물때 이름과 세기가 같은 말이면 한 번만
    page.evaluate("()=>{document.querySelector('#planPanel').classList.remove('show'); document.querySelector('[data-main-tab=today]').click(); document.querySelector('#todayWeek').click();}"); page.wait_for_function("()=>document.querySelector('#weekBody [data-wi]')", timeout=9000)
    r = page.evaluate("""()=>{const W=__QA.WEEK, d=W.cur.days[W.sel], keep=[d.md.name,d.str], out=[]; for(const [n,t] of [['조금','조금 쪽 · 물살 약함'],['7물','사리 쪽 · 물살 셈']]){d.md.name=n; d.str=t; document.querySelector(`#weekBody [data-wi="${W.sel}"]`).click(); out.push(document.querySelector('.weekSec').textContent);} [d.md.name,d.str]=keep; return out;}""")
    check('이번 주 카드 제목에 같은 말이 겹치지 않음', '조금 · 조금' not in r[0] and '· 조금' in r[0] and '7물 · 사리 쪽' in r[1], r)
    check('오류 없음', not errors, errors[:3])
    print(f'결과 {ok}/{ok + fail}'); browser.close()
raise SystemExit(1 if fail else 0)
