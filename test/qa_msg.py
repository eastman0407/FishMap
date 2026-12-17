"""알림 문구·진동 규칙 정적 검사(node test/qa_msg.js)를 시험 묶음 형식으로 감싼다. node가 없으면 실패로 보고한다."""
import subprocess, sys, pathlib
root = pathlib.Path(__file__).resolve().parents[1]
try:
    r = subprocess.run(["node", str(root / "test" / "qa_msg.js")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    out, ok = (r.stdout + r.stderr).strip(), r.returncode == 0
except Exception as e:  # node 없음·시간 초과
    out, ok = f"실행 실패: {e}", False
print(out)
print(("✅" if ok else "❌") + " M1 알림 문구·진동 규칙(qa_msg.js)")
print(f"결과 {1 if ok else 0}/1")
sys.exit(0 if ok else 1)
