"""조류예보 지점(국립해양조사원 crntFcstTime) 시계열 내려받기 — 항내 추정 비교용.
키는 환경변수 DATA_GO_KR_KEY 에서만 읽는다(저장소·출력·파일에 쓰지 않는다).
사용: python tools/fetch_cf_series.py <중심위도> <중심경도> <반경km> <출력.json>
  지점 목록(앱 index.html의 CF_CODES)에서 위치를 확인해 반경 안 지점만 3일치(어제~모레) 시계열을 받는다."""
import sys, os, re, json, time, math, urllib.request, urllib.parse, datetime
KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
if not KEY: sys.exit("환경변수 DATA_GO_KR_KEY(공공데이터포털 일반 인증키)를 설정하세요.")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://apis.data.go.kr/1192136/crntFcstTime/GetCrntFcstTimeApiService"
la0, lo0, rkm, out = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
html = open(ROOT + "/app/src/main/assets/index.html", encoding="utf-8").read()
codes = json.loads(re.search(r"const CF_CODES=(\[\[.*?\]\]);", html, re.S).group(1))
def get(code, date, rows):
    q = urllib.parse.urlencode({"serviceKey": KEY, "type": "json", "numOfRows": rows, "min": 60, "obsCode": code, "reqDate": date})
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL + "?" + q, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                j = json.loads(r.read().decode("utf-8"))
            b = j.get("response", j)["body"]; it = b["items"]; it = it.get("item", it) if isinstance(it, dict) else it
            return it if isinstance(it, list) else ([it] if it else [])
        except Exception as e:
            err = str(e)[:80]; time.sleep(1.5)
    print("실패", code, err.replace(KEY, "<키>")); return []
today = datetime.date.today(); ymd = lambda d: d.strftime("%Y%m%d")
near = []
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as ex: firsts = list(ex.map(lambda cn: get(cn[0], ymd(today), 1), codes))
for (c, n), it in zip(codes, firsts):
    if not it: continue
    la, lo = float(it[0].get("lat", 0) or 0), float(it[0].get("lot", 0) or 0)
    if not la: continue
    d = math.hypot((la - la0) * 111, (lo - lo0) * 111 * math.cos(math.radians(la0)))
    if d <= rkm: near.append((d, c, it[0].get("obsvtrNm") or n, la, lo))
near.sort(); print("반경 안 지점:", [(round(d, 1), n) for d, c, n, la, lo in near])
res = []
for d, c, n, la, lo in near:
    pts = []
    for i in (-1, 0, 1, 2):
        for x in get(c, ymd(today + datetime.timedelta(days=i)), 300):
            pts.append({"t": x.get("predcDt") or x.get("obsrvnDt"), "dir": x.get("crdir"), "crsp": x.get("crsp")})  # crsp: 앱은 51.444로 나눠 노트로 바꾼다 → cm/s
    res.append({"code": c, "name": n, "lat": la, "lon": lo, "dist_km": round(d, 2), "series": pts}); print(n, len(pts), "개")
json.dump({"center": [la0, lo0], "got": datetime.datetime.now().isoformat(), "stations": res}, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("저장:", out)
