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


def shot(name):
    directory = QA_DIR / "shots"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / name


def run_log(name):
    return QA_DIR / f"r_{name}.log"
