"""명세 갱신 한 번에: (선택) 측정 → 명세 생성 → 마크다운 변환. 커밋·푸시는 하지 않는다(내용을 보고 사람이 한다).
사용: PYTHONUTF8=1 python docs/명세/refresh.py [--measure] [--screens B1 B3 ...]
 --measure : 진동 측정(measure_haptic.py)을 먼저 돌린다(화면 수에 따라 수 분~30분). --screens가 있으면 그 화면만 잰다.
 --screens : 그 화면만 다시 만든다. 나머지 화면의 측정값은 measured.json에 있던 옛 값 그대로이므로 끝에 경고를 낸다.
어느 단계든 실패하면 바로 멈춘다."""
import argparse, subprocess, sys, os, pathlib, json, time
d = pathlib.Path(__file__).resolve().parent
env = {**os.environ, "PYTHONUTF8": "1"}
ap = argparse.ArgumentParser()
ap.add_argument("--measure", action="store_true")
ap.add_argument("--screens", nargs="*", default=[])
a = ap.parse_args()

def run(script, *args):
    print(f"▶ {script} {' '.join(args)}", flush=True)
    r = subprocess.run([sys.executable, str(d / script), *args], cwd=str(d.parents[1]), env=env)
    if r.returncode != 0:
        sys.exit(f"✖ {script} 실패(코드 {r.returncode}) — 여기서 멈춤")

t0 = time.time()
if a.measure: run("measure_haptic.py", *a.screens)
run("make_spec.py", *a.screens)
run("html_to_md.py")
mp = d / "measured.json"
if mp.exists():
    age = (time.time() - mp.stat().st_mtime) / 3600
    print(f"측정값(measured.json) 마지막 갱신: {age:.1f}시간 전" + (" ⚠ 이번 실행에서 측정하지 않음 — 코드를 바꿨다면 --measure로 다시 재세요" if not a.measure else ""))
if a.screens: print("⚠ 일부 화면만 다시 만들었다. 나머지는 이전 생성물 그대로.")
print(f"끝({time.time()-t0:.0f}초). 변경은 git diff로 보고 직접 커밋하세요.")
