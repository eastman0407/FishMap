#!/usr/bin/env python3
"""DB/coastal_points/datago_15085788_lifesaving_eq.csv → app/src/main/assets/lifesaving-points.json (r36).

해양경찰청 인명구조장비함 854곳 중 '방파제'(395)는 방파제 레이어(coastal-points.json)에 이미 들어 있어 뺀 나머지 459곳
(선착장 180 · 해수욕장 111 · 해안가 91 · 갯바위 55 · 갯벌 8 · 연육교 7 · 무인도서 5 · 간출암 2)을 '해경 연안사고 구역' 레이어로 만든다.
행: [lat, lon, 장소번호, 구역번호, 지역번호, 동네]  (장소·구역·지역은 같은 파일의 목록 번호)
"""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'DB', 'coastal_points', 'datago_15085788_lifesaving_eq.csv')
OUT = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'lifesaving-points.json')
SIDO = {'강원도': '강원특별자치도', '전라북도': '전북특별자치도'}
def main():
    rows = [r for r in csv.DictReader(open(SRC, encoding='utf-8-sig')) if r['c_jangso'] != '방파제']
    places = sorted({r['c_jangso'] for r in rows})
    zones = ['연안사고 위험구역', '연안사고 다발구역', '사망사고 발생구역', '출입통제장소']
    regions = sorted({SIDO.get(r['c_sido'], r['c_sido']) + ' ' + r['c_sikunku'] for r in rows})
    out_rows = []
    for r in rows:
        reg = SIDO.get(r['c_sido'], r['c_sido']) + ' ' + r['c_sikunku']
        town = (r['c_eubmyeondong'] + (' ' + r['c_dongri'] if r['c_dongri'] else '')).strip()
        out_rows.append([round(float(r['lat']), 5), round(float(r['lon']), 5), places.index(r['c_jangso']), zones.index(r['c_kuyeokkubun']), regions.index(reg), town])
    json.dump({'v': 1, 'asof': '2026-12', 'src': '해양경찰청 인명구조장비함', 'places': places, 'zones': zones, 'regions': regions, 'rows': out_rows},
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{len(out_rows)}곳 · {os.path.getsize(OUT)//1024}KB')
if __name__ == '__main__':
    sys.exit(main())
