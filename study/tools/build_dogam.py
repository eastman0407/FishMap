"""어종도감(위키처럼 어종마다 한 쪽)을 만든다. 형상관리.md의 '명세'(번호 · 항목 · 내용 · 근거) 표 형식을 따른다.
사용: python3 -I build_dogam.py <study_dir(/mnt/project-files/fishmap-study)> <repo_root> <round_label>
읽는 것: sources.json(어종별 자료·팁) · catch.json(조과 기록) · dogam/research/{rules,tackle,data}.json
매 회차 자료가 늘면 다시 돌리면 된다. 바뀐 칸은 dogam/history.json에 회차별로 남는다."""
import re, json, sys, os, html, collections, hashlib

sd, repo, today = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "build_study.py"), encoding="utf-8").read()
ns = {}
exec(src[src.index("ORDER = ["):src.index("def slug")], ns)
c0 = src.index('CSS = """'); c1 = src.index('"""', c0 + 9) + 3
exec(src[c0:c1], ns)
ORDER, ROMA, CSS = ns["ORDER"][:-1], ns["ROMA"], ns["CSS"]
CSS += ("table{border-collapse:collapse;width:100%;font-size:14px;margin:6px 0 14px}"
        "th,td{border:1px solid #ccd;padding:5px 6px;text-align:left;vertical-align:top}th{background:#eef2f7}"
        ".none{color:#888}.id{white-space:nowrap;color:#567;font-size:12px}.toc{background:#f4f6f9;padding:8px 12px;border-radius:8px}")
GROUPS = [(g, [n for n in names if n in ORDER]) for g, names in ns["GROUPS"] if g != "공통"]
J = lambda p: json.load(open(os.path.join(sd, p), encoding="utf-8"))
srcs = J("sources.json")["species"]
catch = J("catch.json")["records"]
rules = {s["name"]: s for s in J("dogam/research/rules.json")["species"]}
rules_meta = J("dogam/research/rules.json")
tackle = {s["name"]: s["items"] for s in J("dogam/research/tackle.json")["species"]}
data = J("dogam/research/data.json")
hist_path = os.path.join(sd, "dogam", "history.json")
hist = json.load(open(hist_path, encoding="utf-8")) if os.path.exists(hist_path) else {}
e = html.escape
T = lambda v: str(v).replace("~", "\\~").replace("|", "/").replace("\n", " ")
NONE = "기록 없음"
NOTE = ("이 도감은 공개 자료(법령·기관 자료·낚시 잡지·강좌·조황 글)를 모아 정리한 것이에요. 규정은 법령 원문을 먼저 따랐고, "
        "조건·위치는 조과 글에 적힌 것을 센 것이라 확인된 사실이 아니에요. 현장 안내판과 지자체 고시가 우선이에요.")

def mo(r):
    m = r["date"][5:7]; return int(m) if m.isdigit() else None
def top(c, n=5, fmt=lambda k, v: f"{k} ({v})" if v > 1 else k):
    return ", ".join(fmt(k, v) for k, v in c.most_common(n))
def rule_txt(items):
    out = []
    for it in items:
        t = (it.get("species") + ": " if it.get("species") else "") + it.get("text", "")
        extra = " · ".join(x for x in (it.get("area"), it.get("note")) if x and x != "전국")
        out.append(t + (f" ({extra})" if extra else ""))
    return " / ".join(x for x in out if x.strip(": "))
def tack_txt(items):
    return " / ".join(" · ".join(x for x in (i.get("season"), i.get("method"), i.get("rig"), i.get("bait")) if x) for i in items)

