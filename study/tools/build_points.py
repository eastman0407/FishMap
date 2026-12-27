"""낚시 포인트 자료를 만든다.
사용: python3 -I build_points.py <repo_root>

읽는 것
- study/raw/master/catch.json : 조과 기록(지역·위치·어종·날짜·물때)
- study/raw/points/*.json     : 강의자료·어종별 자료에서 뽑은 장소 언급(뽑을 때 쓴 규칙은 raw/points/README.md)

만드는 것 (study/md/points, study/html/points)
- points.json : 포인트마다 한 항목. 나중에 채울 칸은 'to_fill'에 있다.
- points.csv  : 같은 내용을 표로(엑셀용). 채울 칸은 빈 열.
- README.md·지역별 md, 같은 이름의 html

다시 돌려도 points.json의 'to_fill' 칸에 이미 채운 내용은 id가 같으면 그대로 남긴다.
"""
import json, os, re, sys, glob, csv, html, collections

repo = sys.argv[1]
S = os.path.join(repo, "study")
OUT_MD = os.path.join(S, "md", "points")
OUT_HTML = os.path.join(S, "html", "points")
os.makedirs(OUT_MD, exist_ok=True)
os.makedirs(OUT_HTML, exist_ok=True)

SIDO = ["부산", "울산", "경남", "전남", "제주", "경북", "강원", "전북", "충남", "경기", "인천"]
SLUG = {"부산": "busan", "울산": "ulsan", "경남": "gyeongnam", "전남": "jeonnam", "제주": "jeju", "경북": "gyeongbuk",
        "강원": "gangwon", "전북": "jeonbuk", "충남": "chungnam", "경기": "gyeonggi", "인천": "incheon", "지역 모름": "etc"}
SIDO_FIX = {"전라남도": "전남", "전라북도": "전북", "경상남도": "경남", "경상북도": "경북", "충청남도": "충남",
            "강원도": "강원", "제주도": "제주", "경기도": "경기", "부산시": "부산", "인천시": "인천", "울산시": "울산"}
SPECIES_FIX = {"우럭": "우럭(조피볼락)", "망둥어": "망둥어(문절망둑)", "숭어": "숭어·가숭어", "노래미": "노래미·쥐노래미",
               "도다리": "도다리·가자미·참가자미", "가자미": "도다리·가자미·참가자미", "도다리·가자미": "도다리·가자미·참가자미",
               "쭈꾸미": "주꾸미", "학꽁치": "학공치"}
SUFFIX = re.compile(r"(도|섬|항|포구|방파제|여|암|바위|곶|등대|해수욕장|해변|선착장|대교|부두|물양장|갯바위|석축|좌대|공원|코지|직벽|만|포|리)$")
BROAD = re.compile(r"(권|일대|일원|해역|먼바다|근해|연안|내만|인근|부근|주변|해상|앞바다|바다|출항|외곽|해안)$")
SKIP = re.compile(r"(위치\s*기록\s*없음|이름\s*미기재|^먼바다$|^내만$|^연안$)")
GENERIC = {"방파제", "갯바위", "내항", "외항", "항구", "포구", "선착장", "테트라포드", "석축", "좌대", "갯벌", "해변", "백사장", "물양장",
           "방파제권", "갯바위권", "내만권", "섬", "여", "수중여", "어초", "침선", "먼바다", "앞바다", "연안", "항", "부두", "다리", "수로"}


def split_region(reg):
    reg = (reg or "").strip()
    if not reg:
        return "", ""
    toks = reg.split()
    first = toks[0].split("·")[0]
    first = SIDO_FIX.get(first, first)
    if first not in SIDO:
        return "", ""
    sigun = ""
    if len(toks) > 1 and "·" not in toks[1]:
        sigun = re.sub(r"\(.*?\)", "", toks[1]).strip()
        if sigun.endswith(("시", "군")) and len(sigun) > 2:
            sigun = sigun[:-1]
    return first, sigun


def norm(name):
    n = re.sub(r"\(.*?\)", "", name)
    return re.sub(r"\s+", "", n)


def clean_name(name):
    return re.sub(r"\s+", " ", re.sub(r"\(\s*\)", "", name)).strip(" ·,")


mentions = []  # 장소 언급 하나하나

