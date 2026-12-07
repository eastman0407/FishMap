# -*- coding: utf-8 -*-
"""`.qa/emu-out/*.json` 을 모아 비교 표로 찍는다."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_paths import QA_DIR

OUT = QA_DIR / "emu-out"
LABEL = {"ga": "가 (1.0/끔/보통)", "na": "나 (1.0/켬/보통)",
         "da": "다 (1.0/켬/큰글씨)", "ra": "라 (1.3/켬/큰글씨)",
         "desk-m": "데스크톱 (보통)", "desk-l": "데스크톱 (큰글씨)"}
ORDER = ["desk-m", "ga", "na", "desk-l", "da", "ra"]
WATCH = ["#nowCard", "#wtChip", "#windChip", "#dataModeBadge"]


def load(name, stage):
    f = OUT / f"{name}.{stage}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def row(v):
    return " | ".join(str(x) for x in v)


def main():
    have = [n for n in ORDER if (OUT / f"{n}.card.json").is_file()]
    if not have:
        raise SystemExit(f"{OUT} 에 보고가 없습니다.")

    print("## 화면 · 글자 기본값\n")
    print("| 경우 | CSS 픽셀 | dpr | --fs | html 글자 | 14px 글 폭 | 14px 굵게 폭 | 21px 글 폭 | 글꼴 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for n in have:
        r = load(n, "card")
        e, p = r["env"], r["probe"]
        print(row([f"| {LABEL.get(n, n)}", f"{e['innerWidth']}x{e['innerHeight']}", e["dpr"],
                   e["fsVar"], e["htmlFontSize"], p["p400"]["w"], p["p700"]["w"],
                   p["p21"]["w"], p["p400"]["family"] + " |"]))

    print("\n## 지금 카드와 칩\n")
    print("| 경우 | 단계 | " + " | ".join(WATCH) + " | 잘림 수 |")
    print("|---|---|" + "---|" * (len(WATCH) + 1))
    for n in have:
        for stage in ("card", "pin"):
            r = load(n, stage)
            if not r:
                continue
            cells = []
            for w in WATCH:
                v = r["watch"].get(w)
                cells.append(f"{v['offsetH']}px / 글 {v['fontSize']}px" if v and v["shown"] else "—")
            print(row([f"| {LABEL.get(n, n)}", stage] + cells + [str(len(r["clipped"])) + " |"]))

    print("\n## 잘리거나 칸 밖으로 나간 것\n")
    for n in have:
        for stage in ("card", "pin"):
            r = load(n, stage)
            if not r:
                continue
            print(f"\n### {LABEL.get(n, n)} — {stage}  ({len(r['clipped'])}곳)")
            for c in r["clipped"]:
                by = f" (자르는 칸 `{c['by']}`)" if c.get("by") and c["by"] != c["el"] else ""
                print(f"- `{c['el']}` {'/'.join(c['kinds'])}{by} "
                      f"넘침 가로 {c.get('overX', 0)}px 세로 {c.get('overY', 0)}px "
                      f"· 글 {c['fontSize']}px · “{c['text']}”")
            if r.get("pointMetrics"):
                for c in r["pointMetrics"]:
                    over = c["sh"] - c["ch"]
                    print(f"  - .pointMetric 값글 {c['valueFontSize']}px "
                          f"({c['valueCw']}→{c['valueSw']}px) 세로넘침 {over}px · \u201c{c['text']}\u201d")

    print("\n## 답\n")

    def R(n, stage="card"):
        return load(n, stage)

    def nc(n, stage="card"):
        r = R(n, stage)
        v = r["watch"].get("#nowCard") if r else None
        return v["offsetH"] if v else None

    def pw(n, which="p400", key="w"):
        r = R(n)
        return r["probe"][which][key] if r else None

    ga, na, da, ra, dm, dl = "ga", "na", "da", "ra", "desk-m", "desk-l"

    if R(ga) and R(ra):
        f0, f1 = pw(ga, "p400", "fontSize"), pw(ra, "p400", "fontSize")
        w0, w1 = pw(ga), pw(ra)
        print("**1) setTextZoom 을 안 건드려 OS 배율이 곱해지는가**\n")
        print(f"- 14px 로 적은 글의 실제 글자 크기: 가 {f0}px → 라 {f1}px = **{round(f1 / f0, 3)}배**")
        print(f"- 같은 글의 폭: {w0}px → {w1}px = {round(w1 / w0, 3)}배")
        print(f"- 지금 카드 높이: 가 {nc(ga)}px → 라 {nc(ra)}px")
        if R(da):
            fd = pw(da, "p400", "fontSize")
            print(f"- 앱 큰글씨만(다) {fd}px → 거기에 OS 1.3 을 더한 라 {f1}px = {round(f1 / fd, 3)}배")
    if R(ga) and R(na):
        w0, w1 = pw(ga), pw(na)
        b0, b1 = pw(ga, "p700"), pw(na, "p700")
        print("\n**2) 글자 굵게가 폭을 얼마나 넓히는가**\n")
        print(f"- 같은 글(굵기 400) 폭: {w0}px → {w1}px = **{round((w1 / w0 - 1) * 100, 1)}%**")
        print(f"- 같은 글(굵기 700) 폭: {b0}px → {b1}px = {round((b1 / b0 - 1) * 100, 1)}%")
        print(f"- 지금 카드 높이: {nc(ga)}px → {nc(na)}px · 잘린 곳 "
              f"{len(R(ga)['clipped'])} → {len(R(na)['clipped'])}곳")
    if R(dm) and R(ga):
        print("\n**3) 데스크톱 측정이 얼마나 낙관적인가**\n")
        for d, e, tag in ((dm, ga, "보통"), (dl, da, "큰글씨")):
            if not (R(d) and R(e)):
                continue
            for stage in ("card", "pin"):
                rd, re_ = R(d, stage), R(e, stage)
                if not (rd and re_):
                    continue
                print(f"- {tag} / {stage}: 지금 카드 {nc(d, stage)}px vs {nc(e, stage)}px, "
                      f"잘린 곳 {len(rd['clipped'])}곳 vs {len(re_['clipped'])}곳")
        print(f"- 화면 폭: 데스크톱 {R(dm)['env']['innerWidth']}px vs 에뮬 {R(ga)['env']['innerWidth']}px")


if __name__ == "__main__":
    main()
