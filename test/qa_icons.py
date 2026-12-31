# C-05-3 해도 기호 어휘 지키기 (1차 다섯과 2차 데이터 기호 셋)
# 왜 시험으로 남기나: 이 항목이 build-119에서 막힌 이유가 둘이었다 —
#   (가) "가는 획이 24px에서 사라지면 전부 다시 그려야 한다"는 되돌리기 비용,
#   (나) 시안의 path가 어디에도 안 남아 처음부터 다시 그려야 했던 것.
# (가)는 굵기를 토큰 둘로 뺐으므로 **토큰을 안 쓰는 획이 하나라도 생기면** 다시 살아난다 → I1·I4가 잡는다.
# (나)는 docs/아이콘_해도기호_path.md에 사본을 뒀으므로 **둘이 어긋나면** 또 잃는다 → I7이 잡는다.
from qa_paths import shot
import sys
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0]
src=src.replace("br.new_page(viewport=", "br.new_page(has_touch=True, viewport=")
exec(src+r'''
    main_tab('map')
    go(13,34.92,128.07,1200)
    # 자리 카드를 열기 전에 지도 도구를 눌러 1차 다섯의 그려진 크기를 잰다.
    pg.locator('#layersBtn').click()
    five=['#nightBtn .navIcon','#locBtn .navIcon','#planBtn .navIcon','#layersBtn .navIcon','#biteFab .fishmapIcon']
    bounds=E("(()=>{return "+str(five).replace("'",'"')+".map(s=>{const e=document.querySelector(s);"
        "if(!e)return null;const b=e.getBBox();"
        "return [Math.round(b.width),Math.round(b.height),e.querySelectorAll('.hair').length,e.querySelectorAll('path,circle,rect').length]})})()")
    pg.locator('#layerClose').click()
    G=r"""const g=(s,p)=>getComputedStyle(document.querySelector(s)).getPropertyValue(p).trim();
           const T=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();"""
    E("__QA.select(34.92,128.07,'시험 자리')")
    D=r"""
        const symbols=['current','wind','temperature'];
        const icons=s=>[...document.querySelectorAll(`.dataIcon[data-symbol="${s}"]`)];
        const paths=s=>icons(s).flatMap(e=>[...e.querySelectorAll('path')]);
        const widths=s=>[...new Set(paths(s).map(e=>getComputedStyle(e).strokeWidth))].sort();
    """
    E("""() => {
        const sample=document.createElement('div');
        sample.id='chartInkTest';
        sample.hidden=true;
        sample.innerHTML=Object.keys(__QA.CHART_INK).map(__QA.chartIcon).join('');
        document.body.append(sample);
    }""")
    chart=r"""
        const chart=[...document.querySelectorAll('#chartInkTest .chartIcon')];
        const instances=[...document.querySelectorAll('.chartIcon')];
        const strokes=instances.flatMap(e=>[...e.children].filter(c=>!c.classList.contains('dot')));
    """

    # ---- I1 굵기가 토큰 둘에만 적혀 있나 ----
    v=E("(()=>{"+G+"return [T('--ink-bold'),T('--ink-hair'),g('#planBtn .navIcon','stroke-width'),g('#biteFab .fishmapIcon','stroke-width')]})()")
    data_widths=E("(()=>{"+D+r"""
        const base=symbols.map(widths), root=document.documentElement.style;
        try {
            root.setProperty('--ink-bold','3px'); root.setProperty('--ink-hair','1px');
            return [base,symbols.map(widths)];
        } finally {
            root.removeProperty('--ink-bold'); root.removeProperty('--ink-hair');
        }
    })()""")
    chart_widths=E("(()=>{"+chart+r"""
        const root=document.documentElement.style;
        const matches=(bold,hair)=>strokes.every(e=>getComputedStyle(e).strokeWidth===
            (e.classList.contains('hair')?hair:bold));
        const base=matches('2.1px','1.2px');
        try {
            root.setProperty('--ink-bold','3px'); root.setProperty('--ink-hair','1px');
            return [chart.length,base,matches('3px','1px')];
        } finally {
            root.removeProperty('--ink-bold'); root.removeProperty('--ink-hair');
        }
    })()""")
    check('I1 획 굵기가 --ink-bold/--ink-hair 토큰에서 온다',
          v==['2.1px','1.2px','2.1px','2.1px'] and data_widths==[
              [['1.2px','2.1px'],['1.2px','2.1px'],['1.2px']],
              [['1px','3px'],['1px','3px'],['1px']]]
          and chart_widths[0]>0 and all(chart_widths[1:]), [v,data_widths,chart_widths])

    # ---- I2 끝 각지게·꺾임 miter (어휘 규칙 3) ----
    v=E("(()=>{"+G+"return [g('#planBtn .navIcon','stroke-linecap'),g('#planBtn .navIcon','stroke-linejoin'),"
        "g('#biteFab .fishmapIcon','stroke-linecap'),g('#biteFab .fishmapIcon','stroke-linejoin')]})()")
    data_ends=E("(()=>{"+D+r"""
        return symbols.map(s=>paths(s).map(e=>{
            const c=getComputedStyle(e);
            return [c.strokeLinecap,c.strokeLinejoin];
        }));
    })()""")
    chart_ends=E("(()=>{"+chart+r"""
        return strokes.every(e=>{const c=getComputedStyle(e);
            return c.strokeLinecap==='butt' && c.strokeLinejoin==='miter';});
    })()""")
    check('I2 끝은 butt, 꺾임은 miter',
          v==['butt','miter','butt','miter'] and all(
              ends and all(end==['butt','miter'] for end in ends) for ends in data_ends)
          and chart_ends, [v,data_ends,chart_ends])

    # ---- I3 다섯이 다 그려지나 (빈 path를 넣고도 시험이 통과하면 안 된다) ----
    # build-122에 바꿨다: **"저마다 가는 획을 가진다"는 어휘 규칙이 아니었다.**
    #   규칙 2는 "굵기가 두 가지뿐"이지 "둘을 다 써야 한다"가 아니다. 사용자가 고른 안에서
    #   내 위치·지도 보기는 굵은 획만으로 선다 — 24px에서 더 세다. 규칙에 없는 것으로 떨어뜨리면
    #   시험이 설계를 가로막는다. 대신 **가는 획이 어디에도 안 남는 것**은 막는다(아래 한 줄).
    #   '조각 둘 이상'도 뺐다 — 지도 보기는 **path 하나로 선다**. 빈 아이콘을 막는 건
    #   조각 수가 아니라 **그려진 넓이(bbox)**다. 조각 수로 막으면 단순한 그림을 벌준다.
    check('I3 다섯이 다 그려진다 (빈 path를 넣고도 통과하면 안 된다)',
          len(bounds)==5 and all(x and x[0]>=10 and x[1]>=10 and x[3]>=1 for x in bounds), bounds)
    check('I3b 가는 획이 적어도 한 아이콘에는 남아 있다 (둘 중 하나가 죽으면 어휘가 아니다)',
          sum(x[2] for x in bounds)>=1, [x[2] for x in bounds])

    # ---- I4 아이콘 안의 획 굵기가 딱 두 가지인가 (어휘 규칙 2) ----
    v=E("(()=>{const o={};document.querySelectorAll('.navIcon,.fishmapIcon').forEach(s=>{"
        "[s,...s.querySelectorAll('*')].forEach(e=>{const w=getComputedStyle(e).strokeWidth;"
        "if(getComputedStyle(e).stroke!=='none')o[w]=(o[w]||0)+1})});return o})()")
    ws=sorted(float(k.replace('px','')) for k in v)
    data_strokes=E("(()=>{"+D+r"""
        return symbols.map(s=>icons(s).every(svg=>svg.getAttribute('viewBox')==='0 0 24 24' &&
            [...svg.querySelectorAll('path')].every(e=>getComputedStyle(e).stroke===getComputedStyle(e).color)));
    })()""")
    chart_grid=E("(()=>{"+chart+r"""
        return instances.every(svg=>svg.getAttribute('viewBox')==='0 0 24 24'
            && svg.querySelector('path')?.getAttribute('d')) && strokes.every(e=>{
                const c=getComputedStyle(e); return c.stroke===c.color;});
    })()""")
    check('I4 획 굵기가 두 가지뿐이고 데이터·3차 기호는 24×24 currentColor다',
          ws==[1.2,2.1] and all(data_strokes) and chart_grid, [v,data_strokes,chart_grid])

    # ---- I5 내 위치 네 상태가 서로 갈리나 ----
    # build-122: 상태를 **보이는 조각 묶음**으로 가른다(사용자가 고른 안).
    #   굵기 한 값을 보던 옛 방식은 못 쓴다 — 이제 모양 자체가 바뀐다.
    #   '따라가기'는 앱에서 `.on` 위에 얹히므로(locDim이 on을 안 뗀다) 거기까지 재현해서 잰다.
    def loc():
        return E("(()=>{const o=[];document.querySelectorAll('#locBtn .navIcon > *').forEach(e=>{"
                 "if(getComputedStyle(e).display!=='none')o.push(e.getAttribute('class'))});return o.sort()})()")
    S='document.querySelector("#locBtn")'
    E(S+".className='ibtn btn btn--icon'"); base=loc()
    E(S+".classList.add('locating')"); lcg=loc()
    E(S+".classList.remove('locating');"+S+".classList.add('on')"); on=loc()
    E(S+".classList.add('follow')"); fol=loc()          # follow는 on 위에 얹힌다
    E(S+".className='ibtn btn btn--icon'")
    seen=[tuple(x) for x in (base,lcg,on,fol)]
    check('I5 내 위치 네 상태가 서로 다른 조각을 보인다 (기본/찾는 중/현위치 이동/따라가기)',
          len(set(seen))==4 and all(len(x)>=2 for x in seen),
          {'기본':base,'찾는 중':lcg,'현위치 이동':on,'따라가기':fol})
    check('I5b 찾는 중에는 내 자리 점을 안 찍는다 (아직 모르는 값을 찍으면 거짓말이다)',
          not any('pDot' in c or 'pRing' in c for c in lcg), lcg)

    # ---- I6 채운 점만 채운다 (어휘 규칙 4) ----
    v=E("(()=>{const bad=[];document.querySelectorAll('.navIcon,.fishmapIcon').forEach(s=>{"
        "[...s.querySelectorAll('path,circle,rect')].forEach(e=>{const f=getComputedStyle(e).fill;"
        "const dot=e.classList.contains('dot');if(dot!==(f!=='none'))bad.push([e.tagName,f,dot])})});return bad})()")
    data_dots=E("(()=>{"+D+r"""
        return symbols.map(s=>icons(s).map(svg=>[...svg.querySelectorAll('.dot')].map(e=>{
            const c=getComputedStyle(e);
            return e.tagName==='circle' && c.fill===c.color && c.stroke==='none';
        })));
    })()""")
    chart_dots=E("(()=>{"+chart+r"""
        return instances.every(svg=>[...svg.children].every(e=>{
            const c=getComputedStyle(e);
            return e.classList.contains('dot')
                ? e.localName==='circle' && c.fill===c.color && c.stroke==='none'
                : c.fill==='none';
        }));
    })()""")
    check('I6 .dot만 채우고 등온선마다 점 하나가 있다', v==[] and all(data_dots) and chart_dots and
          all(dots==[] for group in data_dots[:2] for dots in group) and
          all(dots==[True] for dots in data_dots[2]), [v,data_dots,chart_dots])

    # ---- I7 문서의 path 사본이 앱과 같은가 ----
    import re as _re
    doc=open('docs/아이콘_해도기호_path.md',encoding='utf-8').read()
    app=open('app/src/main/assets/index.html',encoding='utf-8').read()
    ds=[d for d in _re.findall(r'\bd="([^"]+)"',doc)]
    missing=[d for d in ds if ('d="'+d+'"') not in app]
    data_doc=doc.split('## 2차 데이터 기호 셋',1)[-1].split('\n## ',1)[0]
    data_markup=[''.join(block.splitlines()) for block in _re.findall(r'```\n(.*?)\n```',data_doc,_re.S)]
    sun_doc=doc.split('## T-W18 해뜰참',1)[1].split('\n## ',1)[0]
    sun_markup=''.join(_re.findall(r'```\n(.*?)\n```',sun_doc,_re.S)[0].splitlines())
    chart_doc=doc.split('## T-W19 아이콘 3차',1)[1].split('\n## ',1)[0]
    chart_markup={k:''.join(block.splitlines()) for k,block in
                  _re.findall(r'### `([^\n`]+)`[^\n]*\n\n```\n(.*?)\n```',chart_doc,_re.S)}
    chart_live=E("Object.fromEntries(Object.entries(__QA.CHART_INK).filter(([k])=>!['bite','night','map','sun'].includes(k)))")
    sun=E("""() => {
        const box=document.createElement('span'); box.innerHTML=__QA.SUN_ICON; document.body.append(box); const e=box.firstElementChild;   // 달력 범례가 없어져 같은 그림을 붙여 잰다 (2026-12-31)
        const c=getComputedStyle(e), bold=getComputedStyle(e.querySelector('path'));
        const hair=getComputedStyle(e.querySelector('.hair')), dot=getComputedStyle(e.querySelector('.dot'));
        return [e.getAttribute('viewBox'), c.width, c.height, bold.strokeWidth, hair.strokeWidth,
                bold.strokeLinecap, hair.strokeLinejoin, bold.fill, hair.fill, dot.fill===dot.color, dot.stroke];
    }""")
    check('I7 문서의 path·데이터 기호·해뜰참·3차 기호가 앱과 같다. 해뜰참은 16px',
          len(ds)>=15 and missing==[] and len(data_markup)==3 and all(m in app for m in data_markup)
          and sun_markup in app and bool(chart_markup) and chart_markup==chart_live
          and all(f"'{k}':'{markup}'" in app for k,markup in chart_markup.items() if k!='temperature')   # 수온은 데이터 기호(TEMP_ICON)에서 잘라 쓴다. 같은 그림인지는 위의 chart_live가 잰다
          and sun==['0 0 24 24','16px','16px','2.1px','1.2px','butt','miter','none','none',True,'none'],
          {'문서 path 수':len(ds),'앱에 없는 것':missing,'데이터 기호 수':len(data_markup),'해뜰참':sun,
           '3차 기호 수':len(chart_live),'3차 경로 불일치':sorted(k for k in chart_markup.keys()|chart_live.keys()
                                                                 if chart_markup.get(k)!=chart_live.get(k))})

    E("__QA.pointView('none')")
    cdp=pg.context.new_cdp_session(pg)
    names=[]
    for id_,name in (('locBtn','내 위치'),('layersBtn','지도 표시'),('mapFavBtn','저장한 자리'),('planBtn','자리 추천')):
        locator=pg.locator('#'+id_)
        bounds=locator.bounding_box()
        point={'x':bounds['x']+bounds['width']/2,'y':bounds['y']+bounds['height']/2}
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[point]})
        pg.wait_for_timeout(650)
        notice=pg.locator('#toast')
        names.append((name,notice.inner_text(),notice.is_visible(),locator.get_attribute('aria-label')))
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        pg.wait_for_timeout(150)
    opened=E("document.querySelector('.panel.show')?.id||''")
    check('I8 M2 네 아이콘에 접근성 이름이 있고, 길게 누르면 토스트에 이름만 나온다',
          all(actual==name and shown and label.startswith(name) for name,actual,shown,label in names)
          and not opened, [names,opened])

    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
    br.close()
print(f'결과: {sum(res)}/{len(res)}')
sys.exit(0 if all(res) else 1)
''')