# 1) 조과 기록
catch = json.load(open(os.path.join(S, "raw", "master", "catch.json"), encoding="utf-8"))["records"]
for r in catch:
    spot = (r.get("spot") or "").strip()
    if not spot or SKIP.search(spot):
        continue
    paren = " ".join(re.findall(r"\((.*?)\)", spot))
    base = re.sub(r"\(.*?\)", "", spot).strip()
    parts = [p.strip() for p in re.split(r"\s*[·,]\s*", base) if p.strip()]
    if len(parts) > 1 and all(SUFFIX.search(p) for p in parts):
        names = parts
    else:
        names = [base]
    sido, sigun = split_region(r.get("region", ""))
    sp = SPECIES_FIX.get(r["species"], r["species"])
    month = int(r["date"][5:7]) if re.match(r"\d{4}-\d{2}", r.get("date", "")) else None
    pt = r.get("place_type") or ""
    for nm in names:
        if not nm or SKIP.search(nm) or len(norm(nm)) < 2 or norm(nm) in GENERIC:
            continue
        mentions.append({
            "name": clean_name(nm), "sido": sido, "sigun": sigun,
            "unit": "넓은 구역" if BROAD.search(norm(nm)) else "포인트",
            "place_type": pt if pt and pt != "기타" else "",
            "fishing": r.get("mode") or "",
            "species": [sp], "month": month, "season": "",
            "tide": (r.get("tide") or "").strip(),
            "desc": (f"자료 표기: {spot}" if (paren or len(names) > 1) else ""),
            "caution": "",
            "src": {"kind": "조과 기록", "title": (r.get("site") or "") + (" · " + r["result"] if r.get("result") else ""),
                    "url": r.get("url", ""), "date": r.get("date", ""), "file": "study/raw/master/catch.json"},
        })

# 2) 강의자료·어종별 자료에서 뽑은 언급
_fish_cache = {}


def fish_texts(sf):
    """어종별 자료 파일의 요령 부분과 자료 번호별 요약."""
    if sf not in _fish_cache:
        t = open(os.path.join(repo, sf), encoding="utf-8").read() if os.path.exists(os.path.join(repo, sf)) else ""
        a, b = t.find("## 한눈에"), t.find("## 자료 목록")
        tips = t[a:b] if a >= 0 and b > a else ""
        items = {}
        for m in re.finditer(r'<a id="자료-(\d+)"></a>(.*?)(?=<a id="자료-|\Z)', t, re.S):
            items[m[1]] = m[2]
        _fish_cache[sf] = (re.sub(r"\s+", "", tips), {k: re.sub(r"\s+", "", v) for k, v in items.items()})
    return _fish_cache[sf]


def species_ok(sf, ref, name, sp):
    """어종 파일 이름표로 붙은 어종이 정말 이 장소와 함께 나오는지: 요령 줄에 장소가 있거나, 그 자료 요약에 장소와 어종이 함께 있을 때만."""
    if "/fish/" not in sf or sf.endswith("tide-common.md"):
        return True
    tips, items = fish_texts(sf)
    key = norm(name)
    if key and key in tips:
        return True
    m = re.search(r"자료\s*(\d+)", ref or "")
    body = items.get(m[1], "") if m else ""
    base = re.split(r"[(·]", sp)[0]
    return bool(key and key in body and base in body)


