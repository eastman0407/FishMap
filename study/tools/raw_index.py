"""study/raw/README.md(원본 목록과 수집 현황)를 만든다. 사용: python3 -I raw_index.py <repo_root>"""
import json, os, glob, sys, collections
repo = sys.argv[1]; raw = os.path.join(repo, "study", "raw")
J = lambda p: json.load(open(p, encoding="utf-8"))
def count(f):
    d = J(f)
    if isinstance(d, list): return len(d), "다시 읽은 글"
    if "records" in d: return len(d["records"]), "조과 기록"
    if "sources" in d and isinstance(d["sources"], list): return len(d["sources"]), "공공 데이터 출처"
    sp = d.get("species", [])
    if isinstance(sp, dict): return sum(len(v.get("sources", [])) for v in sp.values()), "자료(합본)"
    if isinstance(sp, list) and sp and "items" in sp[0]: return sum(len(s["items"]) for s in sp), "채비 항목"
    if isinstance(sp, list) and sp and "sources" in sp[0]: return sum(len(s["sources"]) for s in sp), "자료"
    if isinstance(sp, list): return len(sp), "규정 어종"
    return 0, ""
SR = {"r01": "2026-12-18 1회차", "r02": "2026-12-18 2회차", "r03": "2026-12-18 3회차", "r04": "2026-12-18 4회차",
      "r05": "2026-12-19", "r06": "2026-12-19 2회차", "r07": "2026-12-19 3회차", "r08": "2026-12-19 4회차",
      "r09": "2026-12-19 5회차", "r10": "2026-12-19 6회차", "r11": "2026-12-19 7회차", "r12": "2026-12-19 8회차", "r13": "2026-12-19 9회차", "r14": "2026-12-19 10회차", "r15": "2026-12-19 11회차", "r16": "2026-12-20", "r17": "2026-12-20 2회차", "r18": "2026-12-20 3회차", "r19": "2026-12-20 4회차", "r20": "2026-12-20 5회차", "r21": "2026-12-20 6회차", "r22": "2026-12-20 7회차", "r23": "2026-12-20 8회차", "r24": "2026-12-20 9회차", "r25": "2026-12-26", "r26": "2026-12-27", "r27": "2026-12-27 2회차", "r28": "2026-12-27 3회차", "r29": "2026-12-28", "r30": "2026-12-28 2회차", "r31": "2026-12-29", "r32": "2026-12-29 2회차", "r33": "2026-12-30", "r34": "2026-12-30 2회차", "r35": "2026-12-31", "r36": "2026-12-31 2회차"}
CR = {"c1": "2026-12-18 1회차", "c2": "2026-12-18 2회차", "c3": "2026-12-19", "c4": "2026-12-19 2회차", "c5": "2026-12-19 3회차",
      "c6": "2026-12-19 4회차", "c7": "2026-12-19 5회차", "c8": "2026-12-19 6회차", "c9": "2026-12-19 7회차", "c10": "2026-12-19 8회차", "c11": "2026-12-19 9회차", "c12": "2026-12-19 10회차", "c13": "2026-12-19 11회차", "c14": "2026-12-20", "c15": "2026-12-20 2회차", "c16": "2026-12-20 3회차", "c17": "2026-12-20 4회차", "c18": "2026-12-20 5회차", "c19": "2026-12-20 6회차", "c20": "2026-12-20 7회차", "c21": "2026-12-20 8회차", "c22": "2026-12-20 9회차", "c23": "2026-12-26", "c24": "2026-12-27", "c25": "2026-12-27 2회차", "c26": "2026-12-27 3회차", "c27": "2026-12-28", "c28": "2026-12-28 2회차", "c29": "2026-12-29", "c30": "2026-12-29 2회차", "c31": "2026-12-30", "c32": "2026-12-30 2회차", "c33": "2026-12-31", "c34": "2026-12-31 2회차", "enrich": "2026-12-18 2회차(기존 글 다시 읽기)"}
