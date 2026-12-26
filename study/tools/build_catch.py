"""조과 현황 원본(JSON)에서 study/md/catch, study/html/catch 파일을 만든다.
사용: python3 -I build_catch.py <catch_dir> <master.json> <repo_root> <round_label>
catch_dir의 *.json(records)을 master에 합치고(같은 어종+주소는 건너뜀), master로 문서를 다시 만든다.
틀(2026-12-18 사용자 지시): 어종마다 ①워킹/선상별 조건(달·물때·수온·시간대·날씨·바람·파도·물색·수심·방법·채비·미끼)
②지역(도→시군)·구체적 위치 ③연도별 기록. 그리고 지역별 보기(도마다 한 쪽). 기록에 없는 조건은 '기록 없음'."""
import json, sys, os, glob, html, collections, re

catch_dir, master_path, repo, today = sys.argv[1:5]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "build_study.py"), encoding="utf-8").read()
ns = {}
exec(src[src.index("ORDER = ["):src.index("def slug")], ns)
c0 = src.index('CSS = """'); c1 = src.index('"""', c0 + 9) + 3
exec(src[c0:c1], ns)
ORDER, ROMA, CSS = ns["ORDER"][:-1], ns["ROMA"], ns["CSS"]
CSS += ("table{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0 14px}"
        "th,td{border:1px solid #ccd;padding:5px 6px;text-align:left;vertical-align:top}th{background:#eef2f7;white-space:nowrap}"
        ".none{color:#888}.pill{display:inline-block;border:1px solid #9ab;border-radius:10px;padding:0 6px;font-size:12px;margin-right:4px}")
GROUPS = [(g, [n for n in names if n in ORDER]) for g, names in ns["GROUPS"] if g != "공통"]

FIELDS = ("species","date","region","spot","method","tide","temp","result","bait","site","url","checked",
          "mode","place_type","time","weather","wind","wave","water","depth","rig","size")
WALK = {"갯바위","방파제","해변·백사장","테트라포드","항·포구"}

def guess_mode(r):
    pt, meth = r.get("place_type",""), r.get("method","")
    if pt == "선상" or "선상" in meth or "배낚시" in meth or "sunsang24" in r["url"]:
        return "선상"
    if pt in WALK or any(w in meth for w in ("갯바위","방파제","연안","워킹","원투","테트라")):
        return "워킹"
    return ""

master = json.load(open(master_path, encoding="utf-8")) if os.path.exists(master_path) else {"records": [], "log": []}
NAME_FIX = {"도다리·가자미": "도다리·가자미·참가자미", "도다리": "도다리·가자미·참가자미", "가자미": "도다리·가자미·참가자미", "우럭": "우럭(조피볼락)", "망둥어": "망둥어(문절망둑)", "숭어": "숭어·가숭어", "노래미": "노래미·쥐노래미"}  # 원본 이름이 조금 다를 때 맞춤(원본 파일은 그대로 둠)
have = {(r["species"], r["url"], r.get("region", ""), r.get("spot", "")) for r in master["records"]}  # 한 기사에 여러 지역이 있으면 지역마다 따로 둠
added = collections.Counter()
for f in sorted(glob.glob(os.path.join(catch_dir, "*.json"))):
    data = json.load(open(f, encoding="utf-8"))
    if "records" not in data:
        continue
    for r in data["records"]:
        r["species"] = NAME_FIX.get(r["species"], r["species"])
        if r["species"] not in ORDER:
            raise SystemExit("알 수 없는 어종 이름: " + r["species"])
        if not r.get("url", "").startswith("http") or not r.get("date", "")[:4].isdigit():
            continue
        if r["date"][:4] < "2022":
            continue
        k = (r["species"], r["url"], r.get("region", ""), r.get("spot", ""))
        if k in have:
            continue
        have.add(k)
        r = {key: str(r.get(key) or "").strip() for key in FIELDS}
        if not r["mode"]:
            r["mode"] = guess_mode(r)
        r["added"] = today
        master["records"].append(r)
        added[r["species"]] += 1
for r in master["records"]:
    for k in FIELDS:
        r.setdefault(k, "")
