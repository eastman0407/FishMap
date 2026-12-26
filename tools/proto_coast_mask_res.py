"""정밀 해안선(국립해양조사원 15083948 전체본)으로 마스크 시제품(A+C) 만들어 현재 방식(OSM 타일 색)과 비교.
A: 해안선 벡터를 11.7m 세밀 격자(=47m 칸의 1/4)에 그려 물/육지 확정(수심 격자 BADA를 '물' 씨앗으로 채움)
C: 세밀 격자를 47m 칸(FIELD_LEVEL=15, SC=12px)으로 줄일 때 '물 비율' 문턱(T)을 바꿔 좁은 물목을 살림
현재: OSM z14 타일 + blockedRGB(6px 칸, 20% 규칙) — 앱 `simDomPrep`과 같은 규칙을 옮김
"""
import sys, os, io, gzip, json, math, csv, urllib.request, collections
import numpy as np
from PIL import Image, ImageDraw
S = sys.argv[1] + "/"; ROOT = sys.argv[2]
Z = 15; SC = 12; F = 3          # F = 세밀 칸 = 3 z15 픽셀(≈11.7m), 47m 칸 = 4×4 세밀 칸
TAG = sys.argv[3]; SLAT, SLON = float(sys.argv[4]), float(sys.argv[5])
LON0, LON1, LAT0, LAT1 = SLON - 0.045, SLON + 0.045, SLAT - 0.028, SLAT + 0.028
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
cache = S + f"coast_win_{TAG}.json"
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

# ── 물 씨앗: BADA 전국 원본(gz) 스트리밍, 수심 ≥ 1m ──
bc = S + f"bada_{TAG}.json"
if os.path.exists(bc): BADA = json.load(open(bc))
else:
    BADA = []
    with gzip.open(ROOT + "/DB/BADA2024_v1.1.txt.gz", "rt", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            p = ln.split()
            if len(p) < 3: continue
            try: lo, la, d = float(p[0]), float(p[1]), float(p[2])
            except ValueError: continue
            if LON0 <= lo <= LON1 and LAT0 <= la <= LAT1: BADA.append((lo, la, d))
    json.dump(BADA, open(bc, "w"))
print("BADA 점", len(BADA), "수심≥1:", sum(1 for b in BADA if b[2] >= 1))
seed = np.zeros((NFY, NFX), bool); nseed = 0
for lon, lat, d in BADA:
    if d >= 1:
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
for lon, lat, d in BADA:
    if d <= -0.5:
        fx, fy = tofine(lon, lat); fx, fy = int(fx), int(fy)
        if 0 <= fx < NFX and 0 <= fy < NFY: tot += 1; bad += int(water[fy, fx])
print(f"누수 점검: BADA 육지(≤-0.5m) {tot}점 중 물로 칠해짐 {bad}점")

# ── 해상도 비교: 11.7m(세밀) / 23m(2×2) / 47m(4×4), 물 비율 문턱 0.5 ──
from collections import deque
wall = raster_lines(lambda f: f["cat"] in (11, 12))
def agg(k, T=0.5):
    h, w = (NFY // k) * k, (NFX // k) * k
    fr = water[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3))
    return fr >= T                                   # True = 물
def trapped_mask(wat):                               # 창 가장자리에서 8방향으로 닿는 물 = 바깥 바다
    H, W = wat.shape; seen = np.zeros_like(wat); q = deque()
    for y in range(H):
        for x in (0, W - 1):
            if wat[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
    for x in range(W):
        for y in (0, H - 1):
            if wat[y, x] and not seen[y, x]: seen[y, x] = True; q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                a, b = y + dy, x + dx
                if 0 <= a < H and 0 <= b < W and wat[a, b] and not seen[a, b]: seen[a, b] = True; q.append((a, b))
    return wat & ~seen
sx, sy = tofine(SLON, SLAT); sx, sy = int(sx), int(sy)
R = 51                                               # 반경 약 600m (세밀 칸 51개)
res = {}
for nm, k in (("47m", 4), ("23m", 2), ("12m", 1)):
    wat = agg(k); tr = trapped_mask(wat)
    cy, cx = sy // k, sx // k; r = R // k
    ys, xs = slice(max(0, cy - r), cy + r + 1), slice(max(0, cx - r), cx + r + 1)
    # 세밀 격자 기준 정확도: 그 해상도 칸을 세밀 칸으로 되키워 진짜(물)와 비교
    up = np.kron(wat, np.ones((k, k), bool))[:water.shape[0], :water.shape[1]] if k > 1 else wat
    hh, ww = up.shape
    yy, xx = slice(max(0, sy - R), min(hh, sy + R + 1)), slice(max(0, sx - R), min(ww, sx + R + 1))
    wrong = (up[yy, xx] != water[:hh, :ww][yy, xx]).mean() * 100
    wl = wall[:hh, :ww][yy, xx]; keep = (~up[yy, xx] & wl).sum() / max(1, wl.sum()) * 100   # 방파제 선이 벽 칸에 들어간 비율
    res[nm] = (wat, tr, k, wrong, keep, int(wat[ys, xs].sum()), int(tr[ys, xs].sum()))
    print(f"{TAG} {nm}: 반경600m 물칸 {res[nm][5]} 갇힌칸 {res[nm][6]} | 세밀 기준 칸 오분류 {wrong:.1f}% | 방파제 선이 벽 칸에 든 비율 {keep:.0f}% | 칸 수(창) {wat.shape[1]}x{wat.shape[0]}")
# 그림: 3패널(반경 600m), 파랑 물·주황 벽·노랑 갇힘, 흰 선 = 해안선
sc = 4; pw = (2 * R + 1) * sc; im = Image.new("RGB", (pw * 3 + 8, pw), (255, 255, 255))
for i, nm in enumerate(("47m", "23m", "12m")):
    wat, tr, k, *_ = res[nm]; P = Image.new("RGB", (pw, pw))
    px = P.load()
    for yy_ in range(2 * R + 1):
        for xx_ in range(2 * R + 1):
            fy, fx = sy - R + yy_, sx - R + xx_
            if not (0 <= fy < NFY and 0 <= fx < NFX): continue
            a, b = fy // k, fx // k
            if a >= wat.shape[0] or b >= wat.shape[1]: continue
            c = (255, 230, 0) if tr[a, b] else ((60, 150, 255) if wat[a, b] else (197, 92, 58))
            for u in range(sc):
                for v in range(sc): px[xx_ * sc + u, yy_ * sc + v] = c
    d = ImageDraw.Draw(P)
    for f in feats:
        pts = [((tofine(*p)[0] - (sx - R)) * sc, (tofine(*p)[1] - (sy - R)) * sc) for p in f["ln"]]
        if len(pts) > 1: d.line(pts, fill=(255, 255, 255), width=1)
    d.text((4, 3), f"{nm}", fill=(255, 255, 255))
    im.paste(P, (i * (pw + 4), 0))
im.save(S + f"proto5_{TAG}.png"); print("그림", S + f"proto5_{TAG}.png")
