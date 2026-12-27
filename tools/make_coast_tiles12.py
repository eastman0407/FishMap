#!/usr/bin/env python3
"""정밀 해안선 → 12m(11.7m) 칸 바다·뭍 타일 (assets/coast12). 2026-12-24 판정 방식을 바꿨다.
칸 = 줌17 픽셀 ÷ 12 (= 줌15 픽셀 ÷ 3), 타일 512×512칸(약 6km). 값 0 물 · 1 육지 · 2 방파제·방사제 벽.

옛 방식: 수심점이 하나라도 떨어진 구역을 물로 보고 점에서 40칸(약 470m)까지 칠했다. 해안선 바로 위에 떨어진 점 하나가
  곶·작은 섬을 통째로 바다로 만들었고(노량 앞·비양도), 수심점이 없는 바다(강화 남쪽·아산만 안쪽)는 뭍이 됐다.
지금 방식: 전국을 해안선으로 나눈 구역을 타일을 넘어 이어 세고, 수심점이 가장 많이 든 구역 하나만 바다로 본다.
  바다 구역은 266칸에 한 점, 본토는 1천만 칸에 한 점이라 뚜렷이 갈린다. 바다 구역은 해안선까지 전부 물이다.
  - 북한 쪽은 해안선 자료가 없다. 타일이 닿는 곳은 한강 하구뿐이라 강 가운데 선(RIVER) 위만 막는다.
    (처음에는 북위 37.7° 위 전체에 옛 방식을 남겨, 고성 북쪽·백령·연평·석모수로 바다가 뭍이었다)
  - 선 굵기(한 칸) 때문에 바다와 끊긴 항 안쪽 물(BASIN)은 지도 그림으로 확인한 곳만 물로 둔다.
공식 해안선에 없는 방파제(--extra, 2026-12-27): OSM 선 가운데 위성사진에서 물 위로 드러난 것만 골라 벽(2)으로 더한다.
  물속 구조물, 밀물에 잠기는 갯벌 선착장, 사진으로 확인 못 한 곳은 넣지 않는다.
  BASIN에 맹방 방파제 속(37.4192)과 후포 물양장(36.6765)이 잘못 들어 있던 것을 뺐다.
얇은 구조물: 칸보다 좁은 둑·안벽·바위는 종류와 상관없이 벽(2)으로 남긴다(2026-12-27).
사용: python tools/make_coast_tiles12.py --coast <해안선 geojson.gz> --bada DB/BADA2024_v1.1.txt.gz --extra DB/coastal_points/extra_breakwaters.json --out <dir> [--cache <dir>]"""
import argparse, gzip, json, math, os, time, zlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

CELL_PX = 3; TILE = 512; MARGIN = 48; G = 64; Z15 = 256 * 2 ** 15
BASIN = [(37.7345, 128.9902), (34.9583, 127.8362), (36.0261, 129.5779), (34.4143, 126.8462), (34.4496, 127.0337), (34.9228, 128.3511), (33.3989, 126.2428), (34.3943, 126.7104), (34.356, 126.8382), (33.3234, 126.1663), (33.3905, 126.2281), (34.2037, 126.9046), (34.7336, 127.7398), (33.4952, 126.4252)]
# 한강 하구 가운데 선(경도, 위도). 건너편 해안선이 자료에 없어 이 선 위는 물로 두지 않는다. 다른 곳은 위도로 자르지 않는다
RIVER = [(126.1478, 37.7197), (126.178, 37.7218), (126.2, 37.7761), (126.2164, 37.8087), (126.237, 37.8282), (126.3263, 37.8358), (126.4087, 37.8434), (126.4499, 37.8304), (126.5186, 37.7848), (126.5872, 37.7653), (126.6422, 37.7924)]
def north(la, lo): x, y = zip(*RIVER); return (lo > x[0]) & (lo < x[-1]) & (la > np.interp(lo, x, y))
def px(lon, lat):
    x = (lon + 180) / 360 * Z15; y = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * Z15
    return x / CELL_PX, y / CELL_PX
def lonlat(cx, cy):
    n = Z15 / CELL_PX; return cx / n * 360 - 180, np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * cy / n))))
ap = argparse.ArgumentParser()
ap.add_argument('--coast', required=True); ap.add_argument('--bada', required=True); ap.add_argument('--out', required=True); ap.add_argument('--cache'); ap.add_argument('--extra', required=True)
ap.add_argument('--bbox', nargs=4, type=float, default=[124.5, 33.0, 131.9, 38.7])
a = ap.parse_args(); W, S, E, N = a.bbox; os.makedirs(a.out, exist_ok=True); t0 = time.time()
def cached(name, fn):
    p = a.cache and os.path.join(a.cache, name)
    if p and os.path.exists(p): return dict(np.load(p))
    r = fn(); p and np.savez(p, **r); return r
