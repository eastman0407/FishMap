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


def start_mock(stack, env, name):
    log_path = QA_DIR / f"mock_{name}.log"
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


# 크로미움이 **접속 자체를 막는 포트**가 있다(net::ERR_UNSAFE_PORT). 포트 0으로 아무 포트나
#   얻다 보면 그 중 하나에 걸리는데, 그러면 `page.goto`가 바로 죽고 **묶음이 통째로 중단된다** —
#   2026-12-07에 6566에 걸려 qa_card가 판정 열셋을 전부 잃었다. 운에 맡기지 않고 피한다.
#   목록은 크로미움 net/base/port_util.cc의 kRestrictedPorts에서 가져왔다.
UNSAFE_PORTS = {
    1, 7, 9, 11, 13, 15, 17, 19, 20, 21, 22, 23, 25, 37, 42, 43, 53, 69, 77, 79, 87, 95, 101,
    102, 103, 104, 109, 110, 111, 113, 115, 117, 119, 123, 135, 137, 139, 143, 161, 179, 389,
    427, 465, 512, 513, 514, 515, 526, 530, 531, 532, 540, 548, 554, 556, 563, 587, 601, 636,
    989, 990, 993, 995, 1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060, 5061, 6000, 6566, 6665,
    6666, 6667, 6668, 6669, 6679, 6697, 10080,
}


def open_server(handler, tries=20):
    """크로미움이 막지 않는 포트에 자리를 잡는다. 못 잡으면 까닭을 분명히 알린다."""
    rejected = []
    for _ in range(tries):
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        if server.server_port not in UNSAFE_PORTS:
            return server
        rejected.append(server.server_port)
        server.server_close()
    raise RuntimeError(f"크로미움이 막는 포트만 {tries}번 나왔습니다: {rejected}")


def run(name, script, timeout):
    if not (QA_DIR / "index.html").is_file():
        raise RuntimeError(f"{QA_DIR}에 시험 페이지가 없습니다. test/tools/mkqa.py를 먼저 실행하세요.")

    log_path = run_log(name)
    with log_path.open("wb") as log, ExitStack() as servers:
        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        runtime = QA_DIR / "runtime"
        runtime.mkdir(exist_ok=True)
        env.update(TEMP=str(runtime), TMP=str(runtime), TMPDIR=str(runtime))
        env["QA_MOCK_URL"] = start_mock(servers, env, name)
        handler = partial(PageHandler, directory=str(QA_DIR))
        http = servers.enter_context(open_server(handler))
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
