#!/usr/bin/env python3
"""갯벌 범위(assets/tidal.json)를 수심 자료로 넓힌다 (2026-12-24, REQ-32).
공식 조간대 구역 112곳은 그대로 두고, 그 밖의 서해·남해를 추정해 덧붙인다. 덧붙인 것은 여섯째 값이 1이다.
갯벌 = 해안선 자료(coast12)로 바다이면서 물 깊이가 '그 지역의 가장 낮은 간조'보다 얕은 곳.
 · 수심: BADA2024(150m, 평균해수면 기준)
 · 가장 낮은 간조(평균해수면 아래 m) = M2+S2+K1+O1 진폭의 합. 인천 4.66 · 군산 3.60 · 여수 1.68 · 부산 0.63
   (국립해양조사원 2018, 한국해양환경안전학회지 25(7) 표 3에서 옮김). 목포는 M2 1.42(1999, 하굿둑 뒤)에 군산의 비율을 곱해 2.47로 잡았다.
 · 수심점이 없는 곳은 갯벌과 땅에만 둘러싸였을 때만 채운다. 북위 37.5도 위(강화·석모도·장봉도)는 수심점이 없어 만들지 못한다.
사용: python tools/make_tidal_flats.py [--check]   (--check는 면적만 재고 쓰지 않는다)"""
import gzip, json, math, sys, zlib
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, label
R = Path(__file__).resolve().parent.parent; A = R / 'app/src/main/assets'; F = 64; PX = 96; NW = 2 ** 25 / PX   # 칸 = 줌17 픽셀 96개(약 94m)
T = json.loads((A / 'coast12/index.json').read_text(encoding='utf-8'))['tiles']
x0, y0 = min(t['bx'] for t in T), min(t['by'] for t in T); W, H = (max(t['bx'] for t in T) - x0 + 1) * F, (max(t['by'] for t in T) - y0 + 1) * F
low = np.unpackbits(np.frombuffer(zlib.decompress((A / 'coast-low.bin').read_bytes()), np.uint8)).reshape(H // 2, W // 2)
sea = low.repeat(2, 0).repeat(2, 1).astype(bool)
for t in T:
    c = np.frombuffer(zlib.decompress((A / f"coast12/{t['bx']}_{t['by']}.bin").read_bytes()), np.uint8).reshape(512, 512)
    j, i = (t['by'] - y0) * F, (t['bx'] - x0) * F; sea[j:j + F, i:i + F] = (c == 0).reshape(F, 8, F, 8).mean(axis=(1, 3)) >= .5
L, n = label(sea); sea = L == (np.bincount(L.ravel())[1:].argmax() + 1)      # 방조제 안쪽 호수처럼 바깥 바다와 끊긴 물은 뺀다
gx = lambda lo: (lo + 180) / 360 * NW - x0 * F
gy = lambda la: (.5 - np.log((1 + np.sin(np.radians(la))) / (1 - np.sin(np.radians(la)))) / (4 * math.pi)) * NW - y0 * F
lon = (np.arange(W) + .5 + x0 * F) / NW * 360 - 180; lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (np.arange(H) + .5 + y0 * F) / NW))))
P = np.loadtxt(gzip.open(R / 'DB/BADA2024_v1.1.txt.gz', 'rt'), skiprows=1, dtype=np.float32).astype(float)
P = P[(P[:, 0] > 124.6) & (P[:, 0] < 131.8) & (P[:, 1] > 33) & (P[:, 1] < 38.8)]; X, Y = gx(P[:, 0]).astype(int), gy(P[:, 1]).astype(int)
ok = (X >= 0) & (Y >= 0) & (X < W) & (Y < H); k = Y[ok] * W + X[ok]; C = np.bincount(k, minlength=W * H).reshape(H, W); S = np.bincount(k, P[ok, 2], W * H).reshape(H, W)
# 원본 수심이 틀린 자리(남, 북, 서, 동): 곰소만에 자오선을 따라 반듯한 네모와 띠만 양옆보다 4~7m 깊다. 위성 사진에서는 이어진 갯벌이다. 버리고 옆 값으로 잇는다
BAD = [(35.543, 35.5735, 126.5490, 126.5720), (35.540, 35.5770, 126.5925, 126.5980)]
bad = np.zeros((H, W), bool)
for s_, n_, w_, e_ in BAD: bad |= (lat[:, None] > s_) & (lat[:, None] < n_) & (lon[None] > w_) & (lon[None] < e_)
C[bad] = 0
dist, ix = distance_transform_edt(C == 0, return_indices=True); near = (S / np.maximum(C, 1))[tuple(ix)]; has = (dist <= 2.2) | bad
west = np.interp(lat, [34.78, 35.98, 37.45], [2.47, 3.60, 4.66]); south = np.interp(lon, [126.38, 127.75, 129.04, 129.4], [2.47, 1.68, .63, .24])
Z = np.where((lat[:, None] > 34.78) & (lon[None] < 127), west[:, None], south[None])
flat = sea & has & (near < Z); gap = sea & ~has; G, n = label(gap)
if n:   # 수심점이 없는 덩어리: 둘레의 바다가 모두 갯벌일 때만 갯벌
    b = np.zeros((n + 1, 2), int)
    for a, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
        q = np.roll(G, d, a); m = (q > 0) & sea & ~gap; b[:, 0] += np.bincount(q[m], minlength=n + 1); b[:, 1] += np.bincount(q[m & flat], minlength=n + 1)
    good = (b[:, 0] > 0) & (b[:, 1] >= .97 * b[:, 0]); good[0] = False; flat |= good[G]
