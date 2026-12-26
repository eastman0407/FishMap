#!/usr/bin/env bash
# GPT 화면·규칙 리뷰어를 띄운다(읽기 전용, 던지고 잊기). 결과는 team/out/review-<시각>.md 에 생긴다.
# 사용: bash tools/review_gpt.sh [기준커밋(기본 HEAD~1)]
#  - 화면 파일(index.html)이 바뀐 커밋 뒤에만 쓴다. 계산·키는 python tools/check_rules.py 가 본다.
#  - 윈도에서는 python 으로 codex 를 못 띄운다(CLAUDE.md '팀 작업'). 그래서 이 파일은 bash 로 돈다.
set -u
cd "$(dirname "$0")/.." || exit 1
base="${1:-HEAD~1}"
ts="$(date +%m%d-%H%M)"
out="team/out/review-$ts.md"
mkdir -p team/out
export PATH="$PATH:/c/Users/eastm/AppData/Roaming/npm"
command -v codex >/dev/null 2>&1 || { echo "codex 를 못 찾음(PATH)"; exit 1; }
model="$(python -c "import json;print(json.load(open('tools/team/config.json',encoding='utf-8'))['gpt']['model'])")"
files="$(git diff --name-only "$base" | head -60)"
prompt="$(cat team/리뷰어/화면규칙리뷰어.md)

## 이번 리뷰 대상
- 기준 커밋: $base (변경분은 \`git diff $base\` 로 직접 읽어라)
- 변경 파일:
$files
"
codex exec -m "$model" -s read-only --ephemeral -C "$(pwd -W 2>/dev/null || pwd)" -o "$out" "$prompt" > "$out.log" 2>&1 < /dev/null &
echo "GPT 리뷰어를 띄웠다(기다리지 않아도 됨). 결과: $out · 진행 기록: $out.log"
