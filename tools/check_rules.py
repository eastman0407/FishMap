#!/usr/bin/env python3
"""시험판(gpt/redesign-v2) 커밋 전 규칙 점검 — 빠진 것을 출력한다(커밋을 막지는 않고, 실패가 있으면 종료 코드 1).

쓰는 법:  python tools/check_rules.py [--base <커밋>] [--touch]
  --base   비교 기준(기본: 마지막 커밋 HEAD). 아직 커밋 안 한 변경과 HEAD 의 차이를 본다. 커밋한 뒤라면 --base HEAD~1.
  --touch  터치 영역 측정(약 5분)까지 돌린다.

점검(자동)
  1. 화면 파일(index.html)이 바뀌었는데 형상관리.md가 안 바뀌었나
  2. 화면 파일이 바뀌었는데 docs/명세/ 가 안 바뀌었나(명세는 시험판의 화면 이름 원본 — CLAUDE.md)
  3. 명세 카드가 가리키는 요소 id가 코드에 아직 있나(없애거나 이름을 바꾼 요소를 명세가 모르는 경우)
  4. 알림 문구·진동 규칙 정적 검사(test/qa_msg.js)
점검(사람이 확인) — 마지막에 목록을 찍는다.
"""
import argparse, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
UI = 'app/src/main/assets/index.html'

def git(*a):
    r = subprocess.run(['git', '-c', 'core.quotepath=false', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.stdout.strip() if r.returncode == 0 else ''

ap = argparse.ArgumentParser()
ap.add_argument('--base', default='HEAD')
ap.add_argument('--touch', action='store_true')
a = ap.parse_args()
changed = set(git('diff', '--name-only', a.base).splitlines()) | set(git('ls-files', '--others', '--exclude-standard').splitlines())
bad, warn = [], []
ui_changed = UI in changed
if ui_changed:
    if '형상관리.md' not in changed: bad.append('화면 파일이 바뀌었는데 형상관리.md 가 안 바뀜(규칙 1)')
    if not any(c.startswith('docs/명세/') for c in changed): bad.append('화면 파일이 바뀌었는데 docs/명세/ 가 안 바뀜 — make_spec.py·html_to_md.py 를 돌렸나(시험판의 화면 이름 원본)')
html = (ROOT / UI).read_text(encoding='utf-8')
ids = set(re.findall(r'id="([^"]+)"', html))
stale = []
for md in sorted((ROOT / 'docs/명세').glob('*.md')):
    if md.name in ('README.md', 'index.md') or md.name.startswith(('UX', '진동', '메시지', '터치')): continue
    for i in set(re.findall(r'id `([A-Za-z0-9_-]+)`', md.read_text(encoding='utf-8'))):
        if i not in ids and ("'" + i + "'") not in html and ('#' + i) not in html: stale.append(f'{md.name}: #{i}')
if stale: bad.append('명세가 가리키는데 코드에 없는 요소 id(명세가 옛것): ' + ', '.join(stale[:10]) + (f' 외 {len(stale)-10}' if len(stale) > 10 else ''))
r = subprocess.run(['node', 'test/qa_msg.js'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
if r.returncode != 0: bad.append('qa_msg.js 실패: ' + (r.stdout + r.stderr).strip().splitlines()[-1][:120])
if a.touch:
    t = subprocess.run([sys.executable, 'docs/명세/measure_touch.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    c = subprocess.run([sys.executable, 'docs/명세/check_touch.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if t.returncode or c.returncode: bad.append('터치 영역 검사 실패: ' + (c.stdout + c.stderr).strip().splitlines()[-1][:120])
print('— 자동 점검 —')
print('\n'.join('❌ ' + b for b in bad) if bad else '✅ 모두 통과')
print('\n— 사람이 확인(해당하면) —')
for s in ['디자인 표준 점검표(docs/앱개발표준.md §8): 대비 4.5:1·터치 48·글자 130% 확대에서 한 줄 원칙',
          '시각 변경은 시안 그림 승인 후 구현했나 — 시안이 실제 화면과 다르면 다르다고 밝혔나',
          '내가 쓴 코드를 다른 쪽(GPT 등)이 한 번 검토했나',
          '기존 실패 시험이 새로 드러났으면 CLAUDE.md 알려진 실패 목록에 적었나',
          '보고는 세 줄(바꾼 것 / 시험으로 확인한 것 / 확인 못 한 것), 번호를 말할 때 그림을 같이']:
    print('☐', s)
sys.exit(1 if bad else 0)
