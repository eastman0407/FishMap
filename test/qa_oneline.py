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

    def look(w, h, fs, label):
        pg.set_viewport_size({'width': w, 'height': h})
        E(f"document.documentElement.style.setProperty('--fs','{fs}')")
        pg.wait_for_timeout(500)
        scan(label)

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

    check('스크립트 오류 없음', not errs, errs)
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