DR = {"r1": "2026-12-18 2회차", "r2": "2026-12-19", "r3": "2026-12-19 2회차", "r4": "2026-12-19 3회차", "r5": "2026-12-19 4회차",
      "r6": "2026-12-19 5회차", "r7": "2026-12-19 6회차", "r8": "2026-12-19 7회차", "r9": "2026-12-19 8회차", "r10": "2026-12-19 9회차", "r11": "2026-12-19 10회차", "r12": "2026-12-19 11회차", "r13": "2026-12-20", "r14": "2026-12-20 2회차", "r15": "2026-12-20 3회차", "r16": "2026-12-20 4회차", "r17": "2026-12-20 5회차", "r18": "2026-12-20 6회차", "r19": "2026-12-20 7회차", "r20": "2026-12-20 8회차", "r21": "2026-12-20 9회차", "r22": "2026-12-26", "r23": "2026-12-27", "r24": "2026-12-27 2회차", "r25": "2026-12-27 3회차", "r26": "2026-12-28", "r27": "2026-12-28 2회차", "r28": "2026-12-29", "r29": "2026-12-29 2회차", "r30": "2026-12-30", "r31": "2026-12-30 2회차", "r32": "2026-12-31", "r33": "2026-12-31 2회차"}
m = os.path.join(raw, "master")
src = J(os.path.join(m, "sources.json"))["species"]; cat = J(os.path.join(m, "catch.json"))["records"]
tk = J(os.path.join(m, "tackle.json"))["species"]; dt = J(os.path.join(m, "data.json"))["sources"]; rl = J(os.path.join(m, "rules.json"))
types = collections.Counter(x["type"] for v in src.values() for x in v["sources"])
modes = collections.Counter(r.get("mode") or "모름" for r in cat)
TN = {"magazine": "잡지·신문 기사", "youtube": "유튜브 영상", "paper": "논문", "community": "커뮤니티 글", "official": "기관 자료"}
L = ["# 원본 보관 (study/raw)", "", "[← 정리 규칙](../md/dogam/rules.md)", "",
     "> 회차마다 조사한 결과를 **그대로** 보관하는 곳이에요. 여기 파일은 한 번 넣으면 고치거나 지우지 않아요.",
     "> 정리본(study/md, study/html)은 아래 **합본(master)** 으로 다시 만들어요. 정리하면서 뺀 줄이 있어도 원본에는 남아 있어요.", "",
     "## 지금까지 모은 것 (합본 기준)", "", "| 묶음 | 개수 | 나눔 |", "|---|---|---|",
     f"| 어종별 자료 | {sum(types.values())}개 | " + ", ".join(f"{TN.get(k,k)} {v}" for k, v in types.most_common()) + " |",
     f"| 어종별 팁 | {sum(len(v['tips']) for v in src.values())}줄 | 27어종 + 공통 |",
     f"| 조과 기록 (2022~2026) | {len(cat)}건 | " + ", ".join(f"{k} {v}" for k, v in modes.most_common()) + " |",
     f"| 채비·미끼 | {sum(len(s['items']) for s in tk)}항목 | 워킹 {sum(1 for s in tk for i in s['items'] if i.get('mode')=='워킹')}, 선상 {sum(1 for s in tk for i in s['items'] if i.get('mode')=='선상')} |",
     f"| 금어기·금지체장 | {len(rl['species'])}어종 | 공통 규정 {len(rl.get('common',{}))}가지, 근거 {sum(len(s['refs']) for s in rl['species']) + len(rl.get('common_refs',[]))}개 |",
     f"| 공공 데이터 출처 | {len(dt)}개 | |",
     f"| 어종도감 쪽 | 27쪽 | 명세 표 + 규정 + 채비 + 팁 |", "",
     "## 원본 목록", "", "| 폴더·파일 | 회차 | 내용 | 개수 |", "|---|---|---|---|"]
for f in sorted(glob.glob(os.path.join(raw, "*", "**", "*.json"), recursive=True)):
    rel = os.path.relpath(f, raw)
    parts = rel.split(os.sep)
    if parts[0] == "master": continue
    if parts[0] == "sources": lab = SR.get(parts[1], "")
    elif parts[0] == "catch": lab = CR.get(parts[1], "")
    elif parts[0] == "dogam":
        k = os.path.basename(f).rsplit("_", 1)[-1].replace(".json", "")
        lab = DR.get(k, "")
    else: lab = "초기 합본"
    n, what = count(f)
    L.append(f"| {rel} | {lab} | {what} | {n} |")
L += ["", "## 합본 (master)", "", "원본을 모두 합친 지금 상태예요. 매 회차 새로 덮어써요(원본에서 다시 만들 수 있어요).", "",
      "- master/sources.json · catch.json · rules.json · tackle.json · data.json · dogam_history.json", ""]
open(os.path.join(raw, "README.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("ok")