def read_coast():
    with gzip.open(a.coast, 'rt', encoding='utf-8') as f: gj = json.load(f)
    P, O, K = [], [0], []
    for ft in gj['features']:
        g = ft['geometry']; cat = int(ft['properties'].get('cat_coa') or 99)
        for p in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
            if len(p) < 2: continue
            v = np.asarray(p, float); P.append(np.stack(px(v[:, 0], v[:, 1]), 1)); O.append(O[-1] + len(v)); K.append(cat)
    return dict(P=np.concatenate(P), O=np.array(O), K=np.array(K))
def read_bada():
    with gzip.open(a.bada, 'rb') as f: raw = f.read()
    v = np.array(raw[raw.index(b'\n') + 1:].split(), dtype=float).reshape(-1, 3)
    v = v[(v[:, 0] > W - .5) & (v[:, 0] < E + .3) & (v[:, 1] > S - .2) & (v[:, 1] < N + .2)]; x, y = px(v[:, 0], v[:, 1]); return dict(x=x, y=y, d=v[:, 2])
c = cached('lines.npz', read_coast); P, O, K = c['P'], c['O'], c['K']
b = cached('bada.npz', read_bada); BX, BY = b['x'], b['y']; print(f"선 {len(K)} · 수심점 {len(BX)} ({time.time()-t0:.0f}s)", flush=True)
SEG = [P[O[i]:O[i + 1]] for i in range(len(K))]; CAT = list(K)
# 끊긴 끝: 서로 가까우면 잇고, 북쪽 끝 두 곳은 북쪽으로 막는다(본토가 바다와 한 구역이 되지 않게)
x0, y0 = px(W, N); x1, y1 = px(E, S); TX0, TX1, TY0, TY1 = int(x0 // TILE) - 1, int(x1 // TILE) + 1, int(y0 // TILE) - 1, int(y1 // TILE) + 1
ends = np.concatenate([P[O[:-1]], P[O[1:] - 1]]); r = np.round(ends * 20).astype(np.int64); key = r[:, 0] * 10 ** 9 + r[:, 1]
_, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); loose = ends[cnt[inv] == 1]
for i, e in enumerate(loose):
    lo, la = lonlat(*e); near = [f for j, f in enumerate(loose) if j != i and np.hypot(*(e - f)) < 30]
    if near: SEG.append(np.array([e, near[0]])); CAT.append(0)
    elif la > 37.7: SEG.append(np.array([e, [e[0], (TY0 - 1) * TILE]])); CAT.append(0)
