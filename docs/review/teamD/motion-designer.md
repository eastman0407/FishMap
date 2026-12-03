# 모션 디자이너 검토 — build-109

검토 대상: `/tmp/.../scratchpad/b109/index.html` (4911줄)
기준: `docs/앱개발표준.md`(움직임 0.2~0.3초·손가락 따라감·M3 스프링·완료 반응·prefers-reduced-motion)
분야: **전환·애니메이션만**(시트·패널·탭·토글·팝업·카드의 전환 모션, 로딩·완료 모션, 밋밋함/끊김/과함, 동작 줄이기 존중). 터치 눌림·제스처·진동 종류·레이아웃은 내 분야 아님(interaction/ui로 넘김).

---

## 총평

build-109는 **모션이 전반적으로 잘 잡혀 있다.** 특히 이번 빌드에서 들어온 **T-016 시트 열림 모션**(line 235-240)이 가장 큰 결함이던 "툭 열림"(패널이 순간적으로 나타남)을 해소했다 — `bgFade .2s` + `sheetUp .26s cubic-bezier(.2,.8,.2,1)`, `prefers-reduced-motion:no-preference` 가드까지 정확히 들어갔다. 완료 반응(계산 완료 ✓ `okpop`/`okdraw`, 입질 기록 물방울 `splash`, 숫자 굴러오름 `rollin`), 로딩(물결+물고기 루프), 입장 모션(fcard `fcin`/pointCardIn), 줌 흐름선 이음(250ms) 모두 시간·곡선이 표준 범위(100~350ms) 안이고, **`prefers-reduced-motion:reduce` 대응이 6군데(169·280·358·440 + no-preference 가드 235·434)로 매우 꼼꼼하다.** 움직이는 속성도 transform·opacity 위주라 성능 기준도 지킨다.

남은 문제는 **"상태가 색만 뚝 바뀜"(밋밋함)** 한 축에 몰려 있다. 토글·세그먼트·탭의 **켜짐/꺼짐 색 전환에 transition이 하나도 없어** 즉시 점프한다(기본 `button` transition이 `transform`·`filter`만 덮고 `background`/`color`/`border-color`는 안 덮음). 그리고 **입장은 애니메이션, 퇴장은 즉시 컷**인 비대칭(패널/시트 닫기, fcard 숨김)이 있다. 둘 다 내 분야의 전형적 지적이고, 추가만으로 고칠 수 있다(구조·닫기 로직 불변 가능). 🔴(치명) 없음 — 이번 빌드의 핵심 결함은 이미 수정됨.

실기기 확인 필요: 저사양 폰에서 `sheetUp`·`snap`·흐름선 줌(250ms)이 16ms 넘는 끊김 없이 부드러운지는 눈으로 재봐야 함(헤드리스에서 프레임 측정 불가).

---

## 현황표 — 109에 들어있는 전환/애니메이션

