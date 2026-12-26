#!/usr/bin/env python3
"""정밀 해안선 → 12m(11.7m) 칸 마스크 타일 (시제품; 47m 타일 make_coast_tiles.py의 세밀판).
칸 = 줌17 픽셀 ÷ 12 (= 줌15 픽셀 ÷ 3), 타일 512×512칸(약 6km). 값 0 물 · 1 육지 · 2 방파제·방사제 벽(선이 지나는 칸, 물로 칠해지지 않음).
12m에서는 줄이기 없이 선(폭 1칸)을 그대로 그리므로 선이 지나는 칸은 육지/물이 아니라 선 칸이다.
  - 선 칸 중 물 영역에 닿고 방파제 선이면 2, 나머지 선 칸은 인접 영역 다수결(물 영역 쪽 이웃이 더 많으면 물, 아니면 육지).
물 영역: 선이 막은 4방향 연결 영역 중 씨앗이 든 것. 씨앗 = BADA 수심≥1m 점 + 47m 타일(--coarse)의 '이웃 8칸이 모두 물'인 칸 안쪽(수심점이 없는 좁은 항 보강).
사용: python tools/make_coast_tiles12.py --coast <gz> --bada <gz> --coarse <47m타일폴더> --out <dir> [--bbox ..] [--only bx,by ..]"""
import argparse, gzip, json, math, os, time, zlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CELL_PX = 3; TILE = 512; MARGIN = 48; Z15 = 256 * 2 ** 15
REACH = 40                           # 씨앗에서 번질 수 있는 칸 수(≈470m)
COARSE_TILE = 512; RATIO = 4          # 47m 칸 1개 = 12m 칸 4×4
def px(lon, lat):
    x = (lon + 180) / 360 * Z15; y = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * Z15
    return x, y
ap = argparse.ArgumentParser()
ap.add_argument('--coast', required=True); ap.add_argument('--bada', required=True); ap.add_argument('--coarse', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--bbox', nargs=4, type=float, default=[124.5, 33.0, 131.9, 38.7]); ap.add_argument('--only', nargs='*'); ap.add_argument('--bada-cache', default=None)
a = ap.parse_args(); W, S, E, N = a.bbox; os.makedirs(a.out, exist_ok=True); t0 = time.time()
with gzip.open(a.coast, 'rt', encoding='utf-8') as f: gj = json.load(f)
lines = []
for ft in gj['features']:
    g = ft['geometry']; parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]; cat = int(ft['properties'].get('cat_coa') or 99)
    for p in parts:
        arr = np.asarray(p, float)
        if len(arr) < 2: continue
        x, y = px(arr[:, 0], arr[:, 1]); lines.append((cat, np.stack([x / CELL_PX, y / CELL_PX], 1)))