for f in sorted(glob.glob(os.path.join(S, "raw", "points", "*.json"))):
    for x in json.load(open(f, encoding="utf-8")):
        nm = clean_name(x.get("name", ""))
        if len(norm(nm)) < 2 or norm(nm) in GENERIC:
            continue
        sido, sigun = split_region(x.get("region", ""))
        sf = x.get("source_file", "")
        kind = "강의 자료" if "/lecture/" in sf else "어종별 자료"
        desc = (x.get("description") or "").strip()
        caution = ""
        if desc.startswith("금지·통제"):
            caution, desc = desc, ""
        pt = x.get("place_type", "")
        # 여러 어종을 다룬 기사에서, 그 장소에 그 어종이 안 나온다고 적힌 경우 어종을 뺀다
        notsp = [m[1] for m in re.finditer(r"(이곳|자료에|기사에|요약에)\s*([가-힣·()]+?)\s*(언급|내용|이야기)(은|이)?\s*(요약에\s*)?없", desc)]
        spl = [SPECIES_FIX.get(s, s) for s in x.get("species", []) if s]
        spl = [s for s in spl if not any(s.startswith(n) or n.startswith(s.split("(")[0].split("·")[0]) for n in notsp)]
        spl = [s for s in spl if species_ok(sf, x.get("source_ref", ""), nm, s)]
        mentions.append({
            "name": nm, "sido": sido, "sigun": sigun, "unit": x.get("unit") or "포인트",
            "place_type": "" if pt in ("모름", "기타") else pt,
            "fishing": "" if x.get("fishing") in ("모름", None) else ("워킹·선상" if x.get("fishing") == "둘 다" else x.get("fishing")),
            "species": spl,
            "month": None, "season": (x.get("season") or "").strip(),
            "tide": (x.get("tide_note") or "").strip(), "desc": desc, "caution": caution,
            "src": {"kind": kind, "title": x.get("source_ref", ""), "url": x.get("source_url", ""), "date": "", "file": sf},
        })

# 3) 같은 장소끼리 묶기: (시도, 이름에서 띄어쓰기·괄호를 뺀 것)
by_name = collections.defaultdict(set)
for m in mentions:
    if m["sido"]:
        by_name[norm(m["name"])].add(m["sido"])
for m in mentions:
    if not m["sido"]:
        cand = by_name.get(norm(m["name"]), set())
        m["sido"] = next(iter(cand)) if len(cand) == 1 else "지역 모름"

groups = collections.OrderedDict()
for m in mentions:
    groups.setdefault((m["sido"], norm(m["name"])), []).append(m)

old = {}
old_p = os.path.join(OUT_MD, "points.json")
if os.path.exists(old_p):
    for p in json.load(open(old_p, encoding="utf-8")).get("points", []):
        old[p["id"]] = p.get("to_fill")


def empty_fill():
    return {"flood_points": "", "ebb_points": "", "species_by_tide": {"들물": [], "날물": [], "만조 전후": [], "간조 전후": []},
            "good_tide_days": "", "coords": "", "notes": "", "fill_sources": [], "filled_at": ""}


points = []
for (sido, key), ms in groups.items():
    names = collections.Counter(m["name"] for m in ms)
    name = names.most_common(1)[0][0]
    sigun = collections.Counter(m["sigun"] for m in ms if m["sigun"]).most_common(1)
    sp = collections.OrderedDict()
    for m in ms:
        for s in m["species"]:
            e = sp.setdefault(s, {"name": s, "mentions": 0, "months": set()})
            e["mentions"] += 1
            if m["month"]:
                e["months"].add(m["month"])
    srcs, src_ids = [], {}

    def sid(src):
        k = (src["kind"], src["url"] or src["title"])
        if k not in src_ids:
            src_ids[k] = "s%d" % (len(srcs) + 1)
            srcs.append(dict(src, id=src_ids[k]))
        return src_ids[k]

    tides, descs, seasons, cautions = [], [], [], []
    for m in ms:
        i = sid(m["src"])
        if m["tide"] and m["tide"] not in [t["text"] for t in tides]:
            tides.append({"text": m["tide"], "source": i})
        if m["desc"] and m["desc"] not in [d["text"] for d in descs]:
            descs.append({"text": m["desc"], "source": i})
        if m["season"] and m["season"] not in seasons:
            seasons.append(m["season"])
        if m["caution"] and m["caution"] not in [c["text"] for c in cautions]:
            cautions.append({"text": m["caution"], "source": i})
    pid = f"{sido}-{key}"
    points.append({
        "id": pid, "name": name, "aliases": [n for n in names if n != name],
        "sido": sido, "sigun": sigun[0][0] if sigun else "",
        "unit": "넓은 구역" if (BROAD.search(key) or sum(m["unit"] == "넓은 구역" for m in ms) * 2 > len(ms)) else "포인트",
        "place_types": sorted({m["place_type"] for m in ms if m["place_type"]}),
        "fishing": sorted({f for m in ms for f in m["fishing"].split("·") if f}),
        "species": [dict(e, months=sorted(e["months"])) for e in sorted(sp.values(), key=lambda e: -e["mentions"])],
        "seasons_from_sources": seasons,
        "tide_notes_from_sources": tides,
        "descriptions_from_sources": descs,
        "cautions": cautions,
        "coords": "",
        "sources": srcs,
        "to_fill": old.get(pid) or empty_fill(),
    })