| 순간 | 셀렉터/함수 | 값(시간·곡선) | 동작 줄이기 | 판정 |
| --- | --- | --- | --- | --- |
| 시트/패널 열림 **(T-016 신규)** | `.panel.show>.lsheet`,`.pbox` | `sheetUp .26s cubic-bezier(.2,.8,.2,1)` + 배경 `bgFade .2s ease-out` | no-preference 가드(235) | ✅ 좋음 |
| 상태창 카드 입장 | `.fcard.show`,`.pinpop.show` | `fcin .16s(--dFast)` ; `#fCard.show` `pointCardIn .22s` | reduce→none(169·434) | ✅ |
| 지금카드 접기/펴기 | `snap`(JS 3875) | 높이 `.3s cubic-bezier(.34,1.35,.64,1)` + `ncfade .25s`/`ncfadeout .15s` | — (높이 전환엔 reduce 가드 없음) | 🟡 과함(튀김 1.35) |
| 지금카드 페이지 스와이프 | `.ncslide` | `transform .22s var(--ease)` ; `.dragging{transition:none}` | — | ✅ 끌기 중 제거 처리 좋음 |
| 계산 중 로딩 | `.loadov .wave/.fish` | `wv 1.1~1.6s linear`, `fish 1.6s ease-in-out` 루프 | reduce→none(169) | ✅ |
| 계산 완료 ✓ | `.loadov.done .ok` | `okpop .35s` + `okdraw .3s .05s`(획 그리기) | (ok엔 가드 없음·정적) | ✅ |
| 입질 기록 물방울 | `.splash`(JS 4064) | `drop .45s` + `ring .4s`, 입자 지연 0/30ms | JS `RM()`+CSS `display:none`(169) | ✅ 완료 반응 |
| 숫자 굴러오름 | `.rollin`(JS 4072) | `rollin .25s` | JS `RM()`+CSS none(169) | ✅ |
| 내 위치 찾는 중 | `#locBtn.locating::after` | `locPulse 1.1s ease-out infinite` | reduce→none(358) | ✅ |
| 흐름선 줌 이음 | `transformFlow`(JS 2245) | `transform 250ms cubic-bezier(0,0,.25,1)` | — | ✅ |
| 오프라인 띠 | `.offbar.show` | `fcin .3s(--dMid)` + `bob 2.4s` 루프 | reduce→none(169) | ✅ |
| 바람 화살표 회전 | `.windchip .wa` | `transform .3s` | — | ✅ |
| 아래줄 패널 전환 | `.side.under` | `top .15s` | reduce→none(440) | ✅ |
| 물결 아이콘(mwv) | `.mwv .mw` | `mwv 1.2s linear infinite` | reduce→none(280) | ✅ |
| **눌림**(참고) | `button:active` | `transform .08s,filter .08s` scale(.96)+brightness | — | ✅(interaction 분야) |
| **탭 내용 전환** | `showTab`(JS 3673) | 없음 — `display:''/'none'` 즉시 컷 | — | 🟠 |
| **토글·세그·탭 켜짐 색** | `.seg/.ptabs/.tseg button.on`,`#nightBtn.on`,`.torchBtn.on`,`layer .ibtn.on` | 없음 — 색/테두리 즉시 점프 | — | 🟠 |
| **패널/시트 닫기** | `.panel` `.remove('show')` | 없음 — 즉시 display:none | — | 🟡 |
| **fcard/pinpop 숨김** | `.remove('show')` | 없음 — 즉시 컷 | — | 🟡 |

토큰 현황: `--dFast:.16s`, `--dMid:.3s`, `--ease:cubic-bezier(.2,.8,.2,1)`(root 187). 일부만 토큰화, 다수는 하드코딩(.08/.15/.22/.25/.26/.3/.35s, 250/320ms).

---

## 발견

### 🟠 F-1. 토글·세그먼트·탭의 켜짐/꺼짐 색이 **즉시 점프**(밋밋함 — "상태가 색만 뚝 바뀜")
- **무엇**: 기본 `button` transition이 line 52 `transition:transform .08s,filter .08s` 뿐이라 `background-color`·`color`·`border-color`를 덮지 않는다. 그래서 다음이 전부 **0ms 점프**한다:
  - `.seg button.on`(line 79, 지금카드 보기 토글) — 배경 rgba+글자색 즉시
  - `.ptabs button.on`(107, 출조 계획/기록/추천 탭) — 글자색·테두리색 즉시
  - `.tseg button.on`(297, 조류 단위 세그) — 테두리 2px 즉시
  - `#nightBtn.on`(293)·`.torchBtn.on`(295) — 밤낚시·손전등 토글 색 즉시
  - 레이어 토글 `#layerPanel .lcell .ibtn.on::after`(345) — "꺼짐→켜짐" 글자·색 즉시
- **왜(근거)**: 표준 8장 감성 "움직임 0.2~0.3초", 스킬 1절 "피드백: 눌림·완료는 움직임으로". 토글은 상태 변화의 대표 순간인데 색만 뚝 바뀌면 "방금 내가 켠 게 이건가"를 눈이 못 따라간다. 모션 스킬이 지적하는 **밋밋함(상태가 색만 뚝 바뀜)의 교과서 사례.**
- **어떻게**: 토글·세그·탭 버튼에 `transition:background-color .15s ease, color .15s ease, border-color .15s ease` 추가(기본 `transform .08s,filter .08s`와 공존하게 `button` 규칙을 `transition:transform .08s,filter .08s,background-color .15s,color .15s,border-color .15s`로 확장하거나, `.seg button,.ptabs button,.tseg button,.ibtn` 전용 규칙 추가). 150ms로 눌림(80ms)보다 길되 300ms 안. `::after` 글자(켜짐/꺼짐)는 opacity 교차가 더 자연스러우나 텍스트 교체라 색 전환만으로 충분.
- **담당**: 모션(값 지정) → ui-designer(토큰 반영).

