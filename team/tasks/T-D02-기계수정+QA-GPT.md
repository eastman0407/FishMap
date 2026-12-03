# T-D02 · 기계적 수정(FE0F·aria) + 시험 (GPT)

담당: **GPT**. 팀장(Claude) 배정. 기계적·시험 작업.
기준: 브랜치 `ccr-flow-divfree`(build-109+흐름보정). 파일 `app/src/main/assets/index.html`.
근거: `docs/review/teamD/brand-icon-designer.md`, `docs/review/teamD/accessibility-specialist.md`.
**유속 계산 손대지 말 것. main 푸시 Claude만.**

## 1) FE0F 5글자 (그림 글자로 보이게)
`⚠`(2곳)·`👁`(3곳)·`🌡`·`🌧`·`⏸` 뒤에 FE0F(`️`) 추가(이미 `⚠️`로 된 곳과 통일). 코드로 노출되는 모든 사용처.

## 2) aria 접근성 (상태·이름 읽히게)
- `aria-pressed` 누락 토글 5개(흐름선·바람·항내추정·위성수온·갯바위) → 다른 토글처럼 `aria-pressed` + on/off 동기화.
- `aria-label` 누락: 닫기 `×`(시트 5곳)·검색 `⌕` 버튼.
- 시간 슬라이더 `aria-valuetext`(현재 시각 문구).
- (대비·큰글씨·터치44는 별도 — 여기선 aria·FE0F만.)

## 3) 별 아이콘 통일
즐겨찾기 별 3종(커스텀 SVG·`⭐`·`★/☆`) 혼용 → **상태는 `★/☆`(단색) 유지, 목록 마커 `⭐`→`★`**로 하나만.

## 4) 시험
- `node test/qa_ban.js`, `python3 test/tools/mkqa.py` 후 `bash test/tools/run_one.sh qa_design`(터치44·대비·FE0F 검사) 실행, 결과 보고.
- `qa_design`의 FE0F 검사 목록에 위 5글자 반영됐는지 확인.

## 합격 기준
FE0F 누락 0, 토글 전부 aria-pressed, 닫기/검색 aria-label, 렌더 JS오류 0, qa_design·qa_ban 통과.
## 제출
브랜치 `gpt/T-D02-fix`, index.html(+필요시 test/). Claude 리뷰·QA·병합.
