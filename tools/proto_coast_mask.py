"""[시제품·실험용, 앱 코드 아님] 실행: python tools/proto_coast_mask.py <작업폴더> <저장소루트> — 작업폴더에 coast/full.geojson.gz(main의 DB/coastal_points/datago_15083948_coastline_full.geojson.gz)를 두고 OSM 타일은 자동 저장.
정밀 해안선(국립해양조사원 15083948 전체본)으로 마스크 시제품(A+C) 만들어 현재 방식(OSM 타일 색)과 비교.
A: 해안선 벡터를 11.7m 세밀 격자(=47m 칸의 1/4)에 그려 물/육지 확정(수심 격자 BADA를 '물' 씨앗으로 채움)
C: 세밀 격자를 47m 칸(FIELD_LEVEL=15, SC=12px)으로 줄일 때 '물 비율' 문턱(T)을 바꿔 좁은 물목을 살림
현재: OSM z14 타일 + blockedRGB(6px 칸, 20% 규칙) — 앱 `simDomPrep`과 같은 규칙을 옮김
"""
import sys, os, io, gzip, json, math, csv, urllib.request, collections
import numpy as np
from PIL import Image, ImageDraw
S = sys.argv[1] + "/"; ROOT = sys.argv[2]
Z = 15; SC = 12; F = 3          # F = 세밀 칸 = 3 z15 픽셀(≈11.7m), 47m 칸 = 4×4 세밀 칸
LON0, LON1, LAT0, LAT1 = 128.018, 128.100, 34.903, 34.950
def mpx(lon, lat):
    n = 2 ** Z * 256
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
x0, y1 = mpx(LON0, LAT0); x1, y0 = mpx(LON1, LAT1)
CX0, CY0 = int(x0 // SC), int(y0 // SC); CX1, CY1 = int(x1 // SC) + 1, int(y1 // SC) + 1
NCX, NCY = CX1 - CX0, CY1 - CY0; NFX, NFY = NCX * 4, NCY * 4
ox, oy = CX0 * SC, CY0 * SC                       # z15 픽셀 원점(칸 정렬)
tofine = lambda lon, lat: ((mpx(lon, lat)[0] - ox) / F, (mpx(lon, lat)[1] - oy) / F)
print("창", NCX, "×", NCY, "칸 (47m)", NFX, "×", NFY, "세밀 칸(11.7m)")

# ── 해안선 읽기 ──
cache = S + "coast_win.json"
if os.path.exists(cache): feats = json.load(open(cache, encoding="utf-8"))
else:
    j = json.load(gzip.open(S + "coast/full.geojson.gz", "rt", encoding="utf-8")); feats = []
    for f in j["features"]:
        g = f["geometry"]; lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for ln in lines:
            if any(LON0 - .01 <= p[0] <= LON1 + .01 and LAT0 - .01 <= p[1] <= LAT1 + .01 for p in ln):
                feats.append({"cat": f["properties"]["cat_coa"], "con": f["properties"]["grp_con"], "ln": ln})
    json.dump(feats, open(cache, "w", encoding="utf-8"))
print("창 안 해안선", len(feats), collections.Counter(f["cat"] for f in feats).most_common(8))

def raster_lines(pred):
    im = Image.new("L", (NFX, NFY), 0); d = ImageDraw.Draw(im)
    for f in feats:
        if pred(f): d.line([tofine(*p) for p in f["ln"]], fill=255, width=1)
    return np.array(im) > 0
art = raster_lines(lambda f: f["con"] == 2); nat = raster_lines(lambda f: f["con"] != 2); line = art | nat
print("선 칸 수 인공", int(art.sum()), "자연", int(nat.sum()))

# ── 물 씨앗: BADA 수심 ≥ 1m ──
seed = np.zeros((NFY, NFX), bool); nseed = 0
for r in csv.DictReader(open(ROOT + "/DB/sacheon_namhae_bada2024.csv", encoding="utf-8")):
    lon, lat, d = float(r["lon"]), float(r["lat"]), float(r["depth_m"])
    if d >= 1 and LON0 <= lon <= LON1 and LAT0 <= lat <= LAT1:
        fx, fy = tofine(lon, lat); fx, fy = int(fx), int(fy)
        if 0 <= fx < NFX and 0 <= fy < NFY and not line[fy, fx]: seed[fy, fx] = True; nseed += 1
print("물 씨앗", nseed)

# ── 4방향 연결 영역으로 나눠 씨앗이 든 영역 = 물 (선에 막힘) ──
from collections import deque
def label4(block):
    lab = np.zeros(block.shape, np.int32); n = 0
    for y in range(NFY):
        for x in range(NFX):
            if block[y, x] or lab[y, x]: continue
            n += 1; lab[y, x] = n; q = deque([(y, x)])
            while q:
                cy, cx = q.popleft()
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, b = cy + dy, cx + dx
                    if 0 <= a < NFY and 0 <= b < NFX and not block[a, b] and not lab[a, b]: lab[a, b] = n; q.append((a, b))
    return lab, n
lab, n = label4(line)
sea_ids = set(np.unique(lab[seed]).tolist()) - {0}
sizes = np.bincount(lab.ravel(), minlength=n + 1)
water = np.isin(lab, list(sea_ids))
print("영역", n, "물 영역", len(sea_ids), "물 비율", round(water.mean(), 3))
# 새는 곳 점검: 물로 칠해졌는데 BADA가 육지(≤0)인 점
bad = 0; tot = 0
for r in csv.DictReader(open(ROOT + "/DB/sacheon_namhae_bada2024.csv", encoding="utf-8")):
    lon, lat, d = float(r["lon"]), float(r["lat"]), float(r["depth_m"])
    if LON0 <= lon <= LON1 and LAT0 <= lat <= LAT1 and d <= -0.5:
        fx, fy = tofine(lon, lat); fx, fy = int(fx), int(fy)
        if 0 <= fx < NFX and 0 <= fy < NFY: tot += 1; bad += int(water[fy, fx])
print(f"누수 점검: BADA 육지(≤-0.5m) {tot}점 중 물로 칠해짐 {bad}점")

# ── 47m 칸으로 줄이기 (C: 물 비율 문턱) ──
frac = water.reshape(NCY, 4, NCX, 4).mean(axis=(1, 3))
wall = raster_lines(lambda f: f["cat"] in (11, 12))             # 방파제·방사제 선
wallcell = wall.reshape(NCY, 4, NCX, 4).any(axis=(1, 3))
def solid_T(T): return frac < T
def solid_TW(T): return (frac < T) | wallcell                       # 방파제 선이 지나가는 칸은 벽으로 유지(C)

# ── 현재 방식 복제: OSM z14 타일 + blockedRGB ──
def tile(z, x, y):
    p = S + f"osm_{z}_{x}_{y}.png"
    if not os.path.exists(p):
        r = urllib.request.Request(f"https://tile.openstreetmap.org/{z}/{x}/{y}.png", headers={"User-Agent": "FishMap-check/1"})
        open(p, "wb").write(urllib.request.urlopen(r, timeout=30).read())
    return Image.open(p).convert("RGB")
def osm_canvas(z):
    sc = 2 ** (Z - z); px0, py0 = ox / sc, oy / sc; w, h = int(NCX * SC / sc), int(NCY * SC / sc)
    big = Image.new("RGB", (w, h))
    for tx in range(int(px0 // 256), int((px0 + w) // 256) + 1):
        for ty in range(int(py0 // 256), int((py0 + h) // 256) + 1):
            big.paste(tile(z, tx, ty), (int(tx * 256 - px0), int(ty * 256 - py0)))
    return big
cv = np.array(osm_canvas(14)).astype(int); r, g, b = cv[..., 0], cv[..., 1], cv[..., 2]
mx = cv.max(2); mn = cv.min(2); av = cv.mean(2)
isw = (abs(r - 170) <= 16) & (abs(g - 211) <= 14) & (abs(b - 223) <= 14)
bl = ~isw & ~(mn >= 250) & ~(av < 90) & ~((mx - mn <= 12) & (av <= 180)) & ~((r >= g) & (mx - mn > 60) & (av > 175)) & ~((b > g) & (b > r) & (b - mn > 25))
cs = SC // 2
cur = bl[:NCY * cs, :NCX * cs].reshape(NCY, cs, NCX, cs).mean(axis=(1, 3)) >= 0.2
# 물 위 글자 같은 작은 점 제거(앱과 같음: 가장자리에 안 닿고 6칸 미만)
def small_remove(sol):
    sol = sol.copy(); seen = np.zeros_like(sol)
    for y in range(NCY):
        for x in range(NCX):
            if not sol[y, x] or seen[y, x]: continue
            comp = []; edge = False; q = deque([(y, x)]); seen[y, x] = True
            while q:
                cy, cx = q.popleft(); comp.append((cy, cx))
                if cy in (0, NCY - 1) or cx in (0, NCX - 1): edge = True
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    a, bq = cy + dy, cx + dx
                    if 0 <= a < NCY and 0 <= bq < NCX and sol[a, bq] and not seen[a, bq]: seen[a, bq] = True; q.append((a, bq))
            if not edge and len(comp) < 6:
                for cy, cx in comp: sol[cy, cx] = False
    return sol
cur = small_remove(cur)

# ── 지표 ──
def reach8(solid):
    seen = np.zeros(solid.shape, bool); q = deque()
    for y in range(NCY):
        for x in range(NCX):
            if not solid[y, x] and (y in (0, NCY - 1) or x in (0, NCX - 1)): seen[y, x] = True; q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                a, bq = cy + dy, cx + dx
                if (dy or dx) and 0 <= a < NCY and 0 <= bq < NCX and not solid[a, bq] and not seen[a, bq]: seen[a, bq] = True; q.append((a, bq))
    return seen
def cell(lat, lon):
    px, py = mpx(lon, lat); return int(py // SC) - CY0, int(px // SC) - CX0
def nearest_water(solid, lat, lon, rad=8):
    cy, cx = cell(lat, lon); best = None
    for dy in range(-rad, rad + 1):
        for dx in range(-rad, rad + 1):
            a, bq = cy + dy, cx + dx
            if 0 <= a < NCY and 0 <= bq < NCX and not solid[a, bq]:
                d = dy * dy + dx * dx
                if best is None or d < best[0]: best = (d, a, bq)
    return best
def comp_size(solid, start):
    seen = np.zeros(solid.shape, bool); q = deque([start]); seen[start] = True; n = 0
    while q:
        cy, cx = q.popleft(); n += 1
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                a, bq = cy + dy, cx + dx
                if (dy or dx) and 0 <= a < NCY and 0 <= bq < NCX and not solid[a, bq] and not seen[a, bq]: seen[a, bq] = True; q.append((a, bq))
    return n, seen
SITES = {"늑도항(안쪽)": (34.92403, 128.03908), "늑도·초양도 물목": (34.9262, 128.0425), "삼천포항": (34.9240, 128.0710)}
NORTH, SOUTH = (34.9318, 128.0420), (34.9205, 128.0440)   # 물목 남북 물길 연결 확인용
METH = [("현재(OSM 타일 색)", cur), ("벡터 T=0.50", solid_T(0.5)), ("벡터 T=0.25", solid_T(0.25)), ("벡터+방파제벽 T=0.50", solid_TW(0.5)), ("벡터+방파제벽 T=0.35", solid_TW(0.35))]
def local_trapped(sol, la, lo, R=14):
    cy, cx = cell(la, lo); n = 0; rc = reach8(sol)
    for y in range(max(0, cy - R), min(NCY, cy + R)):
        for x in range(max(0, cx - R), min(NCX, cx + R)):
            if not sol[y, x] and not rc[y, x]: n += 1
    return n
print("\n방법                  물칸    갇힌물칸(창가장자리 못 닿음)  " + "  ".join(SITES) + "  남북물길")
res = {}
for nm, sol in METH:
    rc = reach8(sol); water_n = int((~sol).sum()); trapped = int(((~sol) & ~rc).sum()); row = []
    for sname, (la, lo) in SITES.items():
        nw = nearest_water(sol, la, lo)
        if not nw: row.append("물없음"); continue
        n, seen = comp_size(sol, (nw[1], nw[2])); row.append(f"{n}{'(바깥과 이어짐)' if rc[nw[1], nw[2]] else '(갇힘)'}")
    a, bq = nearest_water(sol, *NORTH), nearest_water(sol, *SOUTH)
    link = "?"
    if a and bq: _, seen = comp_size(sol, (a[1], a[2])); link = "이어짐" if seen[bq[1], bq[2]] else "끊김"
    lt = {k2: local_trapped(sol, *v2) for k2, v2 in SITES.items()}
    print(f"   └ 항 주변 ±14칸 갇힌 물칸: {lt}")
    print(f"{nm:<18}{water_n:>7}{trapped:>8}   " + "   ".join(row) + f"   {link}")
    res[nm] = (sol, rc)

# ── 그림 ──
ref = Image.fromarray(np.array(osm_canvas(14)).astype('uint8'))
def panel(sol, k, box):
    cy0, cx0, cy1, cx1 = box; im = Image.new("RGB", ((cx1 - cx0) * k, (cy1 - cy0) * k))
    px = im.load(); rc = reach8(sol)
    for y in range(cy0, cy1):
        for x in range(cx0, cx1):
            c = (200, 90, 60) if sol[y, x] else ((60, 150, 255) if rc[y, x] else (255, 235, 0))   # 노랑 = 갇힌 물
            for yy in range(k):
                for xx in range(k): px[(x - cx0) * k + xx, (y - cy0) * k + yy] = c
    return im
def coast_overlay(im, k, box):
    cy0, cx0, cy1, cx1 = box; d = ImageDraw.Draw(im)
    for f in feats:
        pts = []
        for p in f["ln"]:
            fx, fy = tofine(*p); pts.append(((fx / 4 - cx0) * k, (fy / 4 - cy0) * k))
        d.line(pts, fill=(255, 255, 255) if f["con"] == 2 else (255, 255, 255), width=1)
    return im
k = 13
RS = {"늑도항(안쪽)": 14, "늑도·초양도 물목": 15, "삼천포항": 18}
for sname, (la, lo) in SITES.items():
    cy, cx = cell(la, lo); R = RS[sname]; box = (max(0, cy - R), max(0, cx - R), min(NCY, cy + R), min(NCX, cx + R))
    tiles = []
    for nm in ("현재(OSM 타일 색)", "벡터 T=0.50", "벡터+방파제벽 T=0.50", "벡터+방파제벽 T=0.35"):
        p = panel(res[nm][0], k, box)
        if nm != "현재(OSM 타일 색)": p = coast_overlay(p, k, box)
        ImageDraw.Draw(p).text((4, 4), nm, fill=(255, 255, 255)); tiles.append(p)
    # 기준 지도 패널(OSM z14를 칸 격자에 맞춰 확대)
    cs14 = SC // 2; crop = ref.crop((box[1] * cs14, box[0] * cs14, box[3] * cs14, box[2] * cs14)).resize(((box[3] - box[1]) * k, (box[2] - box[0]) * k), Image.LANCZOS)
    ImageDraw.Draw(crop).text((4, 4), "기준: OSM 지도 z14", fill=(0, 0, 0)); tiles.insert(0, crop)
    W = sum(t.size[0] for t in tiles) + 6 * (len(tiles) - 1); out = Image.new("RGB", (W, tiles[0].size[1]), "#fff"); x = 0
    for t in tiles: out.paste(t, (x, 0)); x += t.size[0] + 6
    fn = S + "proto_" + {"늑도항(안쪽)": "neukdo_port", "늑도·초양도 물목": "strait", "삼천포항": "samcheonpo"}[sname] + ".png"
    out.save(fn); print("그림", fn, out.size)
