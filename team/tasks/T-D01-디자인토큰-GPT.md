# T-D01 · 디자인 시스템 토큰 단일화 (GPT 구현 · 대형 리팩터)

담당: **GPT**. 팀장(Claude)이 배정. 토큰 많이 드는 기계적 리팩터라 GPT가 맡는다.
기준: 브랜치 `ccr-flow-divfree`(= build-109 + 흐름보정). 파일 `app/src/main/assets/index.html`(단일).
근거: `docs/review/teamD/design-system-designer.md`(전체 분석·토큰 제안표), `docs/review/teamD/_종합-팀장.md`(배치 D).
**유속 계산(방정식)은 손대지 말 것. main 푸시는 Claude만. 겉모습은 거의 불변(토큰화가 목적, 리디자인 아님).**

## 목표 (겉모습 바꾸지 말고 '값을 토큰으로')
design-system-designer.md의 제안표대로 **단일 출처 토큰**을 `:root`에 정의하고, 흩어진 리터럴을 그 토큰으로 수렴. 단계별로, 각 단계 후 렌더해 화면이 안 바뀌는지 확인.

### 1) 색 토큰 (최우선)
- `var(--b0d2638,#0d2638)`식 **변수명에 hex 박힌 가짜 토큰** → 역할 토큰으로. 다크값이 폴백 56곳에 흩어진 것 → `:root`(다크) + `[data-theme=light]`(라이트) 한 곳으로.
- 안전색은 이미 `--map-ban/--map-limit/--map-risk` 있음 → **CSS·JS 리터럴 중복 제거**(JS `drawBan` 등에서 `getComputedStyle`로 토큰 참조, #ff3b3b/#ffd24a/#ff9d3c 리터럴 삭제).
- 역할 토큰 ~20색(제안표 이름+값 그대로): 배경/카드/글자/보조/강조/안전(danger·limit·caution·safe)/밀물·썰물 등.

### 2) 글자·간격·모서리·그림자 토큰
- 글자 24단계 → **5~6단**(13/16/11 중심), 간격 8배수(6px 혼용 정리), 모서리 17종→5단, 그림자 13종→4단. 전부 `:root` 변수.

### 3) 공통 부품
- 버튼 높이 32~56px·12선택자 제각각 → **공통 `.btn` 부품**(상태: 기본·눌림·켜짐·못누름)으로. 칩 역할 중복 정리.

## 합격 기준
- **전·후 스크린샷 거의 동일**(폭 360·411, 다크·라이트). 토큰화가 목적.
- `python3 test/tools/mkqa.py` 후 `qa_design`(quick) 통과, `node test/qa_ban.js` 통과, 렌더 JS오류 0.
- 리터럴 강제 린트(선택): 남은 하드코딩 색 목록 보고.
## 제출
브랜치 `gpt/T-D01-tokens`, index.html만. 단계별 커밋. Claude 리뷰·QA·병합.