### 🟠 F-2. 탭 내용 전환(출조 계획/기록/추천)이 **하드 컷**
- **무엇**: `showTab`(JS 3673-3674)이 `$('#tabPlan').style.display=t==='plan'?'':'none'` 식으로 세 탭을 즉시 교체. 탭 버튼 `.on`도 F-1처럼 즉시. 내용이 통째로 순간 교체된다.
- **왜**: 표준 "화면 전환 300ms 안팎", 스킬 1절 "연결: 카드→상세, 전환". 같은 패널 안에서 탭만 바뀌는데 전환이 없으면 어느 쪽으로 이동했는지(좌/우) 공간 감각이 끊긴다.
- **어떻게**: 가벼운 교차 페이드가 안전 — 들어오는 탭에 `ncfade .2s ease-out`(이미 정의된 keyframe 재사용). 또는 좌/우 슬라이드(탭 순서 기반 translateX)지만 레이아웃 흔들림 위험 있어 페이드 권장. `prefers-reduced-motion:reduce`에서 페이드 제거.
- **담당**: 모션 → ui-designer(showTab에 class 토글 추가).

### 🟡 F-3. **입장은 애니메이션, 퇴장은 즉시 컷**(비대칭)
- **무엇**: ① 패널/시트: `.panel.show`는 `sheetUp`으로 올라오지만 닫기(`planClose` 3680 등 `classList.remove('show')`)는 즉시 `display:none` — 스르륵 내려가지 않고 사라진다. ② `.fcard`/`.pinpop`도 `.show` 입장(fcin)만 있고 `.remove('show')` 퇴장은 컷.
- **왜**: 스킬 2절 "나가는 것은 들어오는 것보다 짧게" — 전제는 **나가는 모션이 존재**한다는 것. 지금은 아예 없다. 열 땐 바다에서 올라오고 닫을 땐 순간 증발하면 "어디로 갔지"가 생긴다. **단, T-016 주석에 "닫기·구조 불변"이 명시**돼 있어 이번엔 의도적으로 열림만 넣은 범위였다 → **대기 후보**로 올리고, 다음 묶음에서 열림/닫힘을 함께 다룰 때 처리 권장.
- **어떻게(초안)**: 닫기 시 `.closing` 클래스 부여 → `sheetDown .2s cubic-bezier(.4,0,1,1)`(ease-in 가속) 재생 후 `animationend`에 `display:none`. fcard는 `fcout .14s`(dFast보다 짧게). reduce에서는 즉시.
- **담당**: 모션(값·순서) → ui-designer(닫기 핸들러에 지연 추가). interaction과 겹침 없음(퇴장 모션은 모션 분야).

### 🟡 F-4. 스프링 느낌 **불일치**(차분 vs 통통)
- **무엇**: 시트 열림(T-016)은 `cubic-bezier(.2,.8,.2,1)` — 오버슈트 없는 차분한 감속. 반면 지금카드 접기(`snap`, line 176)·핀팝 스냅은 `cubic-bezier(.34,1.35,.64,1)` — 제어점 **1.35로 튀김(오버슈트)**. 두 "스프링"의 성격이 다르다.
- **왜**: 스킬 2절 "튀김은 작게(생산성 앱은 거의 없게)", 2026 흐름 "절제". 조류 지도는 정보 앱이라 통통함은 과함 쪽. M3 Expressive 스프링을 쓰더라도 한 앱 안에서 두 성격이 섞이면 완성도가 깎인다.
- **어떻게**: 지금카드 높이 전환의 오버슈트를 `1.35→1.1` 정도로 낮추거나 시트와 같은 `.2,.8,.2,1`로 통일. 접기엔 오버슈트가 공간 느낌을 줘 소폭(1.1)은 허용 가능 — **값 1.1 권장(튀김 최소)**.
- **담당**: 모션 → design-system-designer(스프링 토큰 1종으로).

