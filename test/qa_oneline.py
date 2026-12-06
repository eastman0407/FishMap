"""글은 한 줄로 (2026-12-06 사용자 지시: "읽다가 다음 줄로 읽는 게 너무 별로야")

**재는 것**: 보이는 글이 **두 줄 이상으로 흘러내리지 않는가.**
안쪽 여백(padding) 때문에 칸이 높은 것은 글이 접힌 것이 아니므로, 상자 높이가 아니라
`Range`로 **글자 자신의 줄 상자 수**를 센다 — 글이 두 줄로 흐르면 줄 상자가 둘이 된다.

문장이 한 줄에 안 들어가면 **문장을 나눠 각 줄을 짧게** 한다(사용자 지시). 그러니
이 시험이 잡는 것은 '글이 많다'가 아니라 '한 문장이 줄을 넘어간다'이다.
값·이름처럼 길이를 앱이 못 정하는 것은 **줄임표(…)**로 끝낸다 — 그것은 접힌 것이 아니다.

지원 폭 360·390·411 × 글씨 100%·160%, 여섯 가지를 다 본다(팀원지침 기준 표본).
"""
from pathlib import Path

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
        if(e.closest('[hidden]')) continue;
        const cs=getComputedStyle(e);
        if(cs.display==='none'||cs.visibility==='hidden') continue;
        const r=e.getBoundingClientRect(); if(!r.width||!r.height) continue;
        if(cs.textOverflow!=='ellipsis') continue;
        if(e.scrollWidth<=e.clientWidth+1) continue;
        const t=(e.textContent||'').replace(/\s+/g,' ').trim();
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

    # O1~O6: 첫 화면 — 지원 폭 셋 × 글씨 둘
    for w, h in ((360, 780), (390, 844), (411, 914)):
        for fs in ('1', '1.6'):
            look(w, h, fs, f'O{w}@{fs}')

    # O7: 처음 안내 카드 (한 번만 뜨는 카드라 손으로 띄워 본다)
    pg.set_viewport_size({'width': 360, 'height': 780})
    E("document.documentElement.style.setProperty('--fs','1.6')")
    E("document.querySelector('#onb').hidden=false"); pg.wait_for_timeout(400)
    scan('O7 처음 안내@360/160%')
    E("document.querySelector('#onb').hidden=true")

    # O8: 지점 카드 (지도를 눌러 띄운다)
    pg.mouse.click(180, 470); pg.wait_for_timeout(1500)
    scan('O8 지점 카드@360/160%')

    # O9: 지도 보기 시트 (단추에 이름이 적혀 있어 줄이 접히기 쉬운 곳)
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
    scan('O9 지도 보기 시트@360/160%')
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(300)

    seen.extend([dict(x, at='O7 처음 안내') for x in cuts('onb')])

    # 내가 쓴 글귀가 잘리는 것만 잡는다. 값·이름(자리 이름·좌표·주소·물때·시각·경고)은
    #   길이를 앱이 못 정하므로 줄임표가 맞다 — 그것은 빼고 센다.
    #   `#dataModeBadge`는 머리 줄 안의 **상태 칩**이다 — 글이 자료에 따라 길어지고
    #   누르면 설명이 뜬다(index.html:1742). 그래서 값과 같이 줄임표를 뜻한 바로 본다.
    VALUE = ('#timeLabel', '.nm', '.co', '#ppAddr', '#iSlackIn', '#biteP', '.warn',
             '.tide', '.pp-l', '#dataModeBadge', '#tideChip')
    copy_cut = [x for x in seen if not any(v in x['where'] for v in VALUE)]
    check('내가 쓴 글귀는 잘리지 않는다 (값·이름의 줄임표는 뜻한 바다)', copy_cut == [], copy_cut)

    check('스크립트 오류 없음', not errs, errs)
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