order = {s: i for i, s in enumerate(SIDO + ["지역 모름"])}
points.sort(key=lambda p: (order[p["sido"]], p["sigun"] == "", p["sigun"], p["unit"] != "포인트", -len(p["sources"]), p["name"]))

meta = {
    "title": "바다흐름지도 낚시 포인트 자료",
    "made": "조과 기록(study/raw/master/catch.json)과 강의자료·어종별 자료에서 뽑은 장소 언급(study/raw/points)을 장소별로 묶음",
    "rules": [
        "자료에 적힌 것만 옮겼다. 좌표는 자료에 없어서 비워 두었다.",
        "같은 시도 안에서 이름(띄어쓰기·괄호 뺀 것)이 같으면 한 포인트로 묶었다. 표기가 조금 다른 같은 곳(예: 수산항 / 수산항 방파제)은 아직 따로 있다.",
        "지역이 안 적힌 언급은 같은 이름이 한 시도에만 있으면 그쪽에 붙이고, 아니면 '지역 모름'에 두었다.",
        "조과 기록의 물때·조과는 글쓴이가 적은 그대로이고 확인된 기록이 아니다.",
        "unit '넓은 구역'은 '통영권', '거제 먼바다'처럼 한 자리로 좁혀지지 않은 곳이다.",
    ],
    "to_fill_guide": {
        "flood_points": "들물(밀물) 때 좋은 자리와 까닭. 예: '북쪽 방파제 끝, 들물에 조류가 부딪힘'",
        "ebb_points": "날물(썰물) 때 좋은 자리와 까닭",
        "species_by_tide": "물때 구간별로 잘 잡히는 어종 이름 목록 (들물·날물·만조 전후·간조 전후)",
        "good_tide_days": "좋은 물때(사리·조금, 몇 물)",
        "coords": "좌표. '위도,경도' (예: 34.9301,128.0712). 확인한 출처를 fill_sources에",
        "notes": "그 밖의 메모",
        "fill_sources": "채운 내용의 근거 [{title, url}]",
        "filled_at": "채운 날짜 YYYY-MM-DD",
    },
}
counts = collections.Counter(p["sido"] for p in points)
json.dump({"meta": meta, "count": len(points), "points": points}, open(old_p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# CSV
with open(os.path.join(OUT_MD, "points.csv"), "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "이름", "다른 표기", "시도", "시군", "단위", "종류", "워킹/선상", "어종(언급 수)", "자료에 나온 물때 이야기", "출처 수",
                "들물 포인트", "날물 포인트", "들물 어종", "날물 어종", "만조 전후 어종", "간조 전후 어종", "좋은 물때", "좌표", "메모"])
    for p in points:
        t = p["to_fill"]
        w.writerow([p["id"], p["name"], " / ".join(p["aliases"]), p["sido"], p["sigun"], p["unit"], " · ".join(p["place_types"]),
                    " · ".join(p["fishing"]), ", ".join(f"{s['name']}({s['mentions']})" for s in p["species"]),
                    " / ".join(x["text"] for x in p["tide_notes_from_sources"]), len(p["sources"]),
                    t["flood_points"], t["ebb_points"], ", ".join(t["species_by_tide"]["들물"]), ", ".join(t["species_by_tide"]["날물"]),
                    ", ".join(t["species_by_tide"]["만조 전후"]), ", ".join(t["species_by_tide"]["간조 전후"]),
                    t["good_tide_days"], t["coords"], t["notes"]])

# md / html
def mdesc(s):
    return s.replace("[", "(").replace("]", ")").replace("|", "／").replace("~", "\\~").replace("\n", " ")


def months_txt(ms):
    return "·".join(str(m) for m in ms) + "월" if ms else ""


def point_md(p):
    L = [f"### {p['name']}" + (" (넓은 구역)" if p["unit"] == "넓은 구역" else ""), ""]
    if p["aliases"]:
        L.append(f"- **다른 표기:** {mdesc(' / '.join(p['aliases']))}")
    kinds = " · ".join(p["place_types"] + p["fishing"])
    if kinds:
        L.append(f"- **종류:** {kinds}")
    if p["species"]:
        L.append("- **자료에 나온 어종:** " + ", ".join(
            s["name"] + f" {s['mentions']}" + (f"({months_txt(s['months'])})" if s["months"] else "") for s in p["species"]))
    if p["seasons_from_sources"]:
        L.append("- **자료에 나온 철:** " + mdesc(" / ".join(p["seasons_from_sources"][:6])))
    for t in p["tide_notes_from_sources"][:6]:
        L.append(f"- **자료의 물때 이야기:** {mdesc(t['text'])} ({t['source']})")
    for d in p["descriptions_from_sources"][:4]:
        L.append(f"- **위치·특징:** {mdesc(d['text'])} ({d['source']})")
    for c in p["cautions"][:3]:
        L.append(f"- **주의:** {mdesc(c['text'])} ({c['source']})")
    f = p["to_fill"]
    L.append(f"- **들물 포인트:** {mdesc(f['flood_points']) or '(채울 칸)'}")
    L.append(f"- **날물 포인트:** {mdesc(f['ebb_points']) or '(채울 칸)'}")
    sbt = "; ".join(f"{k} {', '.join(v)}" for k, v in f["species_by_tide"].items() if v)
    L.append(f"- **물때별 어종:** {sbt or '(채울 칸)'}")
    L.append(f"- **좌표:** {f['coords'] or '(채울 칸)'}")
    sl = []
    for s in p["sources"][:12]:
        label = f"{s['id']} {s['kind']}" + (f" {s['date']}" if s["date"] else "") + (f" · {s['title']}" if s["title"] else "")
        sl.append(f"[{mdesc(label)}]({s['url']})" if s["url"] else mdesc(label))
    more = f" 외 {len(p['sources']) - 12}건" if len(p["sources"]) > 12 else ""
    L.append(f"- **출처 {len(p['sources'])}건:** " + " · ".join(sl) + more)
    L.append("")
    return L


def inl(t):
    t = t.replace("\\~", "~")
    parts = re.split(r"(\[[^\]]*\]\([^)]*\))", t)
    out = []
    for part in parts:
        m = re.match(r"\[([^\]]*)\]\(([^)]*)\)$", part)
        if m:
            href = m[2]
            if href.endswith(".md"):
                href = href[:-3] + ".html"
            if href.startswith(("http://", "https://")) or href.endswith(".html"):
                out.append(f'<a href="{html.escape(href)}">{html.escape(m[1])}</a>')
            else:
                out.append(html.escape(m[1]))
        else:
            out.append(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(part)))
    return "".join(out)


