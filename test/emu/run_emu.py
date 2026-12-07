# -*- coding: utf-8 -*-
"""안드로이드 에뮬레이터에서 OS 글자 배율·글자 굵게를 바꿔 가며 같은 페이지를 잰다.

쓰는 법 (D 드라이브 SDK 를 PATH 에 올린 뒤):
    python test/emu/run_emu.py
환경 변수:
    EMU_BROWSER  web  = org.chromium.webview_shell (웹뷰 그대로, 기본)
                 chrome = com.android.chrome
    EMU_CASES    돌릴 경우 이름을 쉼표로 (기본 ga,na,da,ra)
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import serve

ADB = os.environ.get("ADB", "adb")
SHOTS = serve.QA_DIR / "emu-shots"
OUT = serve.REPORTS

# 경우: (이름, OS 글자 배율, 글자 굵게(0 또는 300), 앱 글씨 설정)
CASES = {
    "ga": ("1.0", 0, "m"),
    "na": ("1.0", 300, "m"),
    "da": ("1.0", 300, "l"),
    "ra": ("1.3", 300, "l"),
}
LABEL = {"ga": "가", "na": "나", "da": "다", "ra": "라"}
STAGES = ["card", "pin"]

BROWSERS = {
    "web": ("org.chromium.webview_shell",
            "org.chromium.webview_shell/.WebViewBrowserActivity"),
    "chrome": ("com.android.chrome",
               "com.android.chrome/com.google.android.apps.chrome.Main"),
}


def sh(*args, check=True):
    r = subprocess.run([ADB] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {' '.join(args)} 실패: {r.stderr.strip()}")
    return (r.stdout or "").strip()


def shell(cmd):
    return sh("shell", cmd)


def read_settings():
    return {
        "font_scale": shell("settings get system font_scale"),
        "font_weight_adjustment": shell("settings get secure font_weight_adjustment"),
        "density": shell("wm density"),
        "size": shell("wm size"),
    }


def main():
    which = os.environ.get("EMU_BROWSER", "web")
    pkg, activity = BROWSERS[which]
    names = os.environ.get("EMU_CASES", "ga,na,da,ra").split(",")

    httpd = serve.start(0)
    port = httpd.server_port
    SHOTS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"페이지 서버 http://127.0.0.1:{port}  (기기에서는 http://10.0.2.2:{port})")
    print("기기 기본 상태:", json.dumps(read_settings(), ensure_ascii=False))

    for name in names:
        scale, weight, fsapp = CASES[name]
        shell(f"settings put system font_scale {scale}")
        shell(f"settings put secure font_weight_adjustment {weight}")
        time.sleep(1.5)
        for stage in STAGES:
            target = OUT / f"{name}.{stage}.json"
            if target.exists():
                target.unlink()
            shell(f"am force-stop {pkg}")
            time.sleep(1.0)
            url = (f"http://10.0.2.2:{port}/index.html"
                   f"?auto=1&case={name}&stage={stage}&fsapp={fsapp}")
            shell(f"am start -a android.intent.action.VIEW -n {activity} -d '{url}'")
            t0 = time.time()
            while not target.exists() and time.time() - t0 < 240:
                time.sleep(0.5)
            if not target.exists():
                print(f"실패 {name}({LABEL[name]}).{stage}: 보고가 오지 않았습니다")
                continue
            time.sleep(1.0)
            png = subprocess.run([ADB, "exec-out", "screencap", "-p"], capture_output=True)
            (SHOTS / f"{name}.{stage}.png").write_bytes(png.stdout)
            rep = json.loads(target.read_text(encoding="utf-8"))
            nc = rep["watch"].get("#nowCard")
            print(f"OK  {name}({LABEL[name]}).{stage}: {rep['env']['innerWidth']}x{rep['env']['innerHeight']} "
                  f"dpr={rep['env']['dpr']} nowCard={nc and nc['offsetH']} "
                  f"probe400={rep['probe']['p400']['w']} 잘림 {len(rep['clipped'])}곳 · {rep.get('log')}")

    # 기기를 기본값으로 되돌린다
    shell("settings put system font_scale 1.0")
    shell("settings put secure font_weight_adjustment 0")
    httpd.shutdown()
    print("되돌림 완료:", json.dumps(read_settings(), ensure_ascii=False))


if __name__ == "__main__":
    main()
