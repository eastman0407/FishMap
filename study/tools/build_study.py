"""어종별 자료 원본(JSON)에서 study/md, study/html 파일을 만든다.
사용: python3 -I build_study.py <research_dir> <master.json> <repo_root> <round_date>
research_dir의 새 결과를 master에 합치고(같은 주소는 건너뜀), master로 문서를 다시 만든다."""
import json, sys, os, glob, html, re

research_dir, master_path, repo, today = sys.argv[1:5]

ORDER = ["감성돔","참돔","벵에돔","볼락","우럭(조피볼락)","노래미·쥐노래미","망상어",
         "갑오징어","무늬오징어","한치","호래기","주꾸미","문어",
         "갈치","삼치","고등어","전갱이","학공치","전어","숭어·가숭어",
         "광어","도다리·가자미·참가자미","붕장어","성대","망둥어(문절망둑)","임연수어","도루묵",
         "물때·조류·포인트 공통"]
GROUPS = [("돔·볼락류", ORDER[0:7]), ("오징어·문어", ORDER[7:13]),
          ("회유어·표층어", ORDER[13:20]), ("바닥고기·기타", ORDER[20:27]),
          ("공통", ORDER[27:28])]
TYPES = [("youtube","유튜브 강의·영상"),("paper","논문·연구"),("magazine","잡지·신문 기사"),
         ("community","커뮤니티·블로그"),("official","기관·법령 자료")]
TL = dict(TYPES)

ROMA = {"감성돔":"gamseongdom","참돔":"chamdom","벵에돔":"bengedom","볼락":"bollak","우럭(조피볼락)":"ureok",
 "노래미·쥐노래미":"noraemi","망상어":"mangsangeo","갑오징어":"gabojingeo","무늬오징어":"munuiojingeo","한치":"hanchi",
 "호래기":"horaegi","주꾸미":"jukkumi","문어":"muneo","갈치":"galchi","삼치":"samchi","고등어":"godeungeo","전갱이":"jeongaengi",
 "학공치":"hakgongchi","전어":"jeoneo","숭어·가숭어":"sungeo","광어":"gwangeo","도다리·가자미·참가자미":"dodari",
 "붕장어":"bungjangeo","성대":"seongdae","망둥어(문절망둑)":"mangdungeo","임연수어":"imyeonsueo","도루묵":"dorumuk",
 "물때·조류·포인트 공통":"tide-common"}
def slug(name):
    return ROMA[name]

# 1) 합치기
if os.path.exists(master_path):
    master = json.load(open(master_path, encoding="utf-8"))
else:
    master = {"species": {}, "log": []}
