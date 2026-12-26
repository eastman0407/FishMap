#!/usr/bin/env python3
"""정밀 해안선 → 항내 추정 육지·바다 마스크 타일 (시제품, 앱 코드는 아직 안 읽음).
입력: 해안선 전체본(DB/coastal_points/datago_15083948_coastline_full.geojson.gz), 수심 BADA(DB/BADA2024_v1.1.txt.gz, 물 씨앗).
출력: <out>/<bx>_<by>.bin(deflate) + index.json.
격자: 앱 항내 격자와 같은 전역 칸(웹 메르카토르 줌15 픽셀 ÷ 12, 칸 ≈47m). 타일 = 512×512칸(≈24km), 칸 값 0 물 · 1 육지 · 2 방파제·방사제 벽(물 비율은 물이지만 선이 지나는 칸).
방법: 칸의 1/4(11.7m, 줌15 3픽셀)로 선을 그리고, 선이 막은 영역 중 BADA 수심≥1m 점이 든 영역을 물로 채운 뒤 4×4 물 비율 0.5 문턱으로 줄인다(검토 보고서 §3·§7).
사용: python tools/make_coast_tiles.py --coast <geojson.gz> --bada DB/BADA2024_v1.1.txt.gz --out <dir> [--bbox W S E N] [--only bx,by ...]"""
import argparse, gzip, json, math, os, time, zlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CELL_PX = 12; SUB = 4; TILE = 512; MARGIN = 16        # 칸 단위
REACH = 40                                            # 씨앗에서 번질 수 있는 세밀 칸 수(11.7m×40 ≈ 470m)
Z15 = 256 * 2 ** 15
def px(lon, lat):
    x = (lon + 180) / 360 * Z15
    y = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * Z15
    return x, y
