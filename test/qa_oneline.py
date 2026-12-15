"""글은 한 줄로 (2026-12-06 사용자 지시: "읽다가 다음 줄로 읽는 게 너무 별로야")

**재는 것**: 보이는 글이 **두 줄 이상으로 흘러내리지 않는가.**
안쪽 여백(padding) 때문에 칸이 높은 것은 글이 접힌 것이 아니므로, 상자 높이가 아니라
`Range`로 **글자 자신의 줄 상자 수**를 센다 — 글이 두 줄로 흐르면 줄 상자가 둘이 된다.

문장이 한 줄에 안 들어가면 **문장을 나눠 각 줄을 짧게** 한다(사용자 지시). 그러니
이 시험이 잡는 것은 '글이 많다'가 아니라 '한 문장이 줄을 넘어간다'이다.
값·이름처럼 길이를 앱이 못 정하는 것은 **줄임표(…)**로 끝낸다 — 그것은 접힌 것이 아니다.

지원 폭 360·390·411 × 글씨 100%·130%를 보고, 추천 핀 복사 단추는 90%까지 잰다.
"""
from pathlib import Path
import os

from qa_card import SCALES, set_font
from qa_paths import QA_DIR

source = Path('test/qa_realshape.py').read_text(encoding='utf-8').split('    c0=calls()')[0]
source = source.replace("br.new_page(viewport={'width':411,'height':700})",
                        "br.new_page(viewport={'width':360,'height':780}, has_touch=True)")

