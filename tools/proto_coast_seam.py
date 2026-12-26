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

# ── 항내 추정(앱 WORKER_SRC 그대로) 47m vs 12m 중첩 창 ──
import subprocess, shutil, time
INDEX = ROOT + "/app/src/main/assets/index.html"; JS = ROOT + "/tools/proto_run_worker.js"
WORK = os.environ["TEMP"] + "/nest_" + TAG; os.makedirs(WORK, exist_ok=True)
def agg(k, T=0.5):
    h, w = (NFY // k) * k, (NFX // k) * k
    return water[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3)) >= T
def make_bc(solid, ufun):
    gy, gx = solid.shape; idx = []; nbl = []; U = []; V = []; IN = []
    for y in range(gy):
        for x in range(gx):
            if solid[y, x] or not (x == 0 or y == 0 or x == gx - 1 or y == gy - 1): continue
            nx = (x == 0) - (x == gx - 1); ny = (y == 0) - (y == gy - 1)
            j = (y + ny) * gx + (x + nx); nb = -1 if solid[y + ny, x + nx] else j
            u, v = ufun(x, y); idx.append(y * gx + x); nbl.append(nb); U.append(u); V.append(v)
            IN.append(1 if (nb < 0 or u * nx + v * ny >= 0) else 0)
    return (np.array(idx, np.int32), np.array(nbl, np.int32), np.array(U, np.float32), np.array(V, np.float32), np.array(IN, np.uint8))
def run_worker(tag, solid, bc, u0=None, v0=None):
    d = WORK + "/" + tag; os.makedirs(d, exist_ok=True); gy, gx = solid.shape
    solid.astype(np.uint8).tofile(d + "/solid.bin"); bc[0].tofile(d + "/bcIdx.bin"); bc[1].tofile(d + "/bcNb.bin")
    bc[4].tofile(d + "/bcIn.bin"); bc[2].tofile(d + "/bcU.bin"); bc[3].tofile(d + "/bcV.bin")
    job = {"gx": gx, "gy": gy, "dir": d, "u0": u0 is not None}
    if u0 is not None: u0.astype(np.float32).ravel().tofile(d + "/u0.bin"); v0.astype(np.float32).ravel().tofile(d + "/v0.bin")
    json.dump(job, open(d + "/job.json", "w"))
    r = subprocess.run(["node", JS, INDEX, d + "/job.json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: print("worker 실패", r.stdout[-300:], r.stderr[-300:]); sys.exit(1)
    info = json.loads(r.stdout.strip().splitlines()[-1])
    u = np.fromfile(d + "/u.bin", np.float32).reshape(gy, gx); v = np.fromfile(d + "/v.bin", np.float32).reshape(gy, gx)
    return u, v, info
def bil(arr, solid, fx, fy):                      # 부모 격자(칸 중심 기준) 쌍선형, 벽 칸은 가중 0
    gy, gx = arr.shape; x = fx - 0.5; y = fy - 0.5; x0 = int(math.floor(x)); y0 = int(math.floor(y)); tx = x - x0; ty = y - y0
    s = 0.0; w = 0.0
    for yy, wy in ((y0, 1 - ty), (y0 + 1, ty)):
        for xx, wx in ((x0, 1 - tx), (x0 + 1, tx)):
            if 0 <= xx < gx and 0 <= yy < gy and not solid[yy, xx]: s += arr[yy, xx] * wx * wy; w += wx * wy
    return s / w if w > 1e-9 else 0.0
sx, sy = tofine(SLON, SLAT); sx, sy = int(sx), int(sy)
S47 = ~agg(4)                                      # 47m 마스크(벽=True)
HF = 85; fx0, fy0 = sx - HF, sy - HF; W12 = 2 * HF + 1
sub = water[fy0:fy0 + W12, fx0:fx0 + W12]; S12 = ~sub
assert sub.shape == (W12, W12), sub.shape
SPD = 0.07                                         # 앱에서 최대 유속이 가리키는 격자 속도(scale=0.07/mx)
# ── 이음매 점검: 창 크기·마스크 종류별로 47m 결과와 열린 바다 값이 얼마나 맞는지 ──
BANDS = [(0, 300), (300, 600), (600, 1000), (1000, 1500), (1500, 2000)]
bc47 = make_bc(S47, lambda x, y: (SPD, 0.0))
u47, v47, i47 = run_worker("seam47", S47, bc47); s47 = np.hypot(u47, v47) / SPD
def child(HF, mode):
    W = 2 * HF + 1; x0, y0 = sx - HF, sy - HF
    if mode == "통제(47m 마스크를 키움)":
        up = np.kron(S47, np.ones((4, 4), bool)); sol = up[y0:y0 + W, x0:x0 + W]
    else: sol = ~water[y0:y0 + W, x0:x0 + W]
    if sol.shape != (W, W): return None
    gu = np.zeros((W, W), np.float32); gv = np.zeros((W, W), np.float32)
    for yy in range(W):
        for xx in range(W):
            if sol[yy, xx]: continue
            px = (x0 + xx + 0.5) / 4; py = (y0 + yy + 0.5) / 4
            gu[yy, xx] = bil(u47, S47, px, py); gv[yy, xx] = bil(v47, S47, px, py)
    bc = make_bc(sol, lambda x, y: (gu[y, x], gv[y, x]))
    u, v, info = run_worker(f"seam_{mode[:2]}_{HF}", sol, bc, gu, gv)
    return sol, np.hypot(u, v) / SPD, info, x0, y0, W
def bands(sol, spd, x0, y0, W, HF):
    res = []
    for lo, hi in BANDS:
        d = []
        for yy in range(0, W - 3, 4):
            for xx in range(0, W - 3, 4):
                if sol[yy:yy + 4, xx:xx + 4].any(): continue
                r = math.hypot(yy + 2 - HF, xx + 2 - HF) * 11.7
                if not (lo <= r < hi): continue
                py, px = int((y0 + yy + 2) // 4), int((x0 + xx + 2) // 4)
                if S47[py, px]: continue
                d.append(spd[yy:yy + 4, xx:xx + 4].mean() - s47[py, px])
        res.append((len(d), float(np.mean(np.abs(d))) if d else float("nan"), float(np.mean(d)) if d else float("nan")))
    return res
print(f"[{TAG}] 47m 구역 {i47['sec']:.1f}초")
for HF in (85, 127, 170):
    for mode in ("통제(47m 마스크를 키움)", "정밀 12m 마스크"):
        r = child(HF, mode)
        if r is None: print(f"[{TAG}] HF={HF} {mode}: 창이 계산 영역 밖"); continue
        sol, spd, info, x0, y0, W = r
        bs = bands(sol, spd, x0, y0, W, HF)
        print(f"[{TAG}] 창 {W*11.7/1000:.1f}km {mode} {info['sec']:.1f}초 | 거리대별 평균|차|(편향): " + "  ".join(f"{lo}-{hi}m {b[1]:.3f}({b[2]:+.3f},n={b[0]})" for (lo, hi), b in zip(BANDS, bs)))
