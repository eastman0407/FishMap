# 묶음지원: 브라우저 시험의 생성물·로그 경로
"""브라우저 QA의 생성물과 로그 경로."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_configured = os.environ.get("QA_DIR") or ".qa"
QA_DIR = (ROOT / _configured).resolve()
WEB_HTML = QA_DIR / "web" / "fishmap.html"
APP_URL = os.environ.get("QA_APP_URL", "http://localhost:8094") + "/index.html"
MOCK_URL = os.environ.get("QA_MOCK_URL", "http://localhost:9098")


def real_leaflet():
    """실제 지도 동작을 재는 시험의 로컬 Leaflet 경로."""
    configured = os.environ.get("NAMETAG_LEAFLET_DIR")
    candidates = [Path(configured)] if configured else [
        QA_DIR / "leaflet", ROOT / "app/src/main/assets/lib", ROOT / ".qa/t-w10-lib",
    ]
    for directory in candidates:
        if all((directory / f"leaflet.min.{ext}").is_file() for ext in ("js", "css")):
            return directory
    checked = ", ".join(map(str, candidates))
    raise FileNotFoundError(f"실제 Leaflet JS/CSS 없음 ({checked}). NAMETAG_LEAFLET_DIR을 지정하세요.")


def shot(name):
    directory = QA_DIR / "shots"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / name


def run_log(name):
    return QA_DIR / f"r_{name}.log"
