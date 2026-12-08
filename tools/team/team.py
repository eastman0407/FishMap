#!/usr/bin/env python3
"""Claude(총괄)가 GPT·Grok 팀원에게 작업을 맡기고 결과를 받아 적용하는 도구.

  python3 tools/team/team.py ping   --to gpt|grok           # 연결·키 확인
  python3 tools/team/team.py models --to gpt|grok           # 쓸 수 있는 모델 목록
  python3 tools/team/team.py new    T-001 "제목" --to gpt    # 작업지시서 만들기
  python3 tools/team/team.py ask    --to gpt --task team/tasks/T-001.md \
          --ctx app/src/main/assets/index.html:1200-1350 [--ctx 파일 ...] [--hard | --model M]
  python3 tools/team/team.py codex  --task team/tasks/T-001.md [--hard]   # GPT를 구독(Codex CLI)으로, 읽기 전용
  python3 tools/team/team.py apply  team/out/T-001.gpt.1.md [--dry]

API 키는 환경변수(OPENAI_API_KEY / XAI_API_KEY) 또는 세션 프록시가 넣어 준다.
XAI_API_KEY가 없고 Grok CLI가 설치된 PC에서는 CLI 계정 로그인으로 Grok을 호출한다.
"""
import argparse, json, os, re, shutil, ssl, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
OUT = ROOT / "team" / "out"
TASKS = ROOT / "team" / "tasks"


def member(to):
    if to not in ("gpt", "grok"):
        sys.exit("--to 는 gpt 또는 grok")
    return CFG[to]


def _ctx():
    ca = "/root/.ccr/ca-bundle.crt"
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()


def call(m, path, body=None, timeout=None):
    # 키가 환경변수에 없으면 자리표시 값을 보낸다(세션 프록시가 진짜 키로 바꿔 넣음).
    key = os.environ.get(m["key_env"]) or "proxy-injected"
    req = urllib.request.Request(
        m["base"] + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout or CFG["timeout_sec"], context=_ctx()) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:800]
            if re.search(r"insufficient_quota|credit|spending limit", msg):
                sys.exit(f"[{m['name']}] API 크레딧 없음 — 결제 페이지에서 충전 필요: {msg[:300]}")
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(5 * (attempt + 1)); continue
            sys.exit(f"[{m['name']}] HTTP {e.code}: {msg}")
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(5 * (attempt + 1)); continue
            sys.exit(f"[{m['name']}] 연결 실패: {e}")


def grok_cli(to):
    if to != "grok" or os.environ.get(CFG["grok"]["key_env"]):
        return None
    installed = Path.home() / ".grok" / "bin" / ("grok.exe" if os.name == "nt" else "grok")
    return shutil.which("grok") or (str(installed) if installed.is_file() else None)


