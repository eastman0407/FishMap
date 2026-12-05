# [작업 T-W01] QA 하네스를 윈도우에서도 돌게 하기
- 담당: GPT
- 배경: build-118 작업을 하려는데 **QA를 한 번도 못 돌리고 있다.** 하네스가 리눅스 전용으로 박혀 있어서다.
  사용자 지시(2026-12-05): "테스트들은 네가 GPT 시켜."
  CLAUDE.md 일 나누기상 **시험 코드는 GPT 담당**이다.
- 목표: 윈도우(PowerShell)에서도 **리눅스에서 쓰던 것과 똑같은 방법**으로 QA가 돌아간다.
  리눅스 동작은 **지금 그대로 유지**된다(회귀 없음).

## 지금 상태 (직접 확인한 것)
이 컴퓨터는 Windows 11 + PowerShell이다. node v26.14.0·python 3.11·playwright·Pillow 다 깔려 있다.
아래까지는 **이미 된다**:
- `python test/tools/mkqa.py` → `C:\tmp\qa\`에 시험 페이지가 만들어진다(`/tmp/qa`가 그리로 풀린다).
- `node test/mock_roms_real.js` (9098) · `python -m http.server 8094` (C:\tmp\qa에서) 둘 다 뜬다.
- `node test/qa_ban.js` **7/7 통과**, `qa_current_seam`·`qa_current_forcing` 통과.

**막히는 곳은 딱 하나**다:

```
playwright._impl._errors.Error: BrowserType.launch: Failed to launch chromium
because executable doesn't exist at /usr/bin/google-chrome
```

## 고칠 구역
브라우저 실행 경로가 **네 파일에 하드코딩**돼 있다:

- `test/qa_full.py` : 60줄 `br=p.chromium.launch(executable_path='/usr/bin/google-chrome')`
- `test/qa_precalc.py` : 11줄 (같은 줄)
- `test/qa_realshape.py` : 28줄 (같은 줄)
- `test/qa_web.py` : 57줄 (같은 줄)

`test/qa_design.py`는 `qa_b48.py`를 거쳐 `qa_full.py`의 `src`를 `exec`하므로 **qa_full.py만 고쳐도 대부분 풀린다.**
네 곳 다 같은 방법으로 고칠 것.

## 어떻게 고칠까 (방법은 네가 정해라, 아래는 제약)
1. **환경 변수 우선**: `QA_CHROME`이 있으면 그 경로를 쓴다.
2. 없으면 **차례로 찾아서** 첫 번째로 있는 것을 쓴다:
   - `/usr/bin/google-chrome` (리눅스 — **기존 동작이 1순위로 남아야 한다**)
   - `/usr/bin/chromium` · `/usr/bin/chromium-browser`
   - `C:\Program Files\Google\Chrome\Application\chrome.exe`
   - `C:\Program Files (x86)\Google\Chrome\Application\chrome.exe`
3. 하나도 없으면 `executable_path`를 **아예 넘기지 않는다**(playwright 번들 크로미움으로 떨어뜨린다).
4. 같은 코드가 네 번 복붙되지 않게 **작은 helper 하나**로 묶어라. 다만 `qa_full.py`의 `src` 문자열이
   다른 시험에서 `exec`되는 구조를 **깨면 안 된다** — 어디에 두는 게 안전한지 네가 판단해라.

## 건드리지 말 것
- `app/` 아래 **전부**. 특히 유속 계산(`realAt`·`interpAt`·`WORKER_SRC`)과 흐름선(`flowStep`).
- 시험의 **판정 기준·KNOWN 목록·측정값**. 통과 기준을 느슨하게 만들지 마라.
- `test/tools/run_one.sh`의 리눅스 동작. (윈도우용 실행기를 **새로** 만드는 건 환영 —
  `test/tools/run_one.ps1`. 만들면 run_one.sh와 같은 일을 하게: 9098·8094 띄우고 `python -u test/<이름>.py` 실행.)

## 합격 기준
1. 리눅스에서 `bash test/tools/run_one.sh qa_design`이 **전과 똑같이** 돈다(동작 변화 없음).
2. 윈도우에서 `python test/qa_design.py`가 브라우저를 띄우고 **끝까지 돈다**
   (통과/실패 여부는 별개 — "실행이 된다"가 합격 기준).
3. `QA_CHROME=<경로>`로 덮어쓸 수 있다.
4. 크롬이 하나도 없는 곳에서도 예외로 죽지 않는다(번들 크로미움으로 뜬다).

## 답 형식
`<<<<<<< SEARCH` / `=======` / `>>>>>>> REPLACE` 블록으로만. SEARCH는 파일에서 **딱 한 곳**에 맞아야 한다.
파일 경로를 SEARCH 줄 뒤에 적어라.