COMLAB = {"ulsan_bangeojin_south_breakwater_access_ban": "울산 방어진남방파제 출입금지(기사)", "yeongheung_anchorage_fishing_boat_ban_note": "영흥도 정박지 낚싯배 영업 금지(옛 기사, 확인 필요)", "incheon_temporary_navigation_restriction_notice_2026_12": "인천 해역 일시 조업·항행 제한 공지(첨부 미확인)", "jinhae_gomseom_badatime_ban_note": "진해 곰섬 낚시금지 표기(민간 사이트, 확인 필요)", "namhae_namyeon_port_spot_restrictions": "남해 남면 방파제·갯바위 낚시 제한(기사)", "geoje_neungpo_military_access_note": "거제 능포 군부대 인접 진입 불가(민간 사이트, 확인 필요)", "namhae_mijo_night_fishing_control_note": "남해 미조 밤낚시 통제 안내(민간 사이트, 확인 필요)", "yeosu_baekdo_scenic_zone_200m_note": "여수 백도 명승 해역(근거 조문 확인 필요)", "busan_molundae_military_zone_note": "다대포 몰운대 군사통제구역 유의(민간 사이트, 확인 필요)", "ulleung_tetrapod_access_control_2026_08": "울릉 방파제 테트라포드 출입통제(기사)", "pohang_gyeongju_coastal_risk_alert_2026_01": "포항·경주 위험예보 때 갯바위·방파제 낚시 금지 안내(기사)", "gangwon_port_night_outer_breakwater_note": "강원 방파제 외항 야간 출입 금지(옛 기사, 확인 필요)", "goseong_ooho_spring_seafog_access_note": "고성 오호항 봄철 해무 출입 제한(민간 사이트, 확인 필요)", "saemangeum_seawall_access_hours": "새만금 방조제 통행 시간(민간 사이트, 확인 필요)", "gyeongnam_goseong_control_dataset": "경남 고성군 낚시통제구역 공공데이터", "sacheon_badatime_ban_islands_note": "사천 섬 낚시금지 표기(민간 사이트, 확인 필요)", "yeosu_badatime_ban_islands_note": "여수 죽도·가덕도 낚시금지 표기(민간 사이트, 확인 필요)", "donghae_samcheok_port_tetrapod_ban": "동해·삼척 항구 테트라포드 출입 금지(기사)", "anglers": "낚시인 적용", "measure": "재는 법", "local": "지역 고시", "fishing_port_ban": "어항구역 낚시 제한",
          "non_angler_harvest": "비어업인 포획 기준", "daily_limit": "1인 1일 포획량",
          "local_ordinance_cases": "지자체 조례 사례", "fishing_port_ban_official": "어항구역 제한 공식 자료",
          "non_angler_harvest_official": "비어업인 기준 공식 자료", "tac_deferral_note": "어선 유예와 낚시인",
          "fishing_port_safety_official": "어항 안전 공식 자료",
          "angling_act_2027": "낚시 관리법 개정(2027 시행)", "angling_license_plan": "낚시면허제 논의", "fishing_boat_roster_bill": "낚시어선 승선자 명부 법안", "inland_angling_laws_2026": "민물 관련 법 개정(참고)", "angling_act_2027_detail": "2027.3.23 시행 개정 내용", "angling_act_alt_bill_status": "낚시관리법 위원회 대안 진행", "coastal_access_control": "해경 출입통제구역", "inland_river_decree_2027": "하천 낚시 금지구역(참고, 바다 아님)", "coastal_access_local_example": "출입통제구역 지역 사례", "non_angler_law_effective": "비어업인 기준 법 시행일", "fishing_port_ban_news_summary": "어항 낚시 제한 정리 기사(주의)", "jeju_non_angler_ordinance": "제주 비어업인 조례 준비", "jeonnam_non_angler_ordinance": "전남 비어업인 조례안", "incheon_yeongheung_access_control": "인천 영흥 갯벌 야간 출입통제", "coast_guard_access_expansion_2026": "해경 출입통제구역 확대·과태료 상향", "chungnam_non_angler_ordinance_status": "충남·태안 해루질 조례 상황", "incheon_non_angler_ordinance_plan": "인천·옹진 해루질 조례 계획", "taean_angling_control_ordinance": "태안 낚시통제구역 조례", "boryeong_daecheon_tetrapod_ban": "대천항 테트라포드 출입통제", "gunsan_non_angler_ordinance_status": "군산 해루질 조례 상황", "jeonbuk_jeonnam_access_control_zones": "전남·전북 해경 출입통제장소", "gunsan_access_control_enforcement": "군산해경 출입통제 단속", "mokpo_coastal_risk_alert_note": "목포해경 연안 위험예보(주의)", "busan_ulsan_access_control_zones": "부산·울산 해경 출입통제장소", "national_park_rock_restrictions": "국립공원 갯바위 규정(과태료)", "sacheon_local_restrictions": "사천 현장 제한(기사 시점)", "changwon_ulsan_local_restrictions": "창원·울산 현장 제한(기사 시점)", "jeju_harbor_tetrapod_danger_zones": "제주 항만 테트라포드 위험구역", "jeju_spot_local_restrictions": "제주 섬·포인트 현장 제한", "chungnam_spot_local_restrictions": "충남 포인트 현장 제한", "fishing_boat_zone_12nm": "낚시어선 영업구역 12해리", "gangwon_fishing_boat_night_limit": "강원 접경 낚싯배 야간 출항 제한(기사 근거)", "uljin_hupo_tetrapod_ban_note": "울진 후포 테트라포드 출입금지(기사 근거)", "geomundo_rock_rest_zone": "거문도·모개도 갯바위 생태휴식제", "namhae_sacheon_spot_restrictions": "남해·사천 포인트 현장 제한(기사 근거)"}