def run_grok(cli, args, timeout, cwd=ROOT):
    try:
        run = subprocess.run([cli, *args], cwd=cwd, stdin=subprocess.DEVNULL,
                             capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        sys.exit(f"[Grok CLI] {timeout}초 안에 응답하지 않았습니다.")
    except OSError as e:
        sys.exit(f"[Grok CLI] 실행 실패: {e}")
    if run.returncode != 0:
        diagnostic = run.stderr.strip() or run.stdout.strip()
        if "not signed in" in diagnostic.lower():
            sys.exit("[Grok CLI] 로그인 필요: grok login")
        sys.exit(f"[Grok CLI] 실패({run.returncode}): {diagnostic[-800:]}")
    return run.stdout


def complete(to, messages, model=None, hard=False, timeout=None):
    m = member(to)
    cli = grok_cli(to)
    if not cli:
        return call(m, "/chat/completions", {
            "model": model or m["model_hard" if hard else "model"],
            "messages": messages,
        }, timeout=timeout)

    with tempfile.TemporaryDirectory(prefix="team-grok-") as directory:
        folder = Path(directory)
        prompt = folder / "prompt.txt"
        prompt.write_text("\n\n".join(msg["content"] for msg in messages if msg["role"] == "user"), encoding="utf-8")
        args = ["--output-format", "json", "--permission-mode", "plan", "--no-subagents",
                "--disable-web-search", "--tools", "", "--prompt-file", str(prompt)]
        system = next((msg["content"] for msg in messages if msg["role"] == "system"), None)
        if system:
            system_file = folder / "system.txt"
            system_file.write_text(system, encoding="utf-8")
            args.extend(["--system-prompt-file", str(system_file)])
        selected_model = model or (m["model_hard"] if hard else None)
        if selected_model:
            args.extend(["--model", selected_model])
        output = run_grok(cli, args, timeout or CFG["timeout_sec"], cwd=folder)

    try:
        report = json.loads(output)
        text = report["result"]
        if report.get("is_error") or not isinstance(text, str) or not text.strip():
            raise ValueError("empty or failed result")
    except (ValueError, KeyError, TypeError):
        sys.exit("[Grok CLI] 응답에서 보고서를 읽을 수 없습니다.")
    usage = report.get("usage", {})
    return {
        "model": next(iter(report.get("modelUsage", {})), selected_model or "grok-cli"),
        "choices": [{"message": {"content": text}}],
        "usage": {"prompt_tokens": usage.get("input_tokens", 0), "completion_tokens": usage.get("output_tokens", 0)},
        "local_cli": True,
    }


def read_ctx(spec):
    """'경로' 또는 '경로:시작-끝'(1부터, 끝 포함)."""
    mt = re.match(r"^(.*?):(\d+)-(\d+)$", spec)
    path, a, b = (mt.group(1), int(mt.group(2)), int(mt.group(3))) if mt else (spec, None, None)
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines(keepends=True)
    if a:
        lines = lines[a - 1:b]
    where = f"{path} {a}~{b}행" if a else f"{path} 전체"
    return f"----- 참고 코드: {where} (원본 그대로) -----\n" + "".join(lines) + "\n----- 끝 -----\n"


def cmd_ask(args):
    m = member(args.to)
    task_path = ROOT / args.task
    task = task_path.read_text(encoding="utf-8")
    ctx = "".join(read_ctx(c) for c in (args.ctx or []))
    if len(ctx) > CFG["max_context_chars"]:
        sys.exit(f"참고 코드가 너무 큼({len(ctx)}자 > {CFG['max_context_chars']}). 구역을 줄일 것.")
    if args.feedback:
        task += "\n\n## 이전 제출에 대한 총괄(Claude) 피드백\n" + (ROOT / args.feedback).read_text(encoding="utf-8")
    messages = [
        {"role": "system", "content": (HERE / "system_prompt.md").read_text(encoding="utf-8")},
        {"role": "user", "content": "# 작업지시서\n" + task + "\n\n" + ctx},
    ]
    t0 = time.time()
    res = complete(args.to, messages, model=args.model, hard=args.hard)
    text = res["choices"][0]["message"]["content"]
    OUT.mkdir(parents=True, exist_ok=True)
    stem = task_path.stem
    n = 1
    while (OUT / f"{stem}.{args.to}.{n}.md").exists():
        n += 1
    out = OUT / f"{stem}.{args.to}.{n}.md"
    usage = res.get("usage", {})
    requested_model = args.model or m["model_hard" if args.hard else "model"]
    model = res.get("model", requested_model)
    price = None if res.get("local_cli") else m.get("price_per_mtok", {}).get(requested_model)
    cost = ""
    if price and usage:
        usd = (usage.get("prompt_tokens", 0) * price[0] + usage.get("completion_tokens", 0) * price[1]) / 1e6
        cost = f", 추정 ${usd:.3f}"
    out.write_text(
        f"<!-- {m['name']} model={model} "
        f"sec={time.time() - t0:.0f} usage={json.dumps(usage)} -->\n" + text,
        encoding="utf-8",
    )
    print(f"[{m['name']}] 답변 저장: {out.relative_to(ROOT)}  ({time.time() - t0:.0f}초, 입력 {usage.get('prompt_tokens')}·출력 {usage.get('completion_tokens')} 토큰{cost})")
    print(f"블록 {len(parse_blocks(text))}개")


BLOCK = re.compile(r"<<<<<<< SEARCH[ \t]*([^\n]*)\n(.*?)^=======[ \t]*\n(.*?)^>>>>>>> REPLACE", re.S | re.M)


def parse_blocks(text):
    return [(p.strip(), s, r) for p, s, r in BLOCK.findall(text)]


def cmd_apply(args):
    text = (ROOT / args.answer).read_text(encoding="utf-8")
    blocks = parse_blocks(text)
    if not blocks:
        sys.exit("SEARCH/REPLACE 블록이 없음")
    files, bad = {}, []
    for i, (path, s, r) in enumerate(blocks, 1):
        if not path:
            bad.append(f"#{i}: 파일 경로 없음"); continue
        fp = ROOT / path
        if path not in files:
            files[path] = fp.read_text(encoding="utf-8") if fp.exists() else None
        cur = files[path]
        if s.strip() == "":
            if cur is not None:
                bad.append(f"#{i} {path}: 새 파일인데 이미 있음"); continue
            files[path] = r; continue
        if cur is None:
            bad.append(f"#{i} {path}: 파일 없음"); continue
        k = cur.count(s)
        if k != 1:
            bad.append(f"#{i} {path}: SEARCH가 {k}곳에 맞음(1곳이어야 함)\n    첫 줄: {s.splitlines()[0][:100]!r}"); continue
        files[path] = cur.replace(s, r, 1)
    if bad:
        print("적용 실패 — 아무것도 바꾸지 않음:\n  " + "\n  ".join(bad)); sys.exit(1)
    for path, content in files.items():
        print(("[미리보기] " if args.dry else "") + f"고침: {path}")
        if not args.dry:
            (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
            (ROOT / path).write_text(content, encoding="utf-8")
    print(f"블록 {len(blocks)}개 {'확인' if args.dry else '적용'} 완료")


def cmd_codex(args):
    """ChatGPT 구독 로그인(Codex CLI)으로 GPT에게 맡긴다. 저장소는 읽기 전용, 결과는 SEARCH/REPLACE 블록."""
    import shutil, subprocess, os
    # 🔴 2026-12-07: 이 컴퓨터의 파이썬은 Microsoft Store 판이라 `AppData\Roaming`이 가려져 있고,
    #   codex가 거기 깔려 있어도 `shutil.which`가 못 찾는다(PATH에 넣어도 None이다).
    #   그래서 **`CODEX_BIN`으로 길을 직접 줄 수 있게** 한다. 없으면 전처럼 PATH에서 찾는다.
    CODEX = os.environ.get("CODEX_BIN") or shutil.which("codex")
    if not CODEX or not Path(CODEX).exists():
        sys.exit("codex 없음: npm i -g @openai/codex 후 codex login --device-auth\n"
                 "  (깔려 있는데 이 말이 나오면 CODEX_BIN으로 길을 직접 줘라 — "
                 "예: CODEX_BIN=\"$APPDATA/npm/codex.cmd\")")
    # 🔴 2026-12-07: codex 출력에 cp949로 못 읽는 바이트가 섞여 `text=True`가 터지고
    #   stdout이 None이 됐다(그 뒤 줄이 TypeError). 윈도에서는 **읽는 글자꼴을 못 박는다.**
    st = subprocess.run([CODEX, "login", "status"], capture_output=True,
                        text=True, encoding="utf-8", errors="replace")
    if "Logged in" not in (st.stdout + st.stderr):
        sys.exit("Codex 로그인 필요: codex login --device-auth (세션마다 다시 로그인)")
    m = CFG["codex"]
    task_path = ROOT / args.task
    prompt = ((HERE / "system_prompt.md").read_text(encoding="utf-8")
              + "\n\n저장소는 현재 폴더다. 필요한 코드는 직접 찾아 읽어라(읽기만, 파일 수정 금지). "
              "SEARCH 부분은 실제 파일 내용 그대로 복사한다.\n\n# 작업지시서\n"
              + task_path.read_text(encoding="utf-8"))
    if args.feedback:
        prompt += "\n\n## 이전 제출에 대한 총괄(Claude) 피드백\n" + (ROOT / args.feedback).read_text(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    n = 1
    while (OUT / f"{task_path.stem}.codex.{n}.md").exists():
        n += 1
    out = OUT / f"{task_path.stem}.codex.{n}.md"
    model = args.model or (m["model_hard"] if args.hard else m["model"])
    t0 = time.time()
    r = subprocess.run([CODEX, "exec", "-m", model, "-s", "read-only", "--ephemeral",
                        "-C", str(ROOT), "-o", str(out), prompt],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=CFG["timeout_sec"])
    tok = re.findall(r"tokens used\s*\n\s*([\d,]+)", r.stdout + r.stderr)
    if r.returncode != 0 or not out.exists():
        sys.exit(f"[Codex] 실패(code {r.returncode}): {(r.stderr or r.stdout)[-800:]}")
    out.write_text(f"<!-- Codex model={model} sec={time.time() - t0:.0f} tokens={tok[-1] if tok else '?'} -->\n"
                   + out.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"[Codex {model}] 답변 저장: {out.relative_to(ROOT)}  ({time.time() - t0:.0f}초, 토큰 {tok[-1] if tok else '?'})")
    print(f"블록 {len(parse_blocks(out.read_text(encoding='utf-8')))}개")
    if subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "app"], capture_output=True, text=True).stdout.strip():
        print("경고: app/ 아래에 변경이 있음 — Codex가 건드렸는지 git diff로 확인할 것")


def cmd_new(args):
    TASKS.mkdir(parents=True, exist_ok=True)
    p = TASKS / f"{args.id}.md"
    if p.exists():
        sys.exit(f"이미 있음: {p.relative_to(ROOT)}")
    t = (TASKS / "_양식.md").read_text(encoding="utf-8")
    t = t.replace("T-000", args.id).replace("제목", args.title, 1).replace("GPT | Grok", member(args.to)["name"])
    p.write_text(t, encoding="utf-8")
    print(p.relative_to(ROOT))


def cmd_models(args):
    m = member(args.to)
    cli = grok_cli(args.to)
    if cli:
        print(run_grok(cli, ["models"], timeout=60).strip())
        return
    for x in sorted(d["id"] for d in call(m, "/models", timeout=60).get("data", [])):
        print(x)


def cmd_ping(args):
    m = member(args.to)
    res = complete(args.to, [{"role": "user", "content": "한 단어로 답해: 준비됐어?"}],
                   model=args.model, timeout=120)
    print(f"[{m['name']}] {res.get('model')}: {res['choices'][0]['message']['content'].strip()[:80]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask"); a.add_argument("--to", required=True); a.add_argument("--task", required=True)
    a.add_argument("--ctx", action="append"); a.add_argument("--model"); a.add_argument("--feedback")
    a.add_argument("--hard", action="store_true", help="어려운 작업: 상급 모델(model_hard) 사용")
    a.set_defaults(f=cmd_ask)
    k = sub.add_parser("codex"); k.add_argument("--task", required=True); k.add_argument("--hard", action="store_true")
    k.add_argument("--model"); k.add_argument("--feedback"); k.set_defaults(f=cmd_codex)
    b = sub.add_parser("apply"); b.add_argument("answer"); b.add_argument("--dry", action="store_true"); b.set_defaults(f=cmd_apply)
    c = sub.add_parser("new"); c.add_argument("id"); c.add_argument("title"); c.add_argument("--to", required=True); c.set_defaults(f=cmd_new)
    d = sub.add_parser("models"); d.add_argument("--to", required=True); d.set_defaults(f=cmd_models)
    e = sub.add_parser("ping"); e.add_argument("--to", required=True); e.add_argument("--model"); e.set_defaults(f=cmd_ping)
    args = ap.parse_args(); args.f(args)


if __name__ == "__main__":
    main()
