# UX 용어 가이드와 FishMap 명세 연결

> 2026-12-17 · 원문: 사용자가 만든 [모바일 앱 UI/UX 디자인 가이드북](https://eastman0407.github.io/fishmap-ux-guide/ui-ux-guide.md) (20장 + 공식 참고자료). 원문 자신이 "기존 대화를 통합한 요약, 공식 자료 최신 원문은 재검증하지 않았다 · 규격 수치는 강제 표준이 아니다"라고 밝혔으므로 이 문서도 같은 전제를 따른다.
> 목적: 명세 번호(예: B3-4)로 말할 때 **"이건 하단 시트의 스위치"처럼 같은 낱말로 말하게** 하는 것. 이미 쓰는 [진동 규칙](진동규칙_초안.md)·[알림 규칙](메시지규칙_초안.md)과 이어진다.

## 1. 말할 때 쓰는 낱말 (가이드에서 추림)

| 갈래 | 낱말(가이드 장) |
|---|---|
| 단추 중요도·의미 | Primary / Secondary / Tertiary · Destructive / Success / Neutral (1장) |
| 단추 모양 | Filled, Tonal, Outlined, Text, Icon, FAB, Extended FAB (1장) |
| 단추 배치 | 본문 안(Inline) · 하단 고정(Sticky) · 플로팅 · 도구 모음 · 하단 탐색 · 대화상자 (1장) |
| 입력 | Switch(켜기/끄기) · Segmented(소수 중 하나) · Radio · Checkbox · Filter chip · Dropdown · Stepper · Slider (2장) |
| 화면 보이는 방식 | Full screen · Modal dialog · Bottom sheet(Peek/Half/Expanded) · Side drawer · Popover · Accordion · Split view · Toast/Snackbar (3장) |
| 탐색 | Stack · Tab · Pager · Hub & Spoke · Master-detail · Deep link (4장) |
| 겹침 | Z-index · Elevation · **Scrim**(배경 어둡게) · Overlay (8장) |
| 제스처 | Tap · Long press · Swipe · Drag · Pinch · Edge swipe (10장) |
| 상태 | Initial · Loading · Empty · Error · Offline · Stale · Partial success · Permission denied (17장) |
| 확인할 조건 | 작은 화면 · 큰 글자 · 다크모드 · 오프라인 · 권한 거부 · 중복 터치 · 뒤로 가기 · 제스처 충돌 · 갱신 실패 (18장) |

## 2. 우리 화면 → 가이드 낱말 (코드·그림 기준)

`.panel`은 화면 전체를 덮는 어두운 막(Scrim)이 있는 창이라 **모달 시트**로 부른다. 자리 카드(`#fCard`)는 막이 없고 지도를 그대로 둔 채 아래에 붙어서 **논모달 하단 카드(Peek)**이다. 아래 표의 "확인 필요"는 코드로 못 읽고 폰 화면으로 봐야 하는 칸이다.

| 명세 | 이름 | 가이드 낱말 | 메모 |
|---|---|---|---|
| A1·A2 | 오늘 | Full screen(탭) | 아래쪽 탭 = 하단 탐색 |
| A4 | 오늘 조석 창 | 모달 시트 | 틀만(자료 없음) |
| A5 | 이번 주 보기 | 모달 시트 | 이전 주/다음 주 = Stepper 느낌 |
| A6 | 장소 고르기 | 모달 시트 | 주요 항구 20곳 = Accordion(접는 제목) |
| A7·B6 | 출조 도우미·자리 추천 | 모달 시트 + 윗 탭(추천/날짜별/기록) | 탭 = Tab, 기준 고르기 = Segmented, 시·도/시·군·구 = Dropdown |
| B1 | 지도 | Full screen + 옆 도구 모음 + FAB(입질 기록) | 옆 단추 줄 = 도구 모음, 입질 기록 = FAB |
| B3 | 지도 보기 | 모달 시트(레이어) | 켜고 끄는 항목 = Switch, 지도 종류 = 순환 단추, 체크 3개 = Checkbox |
| B4 | 자리 카드 | 논모달 하단 카드(Peek) | 위로 끌면 상세(Expanded) |
| B5 | 자리 상세 | Expanded 시트 | 접는 제목(자리 정보) = Accordion |
| B9 | 두 자리 비교 | 모달 시트 | 틀만 |
| B10 | 저장한 자리 | 모달 시트 | — |
| C1·C2 | 낚시 중·밤낚시 | Full screen | 밤낚시 = 다른 테마(빨간 화면) |
| C4 | 물 차오름 큰 경고 | Modal dialog(경고) | 확인형 = Destructive 아닌 Success 의미 단추 |
| C5 | 경고 띠 | Banner(상단) | 접기 단추 포함 |
| F29 | 입질 기록 위치 묻기 | 선택 대화상자(Popover 형태) | 확인 필요: Popover인지 Dialog인지 폰에서 |
| F17·알림 전반 | 토스트 | Toast/Snackbar | 4종류(성공·안내·실패·진행)는 [알림 규칙](메시지규칙_초안.md) |
| E1 | 처음 안내 | Modal dialog(온보딩) | — |
| E7 | 시작·권한 | 시스템 창(Permission) | 앱이 못 그림 |

## 3. 같은 낱말은 같은 동작이어야 한다 (가이드 15장 Consistency → 우리 규칙)

| 가이드 낱말 | 우리 규칙 | 근거 |
|---|---|---|
| Switch | 켜고 끌 때 모두 짧은 진동, 켜고 끈 결과를 알림으로 알리지 않음(시각 표시로 충분) | 진동 규칙 ② |
| Tab / Segmented | 가벼운 진동(고르기) | 진동 규칙 ③ |
| Bottom sheet 열기 | 짧은 진동, 닫기는 진동 없음 | 진동 규칙 ①·⑤ |
| Dialog 확인(저장·시작·기록) | 성공했을 때 완료 진동 | 진동 규칙 ④ |
| Toast/Snackbar | 성공 2초·안내 3초·실패 5초·진행은 끝날 때까지 | 알림 규칙 |
| Destructive(지우기) | 확인 창 대신 5초 "되돌리기"(`toastUndo`) | 이미 구현 |
| Long press | 이름 안내 토스트 + 짧은 진동(옆 단추) | 이미 구현 |

## 4. 가이드의 점검 항목을 우리 시험에 대응시키면 (18장)

| 가이드 점검 | 지금 우리는 | 빈 곳 |
|---|---|---|
| 작은 화면·큰 글자(130%) | 코드 주석에 "글자 130%에서도" 있음 | 자동 시험 없음 |
| 다크모드 | 밤낚시(빨간) 테마만 확인 | 일반 다크모드 명세 없음 |
| 오프라인·갱신 실패 | "인터넷이 안 돼요 · 저장된 예보를 보여줘요" 있음(Stale) | 명세에 상태별 그림 없음 |
| 권한 거부 | 위치·알림 거부 안내 있음 | E7 명세는 글만 |
| 중복 터치·뒤로 가기·제스처 충돌 | 지도 옆 단추 길게 누르기와 탭 분리 있음 | 시트 뒤로 가기·드래그 충돌 확인 목록 없음 |
| 터치 영역 | 우리 표준 44px(`docs/앱개발표준.md`) vs 가이드 Android 48dp·iOS 44pt | **기준이 다름 — 아래 확인 필요** |

## 5. 확인받고 싶은 것
1. **터치 영역 기준**: 우리는 44, 가이드는 안드로이드 48dp. 안드로이드 앱이므로 48로 올릴지(단추 크기 변경은 시안 승인 대상).
2. 가이드 19장 "FishMap 적용 예시"(워킹/선상 Segmented, 어종 Filter chip, 월 Dropdown, 투명도 Slider, 포인트 추가 Extended FAB, 조황 Card/Feed, 도감 Grid)에는 **아직 없는 화면**이 있다. 설계 예시일 뿐 현재 소스 감사가 아니라고 원문이 밝혔으므로, 어느 것을 로드맵에 넣을지 정해 주세요.
3. 명세 카드에 "가이드 낱말" 한 줄(예: **형태: 모달 시트 · 입력: Switch**)을 모든 요소에 붙일지(생성기에서 자동 부착 가능).