### 🟡 F-5. 모션 값이 **토큰 밖에 흩어짐**
- **무엇**: 토큰은 `--dFast/.--dMid/--ease` 3개뿐. 실제로는 .08/.15/.22/.25/.26/.3/.35s, 250ms, 320ms(JS 타이머)가 하드코딩. 같은 "화면 전환"에 .26s와 .22s가 혼재.
- **왜**: 스킬 2절 "값은 토큰으로: motion-duration-short, motion-spring-default… design-system-designer와 맞춘다." 토큰화돼야 전역 조정·동작 줄이기 일괄 대응이 쉽다.
- **어떻게**: `--dur-press:.08s / --dur-fast:.16s / --dur-med:.26s / --dur-slow:.35s`, `--ease-out:cubic-bezier(.2,.8,.2,1) / --ease-in:cubic-bezier(.4,0,1,1) / --spring:cubic-bezier(.34,1.1,.64,1)`. JS 320ms 타이머는 `--dur-med`와 동기(현재 260ms 애니 + 320ms 제거 타이머는 살짝 어긋남 — 60ms 여유는 의도면 유지).
- **담당**: 모션 → design-system-designer.

---

## Top 5 (우선순위)

1. **🟠 F-1 토글·세그·탭 켜짐 색 전환 추가**(`.15s`) — 밋밋함 직격, 가장 눈에 띄고 추가만으로 해결. 최우선.
2. **🟠 F-2 탭 내용 교차 페이드**(`.2s`, ncfade 재사용) — 패널 내 탭 이동 공간감 회복.
3. **🟡 F-3 패널/시트·fcard 닫기 모션**(`sheetDown .2s ease-in`) — 입장/퇴장 비대칭 해소. T-016 "닫기 불변" 범위라 **대기 후보**로 올려 다음 묶음에서.
4. **🟡 F-4 스프링 오버슈트 통일**(지금카드 1.35→1.1) — 차분/통통 혼재 정리.
5. **🟡 F-5 모션 토큰 정리** — design-system-designer와 묶어서.

---

## 구체 제안 (시간·이징·스프링 값)

- **토글/세그/탭 색 전환(F-1)**: `transition: background-color 150ms ease, color 150ms ease, border-color 150ms ease;` — 대상 `.seg button, .ptabs button, .tseg button, #nightBtn, .torchBtn, #layerPanel .lcell .ibtn`. 눌림 `transform .08s,filter .08s`와 병기.
- **탭 전환(F-2)**: 들어오는 탭 `animation: ncfade 200ms ease-out;`(기존 keyframe). `@media(prefers-reduced-motion:reduce)`에서 제외.
- **시트 닫기(F-3)**: `@keyframes sheetDown{from{transform:translateY(0)}to{transform:translateY(100%)}}` `220ms cubic-bezier(.4,0,1,1)`(ease-in 가속) + 배경 `opacity 150ms` 페이드아웃 → `animationend`에 `display:none`. fcard 닫기 `fcout 140ms`(`opacity→0,translateY(4px)`). 둘 다 reduce→즉시.
- **스프링(F-4)**: 접기/스냅 `cubic-bezier(.34,1.1,.64,1)`(오버슈트 1.35→1.1). 또는 열림과 동일 `.2,.8,.2,1`.
- **토큰(F-5)**: 위 §F-5의 duration 4종 + ease 3종.

## 동작 줄이기(prefers-reduced-motion) 대응 — 현황 ✅

이미 모범적: `reduce`에서 wave·bob·splash(display:none)·rollin·fcin·offbar·spin·locPulse·mwv·side.under 모두 off, 열림 모션은 `no-preference` 가드로만 켬. **F-1~F-3로 추가하는 모션은 전부 `reduce`에서 제거(색 전환은 즉시, 탭·닫기는 즉시 컷)해야 일관성 유지.**

## 성능 — 측정/실기기

- 움직이는 속성: 거의 transform·opacity(GPU 친화). `snap`의 `height` 전환(line 176)만 리플로우 유발 속성 — 지금카드 한 요소라 영향 작지만, 저사양에서 접기 320ms가 끊기는지 **실기기 확인 필요**.
- `sheetUp`·흐름선 줌(250ms transform scale)·입자 3600개 재분배의 16ms 초과 프레임 유무 **실기기 확인 필요**(헤드리스 프레임 측정 불가).
- 깜빡임: 1초 3회 초과 애니 없음(loop는 1.1s+ 주기) ✅.

## 정해 줄 것 (사용자/UX 팀장 확인)

- F-3(닫기 모션)을 T-016 "닫기 불변" 범위를 풀고 이번에 넣을지, 다음 묶음으로 미룰지.
- F-4 스프링: 접기에 소폭 오버슈트(1.1) 허용 vs 완전 차분(열림과 동일) 중 택1.
