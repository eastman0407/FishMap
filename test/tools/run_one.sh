#!/bin/bash
# 시험 하나 돌리기: 가짜 예보 서버·시험 페이지 서버를 켜고 실행. 사용: test/tools/run_one.sh qa_flow
exec python3 "$(dirname "$0")/run_one.py" "$@"