exec(source + r'''
    # Range로 글자의 줄 상자를 센다. 여백·줄높이에 속지 않는다.
    SCAN = """()=>{
      const out = [];
      const groups = new Map();
      const rng = document.createRange();
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const n = walker.currentNode, parent = n.parentElement;
        if (parent.closest('[hidden],.srOnly,script,style') ||
            !parent.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})) continue;
        // 같은 문장 안의 span·b·small은 가장 가까운 줄의 그릇에 모은다.
        let e = parent;
        while (getComputedStyle(e).display === 'inline') e = e.parentElement;
        rng.selectNodeContents(n);
        const boxes = [...rng.getClientRects()].filter(r => r.width > 0 && r.height > 0);
        if (!boxes.length) continue;
        if (!groups.has(e)) groups.set(e, []);
        groups.get(e).push(...boxes);
      }
      for (const [e, boxes] of groups) {
        // 작은 글·굵은 글의 top이 달라도 세로로 겹치면 같은 줄이다.
        const tops = new Map();
        for (const r of boxes.sort((a,b) => a.top-b.top)) {
          if (![...tops.values()].some(line => r.top < line.bottom && r.bottom > line.top)) {
            tops.set(r.top, r);
          }
        }
        if (tops.size > 1)
          out.push({where: e.id ? '#' + e.id : e.localName +
                           [...e.classList].slice(0,2).map(c=>'.'+c).join(''),
                    lines: tops.size, text: (e.innerText || '').trim().slice(0,40)});
      }
      return out;}"""

    def scan(label):
        got = E(SCAN)
        check(f'{label} 글이 두 줄로 흐르지 않는다', got == [], got)

    # 한 줄로 만든 대가: 글이 **잘릴** 수 있다. 값·이름이 잘리는 것은 뜻한 바지만
    # **내가 쓴 글귀가 잘리면** 접히는 것보다 나쁘다 — 그래서 따로 잰다.
    CUTS = """(()=>{
      const out=[];
      for(const e of document.querySelectorAll('body *')){
        if(e.closest('[hidden],.srOnly')) continue;
        const cs=getComputedStyle(e);
        if(cs.display==='none'||cs.visibility==='hidden') continue;
        const r=e.getBoundingClientRect(); if(!r.width||!r.height) continue;
        if(cs.overflowX==='visible' && !e.matches('.pointMetric .pointValue')) continue;
        if(e.scrollWidth<=e.clientWidth+1) continue;
        const t=(e.textContent||'').replace(/\s+/g,' ').trim();
        if(!t || (e.children.length && !e.matches('button,.pointMetric .pointValue'))) continue;
        out.push({where:(e.id?'#'+e.id:e.tagName.toLowerCase()+
          (e.className?'.'+String(e.className).split(' ').filter(Boolean).slice(0,2).join('.'):'')),
          cut:e.scrollWidth-e.clientWidth, text:t.slice(0,44)});
      }
      return out;})()"""

    def cuts(label):
        return E(CUTS)

    seen = []

    def look(w, h, fs, label):
        pg.set_viewport_size({'width': w, 'height': h})
        set_font(pg, fs, SCALES[fs])
        pg.wait_for_timeout(500)
        scan(label)
        seen.extend([dict(x, at=label) for x in cuts(label)])

    pg.wait_for_timeout(4000)

    # 가짜 지도에는 출처 컨트롤이 없다. 실제 Leaflet으로 별도 화면을 열어 긴 출처를 잰다.
    # 🔴 2026-12-07: 기본값이 `app/src/main/assets/lib`였는데 **그런 폴더가 없다.** 그러면
    #   route가 없는 파일로 응답하려다 `page.goto`가 30초 만에 시간 초과로 죽고 **묶음이
    #   통째로 중단된다** — push·full에서 판정 열아홉을 잃는다. 실제로 그렇게 죽었다.
    #   그래서 ① 기본값을 이 저장소에 **실제로 있는** 자리로 바꾸고(이름표 그림이 쓰는 것과 같다),
    #   ② 그래도 없으면 **실패를 남기고 넘어간다.** 없는 것을 기다리다 멈추지 않는다.
    leaflet = Path(os.environ.get('NAMETAG_LEAFLET_DIR') or QA_DIR / 'leaflet')
    have_leaflet = (leaflet / 'leaflet.min.js').exists() and (leaflet / 'leaflet.min.css').exists()
    if not have_leaflet:
        check('긴 출처를 재려면 실제 Leaflet이 있어야 한다', False,
              f'{leaflet} 에 leaflet.min.js/css가 없다 — NAMETAG_LEAFLET_DIR로 자리를 알려 달라')
    real = br.new_page(viewport={'width': 360, 'height': 780}, has_touch=True) if have_leaflet else None
    if have_leaflet:
        real.route('**/leaflet.min.js', lambda r: r.fulfill(path=str(leaflet / 'leaflet.min.js'), content_type='text/javascript'))
        real.route('**/leaflet.min.css', lambda r: r.fulfill(path=str(leaflet / 'leaflet.min.css'), content_type='text/css'))
        real.goto(APP); real.wait_for_timeout(1500)
        real.locator('[data-main-tab=map]').click()
        real.evaluate("__QA.map.attributionControl.addAttribution('해양예보 © 국립해양조사원')")
        for w in (360, 390, 411):
            for fs in ('m', 'l'):
                real.set_viewport_size({'width': w, 'height': 780})
                set_font(real, fs, SCALES[fs])
                info = real.evaluate("""() => {
                  const e=document.querySelector('.leaflet-control-attribution');
                  if(!e) return null;
                  const range=document.createRange();
                  range.selectNodeContents(e);
                  const fragments=[...range.getClientRects()].filter(r=>r.width&&r.height);
                  const a=e.getBoundingClientRect(), map=document.querySelector('#map').getBoundingClientRect();
                  const overlaps=['.legend','#biteFab'].map(s=>{const b=document.querySelector(s).getBoundingClientRect();
                    return Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));});
                  // 글자 범위는 10px 줄 상자 밖으로 조금 나와도 보인다. 실제 경계인 지도와 가로 스크롤을 잰다.
                  const clipped=e.scrollWidth>e.clientWidth||fragments.some(r=>
                    r.left<map.left||r.right>map.right||r.top<map.top||r.bottom>map.bottom);
                  return {text:e.textContent, overlaps, clipped,
                    anchored:e.parentElement.id==='mapCredits'&&a.right>=map.right-5&&map.bottom-a.bottom<=4
                      && a.left>=map.left&&a.bottom<=map.bottom,
                    shown:e.checkVisibility()&&a.width>0&&a.height>0,
                    font:parseFloat(getComputedStyle(e).fontSize)};
                }""")
                check(f'긴 출처 지도 오른쪽 아래 {w}@{fs}', bool(info and info['anchored'] and '국립해양조사원' in info['text']), info)
                check(f'긴 출처 범례·입질 단추와 겹침 없음 {w}@{fs}', bool(info and not any(info['overlaps'])), info)
                check(f'지도 출처가 읽히고 잘리지 않음 {w}@{fs}', bool(info and info['shown'] and info['font']>=10 and not info['clipped']), info)
        providers = real.evaluate("""() => {
          const attribution=document.querySelector('#mapCredits .leaflet-control-attribution');
          const link=attribution.querySelector('a[href*="leafletjs.com"]');
          return link?.checkVisibility() && attribution.textContent.includes('국립해양조사원')
            && /Esri|OpenStreetMap|Carto/i.test(attribution.textContent);
        }""")
        check('지도 출처 · 지도 공급자와 추가 출처를 인라인 표시', providers)
        for theme in ('dark', 'light'):
            contrast = real.evaluate("""theme => {
              document.documentElement.dataset.theme=theme;
              const e=document.querySelector('.leaflet-control-attribution'), s=getComputedStyle(e);
              const lum=c=>{const v=c.match(/[\\d.]+/g).slice(0,3).map(x=>{x=+x/255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]};
              const bg=s.backgroundColor.match(/[\d.]+/g).map(Number), base=theme==='dark'?[0,0,0]:[255,255,255];
              const blended='rgb('+base.map((v,i)=>bg[i]*bg[3]+v*(1-bg[3])).join(',')+')';
              const a=lum(s.color), b=lum(blended); return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
            }""", theme)
            check(f'출처 글자 대비 {theme} 3 이상', contrast>=3, contrast)
        real.close()

    # 🔴 아래는 **가짜 지도(pg)로만** 재는 것이다. 실제 Leaflet이 없어도 반드시 돌아야 한다 —
    #   `if have_leaflet:` 아래에 두면 라이브러리가 없는 곳에서 판정 열아홉이 **조용히 사라진다.**
    # O1~O6: 첫 화면 — 지원 폭 셋 × 글씨 둘
    main_tab('map')
    for w, h in ((360, 780), (390, 844), (411, 914)):
        for fs in ('m', 'l'):
            look(w, h, fs, f'O{w}@{fs}')

    # 한 글자짜리 두 마디를 같은 줄과 서로 다른 줄에 차례로 놓아 판정기를 확인한다.
    fixture = pg.evaluate("""scan => {
      const el = document.createElement('div');
      el.id = 'qa-line-fixture';
      el.style.cssText = 'position:fixed;inset:0 auto auto 0;font:16px/24px monospace';
      el.innerHTML = '<span>A</span> <span>~</span>';
      document.body.append(el);
      el.style.width = '100px';
      const measure = eval(scan);
      const wide = measure().some(row => row.where === '#qa-line-fixture');
      el.style.width = '12px';
      const narrow = measure().find(row => row.where === '#qa-line-fixture');
      el.remove();
      return {wide, narrow:narrow?.lines};
    }""", SCAN)
    check('O0 한 글자 마디 사이의 줄바꿈을 잡는다', fixture == {'wide': False, 'narrow': 2}, fixture)

    # O7~O9: 처음 안내, 지점 카드, 지도 보기 시트도 보통·큰글씨에서 각각 본다.
    pg.set_viewport_size({'width': 360, 'height': 780})
    from qa_card import OPEN_PIN, OPEN_PLACE
    for fs in ('m', 'l'):
        set_font(pg, fs, SCALES[fs])
        E("document.querySelector('#onb').hidden=false"); pg.wait_for_timeout(400)
        scan(f'O7 처음 안내@360/{SCALES[fs]}%')
        E("document.querySelector('#onb').hidden=true")

        pg.mouse.click(180, 470); pg.wait_for_timeout(1500)
        scan(f'O8 지점 카드@360/{SCALES[fs]}%')

        E('(' + OPEN_PLACE + ')()'); pg.wait_for_timeout(400)
        seen.extend([dict(x, at=f'자리 카드/{fs}') for x in cuts('place')])
        pg.locator('#fcNav').click()
        seen.extend([dict(x, at=f'자리 길 안내/{fs}') for x in cuts('place-nav')])
        pg.locator('#navCancel').click()
        E("__QA.pointView('none')")
        E('(' + OPEN_PIN + ')()'); pg.wait_for_timeout(400)
        seen.extend([dict(x, at=f'추천 팝업/{fs}') for x in cuts('pin')])
        pg.locator('#pinPop [data-a=navs]').click()
        seen.extend([dict(x, at=f'추천 길 안내/{fs}') for x in cuts('pin-nav')])
        pg.locator('#navCancel').click()
        E("__QA.pinPopClose(); __QA.pointView('none')")

        E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
        scan(f'O9 지도 보기 시트@360/{SCALES[fs]}%')
        E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(300)
        seen.extend([dict(x, at=f'O7 처음 안내/{fs}') for x in cuts('onb')])

    # O10: 공통 잘림 검사의 1px 허용과 별도로 복사 단추의 가로 잘림을 엄격히 잰다.
    for w, h in ((360, 780), (390, 844), (411, 914)):
        pg.set_viewport_size({'width': w, 'height': h})
        for fs, percent in SCALES.items():
            set_font(pg, fs, percent)
            E('(' + OPEN_PIN + ')()')
            copy = pg.locator('#pinPop .pp-addr [data-a="copy"]')
            widths = copy.evaluate('button => ({scrollWidth: button.scrollWidth, clientWidth: button.clientWidth})')
            clipped = widths['scrollWidth'] - widths['clientWidth']
            check(f'O10-{w}-{percent} 추천 핀 복사 단추 가로 잘림 0px',
                  copy.is_visible() and widths['clientWidth'] > 0 and clipped == 0,
                  dict(widths, clipped=clipped))
            E('__QA.pinPopClose()')

    # 내가 쓴 글귀가 잘리는 것만 잡는다. 값·이름(자리 이름·좌표·주소·물때·시각·경고)은
    #   길이를 앱이 못 정하므로 줄임표가 맞다 — 그것은 빼고 센다.
    #   `#dataModeBadge`는 머리 줄 안의 **상태 칩**이다 — 글이 자료에 따라 길어지고
    #   누르면 설명이 뜬다(index.html:1742). 그래서 값과 같이 줄임표를 뜻한 바로 본다.
    VALUE = ('#timeLabel', '.nm', '.co', '.fc-title', '#ppAddr', '#iSlackIn', '#biteP', '.warn',
             '.tide', '.pp-l', '#dataModeBadge', '#tideChip', '.leaflet-control-attribution')
    copy_cut = [x for x in seen if not any(v in x['where'] for v in VALUE)]
    check('내가 쓴 글귀는 잘리지 않는다 (값·이름의 줄임표는 뜻한 바다)', copy_cut == [], copy_cut)

    check('스크립트 오류 없음', not errs, errs)
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
