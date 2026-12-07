# -*- coding: utf-8 -*-
"""웹뷰 화면을 DevTools(CDP)로 찍는다.

`adb exec-out screencap` 이 이 에뮬레이터에서는 **새카만 그림**만 돌려준다(창 모드·헤드리스,
swiftshader·host GPU 모두 같다). 그래서 웹뷰가 자기 페이지를 직접 그려 주는 길로 돌아간다.
찍히는 것은 '웹뷰가 그린 페이지' — 시험에서 보고 싶은 바로 그것이다.
"""
import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".qa/deps"))
import websocket  # noqa: E402

ADB = os.environ.get("ADB", "adb")
PORT = int(os.environ.get("EMU_CDP_PORT", "18222"))
PKG = "org.chromium.webview_shell"


def _adb(*args):
    r = subprocess.run([ADB] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return (r.stdout or "").strip()


def forward(pkg=PKG, port=PORT, tries=20):
    """웹뷰 과정의 DevTools 소켓을 호스트 포트로 끌어온다."""
    for _ in range(tries):
        pid = _adb("shell", "pidof", pkg).split()
        if pid:
            _adb("forward", f"tcp:{port}", f"localabstract:webview_devtools_remote_{pid[0]}")
            try:
                urlopen(f"http://127.0.0.1:{port}/json/version", timeout=3).read()
                return port
            except Exception:
                pass
        time.sleep(1)
    raise RuntimeError("웹뷰 DevTools 에 닿지 못했습니다")


def page_target(port=PORT, want=None, tries=20):
    for _ in range(tries):
        try:
            items = json.loads(urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3).read())
        except Exception:
            items = []
        pages = [t for t in items if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
        if want:
            hit = [t for t in pages if want in (t.get("url") or "")]
            if hit:
                return hit[0]
        elif pages:
            return pages[0]
        time.sleep(1)
    raise RuntimeError("웹뷰에 열린 페이지를 찾지 못했습니다")


def capture(path, port=PORT, want=None):
    t = page_target(port, want)
    ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=60,
                                     suppress_origin=True)
    try:
        ws.send(json.dumps({"id": 1, "method": "Page.enable"}))
        # fromSurface=False 가 핵심이다. 기본값(True)은 화면 표면에서 떠 오는데,
        # 이 에뮬레이터는 표면을 내주지 않아 영영 안 돌아온다.
        ws.send(json.dumps({"id": 2, "method": "Page.captureScreenshot",
                            "params": {"format": "png", "fromSurface": False,
                                       "captureBeyondViewport": False}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == 2:
                if "error" in msg:
                    raise RuntimeError(f"CDP 오류: {msg['error']}")
                Path(path).write_bytes(base64.b64decode(msg["result"]["data"]))
                return path
    finally:
        ws.close()


if __name__ == "__main__":
    forward()
    out = sys.argv[1] if len(sys.argv) > 1 else "shot.png"
    print("찍음:", capture(out))
