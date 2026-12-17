"""창의 열린 순서, 뒤로 가기, 대화상자 속성과 알림 층을 검사한다."""
from pathlib import Path
import re

source = Path('test/qa_realshape.py').read_text(encoding='utf-8').split('    c0=calls()')[0]
exec(source + r'''
    def sequence(first, second):
        return E("""([a,b]) => {
          document.querySelectorAll('.panel.show').forEach(e=>e.classList.remove('show'));
          const x=document.getElementById(a), y=document.getElementById(b);
          x.classList.add('show'); y.classList.add('show');
          return [x.id,y.id];
        }""".replace('([a,b]) =>', '() =>').replace('const x=document.getElementById(a), y=document.getElementById(b);',
              f"const x=document.getElementById('{first}'), y=document.getElementById('{second}');"))
    sequence('setPanel','favPanel')
    pg.wait_for_timeout(50)
    check('나중에 연 창이 위', E("+getComputedStyle(document.querySelector('#favPanel')).zIndex > +getComputedStyle(document.querySelector('#setPanel')).zIndex"))
    check('뒤로 가기는 역순', E("""() => { __onBack(); let b=!document.querySelector('#favPanel').classList.contains('show') && document.querySelector('#setPanel').classList.contains('show'); __onBack(); return b && !document.querySelector('#setPanel').classList.contains('show'); }"""))
    sequence('favPanel','setPanel')
    pg.wait_for_timeout(50)
    check('반대 순서도 역순', E("""() => { let a=+getComputedStyle(document.querySelector('#setPanel')).zIndex > +getComputedStyle(document.querySelector('#favPanel')).zIndex; __onBack(); a=a && !document.querySelector('#setPanel').classList.contains('show') && document.querySelector('#favPanel').classList.contains('show'); __onBack(); return a && !document.querySelector('#favPanel').classList.contains('show'); }"""))
    check('모든 창의 접근성 속성과 이름', E("""() => {let p=[...document.querySelectorAll('.panel')]; return p.length===13 && p.every(e=>e.getAttribute('role')==='dialog' && e.getAttribute('aria-modal')==='true' && (e.getAttribute('aria-label') || document.getElementById(e.getAttribute('aria-labelledby'))));}"""))
    E("document.querySelector('#setPanel').classList.add('show'); __QA.toast('시험')")
    check('창 위 알림', E("""() => {let t=document.querySelector('#toast'); return t.hasAttribute('data-over-panel') && getComputedStyle(t).zIndex==='2100';}"""))
    css=Path('app/src/main/assets/index.html').read_text(encoding='utf-8').split('</style>')[0]
    check('CSS z-index 숫자는 토큰만 사용', not re.search(r'z-index\s*:\s*-?\d',css))
    br.close()
print(f'결과 {sum(map(bool,res))}/{len(res)}')
''')
