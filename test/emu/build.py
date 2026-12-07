# -*- coding: utf-8 -*-
"""에뮬레이터와 데스크톱에 **똑같이** 내려줄 시험 페이지를 QA_DIR/emu 에 만든다.

데스크톱 시험들은 playwright 의 route 가로채기로 레플릿·타일·API를 바꿔 끼웠다.
에뮬레이터에는 가로채기가 없으므로, 같은 일을 **페이지 쪽에서** 하도록 미리 심어 둔다.
그래야 두 쪽이 글자 한 자까지 같은 페이지를 받는다.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_paths import QA_DIR, ROOT

HERE = Path(__file__).resolve().parent
OUT = QA_DIR / "emu"
SRC = QA_DIR / "index.html"


def main():
    if not SRC.is_file():
        raise SystemExit(f"{SRC} 가 없습니다. 먼저 python test/tools/mkqa.py 를 실행하세요.")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lib").mkdir(exist_ok=True)

    html = SRC.read_text(encoding="utf-8")

    # 1) 레플릿: 스텁을 **같은 경로**에 두어 CDN 으로 새지 않게 한다
    stub = (ROOT / "test/leaflet_stub.js").read_text(encoding="utf-8")
    (OUT / "lib/leaflet.min.js").write_text(stub, encoding="utf-8")
    (OUT / "lib/leaflet.min.css").write_text("", encoding="utf-8")

    # 2) 땅·바다 판정에 쓰는 OSM 타일을 우리 서버의 가짜 타일로 돌린다 (인터넷 없이, 양쪽 같게)
    before = html.count("https://tile.openstreetmap.org/")
    html = html.replace("https://tile.openstreetmap.org/", "tiles/")
    assert before >= 1, "타일 주소를 찾지 못했습니다"

    # 3) 가짜 네이티브 다리는 앱 스크립트보다 **먼저** 돌아야 한다
    anchor = '<script src="lib/leaflet.min.js"></script>'
    assert anchor in html, "레플릿 스크립트 자리를 찾지 못했습니다"
    html = html.replace(anchor, '<script src="bridge.js"></script>\n' + anchor, 1)

    # 4) 자막대와 운전수는 맨 뒤에
    html = html.rstrip() + '\n<script src="measure.js"></script>\n<script src="driver.js"></script>\n'

    (OUT / "index.html").write_text(html, encoding="utf-8")
    for name in ("bridge.js", "measure.js", "driver.js"):
        shutil.copy(HERE / name, OUT / name)

    assets = ROOT / "app/src/main/assets"
    for f in ("sgg.json", "rocks.json", "tidal.json", "fishing-spots.json", "banzones.json"):
        if (assets / f).exists():
            shutil.copy(assets / f, OUT / f)
    if (assets / "depth").is_dir():
        d = OUT / "depth"
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(assets / "depth", d)

    print("에뮬레이터 시험 페이지 준비:", OUT, f"(타일 주소 {before}곳 교체)")


if __name__ == "__main__":
    main()
