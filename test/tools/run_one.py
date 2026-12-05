"""가짜 예보 서버와 시험 페이지 서버를 띄워 브라우저 QA 하나를 실행한다."""
import argparse
from contextlib import ExitStack
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Thread
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_paths import QA_DIR, ROOT, run_log


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


class PageHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_mock(stack, env):
    log_path = QA_DIR / "mock.log"
    log = stack.enter_context(log_path.open("wb"))
    process = subprocess.Popen(["node", "test/mock_roms_real.js"], cwd=ROOT,
                               env={**env, "QA_EPHEMERAL_MOCK": "1"}, stdout=log, stderr=log)
    stack.callback(stop, process)
    deadline = time.monotonic() + 10
    with log_path.open("rb") as output:
        while process.poll() is None and time.monotonic() < deadline:
            output.seek(0)
            port = output.readline().strip()
            if port.isdigit():
                return f"http://127.0.0.1:{int(port)}"
            time.sleep(0.1)
    raise RuntimeError(f"가짜 예보 서버 시작 실패 (로그: {log_path})")


def run(name, script, timeout):
    if not (QA_DIR / "index.html").is_file():
        raise RuntimeError(f"{QA_DIR}에 시험 페이지가 없습니다. test/tools/mkqa.py를 먼저 실행하세요.")

    log_path = run_log(name)
    with log_path.open("wb") as log, ExitStack() as servers:
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        runtime = QA_DIR / "runtime"
        runtime.mkdir(exist_ok=True)
        env.update(TEMP=str(runtime), TMP=str(runtime), TMPDIR=str(runtime))
        env["QA_MOCK_URL"] = start_mock(servers, env)
        handler = partial(PageHandler, directory=str(QA_DIR))
        http = servers.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), handler))
        Thread(target=http.serve_forever, daemon=True).start()
        servers.callback(http.shutdown)
        env["QA_APP_URL"] = f"http://127.0.0.1:{http.server_port}"
        return subprocess.run([sys.executable, "-u", str(script)], cwd=ROOT, env=env,
                              stdout=log, stderr=subprocess.STDOUT, timeout=timeout).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="시험 이름 (예: qa_design)")
    args = parser.parse_args()
    script = ROOT / "test" / f"{args.name}.py"
    if not re.fullmatch(r"qa_[A-Za-z0-9_]+", args.name) or not script.is_file():
        parser.error(f"시험 파일을 찾을 수 없습니다: {args.name}")
    try:
        return run(args.name, script, float(os.environ.get("QA_TIMEOUT", "900")))
    except subprocess.TimeoutExpired:
        print(f"시험 시간 초과: {run_log(args.name)}", file=sys.stderr)
        return 124
    except (OSError, RuntimeError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
