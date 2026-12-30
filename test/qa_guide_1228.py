"""처음 안내(실제 화면을 비추는 가이드)·ⓘ 도움말·지도 보기 스위치·연안사고 구역 (2026-12-28 사용자 요청)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_start_1227.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0])
NEW = "AndroidBridge.setPref&&0; localStorage.setItem('qa:onbSeen','');"
ON = "document.querySelector('#onb').classList.contains('show')"
BOX = """()=>{const r=e=>document.querySelector(e).getBoundingClientRect(), b=r('#onb .pbox'), h=r('#onbHole'), t=document.querySelector('#onbText'), s=getComputedStyle(t), lh=parseFloat(s.lineHeight);
  return {title:document.querySelector('#onbTitle').textContent, tab:document.body.dataset.main, inside:b.left>=0&&b.right<=innerWidth&&b.top>=0&&b.bottom<=innerHeight, hole:h.width>20&&h.height>20&&h.top>=0&&h.bottom<=innerHeight+1,
    apart:h.height>innerHeight*.5||b.top>=h.bottom-1||b.bottom<=h.top+1, lines:Math.round(t.getBoundingClientRect().height/lh), want:t.textContent.split('\\n').length,
    btn:Math.min(...['#onbNext','#onbX'].map(x=>r(x).height)), n:document.querySelector('#onbCount').textContent}}"""


def walk(page):
    out = []
    for _ in range(20):
        if not page.evaluate(ON): break
        page.wait_for_timeout(350); out.append(page.evaluate(BOX)); page.locator('#onbNext').click()
    return out


with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = fresh(browser, '[34.925,128.07]', errors, NEW)
    page.wait_for_function(ON, timeout=15000)
    check('G1 처음 설치하면 장소가 정해진 뒤 실제 화면 위에 안내가 뜬다', page.evaluate("document.body.dataset.main") == 'today' and page.locator('#todayForecast').is_visible())
    w = walk(page); tabs = [x['tab'] for x in w]
    check('G2 오늘·지도·기록을 차례로 돌고 끝난다', len(w) >= 9 and tabs[0] == 'today' and 'map' in tabs and 'record' in tabs and len({x['title'] for x in w}) == len(w), [x['title'] for x in w])
    check('G3 비춘 곳과 설명이 화면 안에 있고 서로 가리지 않는다', all(x['inside'] and x['hole'] and x['apart'] for x in w), [x for x in w if not (x['inside'] and x['hole'] and x['apart'])])
    check('G4 문장마다 한 줄, 단추 44px 이상', all(x['lines'] == x['want'] and x['btn'] >= 44 for x in w), [x for x in w if x['lines'] != x['want'] or x['btn'] < 44])
    check('G5 끝나면 오늘 탭으로 돌아오고 다시 뜨지 않게 적는다', page.evaluate("[document.body.dataset.main,AndroidBridge.getPref('onbSeen','')]") == ['today', '1'])

    page.locator('#todaySettings').click(); page.wait_for_timeout(300); page.locator('#onbAgain').click(); page.wait_for_timeout(400)
    a = page.evaluate(ON); page.locator('#onbNext').click(); page.wait_for_timeout(300); n2 = page.evaluate(BOX)['n']
    page.evaluate("window.__onBack()"); page.wait_for_timeout(200); n1 = page.evaluate(BOX)['n']
    page.evaluate("window.__onBack()"); page.wait_for_timeout(300)
    check('G6 설정에서 다시 볼 수 있고 뒤로 가기는 앞 장면, 첫 장면에서는 닫힘', a and n2.startswith('2 ') and n1.startswith('1 ') and not page.evaluate(ON), [a, n2, n1])
    page.evaluate("document.querySelector('#onbAgain').click()"); page.wait_for_timeout(300); page.locator('#onbX').click(); page.wait_for_timeout(300)
    check('G7 건너뛰면 바로 닫힌다', not page.evaluate(ON))

    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(400)
    page.evaluate("__QA.select(34.90,128.03,'내 검사 자리')"); page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#onbAgain').click()"); page.wait_for_timeout(300); walk(page); page.wait_for_timeout(500)
    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(600)
    r = page.evaluate("document.querySelector('.mapbox').parentElement.innerText+document.querySelector('#fCard').innerText")
    check('G9 안내를 다 봐도 지도에서 고른 자리가 남는다', '내 검사 자리' in r, r[:200])
    page.evaluate("__QA.pointView('none')"); page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(300)

    page.set_viewport_size({'width': 360, 'height': 740}); page.evaluate("document.querySelector('#fontSeg [data-fs=l]').click()"); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#onbAgain').click()"); page.wait_for_timeout(300); w = walk(page)
    bad = [x for x in w if not (x['inside'] and x['hole'] and x['apart'] and x['btn'] >= 44)]
    check('G8 좁은 화면·큰 글씨에서도 설명이 화면 안에 다 보이고 비춘 곳을 가리지 않는다', len(w) >= 9 and not bad, bad)
    page.evaluate("document.querySelector('#fontSeg [data-fs=m]').click()"); page.set_viewport_size({'width': 390, 'height': 844})

    b = page.locator('#todayPage [data-help=win]'); s = b.bounding_box(); b.click(); page.wait_for_timeout(300)
    r = [s['width'], s['height'], page.locator('#helpPanel').is_visible(), page.locator('#helpTitle').inner_text(), page.locator('#helpBody p').count()]
    page.evaluate("window.__onBack()"); page.wait_for_timeout(300)
    check('H1 ⓘ는 44px 이상, 누르면 뜻이 나오고 뒤로 가기로 닫힌다', r[0] >= 44 and r[1] >= 44 and r[2:4] == [True, '승부시간'] and r[4] >= 2 and not page.locator('#helpPanel').is_visible(), r)
    miss = page.evaluate("""()=>{const o=[]; for(const b of [...document.querySelectorAll('[data-help]')]){b.click(); if(!document.querySelector('#helpPanel').classList.contains('show')||!document.querySelector('#helpBody').textContent)o.push(b.dataset.help); document.querySelector('#helpClose').click();} return o;}""")
    check('H2 붙어 있는 ⓘ마다 내용이 있다', not miss, miss)

    page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(500)
    rail = page.evaluate("[...document.querySelectorAll('.side.under .ibtn')].map(b=>{const n=b.querySelector('.railN'),r=n.getBoundingClientRect(),q=b.getBoundingClientRect();return [n.textContent,r.left>=q.left&&r.right<=q.right&&r.bottom<=q.bottom]})")
    check('M1 지도 오른쪽 단추에 이름이 보이고 넘치지 않는다', [x[0] for x in rail] == ['내 위치', '지도 표시', '저장', '추천'] and all(x[1] for x in rail), rail)
    page.locator('#layersBtn').click(); page.wait_for_timeout(400)
    r = page.evaluate("""()=>{const l=[...document.querySelectorAll('#layerPanel .lsw')], b=document.querySelector('#fishingLayerBtn'), sub=()=>document.querySelector('#layerPanel .spotSub').getClientRects().length>0; const a=[b.classList.contains('on'),sub()]; b.click(); const c=[b.classList.contains('on'),sub()]; b.click();
      return [l.length,Math.min(...l.map(x=>x.getBoundingClientRect().height)),l.every(x=>x.querySelector('.sw')),a,c]}""")
    check('M2 켜고 끄기는 모두 같은 스위치 줄(44px 이상), 자리 종류는 낚시 자리를 켰을 때만 보인다', r[0] == 9 and r[1] >= 44 and r[2] and r[3][0] == r[3][1] and r[4][0] == r[4][1] and r[3][0] != r[4][0], r)
    page.locator('#layerClose').click(); page.wait_for_timeout(300)
    page.locator('#q').click(); page.locator('#q').fill('문어'); page.wait_for_timeout(900)
    r = page.evaluate("[document.querySelectorAll('#results [data-species]').length,!!document.querySelector('#results .searchMore'),document.querySelector('#results').innerText.includes('검색 중')]")
    page.locator('#q').fill('삼천'); page.wait_for_timeout(700); r.append(page.evaluate("[...document.querySelectorAll('#results div[data-lat]')].some(e=>e.dataset.name.includes('삼천포'))"))
    page.locator('#q').fill(''); page.wait_for_timeout(500); r.append(page.evaluate("document.querySelectorAll('#results div[data-lat]').length"))
    check('Q1 글자를 치는 동안 어종·항구가 바로 나오고, 지우면 사라진다', r[0] >= 1 and r[1:] == [True, False, True, 0], r)
    page.locator('#q').evaluate('e=>e.blur()')
    page.locator('[data-main-tab=today]').click(); page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#setBtn').click()"); page.wait_for_timeout(300)
    r = page.evaluate("[[...document.querySelectorAll('#setPanel .setT')].map(e=>e.textContent),['fontSeg','themeSeg','alertLead','redKn','hapChk','patEstChk','bakOut','onbAgain','diagBtn','keyIn','tbChk','tbTest','urlIn'].filter(i=>document.querySelectorAll('#setPanel #'+i).length!==1)]")
    check('S1 설정은 여섯 묶음이고 빠지거나 겹친 항목이 없다', r == [['안전 알림', '물때와 유속', '화면과 조작', '기록과 백업', '도움말', '고급'], []], r)
    r = page.evaluate("()=>{document.querySelector('#grpMap').open=true; return [...document.querySelectorAll('#setPanel input[type=checkbox]')].filter(e=>e.closest('details:not([open])')===null&&e.closest('[hidden]')===null).map(e=>[e.id,Math.round(e.getBoundingClientRect().width)]).filter(x=>x[1]<13);}")
    check('S2 보이는 체크 칸이 줄어들어 사라지지 않는다', r == [], r)
    page.locator('#setClose').click(); page.wait_for_timeout(300)
    page.locator('.todayStart .fishPrimary').click(); page.wait_for_timeout(800)
    r = page.evaluate("""()=>{const p=document.querySelector('#fishPage'), b=document.querySelector('#fishBite'), nav=document.querySelector('.mainNav').getBoundingClientRect().top, o=[]; for(const y of [0,250,99999]){p.scrollTop=y; const r=b.getBoundingClientRect(), e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2); o.push(r.bottom<=nav+1&&r.top>0&&b.contains(e));} p.scrollTop=0; return o;}""")
    check('F1 히트!는 어디까지 내려도 화면에 남고 눌린다(맨 끝에서는 제자리)', r[:2] == [True, True], r)
    page.evaluate("()=>{AndroidBridge.cancelAlarm=AndroidBridge.cancelAlarm||(()=>{}); document.querySelector('#fishBite').click()}"); page.wait_for_timeout(700)
    seen = page.locator('#fishNote').is_visible(); page.evaluate("document.querySelector('#fishNote').click()"); page.wait_for_timeout(400)
    r = page.evaluate("()=>{const li=document.querySelector('#logList li.editing'), t=document.querySelector('#toast'); return [document.body.dataset.main,!!li,!!li&&li.contains(document.activeElement),getComputedStyle(t).display];}")
    page.locator('#logList li.editing [data-e=fish]').fill('갑오징어'); page.evaluate("document.querySelector('#logList li.editing [data-esave]').click()"); page.wait_for_timeout(400)
    r += [page.evaluate("[document.body.dataset.main,document.querySelector('#fishNote').hidden,JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')[0]?.fish]")]
    check('F2 히트 뒤 바로 어종을 적고, 저장하면 낚시 화면으로 돌아온다', seen and r == ['record', True, True, 'none', ['fish', True, '갑오징어']], [seen, r])
    r = page.evaluate("""()=>{const c={la:34.9,lo:128,score:.1,rawScore:.1,rocks:0,ch:0,wins:[],fav:'우리 자리',noflow:true,kind:'유속 예보 없음'}, ul=document.createElement('ul');
      __QA.renderRecCards(ul,{sg:{n:'시험'},kinds:new Set(['l'])},[c]); return ul.textContent;}""")
    check('R1 유속 예보가 없는 저장한 자리에는 점수를 매기지 않는다', '점수 없음' in r and '11' not in r, r)
    check('Z 화면 오류 없음', not errors, errors)
    browser.close()
print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
