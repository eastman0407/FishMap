# T-D02b · FE0F·aria·별 통일 재적용 (GPT) — T-D01 위로

담당: **GPT**. 네 `gpt/T-D02-fix` 변경이 `gpt/T-D01-tokens`(이미 `ccr-flow-divfree`에 병합됨)와 같은 토글/아이콘 구역을 건드려 충돌했다. T-D01 결과 위에 **다시 적용**해 깨끗한 브랜치로 올려달라.

기준: 최신 `ccr-flow-divfree`(= build-109 + 흐름보정 + 배치A안전 + **T-D01 토큰·토글 그룹화** 반영). 파일 `app/src/main/assets/index.html`(+ `test/qa_design.py`).

## 할 일 (T-D02와 동일, 현재 코드 위에)
현재 코드는 토글에 `class="ibtn btn btn--icon"`가 들어가고 '바다상태/낚시정보/안전정보'로 그룹화돼 있다. 그 위에:
1. **aria-pressed**: 토글 5개(흐름선·바람·항내추정·위성수온·바위/갯바위)에 `aria-pressed` 추가(기존 class 유지한 채 속성만), on/off 동기화.
2. **aria-label**: 닫기 `×`(시트 5곳)·검색 `⌕` 버튼.
3. **시간 슬라이더** `aria-valuetext`(현재 시각).
4. **FE0F 5글자**: `⚠`·`👁`·`🌡`·`🌧`·`⏸` 뒤 FE0F.
5. **별 통일**: 목록 마커 `⭐`→`★`(상태 `★/☆` 유지).
6. **qa_design** FE0F 검사에 위 5글자 반영 + 실행 결과 보고.

## 합격 기준
토글 전부 aria-pressed·닫기/검색 aria-label·FE0F 누락 0, 렌더 JS오류 0, `node test/qa_ban.js`·`qa_design` 통과.
## 제출
브랜치 `gpt/T-D02b`, index.html(+test). Claude가 ccr-flow-divfree에 병합(이번엔 충돌 없을 것).
