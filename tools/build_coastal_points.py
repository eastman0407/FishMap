#!/usr/bin/env python3
"""DB/coastal_points/clean_breakwaters_kr.csv → app/src/main/assets/coastal-points.json (r36).

- 기존 조행기 방파제(fishing-spots.json의 '방파제'로 시작하는 37곳)와 150m 안에서 겹치는 행은 뺀다(조행기 이름·정보 우선).
- 같은 종류끼리 150m 안에서 겹치면 하나만 남긴다(이름 있는 행 > 점 좌표 > 해경 인명구조함 > 선형 가운데 > OSM).
- 시도 표기 강원도→강원특별자치도, 전라북도→전북특별자치도로 통일(원본에 두 가지가 섞여 있음).
- 좌표는 소수 5자리(약 1m). 행: [lat, lon, 이름, 종류(0 방파제·1 어항), 출처번호, 지역번호, 가운데지점(1)/실제점(0), 위험(0 없음·1 연안사고 위험구역·2 사망사고 발생구역)]
"""
import csv, json, math, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'DB', 'coastal_points', 'clean_breakwaters_kr.csv')
OUT = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'coastal-points.json')
CUR = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'fishing-spots.json')
MERGE_M = 150
SRC_LABEL = {
    'datago_15083948_coastline_breakwaters': '공식 해안선 자료(국립해양조사원)',
    'datago_15062764_tongyeong_breakwaters': '통영시 공공데이터',
    'datago_15147455_fishing_ports': '어항 공공데이터(해양수산부)',
    'datago_15147449_local_ports': '지방항 공공데이터(해양수산부)',
    'datago_15149006_national_ports': '국가항 공공데이터(해양수산부)',
    'datago_15085788_lifesaving_eq': '해양경찰청 인명구조장비함 위치',
    'osm_kr_breakwaters_piers': 'OpenStreetMap',
}
SIDO = {'강원도': '강원특별자치도', '전라북도': '전북특별자치도'}
def norm_region(r):
    r = (r or '').strip()
    if r == '기타': return ''
    for a, b in SIDO.items():
        if r.startswith(a): r = b + r[len(a):]
    return r
def prio(r):
    named = 0 if r['name'].strip() else 1
    acc = r['coord_accuracy']
    a = 0 if acc in ('official_point', 'source', 'feature') else 1 if r['source_dataset'].endswith('lifesaving_eq') else 2 if acc.startswith('official') else 3
    return (named, a)
def dist_m(a, b, c, d):
    return math.hypot((a - c) * 111000, (b - d) * 111000 * math.cos(math.radians(a)))
def main():
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    cur = [s for s in json.load(open(CUR, encoding='utf-8'))['spots'] if s['kind'].startswith('방파제')]
    srcs = sorted({r['source_dataset'] for r in rows}); regions = sorted({norm_region(r['region']) for r in rows} - {''})
    kept, dropped_cur, dropped_dup = [], 0, 0
    grid = {}
    for r in sorted(rows, key=prio):
        la, lo = float(r['lat']), float(r['lon'])
        if any(abs(la - s['lat']) < 0.003 and abs(lo - s['lng']) < 0.004 and dist_m(la, lo, s['lat'], s['lng']) <= MERGE_M for s in cur):
            dropped_cur += 1; continue
        cat = 1 if r['category'] == 'fishing_port' else 0
        key = (cat, int(la / 0.003), int(lo / 0.004)); dup = None
        note = r['note']
        danger = 2 if '사망사고 발생구역' in note else 1 if '연안사고 위험구역' in note else 0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for q in grid.get((cat, key[1] + dy, key[2] + dx), ()):
                    if dist_m(la, lo, q[0], q[1]) <= MERGE_M: dup = q; break
                if dup: break
            if dup: break
        if dup:
            dropped_dup += 1
            if danger > dup[7]: dup[7] = danger   # 겹쳐 사라지는 인명구조함의 위험구역 표시는 남는 점이 이어받는다
            continue
        mid = 1 if r['coord_accuracy'].endswith('line_midpoint') or 'centroid' in r['coord_accuracy'] else 0
        reg = norm_region(r['region'])
        row = [round(la, 5), round(lo, 5), r['name'].strip(), cat, srcs.index(r['source_dataset']), regions.index(reg) + 1 if reg else 0, mid, danger]
        kept.append(row); grid.setdefault(key, []).append(row)
    out = {'v': 1, 'asof': '2026-12', 'src': '국립해양조사원·해양경찰청·공공데이터포털·OpenStreetMap contributors',
           'srcs': srcs, 'labels': [SRC_LABEL[s] for s in srcs], 'regions': [''] + regions, 'rows': kept}
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'입력 {len(rows)} → 조행기와 겹쳐 제외 {dropped_cur} · 150m 중복 제외 {dropped_dup} → {len(kept)}행 (방파제 {sum(1 for k in kept if k[3]==0)} · 어항 {sum(1 for k in kept if k[3]==1)}) · {os.path.getsize(OUT)//1024}KB')
if __name__ == '__main__':
    sys.exit(main())
