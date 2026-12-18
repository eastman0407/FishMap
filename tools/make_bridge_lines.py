#!/usr/bin/env python3
"""다리 선 자료 만들기 (2026-12-18). OpenStreetMap 다리(bridge=*, 터널 제외)와 케이블카 선(aerialway)을 Overpass로 받아
app/src/main/assets/bridge-lines.json 으로 저장한다. 앱은 이 선을 흐름선용 바다 지도(바다/육지 구분)에서 '바다'로 열어
다리 밑 물길을 끊지 않게 한다(바다 양쪽이 모두 물인 구간만). 계산(유속)과는 무관하다.
사용: python3 tools/make_bridge_lines.py [--bbox 127.5 34.4 128.6 35.3] [--out app/src/main/assets/bridge-lines.json]
형식: {"v":1,"bbox":[w,s,e,n],"rows":[[lat,lon,lat,lon,...], ...]}  (좌표는 소수 5자리)
실패한 조각은 건너뛰고 알린다(다시 돌리면 이어서 채워짐: --old 로 이전 파일을 주면 합친다)."""
import argparse, json, math, sys, time, urllib.parse, urllib.request
ap = argparse.ArgumentParser()
ap.add_argument('--bbox', nargs=4, type=float, default=[127.5, 34.4, 128.6, 35.3], metavar=('W', 'S', 'E', 'N'))
ap.add_argument('--out', default='app/src/main/assets/bridge-lines.json')
ap.add_argument('--step', type=float, default=0.15)
ap.add_argument('--coastal', default='', help='coastal-points.json 경로를 주면 항 위치가 든 조각(+이웃)만 받는다(전국용). 이미 --out 에 있는 조각은 건너뛴다')
ap.add_argument('--neighbors', action='store_true', help='항 조각의 이웃 8조각도 받는다(기본은 항이 든 조각만)')
ap.add_argument('--host', default='', help='이 서버 하나만 쓴다(서버별로 나눠 동시에 받을 때)')
ap.add_argument('--shard', default='', help='i/n — 남은 조각 중 i번째 몫만(0부터)')
ap.add_argument('--budget', type=float, default=0, help='전체 시간 한도(초). 0=무제한. 넘으면 저장하고 끝(다시 돌리면 이어서)')
ap.add_argument('--min-len', type=float, default=25, help='이보다 짧은 다리는 뺀다(m)')
a = ap.parse_args()
HOSTS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter']
SKIP = {'steps', 'corridor', 'elevator'}   # (케이블카는 highway 태그가 없어 그대로 통과)
def dist(p, q):
    return math.hypot((p[0] - q[0]) * 111000, (p[1] - q[1]) * 111000 * math.cos(math.radians(p[0])))
def fetch(s, w, n, e):
    q = f'[out:json][timeout:40];(way["bridge"]["bridge"!="no"]["tunnel"!="yes"]({s},{w},{n},{e});way["aerialway"~"^(cable_car|gondola|chair_lift|mixed_lift|zip_line)$"]({s},{w},{n},{e}););out geom;'
    for rnd in range(3):
        for h in HOSTS:
            try:
                req = urllib.request.Request(h, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'FishMap-bridgelines/1 (github.com/eastman0407)'})
                j = json.loads(urllib.request.urlopen(req, timeout=60).read().decode('utf-8'))
                if isinstance(j.get('elements'), list): return j['elements']
            except Exception as ex:
                print('  실패', h.split('/')[2], str(ex)[:60], file=sys.stderr)
            time.sleep(8)
    return None
W, S, E, N = a.bbox; rows = {}; bad = 0; done = set(); T0 = time.time()
import os
if os.path.exists(a.out):
    try:
        old = json.load(open(a.out, encoding='utf-8'))
        for r in old.get('rows', []): rows[tuple(r)] = r
        done = {tuple(t) for t in old.get('done', [])}
    except Exception: pass
def save():
    open(a.out, 'w', encoding='utf-8').write(json.dumps({'v': 1, 'bbox': a.bbox, 'done': sorted(done), 'rows': list(rows.values())}, ensure_ascii=False, separators=(',', ':')))
def key(y, x): return (round(math.floor(y / a.step) * a.step, 3), round(math.floor(x / a.step) * a.step, 3))
tiles = []
if a.coastal:
    cp = json.load(open(a.coastal, encoding='utf-8'))['rows']; ks = set()
    for r in cp:
        if W <= r[1] <= E and S <= r[0] <= N:
            k = key(r[0], r[1])
            for dy in ((-1, 0, 1) if a.neighbors else (0,)):
                for dx in ((-1, 0, 1) if a.neighbors else (0,)): ks.add((round(k[0] + dy * a.step, 3), round(k[1] + dx * a.step, 3)))
    tiles = sorted(ks)
else:
    y = S
    while y < N:
        x = W
        while x < E: tiles.append(key(y, x)); x += a.step
        y += a.step
    tiles = sorted(set(tiles))
todo = [t for t in tiles if t not in done]
if a.shard:
    si, sn = map(int, a.shard.split('/')); todo = todo[si::sn]
if os.environ.get('BL_REVERSE'): todo = todo[::-1]
if a.host: HOSTS[:] = [a.host]
print(f'조각 {len(tiles)}개 중 남은 것 {len(todo)}개', flush=True)
for (y, x) in todo:
    if a.budget and time.time() - T0 > a.budget: print('시간 한도 — 저장하고 끝(다시 돌리면 이어서)'); break
    els = fetch(round(y, 4), round(x, 4), round(y + a.step, 4), round(x + a.step, 4))
    if els is None: bad += 1; print(f'  조각 실패 ({x:.2f},{y:.2f})', file=sys.stderr, flush=True)
    else:
        for e in els:
            t = e.get('tags', {}); g = e.get('geometry') or []
            if t.get('highway') in SKIP or len(g) < 2: continue
            pts = [(p['lat'], p['lon']) for p in g]
            if sum(dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) < a.min_len: continue
            r = [round(c, 5) for p in pts for c in p]; rows[tuple(r)] = r
        done.add((y, x))
    save(); time.sleep(6)
print(f'다리 {len(rows)}개 · 실패 조각 {bad} · 끝낸 조각 {len(done)} → {a.out}')
