#!/usr/bin/env python3
"""정밀 해안선(assets/coast12)을 약 190m 칸으로 줄인 전국 바다·뭍 자료를 만든다 (2026-12-24).
왜: 지도 그림을 못 받으면(인터넷 없음) 넓게 본 화면(확대 12 미만)에서 뭍까지 바다로 쳐 육지 위로 흐름선이 그려졌다.
파일: assets/coast-low.bin = zlib(칸당 1비트, 1=바다, 행 우선). 칸=줌17 픽셀 192개. 타일이 없는 곳은 가장 가까운 자료 칸을 따른다.
coast12를 다시 만들면 이것도 다시 만든다. 사용: python tools/make_coast_low.py"""
import json, zlib
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
A = Path(__file__).resolve().parent.parent / 'app/src/main/assets'
T = json.loads((A / 'coast12/index.json').read_text(encoding='utf-8'))['tiles']
x0, y0 = min(t['bx'] for t in T), min(t['by'] for t in T); nx, ny = max(t['bx'] for t in T) - x0 + 1, max(t['by'] for t in T) - y0 + 1
g = np.full((ny * 32, nx * 32), 2, np.uint8)
for t in T:
    c = np.frombuffer(zlib.decompress((A / f"coast12/{t['bx']}_{t['by']}.bin").read_bytes()), np.uint8).reshape(512, 512)
    w = (c == 0).reshape(32, 16, 32, 16).mean(axis=(1, 3)); j, i = (t['by'] - y0) * 32, (t['bx'] - x0) * 32
    g[j:j + 32, i:i + 32] = w >= .5
idx = distance_transform_edt(g == 2, return_distances=False, return_indices=True); g = g[tuple(idx)]
(A / 'coast-low.bin').write_bytes(zlib.compress(np.packbits(g, axis=1).tobytes(), 9))
print('원점 칸', x0 * 32, y0 * 32, '크기', g.shape[1], g.shape[0], '바다 비율', round(float(g.mean()), 3), '파일', (A / 'coast-low.bin').stat().st_size)
