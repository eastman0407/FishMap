# -*- coding: utf-8 -*-
"""QA_DIR/emu 를 내려주고, 가짜 OSM 타일을 만들어 주고, 측정 보고(POST)를 받아 적는 서버.

에뮬레이터에서는 호스트의 127.0.0.1 이 10.0.2.2 로 보인다. 그래서 127.0.0.1 에만 묶어도
에뮬레이터가 닿는다 — 방화벽 창이 뜨지 않는다.
"""
import io
import json
import math
import re
import subprocess
import sys
import time
import urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import os
from qa_paths import QA_DIR, ROOT

from PIL import Image, ImageDraw

EMU = QA_DIR / "emu"
REPORTS = QA_DIR / "emu-out"


def _proj(lat, lng, z):
    s = 256 * 2 ** z
    return ((lng + 180) / 360 * s,
            (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * s)


CX, CY = _proj(34.92, 128.07, 15)


def fake_tile(z, x, y):
    """qa_realshape.py 와 같은 모양: 위쪽 육지 띠 + 오른쪽 아래 섬, 나머지 바다."""
    k = 2 ** (15 - z)
    im = Image.new("RGB", (256, 256), (170, 211, 223))
    d = ImageDraw.Draw(im)
    P = lambda gx, gy: ((gx / k) - x * 256, (gy / k) - y * 256)
    d.rectangle([P(CX - 40000, CY - 40000), P(CX + 40000, CY - 1500)], fill=(242, 239, 233))
    d.ellipse([P(CX + 300, CY + 400), P(CX + 900, CY + 900)], fill=(242, 239, 233))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


TILE_RE = re.compile(r"^/tiles/(\d+)/(\d+)/(\d+)\.png$")

# 가짜 ROMS 서버(node)를 우리가 띄우고 /roms 를 그쪽으로 넘긴다.
# 같은 출처로 들어오니 CORS 도, 주소를 페이지에 박을 일도 없다.
MOCK = {"port": None, "proc": None}


def start_mock():
    if MOCK["proc"]:
        return MOCK["port"]
    env = dict(os.environ, QA_EPHEMERAL_MOCK="1")
    proc = subprocess.Popen(["node", "test/mock_roms_real.js"], cwd=str(ROOT),
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    line = proc.stdout.readline().strip() if proc.stdout else ""
    if not line.isdigit():
        raise RuntimeError("가짜 ROMS 서버를 띄우지 못했습니다")
    MOCK["port"], MOCK["proc"] = int(line), proc
    return MOCK["port"]


def stop_mock():
    if MOCK["proc"]:
        MOCK["proc"].terminate()
        MOCK["proc"] = None


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")

    def _proxy_roms(self):
        _, _, query = self.path.partition("?")
        url = f"http://127.0.0.1:{MOCK['port']}/roms?{query}"
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                body = r.read()
                code = r.status
        except Exception as e:
            body, code = json.dumps({"header": {"resultCode": "03"}}).encode(), 200
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/").endswith("/roms"):
            return self._proxy_roms()
        m = TILE_RE.match(self.path.split("?")[0])
        if m:
            body = fake_tile(*map(int, m.groups()))
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(body)))
            self._cors()
            self.end_headers()
            self.wfile.write(body)
            return
        return SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        path, _, query = self.path.partition("?")
        if path.rstrip("/").endswith("report"):
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n)
            q = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
            from urllib.parse import unquote
            name = unquote(q.get("case", "x"))
            stage = unquote(q.get("stage", "card"))
            REPORTS.mkdir(parents=True, exist_ok=True)
            (REPORTS / f"{name}.{stage}.json").write_bytes(raw)
            self.send_response(204)
            self._cors()
            self.end_headers()
            return
        self.send_error(404)


def start(port=0):
    start_mock()
    handler = partial(Handler, directory=str(EMU))
    httpd = ThreadingHTTPServer(("127.0.0.1", port), handler)
    Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


if __name__ == "__main__":
    import time
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    s = start(port)
    print(f"http://127.0.0.1:{s.server_port}/index.html  (에뮬레이터: http://10.0.2.2:{s.server_port}/index.html)")
    print(f"보고 저장: {REPORTS}")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


import atexit
atexit.register(stop_mock)