def length_m(v): return float(np.hypot(*np.diff(v, axis=0).T).sum()) * 11.7 * math.cos(math.radians(lonlat(*v[0])[1]))
THIN = [CAT[i] != 0 and (CAT[i] not in (54, 99) or length_m(v) >= 60) for i, v in enumerate(SEG)]
by_tile = {}
for i, v in enumerate(SEG):
    for bx in range(int((v[:, 0].min() - G) // TILE), int((v[:, 0].max() + G) // TILE) + 1):
        for by in range(int((v[:, 1].min() - G) // TILE), int((v[:, 1].max() + G) // TILE) + 1): by_tile.setdefault((bx, by), []).append(i)
want = set()
for v in SEG[:len(K)]:
    for bx in range(int((v[:, 0].min() - MARGIN) // TILE), int((v[:, 0].max() + MARGIN) // TILE) + 1):
        for by in range(int((v[:, 1].min() - MARGIN) // TILE), int((v[:, 1].max() + MARGIN) // TILE) + 1): want.add((bx, by))
want = {k for k in want if x0 / TILE - 1 <= k[0] <= x1 / TILE and y0 / TILE - 1 <= k[1] <= y1 / TILE}
EXTRA = {}   # 공식 해안선에 없는 방파제(위성사진으로 확인한 OSM 선)
for it in (json.load(open(a.extra, encoding='utf-8'))['items']):
    v = np.asarray(it['line'], float); v = np.stack(px(v[:, 0], v[:, 1]), 1)
    for bx in range(int((v[:, 0].min() - G) // TILE), int((v[:, 0].max() + G) // TILE) + 1):
        for by in range(int((v[:, 1].min() - G) // TILE), int((v[:, 1].max() + G) // TILE) + 1): EXTRA.setdefault((bx, by), []).append(v)
def draw_extra(k, m):
    im = Image.new('L', (TILE + 2 * m, TILE + 2 * m), 0); d = ImageDraw.Draw(im); ox, oy = k[0] * TILE - m, k[1] * TILE - m
    for v in EXTRA.get(k, []):
        p = [(x - ox, y - oy) for x, y in v]; d.line(p, fill=255, width=1)
        if len(p) >= 4 and p[0] == p[-1]: d.polygon(p, fill=255)
    return np.asarray(im) > 0
def draw(k, idx, m, fill=False):
    im = Image.new('L', (TILE + 2 * m, TILE + 2 * m), 0); d = ImageDraw.Draw(im); ox, oy = k[0] * TILE - m, k[1] * TILE - m
    for i in idx:
        p = [(u - ox, v - oy) for u, v in SEG[i]]
        if not fill: d.line(p, fill=255, width=1)
        elif len(p) >= 4 and abs(p[0][0] - p[-1][0]) < .5 and abs(p[0][1] - p[-1][1]) < .5: d.polygon(p, fill=255)
    return np.asarray(im) > 0
# 1) 타일마다 구역을 나누고 타일 가장자리에서 잇는다
par = [0]; nin = [0]; area = [0]
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
tk = (BX // TILE).astype(int) * 100000 + (BY // TILE).astype(int); order = np.argsort(tk); tks = tk[order]
def pts(k): i, j = np.searchsorted(tks, [k[0] * 100000 + k[1]] * 2 + np.array([0, 1])); q = order[i:j]; return (BX[q] - k[0] * TILE).astype(int).clip(0, TILE - 1), (BY[q] - k[1] * TILE).astype(int).clip(0, TILE - 1)
LAB = {}; edge = {}
for bx in range(TX0, TX1 + 1):
    for by in range(TY0, TY1 + 1):
        k = (bx, by); ix, iy = pts(k); base = len(par) - 1
        if k not in by_tile: par.append(base + 1); nin.append(len(ix)); area.append(TILE * TILE); edge[k] = (np.full(TILE, base + 1),) * 4; continue
        lab, n = ndimage.label(~draw(k, by_tile[k], G)[G:-G, G:-G]); g = np.where(lab > 0, lab + base, 0).astype(np.int32)
        c_ = np.bincount(lab[iy, ix], minlength=n + 1); par += range(base + 1, base + n + 1); nin += c_[1:].tolist(); area += np.bincount(lab.ravel(), minlength=n + 1)[1:].tolist()
        LAB[k] = g; edge[k] = (g[0], g[-1], g[:, 0], g[:, -1])
for (bx, by), e in edge.items():
    for k2, i, j in (((bx + 1, by), 3, 2), ((bx, by + 1), 1, 0)):
        if k2 in edge:
            p, q = e[i], edge[k2][j]; m = (p > 0) & (q > 0)
            for u, v in set(zip(p[m].tolist(), q[m].tolist())): u, v = find(u), find(v); par[max(u, v)] = min(u, v)
root = np.array([find(i) for i in range(len(par))]); tot = np.bincount(root, weights=nin); size_of = np.bincount(root, weights=area); sea = int(tot.argmax()); rank = np.sort(tot)[::-1]
print(f"구역 {len(set(root.tolist()))-1} · 바다 구역 수심점 {rank[0]:.0f}, 그다음 {rank[1]:.0f} ({time.time()-t0:.0f}s)", flush=True)
assert rank[0] > 100 * rank[1], '바다 구역이 뚜렷하지 않다(해안선이 어딘가 끊겨 본토와 섞였는지 확인)'
basin = set()
for la, lo in BASIN:
    u, v = px(lo, la); k = (int(u // TILE), int(v // TILE)); q = LAB[k][max(0, int(v % TILE) - 2):int(v % TILE) + 3, max(0, int(u % TILE) - 2):int(u % TILE) + 3]
    q = root[q[q > 0]]; q = q[q != sea]; assert len(q), (la, lo)
    q = [f for f in set(q.tolist()) if size_of[f] <= 500]; assert q, (la, lo); basin.add(max(q, key=lambda f: size_of[f]))   # 옆의 섬·본토(500칸 넘음)도, 선 사이에 낀 한 칸짜리도 고르지 않게
WAT = np.zeros(len(par), bool); WAT[1:] = (root[1:] == sea) | np.isin(root[1:], list(basin))
def water_of(k):
    if k not in edge: return np.ones((TILE, TILE), bool)
    return WAT[LAB[k]] if k in LAB else np.full((TILE, TILE), WAT[edge[k][0][0]])
cross = ndimage.generate_binary_structure(2, 1); idx = {"cell_px": CELL_PX, "tile": TILE, "z": 17, "states": {"0": "물", "1": "육지", "2": "방파제·방사제 벽"}, "tiles": []}; size = 0
# 2) 타일로 굽는다
for (bx, by) in sorted(want):
    n = TILE + 2 * MARGIN; region = np.zeros((n, n), bool)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k = (bx + dx, by + dy); X, Y = MARGIN + dx * TILE, MARGIN + dy * TILE; xs, xe, ys, ye = max(0, X), min(n, X + TILE), max(0, Y), min(n, Y + TILE)
            region[ys:ye, xs:xe] = water_of(k)[ys - Y:ye - Y, xs - X:xe - X]
    lo, la = lonlat(bx * TILE - MARGIN + np.arange(n) + .5, by * TILE - MARGIN + np.arange(n) + .5); nm = north(la[:, None], lo[None, :])
    water = region & ~nm
    ids = by_tile.get((bx, by), []); wi = [i for i in ids if CAT[i] in (11, 12)]
    line = draw((bx, by), ids, MARGIN); wall = draw((bx, by), wi, MARGIN); body = draw((bx, by), wi, MARGIN, True)
    nb = ndimage.binary_dilation(water, structure=cross); st = np.ones((n, n), np.uint8); st[water] = 0
    st[line & nb & ~water] = 0; st[wall & nb] = 2; st[body] = 2
    # 얇은 구조물(2026-12-27): 폭이 칸보다 좁으면 선이 구조물 전체를 덮어 위 줄에서 통째로 물이 됐다(삼천포구항 서쪽 둑, 종류 15 안벽).
    # 선 둘레에 2×2칸 이상의 뭍이 없으면 종류와 상관없이 벽으로 남긴다. 자연 바위(54·99)는 둘레 60m 이상만
    solid_land = ndimage.binary_opening(~region & ~line, structure=np.ones((2, 2), bool))
    thin = draw((bx, by), [i for i in ids if THIN[i]], MARGIN) & ~ndimage.binary_dilation(solid_land, structure=np.ones((3, 3), bool)) & (st == 0) & ~nm
    if thin.any():   # 벽 때문에 바다와 끊긴 포구가 생기면(비양도) 그 둘레의 벽만 도로 연다
        l0, _ = ndimage.label(st == 0); c0 = np.bincount(l0.ravel()); c0[0] = 0; main = l0 == c0.argmax(); st[thin] = 2
        l1, _ = ndimage.label(st == 0); c1 = np.bincount(l1[main], minlength=l1.max() + 1); c1[0] = 0; c1[c1.argmax()] = 0
        rim = np.unique(np.concatenate([l1[0], l1[-1], l1[:, 0], l1[:, -1]])); c1[rim] = 0
        lost = np.isin(l1, np.nonzero(c1 >= 4)[0]); st[thin & ndimage.binary_dilation(lost, structure=np.ones((3, 3), bool), iterations=2)] = 0
    if (bx, by) in EXTRA: ex = draw_extra((bx, by), MARGIN); st[ex & (st == 0)] = 2
    # 모서리 열기: 벽 칸 둘이 대각선으로만 맞닿아 항 안팎 물을 갈라놓으면 한 칸을 연다(칸이 실제 방파제 폭보다 굵다, 석병항 2026-12-18)
    for _ in range(4):
        chg = 0
        for p, q, r_, s in ((np.s_[:-1, :-1], np.s_[1:, 1:], np.s_[:-1, 1:], np.s_[1:, :-1]), (np.s_[:-1, 1:], np.s_[1:, :-1], np.s_[:-1, :-1], np.s_[1:, 1:])):
            wl, _n = ndimage.label(st == 0); sub = st[p]; hit = (sub == 2) & (st[q] == 2) & (st[r_] == 0) & (st[s] == 0) & (wl[r_] != wl[s]); chg += int(hit.sum()); sub[hit] = 0
        if not chg: break
    st = st[MARGIN:MARGIN + TILE, MARGIN:MARGIN + TILE]; z = zlib.compress(st.tobytes(), 9); size += len(z)
    with open(os.path.join(a.out, f"{bx}_{by}.bin"), 'wb') as f: f.write(z)
    idx["tiles"].append({"bx": bx, "by": by, "bytes": len(z), "water": int((st == 0).sum()), "land": int((st == 1).sum()), "wall": int((st == 2).sum())})
with open(os.path.join(a.out, 'index.json'), 'w') as f: json.dump(idx, f)
print(f"완료: 타일 {len(want)}개 {size/1024:.0f}KB, {time.time()-t0:.0f}s")