def spec_rows(name, idx):
    sid = f"D{idx:02d}"
    s = srcs.get(name, {"aliases": [], "tips": [], "sources": []})
    rs = [r for r in catch if r["species"] == name]
    walk = [r for r in rs if r.get("mode") == "워킹"]; boat = [r for r in rs if r.get("mode") == "선상"]
    rl = rules.get(name, {})
    tk = tackle.get(name, [])
    months = collections.Counter(f"{mo(r)}월" for r in rs if mo(r))
    regions = collections.Counter(r["region"] for r in rs if r["region"])
    spots = collections.Counter(r["spot"] for r in rs if r["spot"])
    tides = collections.Counter(r["tide"] for r in rs if r["tide"])
    temps = collections.Counter(r["temp"] for r in rs if r["temp"])
    times = collections.Counter(r.get("time", "") for r in rs if r.get("time"))
    depth_b = collections.Counter(r.get("depth", "") for r in boat if r.get("depth"))
    seas = collections.Counter({"부산":"남해","울산":"동해","경남":"남해","경북":"동해","강원":"동해","전남":"남해","전북":"서해",
                                "충남":"서해","인천":"서해","경기":"서해","제주":"제주"}.get(r["region"].split()[0] if r["region"] else "", "기타") for r in rs)
    cn = f"조과 글 {len(rs)}건" if rs else ""
    rref = "법령 별표" if rl else ""
    rows = [
        ("이름", name + (" · 다른 이름 " + ", ".join(s["aliases"]) if s["aliases"] else ""), "어종별 자료"),
        ("금어기", rule_txt(rl.get("closed_season", [])), rref),
        ("금지체장", rule_txt(rl.get("min_size", [])), rref),
        ("최근 바뀐 규정", " / ".join(f"{c.get('when','')} {c['text']}".strip() for c in rl.get("changes", [])), rref),
        ("조과 글이 많은 달", ", ".join(f"{k} {v}" for k, v in sorted(months.items(), key=lambda kv: int(kv[0][:-1]))), cn),
        ("바다", top(seas, 4, lambda k, v: f"{k} {v}"), cn),
        ("잘 잡힌 물때 (글에 적힌 것)", top(tides, 6), cn),
        ("수온 (글에 적힌 것)", top(temps, 5), cn),
        ("시간대 (글에 적힌 것)", top(times, 5), cn),
        ("주요 지역", top(regions, 6), cn),
        ("대표 위치 (글에 적힌 곳)", top(spots, 8), cn),
        ("선상 수심 (글에 적힌 것)", top(depth_b, 5), f"선상 글 {len(boat)}건" if boat else ""),
        ("워킹 채비·미끼", tack_txt([i for i in tk if i.get("mode") == "워킹"]), "채비 조사"),
        ("선상 채비·미끼", tack_txt([i for i in tk if i.get("mode") == "선상"]), "채비 조사"),
        ("워킹/선상 조과 글 수", f"워킹 {len(walk)} · 선상 {len(boat)}" if rs else "", cn),
        ("모은 자료", f"강의·논문·커뮤니티 등 {len(s['sources'])}개, 팁 {len(s['tips'])}개", "어종별 자료"),
    ]
    return [(f"{sid}-{i+1}", k, v, ref) for i, (k, v, ref) in enumerate(rows)], s, rs, rl, tk

