#!/usr/bin/env python3
"""시험판(gpt/redesign-v2) 커밋 전 규칙 점검 — 빠진 것을 출력한다(커밋을 막지는 않고, 실패가 있으면 종료 코드 1).

쓰는 법:  python tools/check_rules.py [--base <커밋>] [--touch]
  --base   비교 기준(기본: 마지막 커밋 HEAD). 아직 커밋 안 한 변경과 HEAD 의 차이를 본다. 커밋한 뒤라면 --base HEAD~1.
  --touch  터치 영역 측정(약 5분)까지 돌린다.

점검(자동)
  1. 화면 파일(index.html)이 바뀌었는데 형상관리.md가 안 바뀌었나
  2. 화면 파일이 바뀌었는데 docs/명세/ 가 안 바뀌었나(명세는 시험판의 화면 이름 원본 — CLAUDE.md)
  3. 명세 카드가 가리키는 요소 id가 코드에 아직 있나(없애거나 이름을 바꾼 요소를 명세가 모르는 경우)
  3-1. 새로 들어간 단추(id)·창(panel·dialog)이 명세에 있나 — 새 화면·창은 make_spec.py 의 화면 목록(root)에, 단추는 카드에.
       명세에 못 넣는 까닭이 있으면 docs/명세/명세제외.txt 에 `id  까닭` 한 줄. 이미 있던 단추 중 명세에 없는 것은 개수만 경고.
  4. 알림 문구·진동 규칙 정적 검사(test/qa_msg.js)
  5. 유속 계산 함수가 바뀌었나(flowAt·baseAt·currentAtWorld·realAt·forecastPatch·interpAt·stationForcing·anchorCells·WORKER_SRC)
     — 계산은 사용자가 명시적으로 지시할 때만 손댄다(CLAUDE.md). 바뀌었으면 ❌로 알린다. 지시가 있었으면 무시해도 된다.
  6. 새로 들어간 줄·파일에 비밀(서명 키·비밀번호·토큰)이 있나(패턴 검색, 토큰 0). 이미 저장소에 있는 서명 키는 사용자 결정으로 유지하므로 '새로' 들어간 것만 본다.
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
# 3-1) 새 화면·단추가 명세에 들어갔나 (2026-12-18 사용자 지시: 업데이트마다 명세 갱신 — 새 화면·창을 놓쳐 빠졌던 일)
spec_txt = ''.join(m.read_text(encoding='utf-8') for m in (ROOT / 'docs/명세').glob('*.md'))
spec_py = (ROOT / 'docs/명세/make_spec.py').read_text(encoding='utf-8')
ex_p = ROOT / 'docs/명세/명세제외.txt'
exempt = {l.split()[0] for l in ex_p.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')} if ex_p.exists() else set()
# 눌러 쓰는 요소(단추·입력칸·선택 상자·접는 제목·링크·역할 단추)의 id — 코드가 만드는 템플릿(${…}) id는 뺀다
def _ui_ids(text):
    out = []
    for m in re.finditer(r'<(button|input|select|textarea|summary|a|div|span|label)\b([^>]*)>', text):
        t, a = m.groups(); im = re.search(r'\bid="([^"]+)"', a)
        if not im or '${' in im.group(1): continue
        if t in ('button', 'select', 'textarea', 'summary') or re.search(r'role="(button|tab|switch|checkbox)"|onclick=|href=', a) or (t == 'input' and not re.search(r'type="hidden"', a)):
            out.append(im.group(1))
    return list(dict.fromkeys(out))
btn_all = _ui_ids(html)
if ui_changed:
    diff = git('diff', a.base, '--', UI)
    added = '\n'.join(l[1:] for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++'))
    new_btn = [i for i in _ui_ids(added) if i not in exempt and i not in spec_txt]
    new_win = [i for i in dict.fromkeys(re.findall(r'<(?:dialog|div|section)[^>]*?\bid="([^"]+)"[^>]*?(?:role="dialog"|class="panel[ "])', added)) if i not in exempt and ('#' + i) not in spec_py and i not in spec_txt]
    if new_btn: bad.append('새 단추가 명세에 없음(make_spec.py → html_to_md.py, 또는 명세제외.txt): ' + ', '.join(new_btn[:12]))
    if new_win: bad.append('새 창·화면이 명세 화면 목록(make_spec.py root)에 없음: ' + ', '.join(new_win[:12]))
# 3-2) 값이 비어 있거나 숨김을 풀어서 찍은 명세 화면은 '정상 그림'(normal=) 또는 못 만드는 까닭(nonormal=)이 있어야 한다 (2026-12-18 사용자 지시)
for m in re.finditer(r'    dict\(code="([A-Z]\d+)",(.*?)\),\n(?=    dict|\])', spec_py, re.S):
    body = m.group(2)
    if re.search(r'숨김을 풀어서|틀만|틀이다|값이 채워지기 전', body) and 'normal=' not in body and 'nonormal=' not in body:
        warn.append(f"명세 {m.group(1)}: 값 없는 틀만 있고 정상 그림(normal=)도, 못 만드는 까닭(nonormal=)도 없음")
# 3-3) 명세 화면은 위치 트리(docs/명세/tree.py)에 있어야 한다 (2026-12-18 사용자 지시: 탭별 상위→하위 목록)
import importlib.util as _iu
_sp = _iu.spec_from_file_location('spec_tree', ROOT / 'docs/명세/tree.py'); _tm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_tm)
_placed = {c for c, *_ in _tm.walk()}
_codes = set(re.findall(r'dict\(code="([A-Z]\d+)"', spec_py))
_miss_tree = sorted(_codes - _placed)
if _miss_tree: bad.append('명세 화면이 위치 트리(docs/명세/tree.py)에 없음: ' + ', '.join(_miss_tree))
_no_card = sorted(c for c in _placed if not list((ROOT / 'docs/명세').glob(c + '_*.md')))
if _no_card: warn.append('위치 트리에는 있는데 카드(.md)가 없음: ' + ', '.join(_no_card))
# 3-4) 앱 전체 대조 (2026-12-18): 눌러 쓰는 요소의 id가 명세에 얼마나 있나 + id 없는 단추의 글자가 명세에 있나
_body = re.sub(r'<script\b.*?</script>', '', html, flags=re.S)  # 정적 마크업만(스크립트 안 템플릿 제외)
_noid = []
for _m in re.finditer(r'<button\b([^>]*)>(.*?)</button>', _body, re.S):
    _a, _in = _m.groups()
    if re.search(r'\bid="', _a): continue
    _lab = (re.search(r'aria-label="([^"]+)"', _a) or [None, None])[1] or re.sub(r'<[^>]+>', '', _in).strip()
    _lab = re.sub(r'\s+', ' ', _lab)
    if _lab and _lab not in spec_txt: _noid.append(_lab)
if _noid: warn.append(f'명세에 글자가 없는 id 없는 단추 {len(_noid)}개: ' + ', '.join(_noid[:8]))
_cov = [i for i in btn_all if i in spec_txt or i in exempt]
COVERAGE = f'명세 대조: 눌러 쓰는 요소(id 있음) {len(btn_all)}개 중 명세에 있음 {len(_cov)}개 · 카드 {len(list((ROOT / "docs/명세").glob("[A-Z]*_*.md")))}장'
old_miss = [i for i in btn_all if i not in spec_txt and i not in exempt]
if old_miss: warn.append(f'명세에 없는 요소 {len(old_miss)}개(전에 있던 것·상태에 따라 숨는 것 포함, 점차 채울 것): ' + ', '.join(old_miss[:8]) + ' …')
# 5) 유속 계산 함수 불변 검사 — 기준 커밋의 함수 본문과 지금 본문을 글자 그대로 비교
CALC = ['flowAt', 'baseAt', 'currentAtWorld', 'realAt', 'forecastPatch', 'interpAt', 'stationForcing', 'anchorCells', 'WORKER_SRC']
def extract(src, name):
    m = re.search(r'(?:function\s+' + name + r'\s*\(|const\s+' + name + r'\s*=)', src)
    if not m: return None
    i = m.start()
    if src.startswith('const ' + name + '=`', i):
        j = src.find('`;', i); return src[i:j + 2] if j > 0 else src[i:i + 200]
    k = src.find('{', m.end()); depth = 0
    if k < 0: return src[i:src.find('\n', i)]
    for j in range(k, len(src)):
        c = src[j]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return src[i:j + 1]
    return src[i:i + 200]
old = git('show', f'{a.base}:{UI}')
if old:
    moved = [n for n in CALC if extract(old, n) != extract(html, n)]
    if moved: bad.append('유속 계산 함수가 바뀜: ' + ', '.join(moved) + ' — 사용자가 계산을 바꾸라고 지시했나(CLAUDE.md: 계산은 명시 지시가 있을 때만)')
# 6) 새로 들어간 줄·파일의 비밀 검색
SECRET = [r'-----BEGIN [A-Z ]*PRIVATE KEY', r'(?:store|key)Password\s*[=:]\s*[\'"]?\w{4,}', r'AKIA[0-9A-Z]{16}', r'gh[pousr]_[A-Za-z0-9]{20,}', r'sk-[A-Za-z0-9_-]{20,}',
          r'(?i)(?:api[_-]?key|secret|token)\s*[=:]\s*[\'"][A-Za-z0-9_\-]{20,}[\'"]']
added = [l[1:] for l in git('diff', '-U0', a.base).splitlines() if l.startswith('+') and not l.startswith('+++')]
hit = [pat for pat in SECRET if any(re.search(pat, l) for l in added)]
if hit: bad.append('새로 들어간 줄에 비밀로 보이는 것이 있음(패턴 ' + str(len(hit)) + '개) — 값은 출력하지 않음. git diff 로 직접 확인')
newfiles = [f for f in (set(git('diff', '--name-only', '--diff-filter=A', a.base).splitlines()) | set(git('ls-files', '--others', '--exclude-standard').splitlines())) if re.search(r'\.(keystore|jks|pem|p12)$|(^|/)\.env', f)]
if newfiles: bad.append('새로 들어간 키·비밀 파일: ' + ', '.join(newfiles))
r = subprocess.run(['node', 'test/qa_msg.js'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
if r.returncode != 0: bad.append('qa_msg.js 실패: ' + (r.stdout + r.stderr).strip().splitlines()[-1][:120])
if a.touch:
    t = subprocess.run([sys.executable, 'docs/명세/measure_touch.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    c = subprocess.run([sys.executable, 'docs/명세/check_touch.py'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if t.returncode or c.returncode: bad.append('터치 영역 검사 실패: ' + (c.stdout + c.stderr).strip().splitlines()[-1][:120])
print('— 자동 점검 —')
print('\n'.join('❌ ' + b for b in bad) if bad else '✅ 모두 통과')
print('ℹ ' + COVERAGE)
if warn: print('\n'.join('⚠ ' + w for w in warn))
print('\n— 사람이 확인(해당하면) —')
for s in ['디자인 표준 점검표(docs/앱개발표준.md §8): 대비 4.5:1·터치 48·글자 130% 확대에서 한 줄 원칙',
          '시각 변경은 시안 그림 승인 후 구현했나 — 시안이 실제 화면과 다르면 다르다고 밝혔나',
          '내가 쓴 코드를 다른 쪽(GPT 등)이 한 번 검토했나',
          '기존 실패 시험이 새로 드러났으면 CLAUDE.md 알려진 실패 목록에 적었나',
          '보고는 세 줄(바꾼 것 / 시험으로 확인한 것 / 확인 못 한 것), 번호를 말할 때 그림을 같이']:
    print('☐', s)
sys.exit(1 if bad else 0)