flat &= (Z > .5) & (lat[:, None] > 33.9)          # 조차가 작은 동해, 바위 해안인 제주는 만들지 않는다
OFF = [t for t in json.loads((A / 'tidal.json').read_text(encoding='utf-8')) if len(t) < 6]
off = np.zeros((H, W), bool)
for t in OFF:
    a, b = max(0, int(gy(t[2])) - 1), int(gy(t[0])) + 2; c, d = max(0, int(gx(t[1])) - 1), int(gx(t[3])) + 2; yy, xx = np.mgrid[a:b, c:d] + .5; ins = np.zeros(yy.shape, bool)
    for r in t[4]:
        r = np.array(r).reshape(-1, 2); u, v = gx(r[:, 1]), gy(r[:, 0])
        for q in range(len(u)):
            p = q - 1
            if v[q] != v[p]: ins ^= ((v[q] > yy) != (v[p] > yy)) & (xx < (u[p] - u[q]) * (yy - v[q]) / (v[p] - v[q]) + u[q])
    off[a:b, c:d] |= ins
area = (PX * 156543.03 / 2 ** 17 * np.cos(np.radians(lat)) / 1000) ** 2; km = lambda m: float((m.sum(1) * area).sum())
box = lambda s, n_, w, e: (lat[:, None] >= s) & (lat[:, None] < n_) & (lon[None] >= w) & (lon[None] < e)
raw = flat.copy()
flat = binary_opening(flat, np.ones((2, 2))) & ~binary_dilation(off, iterations=2)
def big(m, k): L, n = label(m); s = np.bincount(L.ravel()); s[0] = 0; return (s >= k)[L]
flat = big(flat, 12); hole = ~flat; flat |= hole & ~big(hole, 8)
allf = flat | off
for nm, m, o in (('인천·경기(37.5도 남쪽)', box(36.97, 37.5, 124, 127), None), ('충남', box(35.99, 36.97, 124, 127), 335), ('전북', box(35.5, 35.99, 124, 127), 108),
                 ('전남', box(33.9, 35.5, 124, 127.8), 1070), ('경남·부산', box(34.4, 35.4, 127.8, 129.35), 90),
                 ('사천만', box(34.93, 35.12, 127.95, 128.1), None), ('순천만', box(34.75, 34.93, 127.4, 127.56), None), ('함평만', box(35.03, 35.2, 126.3, 126.48), None), ('곰소만', box(35.5, 35.63, 126.45, 126.72), None)):
    print(f'{nm}: {km(allf & m):.0f}㎢' + (f' (공식 2023년 {o}㎢)' if o else ''))
print(f'공식 구역 {km(off):.1f}㎢ 가운데 이 방법으로도 갯벌로 나온 비율 {km(off & raw) / km(off):.0%}')
if '--check' in sys.argv: sys.exit()

# 칸 경계를 따라 고리를 만들고(바다 쪽이 늘 왼쪽) 약 60m 안에서 단순하게 한다
def rings(m):
    m = np.pad(m, 1); E = {}
    def add(a, b): E.setdefault(a, []).append(b)
    for y, x in zip(*np.nonzero(m & ~np.roll(m, 1, 0))): add((x, y), (x + 1, y))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, -1, 0))): add((x + 1, y + 1), (x, y + 1))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, 1, 1))): add((x, y + 1), (x, y))
    for y, x in zip(*np.nonzero(m & ~np.roll(m, -1, 1))): add((x + 1, y), (x + 1, y + 1))
    out = []
    while E:
        s = next(iter(E)); r = [s]; p = s; d = None
        while True:
            o = E[p]; q = o[0] if len(o) == 1 or d is None else min(o, key=lambda z: (z[0] - p[0]) * d[1] - (z[1] - p[1]) * d[0] < 0)
            o.remove(q)
            if not o: del E[p]
            d = (q[0] - p[0], q[1] - p[1]); p = q
            if p == s: break
            r.append(p)
        out.append(np.array(r, float) - 1)
    return out
def simp(r, tol):
    keep = np.zeros(len(r), bool); far = int(((r - r[0]) ** 2).sum(1).argmax()); keep[[0, far]] = True; st = [(0, far), (far, len(r))]; q = np.vstack([r, r[:1]])
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        v = q[b] - q[a]; w = q[a + 1:b] - q[a]; l = math.hypot(*v); d = abs(v[0] * w[:, 1] - v[1] * w[:, 0]) / l if l else np.hypot(*w.T); i = int(d.argmax())
        if d[i] > tol: keep[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return r[keep]
L, n = label(flat); out = []; pts = 0
from scipy.ndimage import find_objects
for z, s in enumerate(find_objects(L), 1):
    m = L[s] == z; rr = []
    for r in rings(m):
        r = (r + np.roll(r, -1, 0)) / 2; r = simp(r, .62)          # 변 가운데를 이으면 계단이 누그러진다
        if len(r) < 4: continue
        u = (r[:, 0] + s[1].start + x0 * F) / NW * 360 - 180; v = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (r[:, 1] + s[0].start + y0 * F) / NW))))
        rr.append((len(r) and abs(np.dot(r[:, 0], np.roll(r[:, 1], 1)) - np.dot(r[:, 1], np.roll(r[:, 0], 1))), [round(float(c), 4) for p in zip(v, u) for c in p]))
    if not rr: continue
    rr = [r for _, r in sorted(rr, key=lambda q: -q[0])]; pts += sum(len(r) // 2 for r in rr)
    out.append([min(rr[0][::2]), min(rr[0][1::2]), max(rr[0][::2]), max(rr[0][1::2]), rr, 1])
(A / 'tidal.json').write_text(json.dumps(OFF + out, separators=(',', ':')), encoding='utf-8', newline='')
print('추정 구역', len(out), '점', pts, '파일', (A / 'tidal.json').stat().st_size // 1024, 'KB')
