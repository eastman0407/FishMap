# CLAUDE.md — 바다흐름지도(FishMap) 작업 지침

이 파일은 모든 세션 시작 시 로드된다. 작업 전에 읽고 따른다.

## 이 프로젝트가 뭔가
- **바다흐름지도**: 낚시인을 위한 조류·유속 지도 앱. 위성지도 위에 시간대별 물 흐름(흐름선), 항내 추정 유속, 조석·물때, 바위, 낚시 포인트 등을 보여준다.
- **형태 두 가지**: ① 안드로이드 앱(WebView, 단일 `app/src/main/assets/index.html`) ② 설치 없이 브라우저로 여는 단일 HTML(공개 웹판).
- **현재 형상**: `app/build.gradle`의 `versionName` 참고. 릴리스 번호(build-N)는 GitHub Actions 실행 번호이고, **빌드 때 CI가 `versionCode`를 이 실행 번호로 자동 설정**한다(build.yml) → Play 중복 업로드 방지. build.gradle의 versionCode 값은 자리표시(빌드 시 덮어씀). `versionName`은 사람이 올릴 때만 바꾼다.

## 핵심 파일
- `app/src/main/assets/index.html` — 앱 전체(화면·로직·흐름선·계산)가 든 단일 파일(약 400KB). 거의 모든 작업은 여기서 한다.
- `app/src/main/java/kr/fishmap/app/MainActivity.java` — 안드로이드 WebView 껍데기·네이티브 다리(AndroidBridge: getPref/setPref/httpGet/haptic/알람 등).
- `형상관리.md` — **요구사항 추적·빌드 이력·검증 기록·화면 이름표.** 기능 변경 시 같은 커밋으로 갱신한다.
- `docs/PROGRESS.md` — **작업 진행 로그(최근 세션 요약·대기 항목).** 아래 '대화 마무리 규칙' 참고.
- **12월 8일 개편 시험판** 작업을 이어갈 때는 `gpt/redesign-v2` 브랜치에서 [`docs/PROGRESS.md`의 2026-12-09 인수인계](docs/PROGRESS.md#2026-12-09-개편-시험판-인수인계)를 확인한다.
- `docs/이름표.md`, `docs/이름표/*.png` — 화면·기능 이름표(이미지). `tools/make_nametags.py`로 재생성.
- `docs/앱개발표준.md` — 디자인 표준(HIG·터치 44·대비 4.5:1·한 줄 원칙 등).
- `test/` — 브라우저 QA(파이썬, Playwright)·node 단위시험. `test/tools/` 하네스.

## 유속 계산(방정식) — 함부로 바꾸지 말 것
- **예보**: 국립해양조사원 ROMS. `realAt`→`forecastPatch`(고정 0.1° 블록·예보 회차 확인)→`interpAt`(삼각형 선형보간 + 가장자리 Wendland 가중치).
- **항내 추정**: D2Q9 격자 볼츠만(LBM) Web Worker(`WORKER_SRC`). 고정 지리 격자 `FIELD_LEVEL=15`. `currentAtWorld`가 셀 이중선형 + smoothstep 이음매 보간. 조류예보 지점은 `anchorCells`/`stationForcing`으로 넛징.
- 이 계산은 검증된 상태다. **시현(그리는 법)과 계산(방정식)을 구분**하고, 계산은 사용자가 명시적으로 지시할 때만 손댄다.

## 유속 시현(그리는 법) — build-65 방식
- 단일 캔버스 `#flow`, 지수 감쇠 꼬리(τ 0.16s, 60fps에서 프레임당 ≈0.9), 선 1.5px, 촘촘한 밀도.
- `flowStep`: √속도 보정으로 약한 물살도 길게 흐르게. dt 기준이라 60fps에서 build-65와 같고 120Hz에서 안 빨라진다.
- 확대할수록 입자가 나뉘며 촘촘(줌 비례, 상한 3600). 확대 전환은 이전 캔버스를 배율 맞춰 이어 그려 끊김 없음.
- 항내 계산 중엔 빈 바다 대신 **예보 방향을 흰 선**으로, 완료되면 색으로.

## 작업 규칙 (형상관리.md의 사용자 지시)
1. 기능 변경 시 `형상관리.md`를 같은 커밋으로 갱신(빌드 이력·검증 기록).
2. **문제 보고 → 바로 고치지 말고** 재현·원인 확인 → 원인·수정안 보고 → 승인 후 수정.
3. **기능 개선·추가 전 초안 먼저**(화면 모습·동작·영향·시험 계획) 보여주고 확인받는다.
4. **안 된다고 섣불리 판단 말 것** — 직접 시도·시험해 확인.
5. **화면·기능 이름표 갱신**(화면·버튼·탭 변경 시 `docs/이름표.md` + 이미지).
6. **디자인 표준**(`docs/앱개발표준.md`) 따르고 점검표 통과 후 빌드.
7. **개선 사항은 모아서 한 번에**: 논의 중인 지시·후보는 대기 항목으로 적어두고, 사용자가 묶음 업데이트를 지시하면 함께 수정·검증·배포.
8. 변경은 **브라우저 QA로 검증**(아래) 후 빌드. 실기기만 볼 수 있는 건 '실기기 확인 필요'로 남긴다.

## 검증(시험)
- 브라우저 QA: `python3 test/tools/mkqa.py` 로 시험 페이지 만든 뒤 `bash test/tools/run_one.sh <qa_이름>` (가짜 ROMS 서버 + 스텁 Leaflet). 주요: `qa_b56`(흐름선·유향), `qa_flow`, `qa_ui`, `qa_design`, `qa_b69`(포인트), `qa_tidechip`.
- **윈도우에서 돌릴 때**: `python test/tools/mkqa.py` → `python test/tools/run_one.py <qa_이름>`. 실행기가 가짜 예보 서버와 시험 페이지 서버를 사용 가능한 로컬 포트에 띄우고 시험이 끝나면 종료한다. 실행기가 시험 프로세스에 `PYTHONUTF8=1`을 설정한다. 직접 실행하는 경우 `PYTHONUTF8=1`을 설정하고 가짜 예보 서버(9098)와 현재 `QA_DIR`의 페이지 서버(8094)를 띄운다. 브라우저는 `test/qa_browser.py`가 찾는다(`QA_CHROME`으로 지정 가능).
- **산출물**: 기본 경로는 저장소의 `.qa/`다. `QA_DIR`을 설정하면 생성기와 실행기가 같은 경로를 사용한다. 상대 경로는 저장소 루트 기준이다. 로그 `r_<qa_이름>.log`와 배치 요약 `qa_summary.txt`는 이 폴더에, 스크린샷은 `shots/`에, 웹 시험 페이지는 `web/`에 둔다. 예전 리눅스 경로가 필요하면 생성부터 실행까지 `QA_DIR=/tmp/qa`를 설정한다.
- 물리 단위시험: `node test/qa_current_seam.js`, `node test/qa_current_forcing.js`, `node test/qa_depthgrid.js`(번들 수심 격자 보간·격자→바닥 마찰·육지 벽). 수온: `node test/qa_watertemp.js`(섬 건너편 차단·확대 수준 무관·관측소 경계·위성 보간, TILES_DIR 타일 필요 — `make_depth_tiles.py --bbox 127.5 34.4 128.6 35.3`, BADA 원본은 `git lfs pull`).
- 이 컨테이너엔 파이썬 playwright가 없을 수 있음 → `pip install playwright==<node playwright 버전>`(브라우저는 /opt/pw-browsers 것 사용, `playwright install` 금지).
- 미리 계산(다음 시각): `qa_precalc`(가드·토글·한도600). 쉴 때 앞 12시간 치를 SIMDB에 저장, 화면(`T.cur`)은 안 건드림. ⚙️ `⏩ 다음 시각 미리 계산`(기본 켬).
- 낚시 금지구역: `node test/qa_ban.js`(데이터 무결성·`banAt` 점-다각형 판정). `app/src/main/assets/banzones.json`(zones:[{n,k:'해상'|'어항',b,e?,p:[[lat,lon]…]}]). 지금은 **틀**: 국립해양조사원 해상금지 24곳 + 국가어항 58곳(2010·거침). **전국 정밀본(국가+지방+정주 어항, 토지이음 지형도면)은 GPT가 추후 교체**. 보기 패널 `낚시금지` 토글, 레이어(`banLayer`)·탭 팝업·`select()`에서 구역 안이면 경고. **참고용**(현장 안내판·지자체 고시 우선) 고지 유지.
- 번들 수심(**전국, 타일식**): `app/src/main/assets/depth/`(`index.json` + `<bx>_<by>.json` 타일, 0.5°블록·150m·평균해수면). 전국 BADA(`DB/BADA2024_v1.1.txt.gz`, LFS)에서 **CI가 `tools/make_depth_tiles.py`로 생성** — 저장소엔 원본만, 타일은 빌드 산출물(gitignore). 전역 격자(원점 glon0/glat0, 셀 I행 J열, 블록 bx=⌊J/bc⌋). 앱은 **보는 구역 블록만** 메모리(LRU 16, `blkEnsure`). 웹 단일 HTML은 `build_web.py`가 **남해안만 임베드**(전국은 못 넣음). 육지 마스크는 BADA 점이 150m 안에 없으면 육지(-9999). 덮는 구역은 격자(오프라인), 밖은 자연과학용 수심 API. 수심→바닥 마찰(`K=K0+KZ`)은 그대로. 로컬 시험은 `make_depth_tiles.py --bbox`로 일부 타일 생성 후.
- **같은 `QA_DIR`을 쓰는 QA 배치는 순차로 돌린다.** 로그와 스크린샷의 파일 이름을 공유한다.
- 알려진 기존 실패(수정 전부터, 환경/하네스 문제라 무관): `qa_realshape` R2·R8, `qa_nest` S1(헤드리스 sim 워커 미완료), `qa_tidechip` C3·C9, `qa_levelbadge` L1·L2(배지 이름 노후화).
- ⚠️ **위 목록에 없는데 실패하는 넷이 있다 (2026-12-05 드러남 · 백로그 D-08)**: `qa_flow` **T3**,
  `qa_full` **B1**, `qa_sim` **S2·S8**. build-119 작업분을 `git stash`로 치우고 돌린 기준선에서도
  똑같이 실패했으니 전부터 있던 것이다. **일부러 위 목록에 넣지 않았다** — 넣으면 기준을 낮추는 것이고,
  시험이 늦은 것인지 앱 결함인지 아직 안 갈랐다. **`qa_flow`는 `QUICK`에 있어 빠른 시험이 깨진 채 돈다.**
  그러니 `quick`을 돌려 T3이 빨간 것을 보고 "내가 깼나" 하지 마라 — 먼저 D-08을 보라.
  ✅ **2026-12-11 `qa_flow`는 풀렸다(8/8 세 번)** — 개편 브랜치에서 빨갛던 T1은 F28 딱지 '4시간 뒤'(두 낱말)를 시험 정규식이 못 받던 낡은 기대값이었다. `qa_full` B1·`qa_sim` S2·S8은 아직 D-08.

## 빌드·배포
- **앱**: `main`에 푸시하면 GitHub Actions(`.github/workflows/build.yml`)가 APK·서명 AAB·단일 HTML을 만들어 `build-<run_number>` 공개 릴리스로 올린다. (수동 실행 `gh workflow run build.yml --ref <branch>` 도 가능.)
- **아이폰/공개 웹**: 릴리스의 `fishmap-N.html`을 받아 `eastman0407/fishmap-web` 저장소 `index.html`로 올리고 main에 푸시 → GitHub Pages(`https://eastman0407.github.io/fishmap-web/`) 자동 배포. 릴리스 자산은 `gh api repos/eastman0407/FishMap/releases/assets/<id> -H "Accept: application/octet-stream"` 로 받는다(`gh release download`는 이 환경에서 GraphQL 403).
- 작업 브랜치는 `ccr-...`. main 푸시가 자동 권한 분류기에 막히면 한 번 더 시도하면 통과할 때가 있다.

## 팀 작업 (사용자 지시 2026-11-27)
- 사용자는 Claude하고만 대화한다. Claude가 총괄(설계·일부 구현·리뷰·통합·배포), **GPT·Grok은 구현 팀원**으로 Claude가 팀 도구로 업무를 지시한다.
- **팀원에게 주는 상설 지침은 `team/팀원지침.md`다 (2026-12-06 신설).** 권한 세 갈래·규칙 3·규칙 6·
  환경 함정·시험 돌리는 법·보고서 쓰는 법·이 앱에서 조심할 것이 들어 있다.
  **지시서(`team/tasks/`)에 같은 규칙을 다시 베끼지 않는다** — "`team/팀원지침.md`를 읽어라" +
  그 작업 고유한 것만 적는다. 규칙이 바뀌면 지침서 한 곳만 고친다.
- 상세: `docs/팀작업.md`. 도구: `python3 tools/team/team.py` (codex/ask/apply/new/ping/models). GPT는 기본으로 Codex CLI(구독 로그인, 세션마다 `codex login --device-auth`). 지시서는 `team/tasks/`.
  - 이 PC에서 `XAI_API_KEY`가 없으면 `team.py ping --to grok`과 `team.py ask --to grok`은 로그인된 공식 Grok CLI를 쓴다. 연결 확인 후 작업지시서를 보내고 `team/out/`의 답변을 읽어 보고한다.
  - 🔴 **`team.py codex`로는 GPT를 못 띄운다(2026-12-07). codex를 Bash에서 직접 띄워라.**
    까닭: 이 컴퓨터의 파이썬은 **Microsoft Store 판**이라 앱 컨테이너 안에서 돌고,
    **`AppData\Roaming`이 그 안에서는 없는 것처럼 보인다.** `codex`는 `%APPDATA%\npm`에
    멀쩡히 있는데 파이썬에서는 `shutil.which('codex')`도 `os.path.exists()`도 **전부 거짓**이다.
    PATH를 늘려도, PowerShell로 바꿔도, 파이썬이 띄운 `cmd`로 돌려도 안 된다 —
    **파이썬이 띄운 자식 프로세스도 같은 제약을 물려받는다**(징검다리 `.cmd`도 '지정된 경로를
    찾을 수 없습니다'로 끝난다). 네 가지를 다 해 보고 적는다.
    **Bash는 그 자리를 본다.** 그러니 프롬프트만 파이썬으로 만들고 **띄우기는 Bash에서** 한다:
    ```bash
    export PATH="$PATH:/c/Users/eastm/AppData/Roaming/npm"
    # system_prompt.md + 지시서를 이어 한 파일로 쓴다 (파이썬으로)
    codex exec -m gpt-6.1-terra -s read-only --ephemeral \
      -C "$(pwd -W)" -o team/out/T-Wnn-….codex.1.md "$(cat <프롬프트파일>)"
    ```
    모델 이름은 `tools/team/config.json`의 `codex.model`(어려우면 `model_hard`)에서 가져온다.
    `team.py`에 `CODEX_BIN`으로 길을 직접 주는 길을 열어 뒀으나 **위 제약 때문에 이 컴퓨터에서는
    그것으로도 안 된다** — 다른 컴퓨터에서는 쓸 수 있다.
  - 🔴 **`-s read-only`로는 7할을 못 넘긴다(2026-12-07).** `team.py`의 codex 호출은
    `-s read-only`라 GPT가 **파일을 못 고치고 시험도 못 돌린다.** 그래서 지시서에 '시험을
    고쳐 빨개지는 것을 확인하고 그림을 다시 뽑아라'라고 적으면 GPT가 **'읽기 전용 지시와
    작업지시서가 충돌한다'며 본일을 안 하고 변경안만 내놓는다** — T-W25에서 실제로 그랬다.
    **구현을 넘길 때는 쓸 수 있게 띄운다**: 저장소를 `git clone --local`로 따로 떠서
    `-s workspace-write -C <그 폴더>`로 돌리고, 끝난 뒤 내가 보고 합친다.
    (따로 뜬 폴더에는 `.qa`와 아직 커밋 안 한 지시서·지침서를 **복사해 넣어야** 시험이 돈다.)
    변경안만 받을 거면 `-s read-only` 그대로 쓰고 **지시서에도 '변경안만 내라'고 적어라** —
    할 수 없는 일을 시키지 않는다.
  - 🔴 **윈도에서 바깥 명령을 읽을 때 글자꼴을 못 박는다.** `codex` 출력에 cp949로 못 읽는
    바이트가 섞여 `subprocess.run(text=True)`가 터지고 **stdout이 `None`으로** 와서 그다음 줄이
    `TypeError`로 죽었다. `encoding="utf-8", errors="replace"`를 함께 준다(`team.py`는 고쳤다).
- 유속 계산은 팀원에게 맡기지 않는다. 팀원 코드는 리뷰·QA 통과 후에만 합치고, main 푸시는 Claude만.
- **일 나누기(11-27 사용자 지시)**: GPT가 기본 구현자(화면·API 파서·시험 코드·문서 기록·코드 리뷰). Claude는 설계·지시서·계산식·리뷰 판단·QA 판정·배포만. Claude 코드도 GPT 리뷰 한 번.
- **업무분장 (2026-12-05 사용자 지시 "GPT 쪽에 가중치를 두고 업무분장해서 진행, 문제·결정은 둘이 상의해서 결정")**
  - **GPT 몫(기본값 — 애매하면 GPT에게 간다)**: 시험 코드 전부·시험 하네스·화면 구현·API 파서·
    문서 기록·코드 리뷰·기계적인 고치기(경로 모으기, 이름 바꾸기 등)·고장탐구 조사.
  - **Claude 몫(넘기지 않는다)**: 유속 계산(`flowAt`·`baseAt`·`currentAtWorld`·`realAt`)·
    설계 판단·QA 판정·**main 푸시**.
  - ⚠️ **`app/` 수정을 "늘 금지"로 못박던 줄은 폐기했다 (2026-12-06 사용자 지시
    "gpt한테도 어느정도 수정권한을 주고, 후배를 키운다는 생각으로").**
    현실과 어긋나 있었다 — `T-W17`·`T-W18`에서 GPT는 이미 `index.html`을 고쳤다.
    이제는 **보이는 쪽은 GPT, 유속 계산은 Claude**로 가른다. 권한은 `team/팀원지침.md` 1장에
    세 갈래(🟢 혼자 / 🟡 보고 후 / 🔴 금지)로 적혀 있고, **지시서가 아니라 거기가 원본**이다.
  - **🔴🔴 2026-12-11 사용자 지시 "이젠 지피티보다 너가 좀더 일을 많이해" — 아래 3대 7을 뒤집는다.**
    이제 **Claude가 GPT보다 더 많이** 한다(넘길 수 있는 일 기준). 화면 구현·시험·기록도 Claude가 먼저 잡고,
    GPT에는 따로 떼기 좋은 덩어리만 보낸다. 넘길 때 규칙(사본·fire and forget·재측정·잔량 알림)은 그대로다.
    아래 3대 7 설명은 옛 기준으로 남겨 둔다.
  - **🔴 양은 3대 7이다 (2026-12-05 사용자 지시 "너와 gpt 업무분배를 3대7로 gpt에 일감을 더 몰아줘")**
    **이것이 앞선 잔량 기준(50% 이상이면 더·미만이면 반반)을 대신한다.** 잔량과 상관없이
    **일감의 7할을 GPT에게 준다.**
    - **세는 단위는 "넘길 수 있는 일"이다.** `app/` 수정과 유속 계산은 애초에 넘기는 목록에
      없으므로 3대 7의 분모에 안 들어간다. 분모는 **시험·문서·고장탐구·화면 구현·파서·
      기계적 고치기**다. 그 안에서 열 건이면 **GPT 일곱, 내가 셋**이다.
    - **묶음 하나를 셋으로 쪼개 나보고 둘을 하라는 뜻이 아니다.** 묶음을 GPT에게 통째로 주고,
      내가 쥐는 셋은 **설계·판정·기록**이 아니라 **진짜 일감 중 셋**이어야 한다
      (설계·QA 판정·푸시는 원래 내 일이라 세지 않는다 — 그걸 세면 7할이 안 간다).
    - **애매하면 GPT에게 간다.** 전에는 '애매하면'이었지만 이제는 **기울여서** 보낸다.
    - **잔량이 모자라면 양을 줄이는 게 아니라 쪼갠다.** 지시서를 작게 나눠 여러 번 보낸다.
      GPT가 못 하겠다고 하거나 한도가 끊겨 **실제로 못 한 것만** 내가 받는다.
      ⚠️ **"잔량이 적으니 내가 한다"는 이제 안 한다** — 그건 바뀐 지시다.
    - **넘기기 전에 `-UsageOnly`로 재는 것은 그대로 한다.** 다만 이제 그 숫자는
      **양을 정하는 데가 아니라 쪼개는 크기를 정하는 데** 쓴다.
      (50% 미만이면 사용자에게 알리는 규칙은 그대로다 — 아래 '잔량 조회'.)
    - **🔴 던지고 잊는다 (fire and forget) — 2026-12-05 사용자 지시 "예전에도 말했지만 너가 gpt한테
      시킬때는 fire and forget 방식이야". 여러 번 어겼다.** GPT에 넘긴 뒤 **기다리지 않는다.**
      - 넘기자마자 **내 몫을 시작한다.** "GPT가 끝나면 그때"는 없다.
      - 진행을 **되묻지 않는다**(git status로 엿보기, 프로세스 확인, 결과 파일 들여다보기).
        끝나면 알림이 온다. 그 전에는 **내 일이 있다.**
      - ⚠️ **파일이 겹칠 것 같으면 기다리지 말고 사본을 떠서 거기서 일한다** —
        git clone --local로 떠서 작업하고, GPT 것이 들어온 뒤 합친다.
        (DB/는 LFS 객체가 없어 체크아웃이 한 번 실패하는데, pp/·	est/·docs/는 다 나온다.)
      - **"돌고 있습니다"만 적은 보고를 사용자에게 올리지 않는다.** 그 사이에 내가 한 것을 같이 적는다.
    - **GPT를 놀리지 않는다.** 한 묶음이 끝나기 전에 **다음 지시서를 미리 써 둔다.**
      내가 지시서를 쓰는 시간 때문에 GPT가 쉬면 그만큼 7할이 깎인다.
    - 2026-12-05 전까지는 잔량 기준이었다 — **34%에서 반반으로 줄였던 T-W09가 마지막 사례**다.
  - **결정이 필요하면 혼자 정하지 않는다** — GPT에게 **반론을 내라고** 시켜서 논의하고 정한다.
    내 안을 미리 적되 "동의를 구하는 게 아니다"라고 밝힌다. 실제로 T-W05에서 GPT가 내 논거를
    바로잡았다. 사용자에게는 **무엇을 왜 그렇게 정했는지, GPT와 무엇이 갈렸는지** 같이 보고한다.
  - **GPT 보고를 그대로 믿지 않는다.** 숫자는 내가 다시 잰다 — GPT가 우회해서 잰 적이 여러 번 있다.
    깜빡이는 시험은 **3번 이상** 돌려야 안다(한 번 보고 통과로 적은 일이 있었다).
- **시험을 GPT에게 넘기는 길 (2026-12-05 사용자 지시, 이것을 기본으로)** — 지시서를 UTF-8로 쓰고:
  ```
  $real = "C:\Users\eastm\AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\npm"
  $env:PATH = "C:\Program Files\nodejs;$real;$env:PATH"
  pwsh -NoProfile -File 'C:\Users\eastm\Documents\Codex\2026-12-05\gpt\Invoke-CodexTest.ps1' `
    -RequestPath '<지시서 절대경로>' -ProjectPath '<저장소 루트 절대경로>' -ResultPath '<결과 파일 절대경로>'
  ```
  - `-ResultPath`는 **이미 있는 폴더에 없는 파일 이름**이어야 한다(있으면 바로 실패한다).
  - **`pwsh`에 PATH를 꼭 같이 줘야 하는 이유** — 안 주면 `pwsh`가 `codex`를 못 찾아
    래퍼가 42줄에서 죽는다. **Claude 앱이 MSIX라서다** — `codex`의 실체는
    `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\npm\codex.cmd`에 있다.
    Claude 앱 안에서 `npm i -g`로 깔렸으니 **Claude의 사물함에 들어갔다.** Claude가 띄운 쉘은
    컨테이너 안이라 그것이 `%APPDATA%\npm`으로 보이지만, 밖에서 따로 뜨는 `pwsh`는
    진짜 `%APPDATA%\Roaming`을 보고 거기엔 npm이 없다. **격리된 쪽은 pwsh가 아니라 Claude 쉘이다**
    (2026-12-05에 한 번 거꾸로 적었다 — PowerShell 7 설치본 탓으로 봤는데 아니었다).
  - ⚠️ **딸림 사실: 사용자가 보통 터미널을 열어 `codex`를 쳐도 안 될 수 있다.** 같은 이유다.
    래퍼는 **Claude가 띄운 쉘에서만** 확실히 돈다. 사용자 쪽에서도 쓰게 하려면
    Claude 밖에서 `npm i -g @openai/codex`를 한 번 더 깔아야 한다. 명령을 안내할 때 염두에 둘 것.
  - ✅ **잔량 조회 (2026-12-05 사용자가 알려 준 길).** 래퍼에 `-UsageOnly`가 생겼다.
    **호출할 때마다 새로 조회한다.** 지시서를 넘기기 **전에 먼저 이걸 돌려 양을 정한다.**
    ```
    $real = "C:\Users\eastm\AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\npm"
    $env:PATH = "C:\Program Files\nodejs;$real;$env:PATH"
    pwsh -NoProfile -File 'C:\Users\eastm\Documents\Codex\2026-12-05\gpt\Invoke-CodexTest.ps1' -UsageOnly
    ```
    → `> **Codex 남은 사용량** · 5시간 한도 34% 남음, 주간 한도 85% 남음`
  - ⚠️ **이 호출만은 `pwsh`로 한다 — `powershell`로는 안 된다.** 새 래퍼가 **BOM 없는 UTF-8**이라
    5.1이 ANSI로 읽어 한글이 깨지고 파싱이 터진다. 그런데 `pwsh`는 `codex`를 못 찾으니
    **위처럼 진짜 경로(`...\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\npm`)를 PATH에 준다.**
    pwsh는 컨테이너 밖이라 진짜 경로를 보기 때문이다(위 MSIX 항목).
  - ⚠️⚠️ **2026-12-05 래퍼가 갱신된 뒤로는 시험 넘기기도 `pwsh`다.** 한 파일이라
    `powershell`로는 **파라미터와 무관하게 파싱 자체가 터진다**(103줄 한글 문장).
    한때 "시험은 `powershell`"이라고 적었는데 **틀렸다** — T-W09가 그래서 한 번 죽었다.
    **두 호출 다 위의 `$real` PATH + `pwsh`로 한다.** 위 '`powershell`로 부른다'는 옛 래퍼 얘기다.
  - ⚠️ **어느 한도든 50% 미만이면 사용자에게 알린다** (2026-12-05 사용자 지시).
    해당 한도 이름과 남은 비율을 같이. **정확히 50%는 알리지 않는다**(미만만).
    시험 인계 결과 맨 위에도 같은 기준의 알림이 붙어 온다.
  - **한 번에 얼마나 드나**: T-W07 69,600토큰 · T-W08 102,777토큰, 그 둘로 **46% → 34%.**
    지시서 하나가 5시간 한도의 **10% 남짓**을 먹는다. 한 번에 두세 개 넘기면 바닥난다.
  - **`tokens used`는 받는다** — 실행 stdout 끝에 찍힌다. T-W07 **69,600** · T-W08 **102,777**.
    한 묶음이 얼마나 무거운지 가늠하는 데 쓴다.
  - ⚠️ 그래도 **stdout을 받침으로 읽는다** — 보고문에 안 적혀 오면 거기엔 있다. 래퍼가
    `--output-last-message`로 **마지막 메시지만** 그 파일에 담기 때문이다. 그래서 **매번 stdout도 읽는다**
    (뒤에서 돌렸으면 그 작업의 출력 파일). 거기 있는 것:
    - 실행 끝에 `tokens used` + 숫자. T-W07은 **69,600**이었다. 한 번에 얼마 쓰는지 가늠이 된다.
    - **5시간 한도 남은 %**. 문턱(50% 같은)을 넘을 때 **결과 상단에** 찍힌다(사용자 전달, 2026-12-05).
      T-W07 실행엔 안 찍혔다 — 그때는 아직 문턱 위였다는 뜻이다.
    - 2026-12-05 기준 **46% 남음**(사용자가 Codex에서 받아 전해 준 값).
  - **잔량을 직접 물어볼 길은 없다.** `codex`에 `usage`·`limits` 명령이 없고 `codex doctor`도
    계정 방식(`stored auth mode: chatgpt`)과 모델(`gpt-6.2-sol`)까지만 말한다. `codex exec`는 stdin이
    없어 TUI의 `/status`를 못 띄운다. 그래서 **문턱 알림과 `tokens used`가 내가 가진 전부다.**
  - **받은 잔량으로 그 묶음의 양을 정한다** — 위 '잔량으로 양을 정한다'의 50% 기준을 쓴다.
    한도에 걸리면 래퍼 실행이 그 자리에서 실패하니 그때는 내가 받아서 한다.
  - PATH를 안 붙이면 자식이 `codex`를 못 찾는다(이 세션 PATH가 깎여 있어서다).
  - ⚠️ **지시서에 "작업 나무는 깨끗이 비워 넘긴다"고만 쓰면 GPT가 '끝낼 때도 비우라'로 읽는다.**
    T-W08에서 GPT가 고친 것을 트리에 두지 않고 **`.qa/`에 패치 파일로** 남겼다(`git apply`로 받았다).
    틀린 행동은 아니고 오히려 안전하지만 내가 뜻한 게 아니다. → **이렇게 쓴다**:
    "**시작할 때 트리가 깨끗하다. 네가 고친 것은 트리에 그대로 두고 커밋만 하지 마라.**"
  - ⚠️ **전과 달리 샌드박스가 `workspace-write`다 — GPT가 파일을 직접 고친다.**
    그러니 **반드시 작업 나무가 깨끗할 때 돌리고**, 끝나면 `git diff --stat`으로 **뭘 건드렸는지 먼저 본다.**
    지시서에 손대면 안 되는 곳(특히 `app/` 유속 계산)을 매번 못박고, 다른 데를 건드렸으면 되돌린다.
    커밋·푸시는 그대로 Claude만(59줄).
  - 옛 길(`team.py codex` + `apply`, read-only + SEARCH/REPLACE 블록)도 남아 있다. 고칠 곳이 좁고
    되돌리기 쉬운 쪽을 원할 때 쓴다.

## 대화 마무리 규칙 (사용자 지시 2026-11-26)
- 사용자가 **"대화를 마칠게"**(또는 비슷한 종료 신호)라고 하면, 그 세션에서 한 일을 **`docs/PROGRESS.md`에 요약해 갱신하고 커밋·푸시**한다. (무엇을 바꿨는지, 현재 형상, 남은 대기 항목.)
