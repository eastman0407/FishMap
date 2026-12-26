"""터치 영역 시험: 21화면의 누르는 요소를 재고(measure_touch.py, 약 5분) 48을 보장하기로 한 단추가 48 이상인지 검사한다.
기준은 check_touch.py 상단(MUST48 목록·44 미만 금지)이 원본이다. 느려서 QUICK에는 넣지 않는다."""
import subprocess, sys, os, pathlib
root = pathlib.Path(__file__).resolve().parents[1]
d = root / "docs" / "명세"
env = {**os.environ, "PYTHONUTF8": "1"}
ok = True
out = ""
for script in ("measure_touch.py", "check_touch.py"):
    r = subprocess.run([sys.executable, str(d / script)], cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=900)
    out = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        ok = False
        break
print(out[-800:])
print(("✅" if ok else "❌") + " T1 터치 영역(measure_touch + check_touch)")
print(f"결과 {1 if ok else 0}/1")
sys.exit(0 if ok else 1)
