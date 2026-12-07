# -*- coding: utf-8 -*-
"""데스크톱 크로미움으로 같은 페이지를 재어 비교 기준(기존 방식)을 만든다.

EMU_W / EMU_H 로 화면 크기를, EMU_DPR 로 장치 화소비를 맞출 수 있다.
"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from qa_browser import launch_chromium
from playwright.sync_api import sync_playwright
import serve

W = int(os.environ.get("EMU_W", "390"))
H = int(os.environ.get("EMU_H", "830"))
DPR = float(os.environ.get("EMU_DPR", "3"))
CASES = [("desk-m", "m"), ("desk-l", "l")]
STAGES = ["card", "pin"]
OUT = serve.REPORTS
SHOTS = serve.QA_DIR / "emu-shots"


def main():
    httpd = serve.start(0)
    port = httpd.server_port
    SHOTS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"페이지 서버 http://127.0.0.1:{port}")
    with sync_playwright() as p:
        br = launch_chromium(p)
        ctx = br.new_context(viewport={"width": W, "height": H}, device_scale_factor=DPR,
                             is_mobile=True, has_touch=True,
                             color_scheme="dark", locale="ko-KR")
        for name, fsapp in CASES:
            for stage in STAGES:
                target = OUT / f"{name}.{stage}.json"
                if target.exists():
                    target.unlink()
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                url = (f"http://127.0.0.1:{port}/index.html"
                       f"?auto=1&case={name}&stage={stage}&fsapp={fsapp}")
                pg.goto(url)
                t0 = time.time()
                while not target.exists() and time.time() - t0 < 180:
                    pg.wait_for_timeout(300)
                ok = target.exists()
                if ok:
                    pg.screenshot(path=str(SHOTS / f"{name}.{stage}.png"))
                    rep = json.loads(target.read_text(encoding="utf-8"))
                    print(f"{'OK ' if ok else '실패'} {name}.{stage}: "
                          f"{rep['env']['innerWidth']}x{rep['env']['innerHeight']} "
                          f"nowCard={rep['watch']['#nowCard'] and rep['watch']['#nowCard']['offsetH']} "
                          f"잘림 {len(rep['clipped'])}곳 · 기록 {rep.get('log')}")
                else:
                    print(f"실패 {name}.{stage}: 보고가 오지 않았습니다 (오류 {errs[:2]})")
                if errs:
                    print("   스크립트 오류:", errs[:3])
                pg.close()
        br.close()
    httpd.shutdown()


if __name__ == "__main__":
    main()