added = {}
for f in sorted(glob.glob(os.path.join(research_dir, "*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    for sp in d["species"]:
        name = sp["name"]
        if name not in ORDER:
            raise SystemExit("알 수 없는 어종 이름: " + name)
        m = master["species"].setdefault(name, {"aliases": [], "tips": [], "sources": []})
        for a in sp.get("aliases", []):
            if a not in m["aliases"]:
                m["aliases"].append(a)
        have = {x["url"] for x in m["sources"]}
        idx_map = {}
        for i, x in enumerate(sp["sources"]):
            if x["url"] in have:
                idx_map[i] = next(j for j, y in enumerate(m["sources"]) if y["url"] == x["url"])
                continue
            x = dict(x); x["added"] = today
            m["sources"].append(x); have.add(x["url"])
            idx_map[i] = len(m["sources"]) - 1
            added[name] = added.get(name, 0) + 1
        for t in sp.get("tips", []):
            text = t["text"]
            if any(tt["text"] == text for tt in m["tips"]):
                continue
            m["tips"].append({"text": text, "refs": [idx_map[r] for r in t["refs"] if r in idx_map], "added": today})
if added:
    master["log"].append({"date": today, "added": added})
json.dump(master, open(master_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 2) 문서 만들기
mdir = os.path.join(repo, "study", "md", "fish")
hdir = os.path.join(repo, "study", "html", "fish")
os.makedirs(mdir, exist_ok=True); os.makedirs(hdir, exist_ok=True)

NOTE = ("금어기·포획 금지 크기는 조사할 때 법령 원문(수산자원관리법 시행령 별표, 2024.6.4 개정본)에서 "
        "확인한 것만 적었어요. 법은 바뀔 수 있으니 출조 전에 해양수산부 최신 공지를 한 번 더 보세요.")
SNIP = "검색 결과 제목만 보고 적음"

def md_species(name, m):
    T = lambda v: v.replace("~", "\\~")
    L = [f"# {name}", ""]
    if m["aliases"]:
        L += ["다른 이름: " + ", ".join(m["aliases"]), ""]
    L += [f"[← 어종 목록](README.md)", ""]
    if m["tips"]:
        L += ["## 한눈에 보는 요령 (철·물때·포인트·채비)", ""]
        for t in m["tips"]:
            refs = ", ".join(f"[{r+1}](#자료-{r+1})" for r in t["refs"])
            L.append(f"- {T(t['text'])}" + (f" (근거 {refs})" if refs else ""))
        L += ["", f"> {NOTE}", ""]
    L += ["## 자료 목록", ""]
    for key, label in TYPES:
        items = [(i, x) for i, x in enumerate(m["sources"]) if x["type"] == key]
        if not items:
            continue
        L += [f"### {label}", ""]
        for i, x in items:
            L.append(f'<a id="자료-{i+1}"></a>')
            if x.get("excluded"):
                L.append(f"**{i+1}. {T(x['title'])}** (링크 뺌: {x['excluded']})  ")
            else:
                L.append(f"**{i+1}. [{T(x['title'])}]({x['url']})**  ")
            extra = f" · {SNIP}" if x.get("checked") == "snippet" else ""
            L.append(f"{T(x['maker'])} · 추가 {x['added']}{extra}  ")
            L.append(T(x["summary"]))
            L.append("")
    return "\n".join(L)

CSS = """body{font-family:-apple-system,'Apple SD Gothic Neo','Noto Sans KR',sans-serif;margin:0;padding:16px;line-height:1.65;font-size:17px;color:#1b1f24;background:#fff;max-width:760px;margin:auto}
h1{font-size:1.5em;margin:.2em 0}h2{font-size:1.2em;margin-top:1.6em;border-bottom:2px solid #d0d7de;padding-bottom:4px}h3{font-size:1.05em;margin-top:1.3em;color:#0b5394}
a{color:#0b62c4}ul{padding-left:1.2em}li{margin:.4em 0}.src{padding:10px 12px;margin:10px 0;border:1px solid #d0d7de;border-radius:10px}
.meta{font-size:.85em;color:#57606a}.note{background:#fff8c5;border-radius:8px;padding:10px 12px;font-size:.92em}.nav{font-size:.95em}
.grid a{display:inline-block;margin:4px 6px 4px 0;padding:8px 12px;border:1px solid #d0d7de;border-radius:18px;text-decoration:none}
.tag{font-size:.75em;padding:1px 6px;border-radius:8px;background:#ddf4ff;color:#0b5394}
@media (prefers-color-scheme:dark){body{background:#0d1117;color:#e6edf3}.src,.grid a{border-color:#30363d}h2{border-color:#30363d}h3{color:#79c0ff}a{color:#58a6ff}.meta{color:#8b949e}.note{background:#3b2e00}.tag{background:#0c2d6b;color:#cae8ff}}"""

def page(title, body):
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{CSS}</style></head><body>{body}</body></html>\n')

def h_species(name, m):
    e = html.escape
    B = [f'<p class="nav"><a href="index.html">← 어종 목록</a></p><h1>{e(name)}</h1>']
    if m["aliases"]:
        B.append(f'<p class="meta">다른 이름: {e(", ".join(m["aliases"]))}</p>')
    if m["tips"]:
        B.append("<h2>한눈에 보는 요령</h2><ul>")
        for t in m["tips"]:
            refs = ", ".join(f'<a href="#s{r+1}">{r+1}</a>' for r in t["refs"])
            B.append(f"<li>{e(t['text'])}" + (f' <span class="meta">(근거 {refs})</span>' if refs else "") + "</li>")
        B.append(f'</ul><p class="note">{e(NOTE)}</p>')
    B.append("<h2>자료 목록</h2>")
    for key, label in TYPES:
        items = [(i, x) for i, x in enumerate(m["sources"]) if x["type"] == key]
        if not items:
            continue
        B.append(f"<h3>{e(label)} ({len(items)})</h3>")
        for i, x in items:
            extra = f" · {SNIP}" if x.get("checked") == "snippet" else ""
            new = ' <span class="tag">새로 추가</span>' if x["added"] == today else ""
            head = (f'{e(x["title"])} <span class="meta">(링크 뺌: {e(x["excluded"])})</span>' if x.get("excluded")
                    else f'<a href="{e(x["url"], quote=True)}" target="_blank" rel="noopener">{e(x["title"])}</a>')
            B.append(f'<div class="src" id="s{i+1}"><b>{i+1}. {head}</b>{new}'
                     f'<div class="meta">{e(x["maker"])} · 추가 {e(x["added"])}{e(extra)}</div><div>{e(x["summary"])}</div></div>')
    return page(name, "".join(B))

sp = master["species"]
total = sum(len(v["sources"]) for v in sp.values())
for name in ORDER:
    if name not in sp:
        continue
    open(os.path.join(mdir, slug(name) + ".md"), "w", encoding="utf-8").write(md_species(name, sp[name]) + "\n")
    open(os.path.join(hdir, slug(name) + ".html"), "w", encoding="utf-8").write(h_species(name, sp[name]))

INTRO = ("바다흐름지도 앱이 다루는 어종마다 공부할 자료(유튜브 강의, 논문, 잡지·신문 기사, 커뮤니티 글, 기관 자료)와 "
         "잘 잡히는 철·물때·포인트·채비 요령을 모았어요. 어종 목록은 앱의 낚시 포인트 자료(`fishing-spots.json`)에 나오는 이름에서 가져왔어요. "
         "12월 31일까지 매일 새 자료를 더해요.")
ML = ["# 어종별 낚시 자료", "", INTRO, "", f"지금 {len(sp)}개 항목, 자료 {total}개 · 마지막 갱신 {today}", "",
      "- 유튜브 영상은 사이트를 직접 열지 못해 검색 결과 제목만 보고 적은 것이 많아요. 그런 자료엔 '검색 결과 제목만 보고 적음'이라고 표시했어요.",
      "- 금어기·포획 금지 크기는 각 어종 '요령'에 있어요. 출조 전 최신 공지를 다시 확인하세요.", ""]
HB = [f"<h1>어종별 낚시 자료</h1><p>{html.escape(INTRO).replace('`','')}</p>",
      f'<p class="meta">지금 {len(sp)}개 항목, 자료 {total}개 · 마지막 갱신 {today} · <a href="updates.html">업데이트 기록</a></p>']
for g, names in GROUPS:
    ML += [f"## {g}", ""]
    HB.append(f'<h2>{html.escape(g)}</h2><div class="grid">')
    for n in names:
        if n in sp:
            c = len(sp[n]["sources"])
            ML.append(f"- [{n}]({slug(n)}.md) · 자료 {c}개")
            HB.append(f'<a href="{slug(n)}.html">{html.escape(n)} <span class="meta">{c}</span></a>')
    ML.append(""); HB.append("</div>")
ML += ["## 기록", "", "- [업데이트 기록](updates.md)", ""]
HB.append('<p class="note">유튜브 영상은 검색 결과 제목만 보고 적은 것이 많아요. 금어기·금지 크기는 출조 전 최신 공지를 다시 확인하세요.</p>')
open(os.path.join(mdir, "README.md"), "w", encoding="utf-8").write("\n".join(ML))
open(os.path.join(hdir, "index.html"), "w", encoding="utf-8").write(page("어종별 낚시 자료", "".join(HB)))

LL = ["# 업데이트 기록", "", "[← 어종 목록](README.md)", ""]
HL = ['<p class="nav"><a href="index.html">← 어종 목록</a></p><h1>업데이트 기록</h1>']
for ent in reversed(master["log"]):
    n = sum(ent["added"].values())
    parts = ", ".join(f"{k} {v}" for k, v in ent["added"].items())
    LL += [f"## {ent['date']} · 새 자료 {n}개", "", parts, ""]
    HL.append(f"<h2>{ent['date']} · 새 자료 {n}개</h2><p>{html.escape(parts)}</p>")
open(os.path.join(mdir, "updates.md"), "w", encoding="utf-8").write("\n".join(LL))
open(os.path.join(hdir, "updates.html"), "w", encoding="utf-8").write(page("업데이트 기록", "".join(HL)))
print("added", sum(added.values()), "total", total)
