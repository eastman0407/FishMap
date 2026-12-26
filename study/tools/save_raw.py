"""조사 원본을 study/raw/에 보관한다. 이미 있는 원본 파일은 절대 덮어쓰지 않는다.
사용: python3 -I save_raw.py <작업폴더(fishmap-study)> <repo_root>
- 원본(회차별 조사 결과 그대로): raw/sources/rNN/, raw/catch/cN/, raw/catch/enrich/, raw/dogam/ — 한 번 넣으면 고치지 않는다.
  같은 이름이 이미 있고 내용이 다르면 멈추고 알린다(덮어쓰지 않음).
- 합본(master): raw/master/ — 원본을 합친 현재 상태. 정리본(study/md·html)은 이 합본으로 다시 만든다.
existing*.txt(겹침 확인용 목록)는 원본이 아니라서 넣지 않는다."""
import sys, os, glob, shutil, filecmp, json

sd, repo = sys.argv[1:3]
raw = os.path.join(repo, "study", "raw")
plan = []
# 어종별 자료: research/*.json(1회차) + research/rN/*.json
for f in sorted(glob.glob(os.path.join(sd, "research", "*.json"))):
    plan.append((f, os.path.join(raw, "sources", "r01", os.path.basename(f))))
for d in sorted(glob.glob(os.path.join(sd, "research", "r*"))):
    n = int(os.path.basename(d)[1:])
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        plan.append((f, os.path.join(raw, "sources", f"r{n:02d}", os.path.basename(f))))
# 조과 기록
for d in sorted(glob.glob(os.path.join(sd, "catch", "*"))):
    if os.path.isdir(d):
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            plan.append((f, os.path.join(raw, "catch", os.path.basename(d), os.path.basename(f))))
# 어종도감 조사 원본: 1회차 원본(r1.bak = 첫 조사 그대로) + 회차별 보강분(*_add_rN)
dr = os.path.join(sd, "dogam", "research")
for kind in ("rules", "tackle", "data"):
    f = os.path.join(dr, f"{kind}.r1.bak.json")
    if os.path.exists(f):
        plan.append((f, os.path.join(raw, "dogam", f"{kind}_r1.json")))
    for f in sorted(glob.glob(os.path.join(dr, f"{kind}_add_r*.json"))):
        plan.append((f, os.path.join(raw, "dogam", os.path.basename(f))))
# 1회차 조과 원본 합본(다시 읽기 전), 1회차 어종별 자료 합본(회차 이름 바꾸기 전)
for f, name in ((os.path.join(sd, "catch.r1.bak.json"), "catch_master_before_enrich.json"),
                (os.path.join(sd, "sources.r1.bak.json"), "sources_master_r1.json")):
    if os.path.exists(f):
        plan.append((f, os.path.join(raw, "early", name)))

new = same = 0; clash = []
for src, dst in plan:
    if os.path.exists(dst):
        if filecmp.cmp(src, dst, shallow=False):
            same += 1
        else:
            clash.append(dst)
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst); new += 1
# 합본은 매번 지금 상태로 바꾼다(원본에서 다시 만들 수 있는 것)
md = os.path.join(raw, "master"); os.makedirs(md, exist_ok=True)
for src, name in ((os.path.join(sd, "sources.json"), "sources.json"), (os.path.join(sd, "catch.json"), "catch.json"),
                  (os.path.join(dr, "rules.json"), "rules.json"), (os.path.join(dr, "tackle.json"), "tackle.json"),
                  (os.path.join(dr, "data.json"), "data.json"), (os.path.join(sd, "dogam", "history.json"), "dogam_history.json")):
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(md, name))
print(f"원본 새로 넣음 {new}, 이미 같은 것 {same}, 합본 갱신")
if clash:
    print("멈춤: 이미 있는 원본과 내용이 다름(덮어쓰지 않음):"); [print(" ", c) for c in clash]
    sys.exit(1)