if added:
    master["log"].append({"date": today, "added": dict(added)})
json.dump(master, open(master_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

PROV = {"부산":"busan","울산":"ulsan","경남":"gyeongnam","경북":"gyeongbuk","강원":"gangwon","전남":"jeonnam",
        "전북":"jeonbuk","충남":"chungnam","인천":"incheon","경기":"gyeonggi","제주":"jeju"}
SEA = {"부산":"남해","울산":"동해","경남":"남해","경북":"동해","강원":"동해","전남":"남해","전북":"서해","충남":"서해",
       "인천":"서해","경기":"서해","제주":"제주"}
def prov(r):
    p = r["region"].split()[0] if r["region"] else ""
    return p if p in PROV else "기타"
CITY_FIX = {("제주", "제주"): "제주시", ("제주", "추자도"): "제주시", ("제주", "추자"): "제주시"}
def city(r):
    parts = r["region"].split()
    c = " ".join(parts[1:]) if len(parts) > 1 else "시군 모름"
    return CITY_FIX.get((parts[0] if parts else "", c), c)

mdir = os.path.join(repo, "study", "md", "catch"); hdir = os.path.join(repo, "study", "html", "catch")
for d in (mdir, hdir, os.path.join(mdir, "region"), os.path.join(hdir, "region")):
    os.makedirs(d, exist_ok=True)
by = collections.defaultdict(list)
for r in master["records"]:
    by[r["species"]].append(r)
NOTE = ("공개된 조황·조행 글을 모은 것이에요. 조과·조건은 글쓴이가 적은 그대로이고 확인된 기록이 아니에요. "
        "글쓴이 닉네임·연락처는 옮기지 않았어요. 글에 없는 조건은 '기록 없음'으로 두었어요.")
T = lambda v: str(v).replace("~", "\\~").replace("|", "/").replace("\n", " ")
e = html.escape

def month_of(r):
    m = r["date"][5:7]
    return int(m) if m.isdigit() else None

# 조건 칸: (이름, 값을 꺼내는 함수)
COND = [
    ("달", lambda r: f"{month_of(r)}월" if month_of(r) else ""),
    ("물때", lambda r: r["tide"]),
    ("수온", lambda r: r["temp"]),
    ("시간대", lambda r: r["time"]),
    ("날씨", lambda r: r["weather"]),
    ("바람", lambda r: r["wind"]),
    ("파도·너울", lambda r: r["wave"]),
    ("물색·조류", lambda r: r["water"]),
    ("수심", lambda r: r["depth"]),
    ("자리", lambda r: r["place_type"]),
    ("낚시 방법", lambda r: r["method"]),
    ("채비", lambda r: r["rig"]),
    ("미끼·루어", lambda r: r["bait"]),
]
def cond_rows(rs):
    out = []
    for name, f in COND:
        vals = [f(r) for r in rs]
        c = collections.Counter(v for v in vals if v)
        n = sum(c.values())
        if not c:
            out.append((name, "", 0, len(rs)))
            continue
        if name == "달":
            txt = ", ".join(f"{k} {v}" for k, v in sorted(c.items(), key=lambda kv: int(kv[0][:-1])))
        else:
            txt = ", ".join(f"{k} ({v})" if v > 1 else k for k, v in c.most_common(8))
            if len(c) > 8:
                txt += f" 외 {len(c) - 8}가지"
        out.append((name, txt, n, len(rs)))
    return out

def where(r):
    return " ".join(x for x in (r["region"], r["spot"]) if x)

def facts(r):
    pairs = [("방법", r["method"]), ("자리", r["place_type"]), ("물때", r["tide"]), ("수온", r["temp"]),
             ("시간", r["time"]), ("날씨", r["weather"]), ("바람", r["wind"]), ("파도", r["wave"]),
             ("물색", r["water"]), ("수심", r["depth"]), ("채비", r["rig"]), ("미끼", r["bait"])]
    return [(k, v) for k, v in pairs if v]

def page(title, body):
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><style>{CSS}</style></head><body>{body}</body></html>\n')

def cond_block(rs, L, B, label):
    L += [f"### {label} 조건 ({len(rs)}건)", "", "| 조건 | 글에 적힌 값 (건수) | 적힌 글 |", "|---|---|---|"]
    B.append(f"<h3>{e(label)} 조건 ({len(rs)}건)</h3><table><tr><th>조건</th><th>글에 적힌 값 (건수)</th><th>적힌 글</th></tr>")
    for name, txt, n, tot in cond_rows(rs):
        L.append(f"| {name} | {T(txt) if txt else '기록 없음'} | {n}/{tot} |")
        B.append(f"<tr><th>{e(name)}</th><td>{e(txt) if txt else '<span class=none>기록 없음</span>'}</td><td>{n}/{tot}</td></tr>")
    L.append(""); B.append("</table>")

def place_block(rs, L, B, link_prefix):
    L += ["## 잡히는 지역과 위치", "", "| 바다 | 지역 | 위치 (글에 적힌 곳) | 워킹/선상 | 글 |", "|---|---|---|---|---|"]
    B.append("<h2>잡히는 지역과 위치</h2><table><tr><th>지역</th><th>위치 (글에 적힌 곳)</th><th>글</th></tr>")
    grp = collections.defaultdict(list)
    for r in rs:
        grp[(prov(r), city(r))].append(r)
    for (p, c), g in sorted(grp.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        spots = collections.Counter(r["spot"] for r in g if r["spot"])
        sp = ", ".join(f"{k} ({v})" if v > 1 else k for k, v in spots.most_common(10)) or "위치 기록 없음"
        modes = collections.Counter(r["mode"] or "모름" for r in g)
        md = ", ".join(f"{k} {v}" for k, v in modes.most_common())
        sea = SEA.get(p, "")
        L.append(f"| {sea} | [{p}]({link_prefix}{PROV.get(p,'etc')}.md) {c} | {T(sp)} | {md} | {len(g)} |")
        B.append(f'<tr><td><a href="region/{PROV.get(p,"etc")}.html">{e(p)}</a> {e(c)}<br><span class="meta">{e(sea)} · {e(md)}</span></td>'
                 f'<td>{e(sp)}</td><td>{len(g)}</td></tr>')
    L.append(""); B.append("</table>")

def record_cards(rs, L, B, show_species=False):
    for y in sorted({r["date"][:4] for r in rs}, reverse=True):
        yr = [r for r in rs if r["date"][:4] == y]
        L += [f"### {y}년 ({len(yr)})", ""]
        B.append(f"<h3>{y}년 ({len(yr)})</h3>")
        for r in yr:
            snip = " (제목만 봄)" if r["checked"] == "snippet" else ""
            head = (r["species"] + " · " if show_species else "") + r["date"] + " · " + (where(r) or "장소 모름")
            fx = " · ".join(f"{k} {v}" for k, v in facts(r))
            L.append(f"- **{T(head)}**{' · ' + r['mode'] if r['mode'] else ''} — {T(r['result'])}"
                     + (f"<br>{T(fx)}" if fx else "") + f" · [{T(r['site'] or '원문')}]({r['url']}){snip}")
            new = ' <span class="tag">새로 추가</span>' if r["added"] == today else ""
            pill = f'<span class="pill">{e(r["mode"])}</span>' if r["mode"] else ""
            B.append(f'<div class="src">{pill}<b>{e(head)}</b>{new}<div>{e(r["result"])}</div>'
                     + (f'<div class="meta">{e(fx)}</div>' if fx else "")
                     + f'<div class="meta"><a href="{e(r["url"], quote=True)}" target="_blank" rel="noopener">{e(r["site"] or "원문")}</a>{e(snip)}</div></div>')
        L.append("")

for name in ORDER:
    rs = sorted(by.get(name, []), key=lambda r: r["date"], reverse=True)
    s = ROMA[name]
    L = [f"# {name} 조과 현황 (2022~2026)", "", f"[← 조과 현황 목록](README.md) · [어종도감]({'../dogam/' + s + '.md'})", "", f"> {NOTE}", ""]
    B = [f'<p class="nav"><a href="index.html">← 조과 현황 목록</a> · <a href="../dogam/{s}.html">어종도감</a></p><h1>{e(name)} 조과 현황</h1>',
         f'<p class="note">{e(NOTE)}</p>']
    if not rs:
        L.append("아직 모은 글이 없어요."); B.append("<p>아직 모은 글이 없어요.</p>")
    else:
        years = collections.Counter(r["date"][:4] for r in rs)
        modes = collections.Counter(r["mode"] or "모름" for r in rs)
        seas = collections.Counter(SEA.get(prov(r), "기타") for r in rs)
        summ = [("모은 글", f"{len(rs)}건 · " + ", ".join(f"{y}년 {years[y]}" for y in sorted(years))),
                ("워킹/선상", ", ".join(f"{k} {v}" for k, v in modes.most_common())),
                ("바다", ", ".join(f"{k} {v}" for k, v in seas.most_common()))]
        L += ["## 한눈에 보기", ""] + [f"- **{k}:** {v}" for k, v in summ] + [""]
        B.append("<h2>한눈에 보기</h2><ul>" + "".join(f"<li><b>{e(k)}:</b> {e(v)}</li>" for k, v in summ) + "</ul>")
        L += ["## 낚을 수 있는 조건", "", "글에 적힌 조건을 모아 센 것이에요. '적힌 글'은 그 조건이 적힌 글 수 / 전체 글 수예요.", ""]
        B.append("<h2>낚을 수 있는 조건</h2><p class=meta>글에 적힌 조건을 모아 센 것이에요. '적힌 글'은 그 조건이 적힌 글 수 / 전체 글 수예요.</p>")
        for label in ("워킹", "선상"):
            sub = [r for r in rs if r["mode"] == label]
            if sub:
                cond_block(sub, L, B, label)
        other = [r for r in rs if not r["mode"]]
        if other:
            cond_block(other, L, B, "워킹/선상 모름")
        place_block(rs, L, B, "region/")
        L += ["## 기록", ""]; B.append("<h2>기록</h2>")
        record_cards(rs, L, B)
    open(os.path.join(mdir, s + ".md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    open(os.path.join(hdir, s + ".html"), "w", encoding="utf-8").write(page(f"{name} 조과 현황", "".join(B)))

# 지역별 보기
byprov = collections.defaultdict(list)
for r in master["records"]:
    byprov[prov(r)].append(r)
for p in list(PROV) + ["기타"]:
    rs = sorted(byprov.get(p, []), key=lambda r: r["date"], reverse=True)
    ps = PROV.get(p, "etc")
    L = [f"# {p} 조과 현황 (지역별 보기)", "", "[← 조과 현황 목록](../README.md)", "", f"> {NOTE}", ""]
    B = [f'<p class="nav"><a href="../index.html">← 조과 현황 목록</a></p><h1>{e(p)} 조과 현황</h1><p class="note">{e(NOTE)}</p>']
    if not rs:
        L.append("아직 모은 글이 없어요."); B.append("<p>아직 모은 글이 없어요.</p>")
    for c in sorted({city(r) for r in rs}, key=lambda c: -sum(1 for r in rs if city(r) == c)):
        cr = [r for r in rs if city(r) == c]
        L += [f"## {p} {c} ({len(cr)}건)", "", "| 어종 | 위치 (글에 적힌 곳) | 워킹/선상 | 달 | 물때 |", "|---|---|---|---|---|"]
        B.append(f"<h2>{e(p)} {e(c)} ({len(cr)}건)</h2><table><tr><th>어종</th><th>위치</th><th>조건</th></tr>")
        for sp in ORDER:
            g = [r for r in cr if r["species"] == sp]
            if not g:
                continue
            spots = ", ".join(k for k, _ in collections.Counter(r["spot"] for r in g if r["spot"]).most_common(6)) or "위치 기록 없음"
            md = ", ".join(f"{k} {v}" for k, v in collections.Counter(r["mode"] or "모름" for r in g).most_common())
            mo = ", ".join(f"{m}월" for m in sorted({month_of(r) for r in g if month_of(r)}))
            ti = ", ".join(k for k, _ in collections.Counter(r["tide"] for r in g if r["tide"]).most_common(4)) or "기록 없음"
            L.append(f"| [{sp}](../{ROMA[sp]}.md) {len(g)} | {T(spots)} | {md} | {mo} | {T(ti)} |")
            B.append(f'<tr><td><a href="../{ROMA[sp]}.html">{e(sp)}</a> {len(g)}</td><td>{e(spots)}</td>'
                     f'<td>{e(md)}<br>{e(mo)}<br>물때 {e(ti)}</td></tr>')
        L.append(""); B.append("</table>")
    if rs:
        L += ["## 기록", ""]; B.append("<h2>기록</h2>")
        record_cards(rs, L, B, show_species=True)
    open(os.path.join(mdir, "region", ps + ".md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    open(os.path.join(hdir, "region", ps + ".html"), "w", encoding="utf-8").write(page(f"{p} 조과 현황", "".join(B)))

total = len(master["records"])
modes = collections.Counter(r["mode"] or "모름" for r in master["records"])
ML = ["# 어종별 조과 현황 (2022~2026)", "", f"> {NOTE}", "",
      f"지금 모은 글 {total}개 ({', '.join(f'{k} {v}' for k, v in modes.most_common())}) · 마지막 갱신 {today}", "",
      "어종 쪽마다 **낚을 수 있는 조건**(워킹·선상 따로), **잡히는 지역과 위치**, **연도별 기록**이 있어요. [정리 규칙](../dogam/rules.md)", ""]
HB = ['<p class="nav"><a href="../../index.html">← 공부 자료</a></p><h1>어종별 조과 현황 (2022~2026)</h1>',
      f'<p class="note">{e(NOTE)}</p><p class="meta">지금 모은 글 {total}개 ({e(", ".join(f"{k} {v}" for k, v in modes.most_common()))}) · 마지막 갱신 {e(today)}</p>',
      '<p>어종 쪽마다 <b>낚을 수 있는 조건</b>(워킹·선상 따로), <b>잡히는 지역과 위치</b>, <b>연도별 기록</b>이 있어요. <a href="../dogam/rules.html">정리 규칙</a></p>']
ML += ["## 지역별 보기", ""]; HB.append("<h2>지역별 보기</h2><ul>")
for p in list(PROV) + ["기타"]:
    c = len(byprov.get(p, []))
    if c or p != "기타":
        ML.append(f"- [{p}](region/{PROV.get(p,'etc')}.md) ({SEA.get(p,'')}) · {c}개")
        HB.append(f'<li><a href="region/{PROV.get(p,"etc")}.html">{e(p)}</a> <span class="meta">{e(SEA.get(p,""))}</span> · {c}개</li>')
ML.append(""); HB.append("</ul>")
for g, names in GROUPS:
    ML += [f"## {g}", ""]; HB.append(f"<h2>{e(g)}</h2><ul>")
    for n in names:
        rs = by.get(n, [])
        md = collections.Counter(r["mode"] for r in rs if r["mode"])
        extra = f" (워킹 {md['워킹']} · 선상 {md['선상']})" if rs else ""
        ML.append(f"- [{n}]({ROMA[n]}.md) · {len(rs)}개{extra}"); HB.append(f'<li><a href="{ROMA[n]}.html">{e(n)}</a> · {len(rs)}개{e(extra)}</li>')
    ML.append(""); HB.append("</ul>")
ML += ["## 회차 기록", ""]; HB.append("<h2>회차 기록</h2><ul>")
for ent in reversed(master["log"]):
    n = sum(ent["added"].values())
    txt = ent.get("note") or f"새 글 {n}개"
    ML.append(f"- {ent['date']}: {txt}"); HB.append(f"<li>{e(ent['date'])}: {e(txt)}</li>")
HB.append("</ul>")
open(os.path.join(mdir, "README.md"), "w", encoding="utf-8").write("\n".join(ML) + "\n")
open(os.path.join(hdir, "index.html"), "w", encoding="utf-8").write(page("어종별 조과 현황", "".join(HB)))
print("added", sum(added.values()), "total", total, dict(modes))