CSS = ("body{font-family:-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;max-width:860px;margin:0 auto;padding:12px 14px;line-height:1.6;color:#1b2530}"
       "h1{font-size:22px}h2{font-size:19px;border-bottom:2px solid #d5dde6;padding-bottom:4px;margin-top:28px}h3{font-size:16px;margin:18px 0 4px;color:#0b4f7c}"
       "ul{padding-left:20px;margin:4px 0}li{margin:2px 0;font-size:15px}a{color:#0b62a4;word-break:break-all}.note{background:#f3f6f9;padding:8px 10px;border-radius:6px;font-size:14px}"
       "table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd;padding:5px;text-align:left;vertical-align:top}th{background:#eef2f7}")


def md_to_html(lines, title):
    out, inlist, intab = [], False, False
    for line in lines:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if set("".join(cells)) <= set("-"):
                continue
            if not intab:
                out.append("<table><tr>" + "".join(f"<th>{inl(c)}</th>" for c in cells) + "</tr>")
                intab = True
                continue
            out.append("<tr>" + "".join(f"<td>{inl(c)}</td>" for c in cells) + "</tr>")
            continue
        if intab:
            out.append("</table>")
            intab = False
        if line.startswith("- "):
            if not inlist:
                out.append("<ul>")
                inlist = True
            out.append("<li>" + inl(line[2:]) + "</li>")
            continue
        if inlist:
            out.append("</ul>")
            inlist = False
        m = re.match(r"^(#+) (.*)", line)
        if m:
            out.append(f"<h{len(m[1])}>{inl(m[2])}</h{len(m[1])}>")
        elif line.startswith("> "):
            out.append(f'<p class="note">{inl(line[2:])}</p>')
        elif line.strip():
            out.append(f"<p>{inl(line)}</p>")
    if inlist:
        out.append("</ul>")
    if intab:
        out.append("</table>")
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>{''.join(out)}</body></html>\n")