ap = argparse.ArgumentParser()
ap.add_argument('--coast', required=True); ap.add_argument('--bada', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--bbox', nargs=4, type=float, default=[124.5, 33.0, 131.9, 38.7]); ap.add_argument('--only', nargs='*')
ap.add_argument('--bada-cache', default=None)
a = ap.parse_args(); W, S, E, N = a.bbox
os.makedirs(a.out, exist_ok=True); t0 = time.time()

# 1) 해안선 읽기(칸 좌표로 바꿔 보관)
with gzip.open(a.coast, 'rt', encoding='utf-8') as f: gj = json.load(f)
lines = []   # (cat, Nx2 float array of 칸 좌표)
for ft in gj['features']:
    g = ft['geometry']; parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
    cat = int(ft['properties'].get('cat_coa') or 99)
    for p in parts:
        arr = np.asarray(p, float)
        if len(arr) < 2: continue
        x, y = px(arr[:, 0], arr[:, 1]); lines.append((cat, np.stack([x / CELL_PX, y / CELL_PX], 1)))
del gj
print(f"선 {len(lines)}개 읽음 ({time.time()-t0:.0f}s)", flush=True)
# 선 → 타일 색인
tiles_with = {}
for i, (cat, ar) in enumerate(lines):
    # 여백(MARGIN)까지 겹치는 선을 모두 그 타일에 넣는다. 안 그러면 타일 경계 근처 선이 빠져 바다·육지 영역이 여백으로 이어진다(실안 본토가 물이 된 원인)
    for bx in range(int((ar[:, 0].min() - MARGIN) // TILE), int((ar[:, 0].max() + MARGIN) // TILE) + 1):
        for by in range(int((ar[:, 1].min() - MARGIN) // TILE), int((ar[:, 1].max() + MARGIN) // TILE) + 1):
            tiles_with.setdefault((bx, by), []).append(i)
x0, y0 = px(W, N); x1, y1 = px(E, S)
want = {k: v for k, v in tiles_with.items() if x0 / CELL_PX / TILE - 1 <= k[0] <= x1 / CELL_PX / TILE and y0 / CELL_PX / TILE - 1 <= k[1] <= y1 / CELL_PX / TILE}
if a.only: want = {k: v for k, v in want.items() if f"{k[0]},{k[1]}" in a.only}
print(f"선이 지나는 타일 {len(tiles_with)}개, 이번에 만들 타일 {len(want)}개", flush=True)

# 2) 수심 씨앗(BADA ≥1m) — 만들 타일 범위 점만
need = [(bx, by) for bx, by in want]
bx_min, bx_max = min(k[0] for k in need) - 1, max(k[0] for k in need) + 1; by_min, by_max = min(k[1] for k in need) - 1, max(k[1] for k in need) + 1
cache = a.bada_cache
if cache and os.path.exists(cache): seeds = np.load(cache)
else:
    sx = []; sy = []; opn = gzip.open if a.bada.endswith('.gz') else open
    with opn(a.bada, 'rt') as f:
        f.readline()
        for ln in f:
            p = ln.split()
            if len(p) != 3: continue
            try: lo, la, d = float(p[0]), float(p[1]), float(p[2])
            except ValueError: continue
            if d < 1 or lo < W - .2 or lo > E + .2 or la < S - .2 or la > N + .2: continue
            sx.append(lo); sy.append(la)
    X, Y = px(np.array(sx), np.array(sy)); seeds = np.stack([X / CELL_PX, Y / CELL_PX], 1)
    if cache: np.save(cache, seeds)
print(f"수심 씨앗 {len(seeds)}점 ({time.time()-t0:.0f}s)", flush=True)

# 3) 타일마다 만들기
idx = {"cell_px": CELL_PX, "tile": TILE, "z": 15, "states": {"0": "물", "1": "육지", "2": "방파제·방사제 벽"}, "tiles": []}
tot = 0
for (bx, by), li in sorted(want.items()):
    t1 = time.time()
    cx0, cy0 = bx * TILE - MARGIN, by * TILE - MARGIN; n = TILE + 2 * MARGIN; fw = n * SUB
    lim = Image.new('L', (fw, fw), 0); wim = Image.new('L', (fw, fw), 0); dl = ImageDraw.Draw(lim); dw = ImageDraw.Draw(wim)
    for i in li:
        cat, ar = lines[i]; pts = [((u - cx0) * SUB, (v - cy0) * SUB) for u, v in ar]
        dl.line(pts, fill=255, width=1)
        if cat in (11, 12): dw.line(pts, fill=255, width=1)
    line = np.asarray(lim) > 0; wall = np.asarray(wim) > 0
    lab, nl = ndimage.label(~line)                         # 4방향 연결
    m = (seeds[:, 0] >= cx0) & (seeds[:, 0] < cx0 + n) & (seeds[:, 1] >= cy0) & (seeds[:, 1] < cy0 + n)
    sxx = ((seeds[m, 0] - cx0) * SUB).astype(int); syy = ((seeds[m, 1] - cy0) * SUB).astype(int)
    ids = np.unique(lab[syy, sxx]); ids = ids[ids > 0]
    region = np.isin(lab, ids)
    # 해안선이 끊긴 곳(강 하구 등)으로 바다 영역이 육지까지 번지는 것을 막는다: 씨앗에서 열린 칸을 따라 REACH칸(≈470m) 안만 물
    seedmask = np.zeros(region.shape, bool); seedmask[syy, sxx] = True; seedmask &= region
    water = seedmask.copy(); cross = ndimage.generate_binary_structure(2, 1)
    for _ in range(REACH): water = ndimage.binary_dilation(water, structure=cross, mask=region)
    frac = water.reshape(n, SUB, n, SUB).mean(axis=(1, 3)); wc = wall.reshape(n, SUB, n, SUB).any(axis=(1, 3))
    st = np.where(frac >= 0.5, np.where(wc, 2, 0), 1).astype(np.uint8)[MARGIN:MARGIN + TILE, MARGIN:MARGIN + TILE]
    sc = ((seeds[m, 0] - bx * TILE)).astype(int); sr = ((seeds[m, 1] - by * TILE)).astype(int)
    ok = (sc >= 0) & (sc < TILE) & (sr >= 0) & (sr < TILE); seed_land = int((st[sr[ok], sc[ok]] == 1).sum()); seed_n = int(ok.sum())   # 수심≥1m 점이 육지 칸에 든 수(자체 점검)
    raw = st.tobytes(); z = zlib.compress(raw, 9)
    open(os.path.join(a.out, f"{bx}_{by}.bin"), 'wb').write(z); tot += len(z)
    idx["tiles"].append({"bx": bx, "by": by, "bytes": len(z), "water": int((st == 0).sum()), "land": int((st == 1).sum()), "wall": int((st == 2).sum()), "seeds": int(m.sum()), "seed_in_land": seed_land, "seed_in": seed_n})
    print(f"  타일 {bx}_{by}: {len(z)/1024:.0f}KB (물 {int((st==0).sum())} 육지 {int((st==1).sum())} 벽 {int((st==2).sum())}, 선 {len(li)}, 씨앗 {int(m.sum())}) {time.time()-t1:.1f}s", flush=True)
json.dump(idx, open(os.path.join(a.out, 'index.json'), 'w'))
tl = sum(t["seed_in_land"] for t in idx["tiles"]); tn = sum(t["seed_in"] for t in idx["tiles"])
print(f"자체 점검: 수심>=1m 점 {tn}개 중 육지 칸에 든 것 {tl}개 ({100*tl/max(1,tn):.2f}%)")
print(f"완료: 타일 {len(want)}개 합계 {tot/1024:.0f}KB, {time.time()-t0:.0f}s")
