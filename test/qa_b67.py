"""Focused regressions for the two-page header, light mode and map toolbar."""
from pathlib import Path

source = Path('test/qa_realshape.py').read_text().split('    c0=calls()')[0]
source = source.replace("br.new_page(viewport={'width':411,'height':700})",
                        "br.new_page(viewport={'width':360,'height':780}, has_touch=True)")
exec(source + r'''
    E("__QA.setTheme('light')")
    # Wait for the initial network fixtures before substituting display states.
    pg.wait_for_timeout(3000)
    check('상단 지도 버튼 4개는 글자 없이 독립된 접근성 이름을 가짐',
          E("[...document.querySelectorAll('.side button')].every(b=>!b.querySelector('small')&&!!b.getAttribute('aria-label'))"))
    check('다른 날 단추가 날짜별 탭을 엶', E("""()=>{
        document.querySelector('#todayPlan').click();
        const active=document.querySelector('.ptabs .on').dataset.tab;
        document.querySelector('#planClose').click();
        return active==='plan';
    }"""))
    # 🔴 2026-12-06 (E-Z): build-121에서 밤낚시 단추가 **지도 보기 시트 안으로** 들어갔다
    #   (`#layerPanel`의 `.lcell`). 시험은 아직 지도 위에 떠 있던 단추를 집어 `bounding_box()`가
    #   `None`이었고 그 줄에서 묶음이 통째로 멈췄다(판정 2개만 찍고 중단).
    #   단추는 살아 있으니 **시트를 열고** 누른다. 길게 누르기 설명 풍선은 **그 단추에 없다** —
    #   새 단추에는 `밤낚시`라는 **이름이 적혀 있어** 설명이 필요 없다. 없어진 것을 재지 않는다.
    main_tab('map')
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(400)
    night=pg.locator('#nightBtn')
    check('밤낚시 단추는 지도 보기 시트 안에 있고, 이름이 글자로 적혀 있다',
          night.is_visible() and '밤낚시' in night.inner_text(), night.inner_text() if night.count() else '단추 없음')
    check('짧게 누르면 밤낚시 모드가 동작',
          E("document.querySelector('#nightBtn').click(); document.documentElement.dataset.theme==='night'"))
    # 길게 눌러도 글자가 잡히지 않아야 한다(옛 판정이 지키던 것). 다만 `user-select:none`은 `.side .ibtn`에만
    #   걸려 있어 시트 안으로 옮긴 이 단추는 덮지 못한다(build-121이 남긴 것, 백로그 E-Z에 적었다).
    #   그래서 **글자가 실제로 잡히나**를 잰다 — 규칙이 아니라 결과를 본다.
    bx=night.bounding_box()
    cdp=pg.context.new_cdp_session(pg)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':bx['x']+bx['width']/2,'y':bx['y']+bx['height']/2}]})
    pg.wait_for_timeout(680)
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    pg.wait_for_timeout(200)
    check('길게 누르고 손을 떼도 글자가 잡히지 않음', E("!getSelection().toString()"), E("getSelection().toString()"))
    E("__QA.setTheme('light')")
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(300)
    # 2026-12-24: '지금 카드'의 쪽 넘김(#ncFrame·#ncNext)과 칩(#tideChip·#driftChip…)은 개편 때 없어져 그 판정 둘을 뺐다.
    #   칩이 밀려 사라지지 않는지는 지금 화면의 qa_b42 K3(폭·글자 크기별)과 qa_ui가 잰다.
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(300)
    colors=E("""()=>{
      const read=(el,key)=>getComputedStyle(el)[key].match(/[0-9.]+/g).slice(0,3).map(Number);
      const l=rgb=>rgb.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0);
      const ratio=(a,b)=>(Math.max(l(a),l(b))+.05)/(Math.min(l(a),l(b))+.05);
      const station=document.createElement('span');station.className='cfst';document.body.append(station);
      const button=document.querySelector('#nightBtn');
      return [ratio(read(station,'color'),read(station,'backgroundColor')),
        ratio(read(button,'borderTopColor'),read(document.querySelector('#layerPanel .pbox')||document.querySelector('#layerPanel'),'backgroundColor'))];
    }""")
    # 🔴 2026-12-06 (E-Z): 밤낚시 단추는 build-121에서 **흰 시트(`#pbox`) 안으로** 들어갔다.
    #   어두운 패널에 맞춘 칩 색을 그대로 가져가 **밝은 모드에서 단추 경계가 안 보인다** —
    #   채움 1.09 : 1, 윤곽 2.43 : 1(WCAG 1.4.11은 3 : 1을 요구한다). 글자는 11 : 1로 잘 보여
    #   글씨로는 찾을 수 있지만, 눌리는 자리의 테두리가 보이지 않는다. **앱 문제라 승인이 필요하다**(E-AA).
    #   그래서 판정을 둘로 가른다 — 지킬 수 있는 둘은 그대로 지키고, 승인 대기 하나만 등록한다.
    check('밝은 모드 유속 글씨 4.5 이상', colors[0] >= 4.5, colors)
    check('B1 밝은 모드에서 밤낚시 단추 윤곽도 3 이상', colors[1] >= 3, colors[1])
    check('스크립트 오류 없음',not errs,errs)
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
