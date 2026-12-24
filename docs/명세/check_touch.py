"""R-12 시험: measure_touch.py가 만든 touch.json을 읽어, 48을 보장하기로 한 단추가 48 이상인지 + 어떤 요소도 44 미만이 아닌지 확인한다.
실행: PYTHONUTF8=1 python docs/명세/measure_touch.py && python docs/명세/check_touch.py"""
import json, pathlib, sys
t = json.loads((pathlib.Path(__file__).parent / "touch.json").read_text(encoding="utf-8"))
MUST48 = {"locBtn", "layersBtn", "mapFavBtn", "planBtn", "setBtn", "todayWeek", "todayOpenMap", "todayPlan", "fcClose", "fcStar", "fcGraph", "fcNav", "fcSetToday", "undo"}
# 켜고 끄는 칸은 measure_touch.py가 실제로 눌리는 줄 전체(label)를 잰다
bad = []
for code, v in t.items():
    for e in v["els"]:
        i, lab, w, h, ty = e
        if i in MUST48 and (w < 48 or h < 48): bad.append(f"{code} {i} {lab} {w}x{h} (<48)")
        elif (w < 44 or h < 44): bad.append(f"{code} {i} {lab} {w}x{h} (<44)")
print("\n".join(bad) or "모두 통과", f"\n실패 {len(bad)}")
sys.exit(1 if bad else 0)