def write(name, lines, title):
    open(os.path.join(OUT_MD, name + ".md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    open(os.path.join(OUT_HTML, name + ".html"), "w", encoding="utf-8").write(md_to_html(lines, title))


n_point = sum(p["unit"] == "포인트" for p in points)
n_broad = len(points) - n_point
n_tide = sum(bool(p["tide_notes_from_sources"]) for p in points)
idx = ["# 낚시 포인트 자료", "",
       "> 지금까지 모은 조과 기록·어종별 자료·강의자료에서 낚시 장소만 뽑아 장소별로 묶었어요. 자료에 적힌 것만 옮겼고, 좌표는 자료에 없어서 비워 두었어요. "
       "조과·물때는 글쓴이가 적은 그대로라 확인된 기록이 아니에요.", "",
       f"- **모은 곳:** {len(points)}곳 (한 자리로 좁혀진 포인트 {n_point}곳, '통영권'처럼 넓은 구역 {n_broad}곳)",
       f"- **자료에 물때 이야기가 이미 있는 곳:** {n_tide}곳",
       "- **나중에 채울 칸:** 들물 포인트, 날물 포인트, 물때별 어종(들물·날물·만조 전후·간조 전후), 좋은 물때, 좌표, 메모",
       "- **표로 보기·채우기:** [points.csv](points.csv) (엑셀), 프로그램용 [points.json](points.json)", "",
       "## 지역별", "", "| 지역 | 포인트 | 넓은 구역 | 합계 |", "|---|---|---|---|"]
for s in SIDO + ["지역 모름"]:
    ps = [p for p in points if p["sido"] == s]
    if ps:
        a = sum(p["unit"] == "포인트" for p in ps)
        idx.append(f"| [{s}]({SLUG[s]}.md) | {a} | {len(ps) - a} | {len(ps)} |")
idx += ["", "## 자료 원본", "",
        "- 조과 기록: study/raw/master/catch.json",
        "- 강의자료·어종별 자료에서 뽑은 장소 언급: study/raw/points (뽑은 규칙은 그 폴더 README)",
        "- 다시 만들기: `python3 -I study/tools/build_points.py .` (이미 채운 칸은 남아요)", "",
        "## 나중에 채우는 방법 (Claude에게 맡길 때)", "",
        "- points.json의 각 포인트 'to_fill' 칸만 채워요. 다른 칸은 원본에서 다시 만들어지니 고치지 않아요.",
        "- flood_points·ebb_points에는 자리와 까닭을 적고, species_by_tide에는 물때 구간별 어종 이름을 넣어요.",
        "- 채운 근거는 fill_sources에 제목·링크로, 날짜는 filled_at에 적어요. 확인하지 못한 내용은 넣지 않아요.",
        "- 채운 뒤 build_points.py를 다시 돌리면 md·html·csv에도 반영돼요.", ""]
write("README", idx, "낚시 포인트 자료")

for s in SIDO + ["지역 모름"]:
    ps = [p for p in points if p["sido"] == s]
    if not ps:
        continue
    L = [f"# {s} 낚시 포인트 ({len(ps)}곳)", "", "[← 포인트 자료 목록](README.md)", "",
         "> (s1)처럼 붙은 번호는 그 포인트 '출처' 줄의 번호예요. '(채울 칸)'은 나중에 채울 자리예요.", ""]
    cur = None
    for p in ps:
        g = p["sigun"] or "시군 모름"
        if g != cur:
            cur = g
            cnt = sum(1 for q in ps if (q["sigun"] or "시군 모름") == g)
            L += [f"## {s} {g} ({cnt}곳)", ""]
        L += point_md(p)
    write(SLUG[s], L, f"{s} 낚시 포인트")

print(len(points), "곳 · 포인트", n_point, "· 넓은 구역", n_broad, "· 물때 이야기 있음", n_tide)
print(dict(counts))