del gj; print(f"선 {len(lines)}개 ({time.time()-t0:.0f}s)", flush=True)
tiles_with = {}
for i, (cat, ar) in enumerate(lines):
    # 여백(MARGIN)까지 겹치는 선을 모두 그 타일에 넣는다(안 그러면 경계 근처 선이 빠져 바다·육지 영역이 여백으로 이어진다)
    for bx in range(int((ar[:, 0].min() - MARGIN) // TILE), int((ar[:, 0].max() + MARGIN) // TILE) + 1):
        for by in range(int((ar[:, 1].min() - MARGIN) // TILE), int((ar[:, 1].max() + MARGIN) // TILE) + 1): tiles_with.setdefault((bx, by), []).append(i)
x0, y0 = px(W, N); x1, y1 = px(E, S)
want = {k: v for k, v in tiles_with.items() if x0 / CELL_PX / TILE - 1 <= k[0] <= x1 / CELL_PX / TILE and y0 / CELL_PX / TILE - 1 <= k[1] <= y1 / CELL_PX / TILE}
if a.only: want = {k: v for k, v in want.items() if f"{k[0]},{k[1]}" in a.only}
print(f"선이 지나는 12m 타일 {len(tiles_with)}개, 이번에 만들 {len(want)}개", flush=True)
if a.bada_cache and os.path.exists(a.bada_cache): seeds = np.load(a.bada_cache)
else:
    sx = []; sy = []
    with (gzip.open if a.bada.endswith('.gz') else open)(a.bada, 'rt') as f:
        f.readline()
        for ln in f:
            p = ln.split()
            if len(p) != 3: continue
            try: lo, la, d = float(p[0]), float(p[1]), float(p[2])
            except ValueError: continue
            if d < 1 or lo < W - .2 or lo > E + .2 or la < S - .2 or la > N + .2: continue
            sx.append(lo); sy.append(la)
    X, Y = px(np.array(sx), np.array(sy)); seeds = np.stack([X / CELL_PX, Y / CELL_PX], 1)
    if a.bada_cache: np.save(a.bada_cache, seeds)
print(f"수심 씨앗 {len(seeds)}점 ({time.time()-t0:.0f}s)", flush=True)
cache = {}
def coarse_tile(cbx, cby):
    k = (cbx, cby)
    if k not in cache:
        fp = os.path.join(a.coarse, f"{cbx}_{cby}.bin")
        cache[k] = np.frombuffer(zlib.decompress(open(fp, 'rb').read()), np.uint8).reshape(COARSE_TILE, COARSE_TILE) if os.path.exists(fp) else None
    return cache[k]
def coarse_state(cx, cy):               # 47m 전역 칸 → 값(0/1/2), 없으면 -1
    t = coarse_tile(cx // COARSE_TILE, cy // COARSE_TILE)
    return -1 if t is None else int(t[cy % COARSE_TILE, cx % COARSE_TILE])
idx = {"cell_px": CELL_PX, "tile": TILE, "z": 17, "states": {"0": "물", "1": "육지", "2": "방파제·방사제 벽"}, "tiles": []}; tot = 0
for (bx, by), li in sorted(want.items()):
    t1 = time.time(); fx0, fy0 = bx * TILE - MARGIN, by * TILE - MARGIN; n = TILE + 2 * MARGIN
    lim = Image.new('L', (n, n), 0); wim = Image.new('L', (n, n), 0); fim = Image.new('L', (n, n), 0); dl = ImageDraw.Draw(lim); dw = ImageDraw.Draw(wim); df = ImageDraw.Draw(fim)
    for i in li:
        cat, ar = lines[i]; pts = [(u - fx0, v - fy0) for u, v in ar]; dl.line(pts, fill=255, width=1)
        if cat in (11, 12):
            dw.line(pts, fill=255, width=1)
            # 닫힌 윤곽선(폭 좁은 방파제 몸통)은 안쪽까지 벽으로 채운다 — 안쪽이 물·육지 점으로 남는 것을 막는다(2026-12-18 전국 점검)
            if len(pts) >= 4 and abs(pts[0][0] - pts[-1][0]) < 0.5 and abs(pts[0][1] - pts[-1][1]) < 0.5: df.polygon(pts, fill=255)
    line = np.asarray(lim) > 0; wall = np.asarray(wim) > 0; bodyfill = np.asarray(fim) > 0
    lab, _ = ndimage.label(~line)
    m = (seeds[:, 0] >= fx0) & (seeds[:, 0] < fx0 + n) & (seeds[:, 1] >= fy0) & (seeds[:, 1] < fy0 + n)
    seedlab = set(lab[(seeds[m, 1] - fy0).astype(int), (seeds[m, 0] - fx0).astype(int)].tolist())
    # 47m 타일의 '이웃 8칸이 모두 물'인 칸 안쪽 한 점씩
    cx_lo, cx_hi, cy_lo, cy_hi = fx0 // RATIO, (fx0 + n) // RATIO, fy0 // RATIO, (fy0 + n) // RATIO
    for cy in range(cy_lo, cy_hi + 1):
        for cx in range(cx_lo, cx_hi + 1):
            if coarse_state(cx, cy) != 0: continue
            if any(coarse_state(cx + dx, cy + dy) != 0 for dx in (-1, 0, 1) for dy in (-1, 0, 1)): continue
            px_, py_ = cx * RATIO + 2 - fx0, cy * RATIO + 2 - fy0
            if 0 <= px_ < n and 0 <= py_ < n and lab[py_, px_] > 0: seedlab.add(int(lab[py_, px_]))
    seedlab.discard(0)
    region = np.isin(lab, list(seedlab))
    # 해안선이 끊긴 곳으로 번지는 것 방지: 씨앗(BADA + 47m 물 칸 점)에서 REACH칸 안만 물
    seedmask = np.zeros(region.shape, bool)
    sxx = (seeds[m, 0] - fx0).astype(int); syy = (seeds[m, 1] - fy0).astype(int); seedmask[syy, sxx] = True
    for cy in range(cy_lo, cy_hi + 1):
        for cx in range(cx_lo, cx_hi + 1):
            # 씨앗 조건을 위의 영역 선택과 같게(이웃 8칸이 모두 물인 47m 칸만). 해안 칸의 물 표시가 12m로 번지는 것을 막는다(T-S06 지적)
            if coarse_state(cx, cy) == 0 and all(coarse_state(cx + dx, cy + dy) == 0 for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                qx, qy = cx * RATIO + 2 - fx0, cy * RATIO + 2 - fy0
                if 0 <= qx < n and 0 <= qy < n: seedmask[qy, qx] = True
    seedmask &= region; water = seedmask.copy(); cross = ndimage.generate_binary_structure(2, 1)
    for _ in range(REACH): water = ndimage.binary_dilation(water, structure=cross, mask=region)
    # 선 칸: 물 영역과 4방향으로 이웃하면 (방파제 선이면 2, 아니면 물), 아니면 육지. (선 폭 1칸이라 가장자리 기준으로 충분)
    nb = ndimage.binary_dilation(water, structure=ndimage.generate_binary_structure(2, 1))
    st = np.ones((n, n), np.uint8); st[water] = 0
    st[line & nb & ~water] = 0
    st[wall & nb] = 2
    st[bodyfill] = 2
    # 모서리 열기: 벽 칸 둘이 대각선으로만 맞닿아 서로 다른 물 영역(항 안쪽 / 바깥)을 갈라놓으면 한쪽 벽 칸을 물로 연다.
    # 칸(11.7m)이 실제 방파제·부두 폭보다 굵어 20~30m 입구가 0폭이 되는 것을 푼다(석병항 2026-12-18). 벽(2)만, 육지(1)는 안 건드림.
    for _ in range(4):
        wl, _n = ndimage.label(st == 0); chg = 0
        qa = st[:-1, :-1] == 2; qd = st[1:, 1:] == 2; qb = st[:-1, 1:] == 0; qc = st[1:, :-1] == 0
        m1 = qa & qd & qb & qc & (wl[:-1, 1:] != wl[1:, :-1])
        ys, xs = np.nonzero(m1)
        for y0, x0 in zip(ys, xs):
            if st[y0, x0] == 2: st[y0, x0] = 0; chg += 1
        qa = st[:-1, 1:] == 2; qd = st[1:, :-1] == 2; qb = st[:-1, :-1] == 0; qc = st[1:, 1:] == 0
        wl, _n = ndimage.label(st == 0)
        m2 = qa & qd & qb & qc & (wl[:-1, :-1] != wl[1:, 1:])
        ys, xs = np.nonzero(m2)
        for y0, x0 in zip(ys, xs):
            if st[y0, x0 + 1] == 2: st[y0, x0 + 1] = 0; chg += 1
        if not chg: break
    st = st[MARGIN:MARGIN + TILE, MARGIN:MARGIN + TILE]
    z = zlib.compress(st.tobytes(), 9); open(os.path.join(a.out, f"{bx}_{by}.bin"), 'wb').write(z); tot += len(z)
    idx["tiles"].append({"bx": bx, "by": by, "bytes": len(z), "water": int((st == 0).sum()), "land": int((st == 1).sum()), "wall": int((st == 2).sum())})
    print(f"  12m 타일 {bx}_{by}: {len(z)/1024:.0f}KB (물 {int((st==0).sum())} 육지 {int((st==1).sum())} 벽 {int((st==2).sum())}, 선 {len(li)}, 씨앗 {len(seedlab)}) {time.time()-t1:.1f}s", flush=True)
json.dump(idx, open(os.path.join(a.out, 'index.json'), 'w'))
print(f"완료: 12m 타일 {len(want)}개 합계 {tot/1024:.0f}KB, {time.time()-t0:.0f}s")