def page(title, body):
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><style>{CSS}</style></head><body>{body}</body></html>\n')

mdir = os.path.join(repo, "study", "md", "dogam"); hdir = os.path.join(repo, "study", "html", "dogam")
os.makedirs(mdir, exist_ok=True); os.makedirs(hdir, exist_ok=True)
index_rows = []
changed_total = 0
for idx, name in enumerate(ORDER, 1):
    slug = ROMA[name]
    rows, s, rs, rl, tk = spec_rows(name, idx)
    # 고친 기록: 칸 내용이 지난 회차와 달라졌으면 남긴다
    h = hist.setdefault(name, {"cells": {}, "log": []})
    changed = [k for _, k, v, _ in rows if h["cells"].get(k) != hashlib.sha1(v.encode()).hexdigest()[:10]]
    if changed:
        h["log"].append({"round": today, "changed": changed}); changed_total += 1
        for _, k, v, _ in rows:
            h["cells"][k] = hashlib.sha1(v.encode()).hexdigest()[:10]
    index_rows.append((rows[0][0].split("-")[0], name, rows[1][2], rows[2][2], rows[4][2], len(rs)))
    L = [f"# {name}", "", f"[← 어종도감 목록](README.md) · [조과 현황](../catch/{slug}.md) · [모은 자료](../fish/{slug}.md)", "",
         f"> {NOTE}", "", "**목차:** 1. 명세 · 2. 규정 · 3. 낚을 수 있는 조건 · 4. 채비·미끼 · 5. 알아 둘 것 · 6. 고친 기록", "",
         "## 1. 명세", "", "| 번호 | 항목 | 내용 | 근거 |", "|---|---|---|---|"]
    B = [f'<p class="nav"><a href="index.html">← 어종도감 목록</a> · <a href="../catch/{slug}.html">조과 현황</a> · <a href="../fish/{slug}.html">모은 자료</a></p>',
         f"<h1>{e(name)}</h1><p class=note>{e(NOTE)}</p>",
         '<div class="toc"><b>목차</b> 1. 명세 · 2. 규정 · 3. 낚을 수 있는 조건 · 4. 채비·미끼 · 5. 알아 둘 것 · 6. 고친 기록</div>',
         "<h2>1. 명세</h2><table><tr><th>번호</th><th>항목</th><th>내용</th><th>근거</th></tr>"]
    for i, k, v, ref in rows:
        L.append(f"| {i} | {k} | {T(v) if v else NONE} | {ref if v else ''} |")
        B.append(f"<tr><td class=id>{i}</td><th>{e(k)}</th><td>{e(v) if v else '<span class=none>'+NONE+'</span>'}</td><td class=meta>{e(ref) if v else ''}</td></tr>")
    L.append(""); B.append("</table>")
    # 2. 규정
    L += ["## 2. 규정 (금어기·금지체장)", ""]; B.append("<h2>2. 규정 (금어기·금지체장)</h2>")
    if rl:
        com = rules_meta.get("common", {})
        for k, v in (("금어기", rule_txt(rl.get("closed_season", []))), ("금지체장", rule_txt(rl.get("min_size", [])))):
            L.append(f"- **{k}:** {T(v) or NONE}"); B.append(f"<p><b>{k}:</b> {e(v) or NONE}</p>")
        for c in rl.get("changes", []):
            L.append(f"- **바뀐 규정 {T(c.get('when',''))}:** {T(c['text'])}"); B.append(f"<p><b>바뀐 규정 {e(c.get('when',''))}:</b> {e(c['text'])}</p>")
        for k in ["anglers", "measure", "local"]:
            if com.get(k):
                L.append(f"- {T(com[k])}"); B.append(f"<p class=meta>{e(com[k])}</p>")
        rest = [COMLAB.get(k, k) for k in com if k not in ("anglers", "measure", "local") and com.get(k)]
        if rest:  # 공통 규정 전문은 목록 쪽에 한 번만 둔다(어종 쪽이 너무 길어져서, 2026-12-20)
            L.append(f"- 모든 어종에 해당하는 규정 {len(rest)}가지({', '.join(rest)})는 [어종도감 목록](README.md)에 있어요.")
            B.append(f'<p class=meta>모든 어종에 해당하는 규정 {len(rest)}가지({e(", ".join(rest))})는 <a href="index.html">어종도감 목록</a>에 있어요.</p>')
        L += ["", "근거:"]; B.append("<p class=meta>근거:</p><ul>")
        for r in rl.get("refs", []):
            L.append(f"- [{T(r['title'])}]({r['url']})"); B.append(f'<li><a href="{e(r["url"], quote=True)}" target="_blank" rel="noopener">{e(r["title"])}</a></li>')
        bparts = [x for x in re.split(r"\n(?=\()", rules_meta.get("basis", "")) if x.strip()]
        blast = bparts[-1] if bparts else ""
        bmore = f" (그 전 확인 기록 {len(bparts)-1}번은 원본 rules.json에 그대로 있어요)" if len(bparts) > 1 else ""
        L.append(f"\n(마지막 확인: {T(blast)}{bmore})"); B.append(f"</ul><p class=meta>마지막 확인: {e(blast)}{e(bmore)}</p>")
    else:
        L.append(NONE); B.append(f"<p class=none>{NONE}</p>")
    L.append("")
    # 3. 조건
    L += ["## 3. 낚을 수 있는 조건", "", f"워킹·선상 따로, 조건 하나하나와 지역·위치는 [조과 현황](../catch/{slug}.md)에 정리돼 있어요. "
          f"여기에는 명세 표(1장)에 요약만 두었어요.", ""]
    B.append(f'<h2>3. 낚을 수 있는 조건</h2><p>워킹·선상 따로, 조건 하나하나와 지역·위치는 <a href="../catch/{slug}.html">조과 현황</a>에 정리돼 있어요. 여기에는 명세 표(1장)에 요약만 두었어요.</p>')
    # 4. 채비
    L += ["## 4. 채비·미끼", ""]; B.append("<h2>4. 채비·미끼</h2>")
    if not tk:
        L.append(NONE); B.append(f"<p class=none>{NONE}</p>")
    for mode in ("워킹", "선상", "워킹/선상 모름"):
        its = [i for i in tk if (i.get("mode") or "워킹/선상 모름") == mode]
        if not its:
            continue
        L += [f"### {mode}", "", "| 철 | 방법 | 채비 | 미끼·루어 | 요령 | 근거 |", "|---|---|---|---|---|---|"]
        B.append(f"<h3>{mode}</h3><table><tr><th>방법</th><th>채비·미끼</th><th>요령</th></tr>")
        for i in its:
            refs = " ".join(f"[{T(r['title'])}]({r['url']})" for r in i.get("refs", []))
            L.append(f"| {T(i.get('season','')) or '-'} | {T(i.get('method',''))} | {T(i.get('rig','')) or '-'} | {T(i.get('bait','')) or '-'} | {T(i.get('tip','')) or '-'} | {refs} |")
            hr = " ".join(f'<a href="{e(r["url"], quote=True)}" target="_blank" rel="noopener">{e(r["title"])}</a>' for r in i.get("refs", []))
            B.append(f"<tr><td><b>{e(i.get('method',''))}</b><br><span class=meta>{e(i.get('season','') or '철 기록 없음')}</span></td>"
                     f"<td>{e(i.get('rig','') or '-')}<br>미끼: {e(i.get('bait','') or '-')}</td><td>{e(i.get('tip','') or '-')}<div class=meta>{hr}</div></td></tr>")
        L.append(""); B.append("</table>")
    # 5. 팁
    L += ["", "## 5. 알아 둘 것", ""]; B.append("<h2>5. 알아 둘 것</h2><ul>")
    for t in s["tips"][:10]:
        L.append(f"- {T(t['text'])}"); B.append(f"<li>{e(t['text'])}</li>")
    if not s["tips"]:
        L.append(NONE); B.append(f"<li class=none>{NONE}</li>")
    if len(s["tips"]) > 10:
        L.append(f"- 나머지 {len(s['tips'])-10}개는 [모은 자료](../fish/{slug}.md)에 있어요.")
        B.append(f'<li>나머지 {len(s["tips"])-10}개는 <a href="../fish/{slug}.html">모은 자료</a>에 있어요.</li>')
    L.append(""); B.append("</ul>")
    # 6. 고친 기록
    L += ["## 6. 고친 기록", ""]; B.append("<h2>6. 고친 기록</h2><ul>")
    for ent in reversed(h["log"]):
        txt = "처음 만듦" if ent is h["log"][0] else "바뀐 칸: " + ", ".join(ent["changed"])
        L.append(f"- {ent['round']}: {T(txt)}"); B.append(f"<li>{e(ent['round'])}: {e(txt)}</li>")
    L.append(""); B.append("</ul>")
    open(os.path.join(mdir, slug + ".md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    open(os.path.join(hdir, slug + ".html"), "w", encoding="utf-8").write(page(f"{name} · 어종도감", "".join(B)))
json.dump(hist, open(hist_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 공공 데이터 출처 쪽
L = ["# 낚시에 쓸 공공 데이터 출처", "", "[← 어종도감 목록](README.md)", "",
     f"> 기관 공식 페이지에 적힌 이용 조건만 옮겼어요. 빈 칸은 페이지에서 찾지 못한 것이에요. 확인한 날 {data.get('checked_on','')}.", ""]
B = ['<p class="nav"><a href="index.html">← 어종도감 목록</a></p><h1>낚시에 쓸 공공 데이터 출처</h1>',
     f"<p class=note>기관 공식 페이지에 적힌 이용 조건만 옮겼어요. 빈 칸은 페이지에서 찾지 못한 것이에요. 확인한 날 {e(data.get('checked_on',''))}.</p>"]
byp = collections.defaultdict(list)
for x in data["sources"]:
    byp[x.get("provider", "")].append(x)
for i, (p, xs) in enumerate(byp.items(), 1):
    L += [f"## {p}", "", "| 번호 | 자료 | 무엇 | 워킹/선상 | 받는 법·인증키 | 이용 조건 |", "|---|---|---|---|---|---|"]
    B.append(f"<h2>{e(p)}</h2><table><tr><th>자료</th><th>무엇·쓰임</th><th>이용 조건</th></tr>")
    for j, x in enumerate(xs, 1):
        cond = " · ".join(v for v in (x.get("fee"), x.get("license"), x.get("limit") and "한도 " + x["limit"], x.get("update") and "갱신 " + x["update"], x.get("terms_note")) if v)
        acc = " · ".join(v for v in (x.get("access"), x.get("key") and "인증키 " + x["key"]) if v)
        nm = f"[{T(x['name'])}]({x['url']})" if x.get("url") else T(x["name"])
        L.append(f"| P{i:02d}-{j} | {nm} | {T(x.get('what',''))} | {T(x.get('use_for',''))} | {T(acc)} | {T(cond)} |")
        hn = f'<a href="{e(x["url"], quote=True)}" target="_blank" rel="noopener">{e(x["name"])}</a>' if x.get("url") else e(x["name"])
        B.append(f"<tr><td><span class=id>P{i:02d}-{j}</span><br><b>{hn}</b></td><td>{e(x.get('what',''))}<br><span class=meta>{e(x.get('use_for',''))} · {e(x.get('coverage',''))}</span></td>"
                 f"<td>{e(acc)}<br>{e(cond)}</td></tr>")
    L.append(""); B.append("</table>")
for n in data.get("notes", []) if isinstance(data.get("notes"), list) else [data.get("notes", "")]:
    if n:
        L.append(f"- {T(n)}"); B.append(f"<p class=meta>{e(n)}</p>")
open(os.path.join(mdir, "data.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
open(os.path.join(hdir, "data.html"), "w", encoding="utf-8").write(page("낚시에 쓸 공공 데이터 출처", "".join(B)))

# 목록(명세 총괄표)
L = ["# 어종도감", "", f"> {NOTE}", "", f"27어종 · 마지막 갱신 {today} · [정리 규칙](rules.md) · [공공 데이터 출처](data.md) · [조과 현황](../catch/README.md)", "",
]
B = ['<p class="nav"><a href="../../index.html">← 공부 자료</a></p><h1>어종도감</h1>', f"<p class=note>{e(NOTE)}</p>",
     f'<p class=meta>27어종 · 마지막 갱신 {e(today)} · <a href="rules.html">정리 규칙</a> · <a href="data.html">공공 데이터 출처</a> · <a href="../catch/index.html">조과 현황</a></p>']
com = rules_meta.get("common", {})
if com:
    L += ["## 모든 어종에 해당하는 규정", ""]; B.append("<h2>모든 어종에 해당하는 규정</h2><ul>")
    for k, v in com.items():
        L.append(f"- **{COMLAB.get(k, k)}:** {T(v)}"); B.append(f"<li><b>{e(COMLAB.get(k, k))}:</b> {e(v)}</li>")
    B.append("</ul>")
    if rules_meta.get("common_refs"):
        L += ["", "근거:"]; B.append("<p class=meta>근거:</p><ul>")
        for r in rules_meta["common_refs"]:
            L.append(f"- [{T(r['title'])}]({r['url']})"); B.append(f'<li><a href="{e(r["url"], quote=True)}" target="_blank" rel="noopener">{e(r["title"])}</a></li>')
        B.append("</ul>")
    L.append("")
L += ["## 명세 총괄표", "", "| 번호 | 어종 | 금어기 | 금지체장 | 조과 글이 많은 달 | 조과 글 |", "|---|---|---|---|---|---|"]
B.append("<h2>명세 총괄표</h2>")
byname = {r[1]: r for r in index_rows}
for g, names in GROUPS:
    B.append(f"<h2>{e(g)}</h2><table><tr><th>어종</th><th>금어기 · 금지체장</th></tr>")
    for n in names:
        sid, _, cs, ms, mon, cnt = byname[n]
        L.append(f"| {sid} | [{n}]({ROMA[n]}.md) | {T(cs) or NONE} | {T(ms) or NONE} | {T(mon) or NONE} | {cnt} |")
        B.append(f'<tr><td><span class=id>{sid}</span> <a href="{ROMA[n]}.html"><b>{e(n)}</b></a><br><span class=meta>조과 글 {cnt}</span></td>'
                 f"<td>{e(cs) or NONE}<br>{e(ms) or NONE}</td></tr>")
    B.append("</table>")
L.append("")
open(os.path.join(mdir, "README.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
open(os.path.join(hdir, "index.html"), "w", encoding="utf-8").write(page("어종도감", "".join(B)))
print("dogam pages", len(ORDER), "changed", changed_total)
