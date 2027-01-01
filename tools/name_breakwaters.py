"""이름 없는 방파제 점에 이름을 붙인다. build_coastal_points.py 를 다시 돌린 뒤에 실행한다.
이름 출처(2027-01-01 모음): 지방해양수산청 항로표지 현황의 방파제등대(군산·마산·대산·인천),
OpenStreetMap, 그 밖에는 500m 안의 항·어항 이름 + '방파제'. 2027-01-01 저녁에 사용자가 조사한 1,604곳(공공데이터포털·어촌어항관리시스템 등)을 더하고 210곳을 바로잡았다. 자료: tools/data/breakwater_names.json"""
import json, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
path = root/'app/src/main/assets/coastal-points.json'
raw = path.read_text(encoding='utf-8')
names = json.loads((root/'tools/data/breakwater_names.json').read_text(encoding='utf-8'))
by = {(a, b): n for a, b, n in names}
doc = json.loads(raw); done = 0
for r in doc['rows']:
    n = by.get((r[0], r[1]))
    if n and r[3] == 0 and not r[2]:
        r[2] = n; done += 1
if '지방해양수산청' not in doc['src']: doc['src'] += '·지방해양수산청'
path.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='')
print(f'{done}곳에 이름을 붙였습니다')
