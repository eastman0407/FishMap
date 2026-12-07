"""글은 한 줄로 (2026-12-06 사용자 지시: "읽다가 다음 줄로 읽는 게 너무 별로야")

**재는 것**: 보이는 글이 **두 줄 이상으로 흘러내리지 않는가.**
안쪽 여백(padding) 때문에 칸이 높은 것은 글이 접힌 것이 아니므로, 상자 높이가 아니라
`Range`로 **글자 자신의 줄 상자 수**를 센다 — 글이 두 줄로 흐르면 줄 상자가 둘이 된다.

문장이 한 줄에 안 들어가면 **문장을 나눠 각 줄을 짧게** 한다(사용자 지시). 그러니
이 시험이 잡는 것은 '글이 많다'가 아니라 '한 문장이 줄을 넘어간다'이다.
값·이름처럼 길이를 앱이 못 정하는 것은 **줄임표(…)**로 끝낸다 — 그것은 접힌 것이 아니다.

지원 폭 360·390·411 × 글씨 100%·170%, 여섯 가지를 다 본다(팀원지침 기준 표본).
"""
from pathlib import Path
import os

source = Path('test/qa_realshape.py').read_text(encoding='utf-8').split('    c0=calls()')[0]
source = source.replace("br.new_page(viewport={'width':411,'height':700})",
                        "br.new_page(viewport={'width':360,'height':780}, has_touch=True)")

