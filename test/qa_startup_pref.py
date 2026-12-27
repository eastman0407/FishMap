"""켜 둔 설정이 저장된 채로 앱을 다시 켜도 시작이 끝까지 되는지 본다(설정마다 한 번씩 새로 연다)."""
from concurrent.futures import ThreadPoolExecutor
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
exec(Path(__file__).with_name('qa_redesign_map.py').read_text(encoding='utf-8').split('def map_geometry')[0])

LOG = [{'t': 1765000000000 - i * 7200000, 'lat': 34.92, 'lng': 128.07, 'name': '삼천포', 'mul': '8물', 'fish': ['감성돔', '한치', ''][i % 3], 'sp': .4, 'phase': '들물'} for i in range(6)]
FAV = [{'name': '집 앞', 'lat': 34.92, 'lng': 128.07}]
SRC = (Path(__file__).resolve().parents[1] / 'app/src/main/assets/index.html').read_text(encoding='utf-8')
# 백업에 담는 설정 이름을 화면 코드에서 그대로 읽는다(새 설정이 생겨도 따라온다)
NAMES = re.findall(r"'(\w+)'", re.search(r"BAK_PREFS=\[(.*?)\]", SRC, re.S)[1])
MORE = sorted(set(re.findall(r"\b(?:pref|setPref)\('(\w+)'", SRC)) - set(NAMES))   # 백업에 안 담는 설정
STORES = sorted(set(re.findall(r"'(fishmap\.[\w.]+)'", SRC)))
SHAPED = ['todayPlaceV1', 'todayRecentPlacesV1', 'fishingSession', 'tideSt2', 'cfSt1', 'dtSt1', 'nifsSt1', 'recKinds', 'alertSet', 'patEst', 'todayNearbyDismissedV1']
BROKEN = ['깨진{', 'null', '[]', '{}', '[null]', '[{}]', '"글자"', '-1', '[{"t":"x"}]']
KEYS = {'dataKey', 'vworldKey', 'nifsKey', 'romsUrl', 'field_dir', 'field_speed'}   # 켜고 끄는 값이 아닌 것
VALUES = {'theme': ['light', 'dark', 'night'], 'fontScale': ['0.9', '1.3'], 'mulSys': ['7', '8'], 'redKn': ['1.5']}
results = []


def verdict(label, ok, detail=''):
    results.append(bool(ok))
    print(f"{'✅' if ok else '❌'} {label} {'' if ok else str(detail)[:400]}", flush=True)


def start(browser, prefs, logs, stored=None):
    """설정과 기록이 이미 저장된 상태로 새로 열고, 시작 오류와 세 탭이 눌리는지를 돌려준다."""
    page = browser.new_page(viewport={'width': 360, 'height': 740})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:160]))
    # 앱의 저장소 흉내(BRIDGE)는 첫 화면 코드보다 먼저 만들어지므로, 그 바로 뒤에 저장된 값을 채운다
    original = page.add_init_script
    page.add_init_script = lambda js: original(js + ';(([p,l,f])=>{Object.assign(AndroidBridge._p,p); if(l)localStorage.setItem("fishmap.log.v1",JSON.stringify(l)); localStorage.setItem("fishmap.favs.v1",JSON.stringify(f));})('
                                               + json.dumps([prefs, logs, FAV], ensure_ascii=False) + ');for(const [k,v] of Object.entries('
                                               + json.dumps(stored or {}, ensure_ascii=False) + '))localStorage.setItem(k,v);')
    try:
        open_page(page, today_point=True)
    except Exception as e:   # 시작이 끝나지 않음
        page.close()
        return errors or [str(e)[:120]], False
    tabs = []
    for tab in ('map', 'record', 'today'):
        page.evaluate("t=>document.querySelector(`[data-main-tab=${t}]`).click()", tab)
        page.wait_for_timeout(120)
        tabs.append(page.evaluate("document.body.dataset.main") == tab)
    page.close()
    return errors, all(tabs)


def survey(cases):
    """(이름표, 설정, 기록, 저장된 값) 묶음을 브라우저 하나로 차례로 열어 보고, 잘못된 것만 돌려준다."""
    bad = {}
    with sync_playwright() as p:
        br = launch_chromium(p)
        for group, name, prefs, logs, stored in cases:
            errors, tabs = start(br, prefs, logs, stored)
            if errors or not tabs:
                bad.setdefault(group, {})[name] = [errors[:1], tabs]
        br.close()
    return bad


CASES = []
for logs, what in ((LOG, '기록 있음'), (None, '기록 없음')):
    for name in ['', *(n for n in NAMES if n not in KEYS)]:
        for value in VALUES.get(name, ['1']):
            CASES.append((what, f'{name}={value}', {name: value} if name else {}, logs, None))
CASES += [('백업 밖', name, {name: '1'}, LOG, None) for name in MORE if name not in KEYS]
for value in BROKEN:
    CASES.append(('깨진 값', f'설정 {value}', dict.fromkeys(SHAPED, value), None, None))
    CASES.append(('깨진 값', f'기록 {value}', {}, None, dict.fromkeys(STORES, value)))

verdict('설정 목록을 코드에서 읽음', len(NAMES) > 10 and 'logPins' in NAMES, NAMES)
WORKERS = 3   # 경우마다 새로 여는 독립된 확인이라 브라우저 셋이 나눠 본다(확인하는 경우의 수는 같다)
with ThreadPoolExecutor(WORKERS) as pool:
    parts = list(pool.map(survey, [CASES[k::WORKERS] for k in range(WORKERS)]))
BAD = {}
for part in parts:
    for group, items in part.items():
        BAD.setdefault(group, {}).update(items)
print('열어 본 경우', len(CASES), flush=True)
for group, label in (('기록 있음', '기록 있음: 설정을 하나씩 켠 채 다시 열어도 오류 없이 세 탭이 열린다'), ('기록 없음', '기록 없음: 설정을 하나씩 켠 채 다시 열어도 오류 없이 세 탭이 열린다'),
                     ('백업 밖', '백업에 안 담는 설정도 하나씩 켠 채 다시 열린다'), ('깨진 값', '저장된 값이 깨져 있어도 앱은 열린다')):
    verdict(label, group not in BAD, BAD.get(group))
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
