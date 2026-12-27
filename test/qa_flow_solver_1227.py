# 물 수지 계산기(SOLVER_SRC)의 식 시험: Node로 test/qa_flow_balance.js를 돌린다
import subprocess, sys
r=subprocess.run(['node','test/qa_flow_balance.js'],capture_output=True,text=True,encoding='utf-8',timeout=120)
print(r.stdout.strip()); print(r.stderr.strip()[:500]) if r.stderr.strip() else None
sys.exit(r.returncode)
