#!/usr/bin/env python3
"""형상관리 규칙 6 지킴이 — 화면이 바뀌었는데 이름표가 그대로면 빌드를 멈춘다.

규칙 6 (2026-11-20 사용자 지시):
  화면·버튼·창·탭·기능이 추가·변경·삭제되면 **같은 작업에서**
  ① 이름표 문서(docs/이름표.md + docs/이름표/ 그림)
  ② 형상관리.md의 '화면·기능 이름표' 요약
  ③ 형상관리.md '형상(빌드) 이력' 줄에 "이름표 갱신"
  을 함께 고친다.

규칙이 글로만 있던 동안 build-96 → build-112까지 16빌드가 밀렸다(2026-12-04 확인).
그래서 자동으로 확인한다. 화면 파일이 바뀐 밀어넣기(push)에 이름표 변경이 없으면 실패한다.

쓰는 법
  CI:    python3 tools/check_nametag.py --base "$BEFORE" --head "$SHA"
  내 PC: python3 tools/check_nametag.py --base origin/main

빠져나가기
  화면이 실제로 안 바뀌는 수정(주석·공백·내부 계산만)이면 커밋 **제목 줄**에 [이름표 생략]을 넣는다.
  (제목 줄에서만 찾는다 — 본문에서 이 표시를 '말로 설명'했다고 건너뛰면 안 되니까.)
"""
import argparse
import subprocess
import sys

UI_FILES = ('app/src/main/assets/index.html',)      # 화면이 들어 있는 파일
NAMETAG_DOC = 'docs/이름표.md'
NAMETAG_DIR = 'docs/이름표/'
CONFIG_DOC = '형상관리.md'
SKIP_TAG = '[이름표 생략]'
EMPTY = '0000000000000000000000000000000000000000'


def git(*args):
    # core.quotepath=false: 한글 경로를 \354\235… 로 바꾸지 말고 그대로 내놓게 한다
    cmd = ['git', '-c', 'core.quotepath=false'] + list(args)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        return None
    return (r.stdout or '').strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='', help='견줄 시작점 (CI에서는 github.event.before)')
    ap.add_argument('--head', default='HEAD')
    args = ap.parse_args()

    base = args.base
    if not base or base == EMPTY or git('cat-file', '-e', base + '^{commit}') is None:
        # 가지를 새로 밀어넣었거나 시작점을 모를 때 → 바로 앞 커밋과 견준다
        base = git('rev-parse', args.head + '~1')
        if not base:
            print('이름표 확인: 견줄 앞 커밋이 없어 건너뜁니다.')
            return 0

    rng = f'{base}..{args.head}'
    changed = (git('diff', '--name-only', rng) or '').splitlines()
    # 제목 줄(%s)만 본다. 본문에서 표시를 설명만 해도 건너뛰면 지킴이가 뚫린다.
    subjects = (git('log', '--format=%s', rng) or '').splitlines()

    ui = [f for f in changed if f in UI_FILES]
    if not ui:
        print('이름표 확인: 화면 파일이 안 바뀌었습니다. 통과.')
        return 0

    skipped = [s for s in subjects if SKIP_TAG in s]
    if skipped:
        print(f'이름표 확인: 커밋 제목에 {SKIP_TAG}가 있어 건너뜁니다 — {skipped[0]}')
        return 0

    missing = []
    if not any(f == NAMETAG_DOC or f.startswith(NAMETAG_DIR) for f in changed):
        missing.append(f'① 이름표 문서 — {NAMETAG_DOC} 또는 {NAMETAG_DIR} 그림')
    if CONFIG_DOC not in changed:
        missing.append(f'②③ {CONFIG_DOC} — 화면·기능 이름표 요약과 빌드 이력의 "이름표 갱신"')

    if not missing:
        print('이름표 확인: 화면과 이름표가 같이 바뀌었습니다. 통과.')
        return 0

    print('─' * 60)
    print('❌ 형상관리 규칙 6 — 화면을 고쳤는데 이름표가 그대로입니다.')
    print('─' * 60)
    print('바뀐 화면 파일:')
    for f in ui:
        print(f'  - {f}')
    print('\n같이 고쳐야 하는데 안 고친 것:')
    for m in missing:
        print(f'  - {m}')
    print('\n하는 법:')
    print('  1. 화면 그림 다시 만들기 :  python3 tools/make_nametags.py')
    print(f'  2. {NAMETAG_DOC} 에 바뀐 부분을 글로 적기')
    print(f'  3. {CONFIG_DOC} 의 요약과 빌드 이력 줄에 "이름표 갱신" 적기')
    print(f'\n화면이 실제로는 안 바뀌는 수정이면 커밋 제목 줄에 {SKIP_TAG} 를 넣으세요.')
    print('─' * 60)
    return 1


if __name__ == '__main__':
    sys.exit(main())