exec(source + r'''
    # Range로 글자의 줄 상자를 센다. 여백·줄높이에 속지 않는다.
    SCAN = """(()=>{
      const skip = e => {
        const cs = getComputedStyle(e);
        if (cs.display === 'none' || cs.visibility === 'hidden') return true;
        const r = e.getBoundingClientRect();
        return !r.width || !r.height;
      };
      const out = [];
      const rng = document.createRange();
      for (const e of document.querySelectorAll('body *')) {
        if (e.closest('[hidden]')) continue;
        if (skip(e)) continue;
        for (const n of e.childNodes) {
          if (n.nodeType !== 3) continue;
          const t = n.textContent.replace(/\s+/g, ' ').trim();
          if (t.length < 2) continue;          // 공백·기호 하나는 세지 않는다
          rng.selectNodeContents(n);
          const boxes = [...rng.getClientRects()].filter(r => r.width > 1 && r.height > 1);
          // 줄 상자가 둘 이상이면 글이 다음 줄로 흘렀다.
          const tops = new Set(boxes.map(r => Math.round(r.top)));
          if (tops.size > 1)
            out.push({ where: (e.id ? '#' + e.id : e.tagName.toLowerCase() +
                        (e.className ? '.' + String(e.className).split(' ').filter(Boolean).slice(0, 2).join('.') : '')),
                       lines: tops.size, text: t.slice(0, 40) });
        }
      }
      rng.detach && rng.detach();
      return out;})()"""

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
        E(f"document.documentElement.style.setProperty('--fs','{fs}')")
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
    leaflet = Path(os.environ.get('NAMETAG_LEAFLET_DIR') or '.qa/t-w10-lib')
    have_leaflet = (leaflet / 'leaflet.min.js').exists() and (leaflet / 'leaflet.min.css').exists()
    if not have_leaflet:
        check('긴 출처를 재려면 실제 Leaflet이 있어야 한다', False,
              f'{leaflet} 에 leaflet.min.js/css가 없다 — NAMETAG_LEAFLET_DIR로 자리를 알려 달라')
    real = br.new_page(viewport={'width': 360, 'height': 780}, has_touch=True) if have_leaflet else None
    if have_leaflet:
        real.route('**/leaflet.min.js', lambda r: r.fulfill(path=str(leaflet / 'leaflet.min.js'), content_type='text/javascript'))
        real.route('**/leaflet.min.css', lambda r: r.fulfill(path=str(leaflet / 'leaflet.min.css'), content_type='text/css'))
        real.goto(APP); real.wait_for_timeout(1500)
        real.evaluate("__QA.map.attributionControl.addAttribution('해양예보 © 국립해양조사원')")
        for w in (360, 390, 411):
            for fs in ('1', '1.7'):
                real.set_viewport_size({'width': w, 'height': 780})
                real.evaluate("fs => document.documentElement.style.setProperty('--fs', fs)", fs)
                info = real.evaluate("""() => {
                  const e=document.querySelector('.leaflet-control-attribution');
                  if(!e) return null;
                  const pseudo=getComputedStyle(e,'::after'); e.click();
                  const t=document.querySelector('#toast'), range=document.createRange();
                  range.selectNodeContents(t);
                  const tops=[...range.getClientRects()].filter(r=>r.width>1&&r.height>1).map(r=>Math.round(r.top));
                  const a=e.getBoundingClientRect();
                  const overlaps=['.legend','#biteFab'].map(s=>{const b=document.querySelector(s).getBoundingClientRect();
                    return Math.max(0,Math.min(a.right,b.right)-Math.max(a.left,b.left))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top));});
                  return {lines:new Set(tops).size, text:e.textContent, overlaps, label:pseudo.content, clipped:e.scrollWidth>e.clientWidth,
                    shown:pseudo.display!=='none' && pseudo.visibility==='visible' && +pseudo.opacity>0 && parseFloat(pseudo.fontSize)>0 && a.width>0 && a.height>0,
                    rect:a.toJSON(), legend:document.querySelector('.legend').getBoundingClientRect().toJSON()};
                }""")
                check(f'긴 출처 한 줄 {w}@{fs}', bool(info and '국립해양조사원' in info['text'] and info['lines']==1), info)
                check(f'긴 출처 범례·입질 단추와 겹침 없음 {w}@{fs}', bool(info and not any(info['overlaps'])), info)
                check(f'출처 버튼 문구가 보이고 잘리지 않음 {w}@{fs}', bool(info and '지도 출처 ›' in info['label'] and info['shown'] and not info['clipped']), info)
        detail = real.evaluate("""() => {
          const e=document.querySelector('.leaflet-control-attribution'), r=e.getBoundingClientRect();
          const original=e.textContent, style=getComputedStyle(e); e.click();
          const t=document.querySelector('#toast');
          return {width:r.width,height:r.height,
            full:t.textContent===original,shown:getComputedStyle(t).display!=='none'};
        }""")
        check('긴 출처 44px 터치·전체 보기', bool(detail and detail['width']>=44 and detail['height']>=44 and detail['full'] and detail['shown']), detail)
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
    for w, h in ((360, 780), (390, 844), (411, 914)):
        for fs in ('1', '1.7'):
            look(w, h, fs, f'O{w}@{fs}')

    # O7: 처음 안내 카드 (한 번만 뜨는 카드라 손으로 띄워 본다)
    pg.set_viewport_size({'width': 360, 'height': 780})
    E("document.documentElement.style.setProperty('--fs','1.7')")
    E("document.querySelector('#onb').hidden=false"); pg.wait_for_timeout(400)
    scan('O7 처음 안내@360/170%')
    E("document.querySelector('#onb').hidden=true")

    # O8: 지점 카드 (지도를 눌러 띄운다)
    pg.mouse.click(180, 470); pg.wait_for_timeout(1500)
    scan('O8 지점 카드@360/170%')

    from qa_card import OPEN_PIN, OPEN_PLACE
    E('(' + OPEN_PLACE + ')()'); pg.wait_for_timeout(400)
    E("document.querySelector('#fcExtras summary').click(); document.querySelector('#fcNav').click()")
    seen.extend([dict(x, at='자리 카드') for x in cuts('place')])
    E('(' + OPEN_PIN + ')()'); pg.wait_for_timeout(400)
    E("document.querySelector('#pinPop [data-a=navs]').click()")
    seen.extend([dict(x, at='추천 팝업') for x in cuts('pin')])
    E('__QA.pinPopClose()')

    # O9: 지도 보기 시트 (단추에 이름이 적혀 있어 줄이 접히기 쉬운 곳)
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
    scan('O9 지도 보기 시트@360/170%')
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(300)

    seen.extend([dict(x, at='O7 처음 안내') for x in cuts('onb')])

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
