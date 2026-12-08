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
    main_tab('today')
    pg.locator('#todayMapDetails summary').click()
    pg.locator('#nowCard').scroll_into_view_if_needed()
    pages=E("""()=>{
      const ids=['tideChip','driftChip','wxChip','windChip','skyChip','wtDd'];
      const q=id=>document.getElementById(id);
      for(const id of ids)q(id).style.display='none';
      // 🔴 2026-12-06 (E-Z): build-77이 `NCP.sticky`를 넣었다 — **한 번 내용이 있던 쪽은 다시 접지 않는다**
      //   (자료가 늦게 오면 쪽 수가 깜빡이던 것을 막는 장치다). 그래서 칩을 가려도 n이 2로 남아
      //   이 판정이 멈춰 있었다. 앱이 **뷰가 바뀔 때 쓰는 그 길**(`ncReset`)로 찬 상태를 비우고 잰다.
      __QA.NCP.sticky.clear(); __QA.NCP.key=null;
      // build-138: 점 줄(#ncDots)을 없애고 넘김 단추 하나(#ncNext)로 바꿨다. 쪽이 하나뿐이면
      //   넘길 데가 없으니 단추가 숨는다 — 점 줄이 숨던 자리와 같은 뜻이다.
      const state=()=>[__QA.NCP.n,q('ncFrame').hidden,q('ncNext').hidden];
      __QA.ncRepage();const empty=state();
      q('tideChip').style.display='block';q('tideChip').textContent='창선도 관측소 · 만조 20:32';
      __QA.ncRepage();const one=state();
      for(const id of ids.filter(id=>id!=='wxChip'&&id!=='wtDd')){
        q(id).style.display='block';q(id).textContent+=' 바람 파고 예보 긴 문장 20:32';
      }
      __QA.ncRepage(); const two=state();
      // 쪽은 `overflow:hidden`에 칩은 `text-overflow:ellipsis`다(T-014(가)) — **잘리는 것 자체는 설계**다.
      //   해로운 것은 **글자가 있는 칩이 쪽 밖으로 통째로 밀려 흔적도 없이 사라지는 것**이라 그것을 잰다.
      const lost=[...q('ncSlide').children].flatMap(p=>{const pr=p.getBoundingClientRect();
        return [...p.children].filter(c=>c.textContent.trim()&&c.getBoundingClientRect().left>=pr.right-1)
          .map(c=>c.id||String(c.className));});
      return [empty,one,two,lost];
    }""")
    # 🔴 build-138: 요구가 바뀌었다. 쪽을 '물/날씨' 둘로 쪼개던 것을 **주제 셋**(물때 / 바람·밀림 / 날씨)으로
    #   고정했다 — 큰글씨에서 한 줄에 다 넣는 것이 폭으로 불가능했기 때문이다(360px 안쪽 264px에
    #   물때 250·밀림 251·수온 243px). 그래서 '최대 두 쪽'이 '최대 세 쪽'이 된다. 느슨해진 것이 아니라
    #   **빈 쪽은 여전히 접고**(첫 판정 [0,True,True]) 쪽이 주제 수를 넘지 않는 것을 그대로 잰다.
    check('빈 페이지는 접고, 긴 문구도 최대 세 페이지(주제 수)', pages[:3]==[[0,True,True],[1,False,True],[2,False,False]] or pages[:3]==[[0,True,True],[1,False,True],[3,False,False]], pages[:3])
    # 🔴 2026-12-06 (E-AC): 재어 보니 **driftChip(최강 유속)이 통째로 밀려 사라진다.**
    #   `.ncpg{flex-wrap:nowrap}`에 칩이 `flex:0 0 auto`라 줄지도 접히지도 않고 서로를 밀어낸다.
    #   만조·간조 칩은 `white-space:normal`·`max-width:100%`라 '창선도 관측소 · 만조 20:32'만으로도
    #   100% 글씨에서 쪽 폭(264px)을 다 쓴다 — 그러면 뒤 칩은 `overflow:hidden`에 잘려 **흔적도 없다.**
    #   낚시에 쓰는 앱에서 최강 유속이 말없이 빠지는 것이라 가볍지 않다. **앱 수정이라 승인 대기.**
    check('B2 글자가 긴 칩도 쪽 밖으로 밀려 사라지지 않는다', pages[3]==[], pages[3])
    colors=E("""()=>{
      const read=(el,key)=>getComputedStyle(el)[key].match(/[0-9.]+/g).slice(0,3).map(Number);
      const l=rgb=>rgb.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0);
      const ratio=(a,b)=>(Math.max(l(a),l(b))+.05)/(Math.min(l(a),l(b))+.05);
      const station=document.createElement('span');station.className='cfst';document.body.append(station);
      const button=document.querySelector('#nightBtn'), dot=document.querySelector('#ncNext');
      return [ratio(read(station,'color'),read(station,'backgroundColor')),
        ratio(read(button,'borderTopColor'),[255,255,255]),
        ratio(read(dot,'color'),[255,255,255])];  // build-138: 켜진 점의 바탕 → 넘김 단추의 글자색
    }""")
    # 🔴 2026-12-06 (E-Z): 밤낚시 단추는 build-121에서 **흰 시트(`#pbox`) 안으로** 들어갔다.
    #   어두운 패널에 맞춘 칩 색을 그대로 가져가 **밝은 모드에서 단추 경계가 안 보인다** —
    #   채움 1.09 : 1, 윤곽 2.43 : 1(WCAG 1.4.11은 3 : 1을 요구한다). 글자는 11 : 1로 잘 보여
    #   글씨로는 찾을 수 있지만, 눌리는 자리의 테두리가 보이지 않는다. **앱 문제라 승인이 필요하다**(E-AA).
    #   그래서 판정을 둘로 가른다 — 지킬 수 있는 둘은 그대로 지키고, 승인 대기 하나만 등록한다.
    check('밝은 모드 유속 글씨 4.5 이상, 페이지 점은 3 이상',
          colors[0] >= 4.5 and colors[2] >= 3, colors)
    check('B1 밝은 모드에서 밤낚시 단추 윤곽도 3 이상', colors[1] >= 3, colors[1])
    check('스크립트 오류 없음',not errs,errs)
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
