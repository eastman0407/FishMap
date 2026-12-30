#!/usr/bin/env python3
"""바다흐름지도 중계·저장 서버 (라즈베리파이 5). 파이썬 표준 라이브러리만 쓴다.

앱 → (키 없음) → 이 서버 → (키 붙여서) → 공공데이터포털·수과원·브이월드
- 정해 둔 경로·인자만 받는다 (아무 주소나 대신 불러 주지 않는다)
- 키는 환경변수에만 둔다. 응답·로그에서 가린다
- 저장본이 조금 지났으면 먼저 주고 뒤에서 새로 받는다 (ROMS 예보는 회차가 섞이지 않게 제외)
"""
import collections
import datetime as dt
import gzip
import http.client
import json
import logging
import math
import os
import re
import socket
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

import ocean

log = logging.getLogger("fishmap")
MIN, HOUR, DAY = 60, 3600, 86400
ROMS = "/data/1192136/roms/GetRomsApiService"
WAIT = 19  # 사용자 요청 하나가 원본을 기다리는 시간(초). 마지막 한 번의 읽기(10초)가 더해져도 앱이 끊는 30초를 넘지 않는다
BG_WAIT = 180  # 뒤에서 받는 일의 한도(초). 원본이 조금씩만 보내도 일꾼이 묶이지 않는다
KST = dt.timezone(dt.timedelta(hours=9))

NUM = r"-?\d{1,3}(\.\d{1,8})?"
COMMON = {"type": r"json", "dataType": r"JSON", "numOfRows": r"\d{1,4}", "pageNo": r"\d{1,3}"}
BBOX = {"ymin": NUM, "ymax": NUM, "xmin": NUM, "xmax": NUM}
STATION = {"obsCode": r"[A-Za-z0-9_-]{2,16}", "reqDate": r"\d{8}", "min": r"\d{1,3}"}


def route(path, ttl, stale, params, **more):
    return dict(path=path, ttl=ttl, stale=stale, params={**COMMON, **params},
                base="data", key="DATA_KEY", keyname="serviceKey", bbox=None, group=False, **more)


# ttl: 새것으로 치는 시간 · stale: 그 뒤에도 먼저 내주는(뒤에서 새로 받는) 시간
ROUTES = {}
for _r in (
    route("1192136/roms/GetRomsApiService", 6 * HOUR, 0, BBOX),
    route("1192136/waterDepth/GetWaterDepthApiService", 30 * DAY, 30 * DAY, BBOX),
    route("1192136/dtRecent/GetDTRecentApiService", 10 * MIN, 20 * MIN, STATION),
    route("1192136/tideFcstHghLw/GetTideFcstHghLwApiService", 12 * HOUR, 2 * DAY, STATION),
    route("1192136/tidebed/GetTidebedApiService", 12 * HOUR, 2 * DAY, {**STATION, "lat": NUM, "lot": NUM}),
    route("1192136/crntFcstTime/GetCrntFcstTimeApiService", 12 * HOUR, 2 * DAY, STATION),
    route("1360000/VilageFcstInfoService_2.0/getVilageFcst", HOUR, HOUR,
          {"base_date": r"\d{8}", "base_time": r"\d{4}", "nx": r"\d{1,3}", "ny": r"\d{1,3}"}),
    route("1360000/AsosHourlyInfoService/getWthrDataList", 6 * HOUR, 6 * HOUR,
          {"dataCd": r"ASOS", "dateCd": r"HR", "startDt": r"\d{8}", "startHh": r"\d{1,2}",
           "endDt": r"\d{8}", "endHh": r"\d{1,2}", "stnIds": r"\d{1,4}"}),
):
    ROUTES["/data/" + _r["path"]] = _r
ROUTES["/data/1192136/roms/GetRomsApiService"].update(group=True, bbox=0.21)
ROUTES["/data/1192136/roms/GetRomsApiService"]["params"]["numOfRows"] = r"300"
ROUTES["/data/1192136/waterDepth/GetWaterDepthApiService"].update(bbox=0.6)
ROUTES["/nifs"] = dict(path="", ttl=10 * MIN, stale=20 * MIN, base="nifs", key="NIFS_KEY", keyname="key",
                       params={"id": r"risaCode|risaList", "use_yn": r"Y"}, bbox=None, group=False)
# 브이월드 검색·주소는 저장하지 않는다(ttl 0). 배경 지도는 /tile 에서 저장하지 않고 넘겨만 준다
_VW = {"service": r"address|search", "request": r"getAddress|getcoord|search", "version": r"2\.0",
       "crs": r"(?i:epsg):4326", "point": r"[\d.,-]{3,40}", "format": r"json", "type": r"both|road|parcel|place",
       "zipcode": r"false", "simple": r"true|false", "refine": r"true", "size": r"\d{1,2}", "page": r"\d",
       "query": r"[^\x00-\x1f]{1,100}", "address": r"[^\x00-\x1f]{1,100}"}
for _n in ("address", "search"):
    ROUTES["/vworld/" + _n] = dict(path="req/" + _n, ttl=0, stale=0, base="vworld", key="VWORLD_KEY",
                                   keyname="key", params=_VW, bbox=None, group=False)

# 원본 장애·한도 초과 때 옛 저장본을 내줄 수 있는 최대 나이. 넘으면 오류를 돌려준다(옛 값을 최신처럼 보이지 않게)
MAX_AGE = {"GetRomsApiService": 24 * HOUR, "GetWaterDepthApiService": 180 * DAY,
           "GetDTRecentApiService": 2 * HOUR, "GetTideFcstHghLwApiService": 7 * DAY,
           "GetTidebedApiService": 7 * DAY, "GetCrntFcstTimeApiService": 7 * DAY,
           "getVilageFcst": 6 * HOUR, "getWthrDataList": 2 * DAY, "/nifs": 3 * HOUR}
for _n, _rt in ROUTES.items():
    _rt["max_age"] = MAX_AGE.get(_n.rsplit("/", 1)[-1], MAX_AGE.get(_n, 0))

# 최근 사흘 동안 앱이 물은 곳을 미리 받는다: 경로 → (많아야 몇 곳, 세는 최소 줄 수). 줄 수가 작은 것은 관측소 훑기라 뺀다
POPULAR = {"/data/1192136/roms/GetRomsApiService": (20, 300),
           "/data/1192136/tideFcstHghLw/GetTideFcstHghLwApiService": (15, 10),
           "/data/1192136/tidebed/GetTidebedApiService": (10, 300),
           "/data/1192136/crntFcstTime/GetCrntFcstTimeApiService": (10, 300)}

# 브이월드 배경 지도(2026-12-27 사용자 결정). 약관상 저장이 안 되므로 서버에는 남기지 않고 그때그때 넘겨만 준다
TILE = re.compile(r"/tile/(Satellite|Hybrid|Base)/(\d{1,2})/(\d{1,6})/(\d{1,6})")
TILE_EXT = {"Satellite": "jpeg", "Hybrid": "png", "Base": "png"}


def in_korea(z, y, x):
    """앱이 보여 주는 바다(북위 31~41도, 동경 121~134도) 안의 조각인가."""
    n = 1 << z
    row = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return 6 <= z <= 19 and int((121 + 180) / 360 * n) <= x <= (134 + 180) / 360 * n and int(row(41)) <= y <= row(31)


BASES = {"data": "https://apis.data.go.kr", "nifs": "https://www.nifs.go.kr/OpenAPI_json",
         "vworld": "https://api.vworld.kr"}


class Refused(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


def canon(rt, query):
    """허용한 인자만, 늘 같은 모양으로. 앱이 붙인 키는 버린다."""
    out = {}
    for k, v in query:
        if k in ("serviceKey", "key"):
            continue
        rx = rt["params"].get(k)
        if rx is None or not re.fullmatch(rx, v):
            raise Refused(400, "허용하지 않는 인자: " + k[:30])
        if k in ("ymin", "ymax", "xmin", "xmax"):
            v = format(round(float(v), 4), "g") if abs(float(v)) < 100 else format(round(float(v), 4), ".7g")
        out[k] = v
    if int(out.get("numOfRows", 1)) > 1000 or int(out.get("pageNo", 1)) > 100:
        raise Refused(400, "요청이 너무 큼")
    if rt["bbox"]:
        try:
            dx = float(out["xmax"]) - float(out["xmin"])
            dy = float(out["ymax"]) - float(out["ymin"])
        except KeyError:
            raise Refused(400, "범위 인자 필요")
        if not (0 < dx <= rt["bbox"] and 0 < dy <= rt["bbox"]):
            raise Refused(400, "범위가 너무 큼")
    return out


def find(obj, name):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == name.lower():
                return v
        obj = list(obj.values())
    if isinstance(obj, list):
        for v in obj:
            r = find(v, name)
            if r is not None:
                return r
    return None


def values(obj, name):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == name:
                yield str(v)
            else:
                yield from values(v, name)
    elif isinstance(obj, list):
        for v in obj:
            yield from values(v, name)


NO_PLACE = ("/data/1192136/tidebed/GetTidebedApiService",)


def place_refused(body):
    """원본이 '잘못된 요청 값(10)'이라고 답했나. 좌표로 묻는 정밀 조위에서는 제공하지 않는 자리라는 뜻이다."""
    try:
        return str(find(json.loads(body), "resultCode")) == "10"
    except ValueError:
        return False


def verdict(body):
    """(저장해도 되나, 빈 대답인가, totalCount)"""
    try:
        js = json.loads(body)
    except ValueError:
        return False, False, 0
    code = find(js, "resultCode")
    try:
        code = None if code is None else int(code)
    except (TypeError, ValueError):
        return False, False, 0
    if code not in (0, 3):
        return False, False, 0
    try:
        total = int(find(js, "totalCount") or 0)
    except (TypeError, ValueError):
        total = 0
    return True, code == 3, total


class Cache:
    def __init__(self, path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock, self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS c(k TEXT PRIMARY KEY, body BLOB, at REAL, empty INT)")
            self.db.execute("CREATE TABLE IF NOT EXISTS u(name TEXT, tpl TEXT, day TEXT, n INT, PRIMARY KEY(name, tpl, day))")
            self.db.execute("CREATE TABLE IF NOT EXISTS q(day TEXT, name TEXT, n INT, PRIMARY KEY(day, name))")

    def get(self, k):
        try:
            with self.lock:
                return self.db.execute("SELECT body, at, empty FROM c WHERE k=?", (k,)).fetchone()
        except sqlite3.Error as e:  # 저장소를 못 읽어도 원본에서 받아 준다
            log.error("read: %s", e)
            return None

    def newest_run(self):
        """저장된 조류 예보 가운데 가장 새 회차와 그것을 처음 받은 때. 없으면 ('', 0)"""
        best, since = "", 0.0
        with self.lock:
            for body, at in self.db.execute("SELECT body, at FROM c WHERE k LIKE ? AND k LIKE '%pageNo=1&%'", (ROMS + "?%",)):
                run = min(values(json.loads(body), "predcDt"), default="")
                if run > best or run and run == best and at < since:
                    best, since = run, at
        return best, since

    def put(self, rows):
        with self.lock, self.db:
            self.db.executemany("INSERT OR REPLACE INTO c VALUES(?,?,?,?)", rows)

    def swap(self, keys, rows):
        """옛것을 지우고 새것을 넣기를 한 번에. 도중에 전원이 나가거나 저장이 안 되면 옛것이 그대로 남는다."""
        with self.lock, self.db:
            self.db.executemany("DELETE FROM c WHERE k=?", [(k,) for k in keys])
            self.db.executemany("INSERT OR REPLACE INTO c VALUES(?,?,?,?)", rows)

    def trim(self, max_bytes):
        with self.lock, self.db:
            while (self.db.execute("SELECT IFNULL(SUM(LENGTH(body)),0) FROM c").fetchone()[0]) > max_bytes:
                self.db.execute("DELETE FROM c WHERE k IN (SELECT k FROM c ORDER BY at LIMIT 500)")

    def count(self, day, name):
        """오늘 원본 호출 수를 1 올리고 돌려준다. 다시 켜도 남는다."""
        with self.lock, self.db:
            self.db.execute("INSERT OR IGNORE INTO q VALUES(?,?,0)", (day, name))
            self.db.execute("UPDATE q SET n=n+1 WHERE day=? AND name=?", (day, name))
            return self.db.execute("SELECT n FROM q WHERE day=? AND name=?", (day, name)).fetchone()[0]

    def uncount(self, day, name):
        with self.lock, self.db:
            self.db.execute("UPDATE q SET n=n-1 WHERE day=? AND name=? AND n>0", (day, name))

    def add_use(self, day, oldest, uses):
        """어느 바다·관측소를 몇 번 물었는지 하루 단위로만 더한다(누가 물었는지는 남기지 않는다)."""
        with self.lock, self.db:
            for (name, tpl), n in uses.items():
                self.db.execute("INSERT OR IGNORE INTO u VALUES(?,?,?,0)", (name, tpl, day))
                self.db.execute("UPDATE u SET n=n+? WHERE name=? AND tpl=? AND day=?", (n, name, tpl, day))
            self.db.execute("DELETE FROM u WHERE day<?", (oldest,))
            self.db.execute("DELETE FROM q WHERE day<?", (oldest,))

    def top_use(self, name, since, limit):
        with self.lock:
            return [t for t, in self.db.execute(
                "SELECT tpl FROM u WHERE name=? AND day>=? GROUP BY tpl ORDER BY COUNT(*) DESC, SUM(n) DESC, tpl LIMIT ?",
                (name, since, limit))]

    def purge(self, older_than):
        with self.lock, self.db:
            self.db.execute("DELETE FROM c WHERE at<?", (older_than,))


class Core:
    def __init__(self, db=":memory:", env=None, bases=None, daily_limit=None, clock=time.time):
        env = os.environ if env is None else env
        # 포털의 '인코딩' 키와 '디코딩' 키 어느 쪽을 넣어도 되게 한 번 푼다
        self.keys = {k: unquote(env.get(k, "").strip()) for k in ("DATA_KEY", "NIFS_KEY", "VWORLD_KEY")}
        self.bases = {**BASES, **(bases or {})}
        self.limit = daily_limit if daily_limit is not None else int(env.get("DAILY_MAX", "8000"))
        self.cache = Cache(db)
        self.clock = clock
        self.run_lock, self.run_seen = threading.Lock(), 0.0
        try:
            self.run, self.run_at = self.cache.newest_run()
        except (sqlite3.Error, ValueError) as e:
            log.error("run: %s", e)
            self.run, self.run_at = "", 0.0
        self.used = {}
        self.tile_gate = threading.BoundedSemaphore(48)  # 지도가 몰려도 예보 요청 자리를 차지하지 않는다
        self.tile_max, self.tiles, self.tile_lock = int(env.get("TILE_MAX", "60000")), ("", 0), threading.Lock()
        self.locks = [threading.Lock() for _ in range(64)]
        self.refreshing, self.ref_lock = set(), threading.Lock()
        self.pool = ThreadPoolExecutor(4)
        self.bg = ThreadPoolExecutor(2)
        # 원본에 한꺼번에 몰리면 연결을 끊는다(2026-12-27 실측: 새로 켠 앱 한 대가 180건 중 12건 실패)
        self.gates = {b: threading.BoundedSemaphore(8) for b in self.bases}
        self.waiting = threading.BoundedSemaphore(56)  # 원본을 부르는 요청 수. 다 차도 저장본은 바로 내준다
        self.queue = threading.BoundedSemaphore(160)  # 같은 자료를 먼저 물은 요청을 기다리는 것까지 합친 수. 나머지 자리는 저장본 몫
        self.uses, self.use_lock = collections.Counter(), threading.Lock()

    def note_use(self, name, params):
        """자주 보는 곳을 미리 받으려고 요청 모양만 센다. 날짜는 뺀다."""
        if name not in POPULAR or int(params.get("numOfRows", 0)) < POPULAR[name][1]:
            return
        skip = ("reqDate", "pageNo") if ROUTES[name]["group"] else ("reqDate",)
        tpl = urlencode(sorted((k, v) for k, v in params.items() if k not in skip))
        with self.use_lock:
            if len(self.uses) < 5000 or (name, tpl) in self.uses:
                self.uses[(name, tpl)] += 1

    def flush_use(self):
        with self.use_lock:
            uses, self.uses = self.uses, collections.Counter()
        today = dt.datetime.fromtimestamp(self.clock(), KST).date()
        self.cache.add_use(today.strftime("%Y%m%d"), (today - dt.timedelta(days=7)).strftime("%Y%m%d"), uses)

    def see_run(self, run):
        """받은 조류 예보의 회차를 적는다. 새 회차가 나왔으면 앞서 받은 칸은 모두 옛것이 된다 → 저장 시각으로 쓸 값"""
        with self.run_lock:
            now = self.run_seen = self.clock()
            if run > self.run:
                log.info("new run %s", run)
                self.run, self.run_at = run, now
            return now if run == self.run or not run else self.run_at - 1  # 원본이 이 칸만 아직 옛 회차면 다음에 다시 묻는다

    def mask(self, text):
        for k in filter(None, self.keys.values()):
            for form in (k, quote(k, safe="")):
                text = text.replace(form, "***")
        return text

    @staticmethod
    def left(until, most):
        if until is None:
            return most
        t = until - time.monotonic()
        if t < 0.5:
            raise Refused(504, "원본이 느림")
        return min(most, t)

    def tile(self, layer, z, y, x):
        """배경 지도 한 조각 → (자료, 형식). 못 받으면 Refused: 앱이 그 조각만 다른 지도로 채운다."""
        key = self.keys["VWORLD_KEY"]
        if not key:
            raise Refused(503, "서버에 키가 없음: VWORLD_KEY")
        if not in_korea(z, y, x):
            raise Refused(404, "없는 조각")
        if not self.tile_gate.acquire(timeout=5):
            raise Refused(503, "지도 요청이 밀림")
        try:
            day = dt.datetime.fromtimestamp(self.clock(), KST).strftime("%Y%m%d")
            with self.tile_lock:
                n = self.tiles[1] + 1 if self.tiles[0] == day else 1
                if n > self.tile_max:
                    raise Refused(429, "오늘 지도 한도를 다 씀")
                self.tiles = (day, n)
            url = "%s/req/wmts/1.0.0/%s/%s/%d/%d/%d.%s" % (self.bases["vworld"], key, layer, z, y, x, TILE_EXT[layer])
            try:
                with urllib.request.urlopen(url, timeout=8) as r:
                    body = r.read(3_000_000)
            except urllib.error.HTTPError as e:
                raise Refused(404 if e.code == 404 else 502, "지도 응답 %d" % e.code) from None
            except OSError:
                raise Refused(502, "지도 연결 실패") from None
        finally:
            self.tile_gate.release()
        kind = "image/jpeg" if body[:3] == b"\xff\xd8\xff" else "image/png" if body[:4] == b"\x89PNG" else None
        if not kind:  # 키 오류도 200으로 오므로 그림인지 본다. 본문은 내보내지 않는다
            raise Refused(502, "지도가 아닌 답")
        return body, kind

    def upstream(self, name, params, until=None):
        rt = ROUTES[name]
        key = self.keys[rt["key"]]
        if not key:
            raise Refused(503, "서버에 키가 없음: " + rt["key"])
        url = self.bases[rt["base"]] + ("/" + rt["path"] if rt["path"] else "")
        url += "?" + urlencode({rt["keyname"]: key, **params})
        for attempt in range(3):  # 공공데이터포털은 가끔 연결을 끊는다 (2026-12-26 실측)
            try:
                if not self.gates[rt["base"]].acquire(timeout=self.left(until, 30)):
                    raise Refused(503, "원본 요청이 밀림")
                try:
                    day = dt.datetime.fromtimestamp(self.clock(), KST).strftime("%Y%m%d")
                    try:
                        n = self.cache.count(day, name)  # 실제로 보내기 직전에만 센다
                    except sqlite3.Error as e:  # 저장 공간이 없어도 자료는 내준다
                        log.error("count: %s", e)
                        n = self.used.get((day, name), 0) + 1
                    if n > self.limit:
                        raise Refused(429, "오늘 서버 호출 한도를 다 씀")
                    self.used = {k: v for k, v in self.used.items() if k[0] == day} if (day, name) not in self.used else self.used
                    self.used[(day, name)] = n
                    with urllib.request.urlopen(url, timeout=self.left(until, 10)) as r:
                        status, body = r.status, b""
                        while len(body) < 8_000_000 and (part := r.read1(65536)):  # 조금씩만 와도 정한 시간을 넘기지 않게
                            body += part
                            self.left(until, 1)
                finally:
                    self.gates[rt["base"]].release()
                break
            except urllib.error.HTTPError as e:
                status, body = e.code, e.read(100_000)
                break
            except (OSError, ValueError, http.client.HTTPException) as e:
                if isinstance(getattr(e, "reason", None), (socket.gaierror, ConnectionRefusedError)):  # 인터넷이 끊겨 보내지 못한 것은 한도에서 뺀다
                    try:
                        self.cache.uncount(day, name)
                    except sqlite3.Error as err:
                        log.error("uncount: %s", err)
                if attempt == 2:
                    raise Refused(502, "원본 서버 연결 실패: " + self.mask(str(e))[:120])
                time.sleep(0.5 * (attempt + 1))
        return status, self.mask(body.decode("utf-8", "replace")).encode()

    @staticmethod
    def ck(name, params):
        return name + "?" + urlencode(sorted(params.items()))

    def fetch(self, name, params, until=None):
        """원본에서 받아 저장. ROMS는 한 칸의 모든 쪽을 함께 받아 한 번에 바꾼다(회차 섞임 방지)."""
        rt = ROUTES[name]
        status, body = self.upstream(name, params if not rt["group"] else {**params, "pageNo": "1"}, until)
        ok, empty, total = verdict(body)
        if status == 200 and not ok and name in NO_PLACE and place_refused(body):  # 정밀 조위가 없는 자리: 답을 기억해 매번 되묻지 않는다
            self.cache.put([(self.ck(name, params), body, self.clock(), 2)])
            return {params.get("pageNo", "1"): (status, body)}, True
        if status != 200 or not ok:
            return {params.get("pageNo", "1"): (status, body)}, False
        pages = {params.get("pageNo", "1"): (status, body)}
        if rt["group"]:
            pages = {"1": (status, body)}
            rows = 300
            last = min(96, -(-total // rows))
            nums = [str(n) for n in range(2, last + 1)]
            for n, res in zip(nums, self.pool.map(lambda n: self.upstream(name, {**params, "pageNo": n}, until), nums)):
                if res[0] != 200 or not verdict(res[1])[0]:
                    raise Refused(502, "일부 쪽을 못 받음")
                pages[n] = res
            firsts = set()
            for n, (_, b) in pages.items():
                js = json.loads(b)
                if int(find(js, "totalCount") or 0) != total:
                    raise Refused(502, "쪽마다 자료 개수가 다름")
                dates = list(values(js, "predcDt"))
                if len(dates) != max(0, min(rows, total - (int(n) - 1) * rows)):  # 성공이라면서 비었거나 모자란 답으로 저장본을 덮지 않는다
                    raise Refused(502, "쪽의 자료 수가 모자람")
                if len(dates) >= rows:  # 꽉 찬 쪽에는 반드시 첫 시각이 들어 있다
                    firsts.add(min(dates))
            if len(firsts) > 1:
                raise Refused(502, "쪽마다 예보 회차가 다름")
            stamp = self.see_run(min(values(json.loads(pages["1"][1]), "predcDt"), default=""))
        if rt["ttl"]:
            now = stamp if rt["group"] else self.clock()
            old = [self.ck(name, {**params, "pageNo": str(n)}) for n in range(1, 101)] if rt["group"] else []  # 앞서 받은 남는 쪽이 섞이지 않게
            try:
                self.cache.swap(old, [(self.ck(name, {**params, "pageNo": n} if rt["group"] else params), b, now, int(empty))
                                      for n, (_, b) in pages.items()])
            except sqlite3.Error as e:  # 저장은 못 했어도 받은 자료는 내준다
                log.error("save: %s", e)
        return pages, True

    def group_lock(self, name, params):
        group = {**params, "pageNo": "1"} if ROUTES[name]["group"] else params
        return self.locks[hash(self.ck(name, group)) % len(self.locks)]

    def old(self, name, k):
        """장애 때 내줄 옛 저장본. 너무 오래됐으면 없음."""
        row = self.cache.get(k)
        if row and row[2] != 2 and self.clock() - row[1] < ROUTES[name]["max_age"]:  # '제공하지 않는 자리'는 옛것을 다시 쓰지 않는다
            return 200, row[0], "OLD", self.clock() - row[1]  # 앱이 옛것으로 표시하고, 자기 키가 있으면 직접 묻는다
        return None

    def refresh_later(self, name, params):
        k = self.ck(name, {**params, "pageNo": "1"} if ROUTES[name]["group"] else params)
        with self.ref_lock:
            if k in self.refreshing or len(self.refreshing) >= 32:
                return
            self.refreshing.add(k)

        def work():
            try:
                with self.group_lock(name, params):
                    self.fetch(name, params, time.monotonic() + BG_WAIT)
            except Exception as e:  # 뒤에서 도는 일: 기록만 하고 저장본 유지
                log.warning("refresh %s: %s", name, self.mask(str(e)))
            finally:
                with self.ref_lock:
                    self.refreshing.discard(k)
        self.bg.submit(work)

    def get(self, name, query, allow=None):
        """→ (status, body, 'HIT'|'STALE'(뒤에서 새로 받는 중)|'OLD'(원본 장애)|'MISS', 저장 후 지난 초)"""
        rt = ROUTES.get(name)
        if rt is None:
            raise Refused(404, "없는 경로")
        params = canon(rt, query)
        if rt["group"]:
            params.setdefault("pageNo", "1")
        k = self.ck(name, params)
        if allow:  # 사용자가 물은 것만 센다
            self.note_use(name, params)

        def saved(allow_stale):
            row = self.cache.get(k) if rt["ttl"] else None
            if not row:
                return None
            body, at, empty = row
            age = self.clock() - at
            if rt["group"] and at < self.run_at:  # 새 회차가 나온 뒤에는 앞 회차를 새것으로 주지 않는다. 앱은 두 회차를 섞지 못한다
                return None
            ttl, stale = (6 * HOUR, 0) if empty == 2 else (10 * MIN, 0) if empty else (rt["ttl"], rt["stale"])
            if age < ttl:
                return 200, body, "HIT", age
            if allow_stale and age < ttl + stale:
                self.refresh_later(name, params)
                return 200, body, "STALE", age
            return None

        hit = saved(True)
        if hit:
            return hit
        if not self.queue.acquire(blocking=False):
            return self.crowded(name, k)
        try:
            return self.get_new(rt, name, params, k, saved, allow)
        finally:
            self.queue.release()

    def crowded(self, name, k):
        old = self.old(name, k)
        if old:
            return old
        raise Refused(503, "잠시 붐빔")

    def bundle(self, query, allow=None):
        """조류 예보 한 칸의 모든 쪽을 한 번에. 쪽 본문은 원본 그대로 이어 붙인다 → get과 같은 꼴"""
        query = [(k, v) for k, v in query if k != "pageNo"] + [("pageNo", "1")]
        params = canon(ROUTES[ROMS], query)
        for _ in range(2):
            status, body, how, age = self.get(ROMS, query, allow)
            ok, _, total = verdict(body)
            if status != 200 or not ok:
                return status, b'{"pages":[' + body + b"]}", how, age
            last = min(96, -(-total // 300))
            rows = [self.cache.get(self.ck(ROMS, {**params, "pageNo": str(n)})) for n in range(1, last + 1)]
            # 읽는 사이 새 회차로 바뀌었으면(저장 시각이 다름) 처음부터 다시 읽는다
            if last <= 1 or all(rows) and len({r[1] for r in rows}) == 1 and rows[0][0] == body:
                return 200, b'{"pages":[' + b",".join([body] if last <= 1 else [r[0] for r in rows]) + b"]}", how, age
        raise Refused(409, "쪽을 다 모으지 못함")  # 앱은 쪽마다 묻는 길로 돌아간다

    def get_new(self, rt, name, params, k, saved, allow):
        until = time.monotonic() + WAIT  # 앱이 30초를 기다리다 끊기 전에 저장본이나 오류로 답한다
        lock = self.group_lock(name, params)
        if not lock.acquire(timeout=WAIT):  # 같은 요청이 몰리면 한 번만 받는다
            old = self.old(name, k)
            if old:
                return old
            raise Refused(504, "원본이 느림")
        going = False
        try:
            hit = saved(False)
            if hit:
                return hit
            going = self.waiting.acquire(blocking=False)
            if not going:
                return self.crowded(name, k)
            if allow and not allow():
                old = self.old(name, k)
                if old:  # 새로 받을 몫을 다 썼어도 저장본은 준다
                    return old
                raise Refused(429, "새 자료 요청이 너무 잦음")
            try:
                pages, ok = self.fetch(name, params, until)
            except Refused:
                if until - time.monotonic() < 0.5:  # 시간이 다 됐으면 뒤에서 마저 받아 다음 물음에 준다
                    self.refresh_later(name, params)
                old = self.old(name, k)
                if old:  # 원본 장애·한도 초과
                    return old
                raise
            res = pages.get(params.get("pageNo", "1"))
            if res is None:  # 마지막 쪽 너머: 그 쪽을 그대로 물어 빈 대답을 돌려준다
                res = self.upstream(name, params, until) if ok else next(iter(pages.values()))
            if not ok:
                old = self.old(name, k)
                if old:
                    return old
                # 원본의 오류 번호(한도 초과·키 오류)는 앱이 읽는다. 그 밖의 본문은 내보내지 않는다
                try:
                    known = rt["base"] == "vworld" or find(json.loads(res[1]), "resultCode") is not None
                except ValueError:
                    known = False
                if not known:
                    raise Refused(502, "원본 응답 오류")
            return res[0], res[1], "MISS", 0
        finally:
            if going:
                self.waiting.release()
            lock.release()


class Bucket:
    """접속자별 요청 제한: 한 번에 burst개, 초당 rate개씩 다시 참."""

    def __init__(self, rate=30.0, burst=1500):  # 앱이 바다를 넓게 보면 저장본을 한 번에 400번 넘게 묻는다(2026-12-27 실측). 통신사 주소는 여럿이 함께 쓴다
        self.rate, self.burst, self.d, self.lock = rate, burst, {}, threading.Lock()

    def ok(self, who):
        now = time.monotonic()
        with self.lock:
            if len(self.d) > 5000:
                for k in sorted(self.d, key=lambda k: self.d[k][1])[:2500]:
                    del self.d[k]
            n, t = self.d.get(who, (self.burst, now))
            n = min(self.burst, n + (now - t) * self.rate)
            self.d[who] = (n - 1 if n >= 1 else n, now)
            return n >= 1


def make_server(core, host="127.0.0.1", port=8080, bucket=None):
    bucket = bucket or Bucket()
    miss = Bucket(rate=0.2, burst=400)  # 저장본이 없어 원본을 부르는 요청 (앱의 조류 지점 훑기가 약 230번)
    slots = threading.BoundedSemaphore(256)
    tiles = Bucket(rate=40, burst=2000)
    tile_slots = threading.BoundedSemaphore(128)

    class H(BaseHTTPRequestHandler):
        timeout = 30

        def send(self, status, body, extra=()):
            zipped = len(body) > 1400 and "gzip" in self.headers.get("Accept-Encoding", "")
            if zipped:
                body = gzip.compress(body, 5)
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Vary", "Accept-Encoding")
            if zipped:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Expose-Headers", "X-Cache, Age")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def who(self):
            # Funnel은 이 기기 안에서 넘겨주므로, 그때만 X-Forwarded-For를 믿는다
            w = self.client_address[0]
            return (self.headers.get("X-Forwarded-For") or w).split(",")[-1].strip() if w == "127.0.0.1" else w

        def send_tile(self, m):
            if not tile_slots.acquire(blocking=False):
                return self.send(503, b'{"error":"busy"}')
            try:
                if not tiles.ok(self.who()):
                    raise Refused(429, "요청이 너무 잦음")
                body, kind = core.tile(m[1], int(m[2]), int(m[3]), int(m[4]))
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "public, max-age=259200")  # 원본이 알려 주는 기간(3일)과 같다
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
            except Refused as e:
                self.send(e.status, json.dumps({"error": str(e)}, ensure_ascii=False).encode())
            except ConnectionError:
                self.close_connection = True
            except Exception as e:
                log.error("tile: %s", core.mask(repr(e)))
                self.send(500, b'{"error":"server"}')
            finally:
                tile_slots.release()

        def do_GET(self):
            m = TILE.fullmatch(self.path.split("?")[0])
            if m:
                return self.send_tile(m)
            if not slots.acquire(blocking=False):
                return self.send(503, b'{"error":"busy"}')
            try:
                self.handle_get()
            finally:
                slots.release()

        def handle_get(self):
            u = urlsplit(self.path)
            if u.path == "/healthz":
                info = {"ok": True}
                if not self.headers.get("X-Forwarded-For"):  # 파이 안에서 물을 때만 키 설정 여부를 알려 준다
                    info["keys"] = {k: bool(v) for k, v in core.keys.items()}
                return self.send(200, json.dumps(info).encode())
            who = self.who()
            try:
                if not bucket.ok(who):
                    raise Refused(429, "요청이 너무 잦음")
                ask, allow = parse_qsl(u.query), lambda: miss.ok(who)
                if u.path.startswith("/ocean/"):
                    return self.send_ocean(u.path, dict(ask))
                status, body, how, age = core.bundle(ask, allow) if u.path == "/bundle/roms/cell" else core.get(u.path, ask, allow)
                self.send(status, body, (("X-Cache", how), ("Age", str(int(age)))))
            except Refused as e:
                self.send(e.status, json.dumps({"error": str(e)}, ensure_ascii=False).encode())
            except ConnectionError:  # 앱이 기다리다 끊음. 받은 자료는 이미 저장됐다
                self.close_connection = True
            except Exception as e:
                log.error("%s: %s", u.path, core.mask(repr(e)))
                self.send(500, b'{"error":"server"}')

        def send_ocean(self, path, ask):
            data = getattr(core, "ocean", None)
            if path == "/ocean/wind":
                body = data and data.wind_grid()
            elif path == "/ocean/point":
                try:
                    lat, lon = float(ask["lat"]), float(ask["lon"])
                except (KeyError, ValueError):
                    raise Refused(400, "lat·lon이 필요함")
                if not (30 <= lat <= 41 and 121 <= lon <= 134):
                    raise Refused(400, "다루는 바다 밖")
                body = data and data.point(lat, lon)
            else:
                raise Refused(404, "없는 길")
            if not body:
                raise Refused(503, "예보를 아직 받는 중")
            self.send(200, json.dumps(body, separators=(",", ":")).encode(), (("Cache-Control", "public, max-age=1800"),))

        def log_message(self, *a):  # 요청 주소(좌표·검색어)는 남기지 않는다
            pass

    return ThreadingHTTPServer((host, port), H)


def prefetch_jobs(cfg, today):
    """앱이 묻는 것과 같은 모양의 요청 목록."""
    for w, s, e, n in cfg.get("areas", []):
        for x in range(int(w * 10 + 1e-6), int(e * 10 - 1e-6) + 1):
            for y in range(int(s * 10 + 1e-6), int(n * 10 - 1e-6) + 1):
                yield ("/data/1192136/roms/GetRomsApiService",
                       {"type": "json", "numOfRows": "300", "pageNo": "1", "ymin": str(y / 10),
                        "ymax": str((y + 1) / 10), "xmin": str(x / 10), "xmax": str((x + 1) / 10)})
    for i in range(int(cfg.get("days", 3))):
        d = (today + dt.timedelta(days=i)).strftime("%Y%m%d")
        for c in cfg.get("tide_stations", []):
            yield ("/data/1192136/tideFcstHghLw/GetTideFcstHghLwApiService",
                   {"type": "json", "numOfRows": "10", "obsCode": c, "reqDate": d})
        for c in cfg.get("current_stations", []):
            yield ("/data/1192136/crntFcstTime/GetCrntFcstTimeApiService",
                   {"type": "json", "numOfRows": "300", "min": "60", "obsCode": c, "reqDate": d})


def popular_jobs(core, today, days):
    """최근 사흘 동안 앱이 물은 바다·관측소를 많이 찾은 순서로."""
    since = (today - dt.timedelta(days=2)).strftime("%Y%m%d")
    for name, (limit, _) in POPULAR.items():
        for tpl in core.cache.top_use(name, since, limit):
            params = dict(parse_qsl(tpl))
            if ROUTES[name]["group"]:
                yield name, {**params, "pageNo": "1"}
                continue
            for i in range(days):
                yield name, {**params, "reqDate": (today + dt.timedelta(days=i)).strftime("%Y%m%d")}


def prefetch_once(core, cfg):
    done = failed = 0
    core.flush_use()
    today = dt.datetime.fromtimestamp(core.clock(), KST).date()
    jobs = list(prefetch_jobs(cfg, today)) + list(popular_jobs(core, today, int(cfg.get("days", 3))))
    every = float(cfg.get("every_hours", 5)) * HOUR
    skip = set()
    probe = next((p for n, p in jobs if n == ROMS), None)
    if probe and core.run and core.clock() - core.run_seen > 25 * MIN:  # 한 칸의 첫 쪽만 물어 새 회차가 나왔는지 본다(30분에 한 번)
        try:
            res = core.upstream(ROMS, canon(ROUTES[ROMS], probe.items()), time.monotonic() + BG_WAIT)
            if res[0] == 200 and verdict(res[1])[0]:
                core.see_run(min(values(json.loads(res[1]), "predcDt"), default=""))
        except Refused as e:
            log.warning("probe: %s", e)
    for name, params in jobs:
        if name in skip:
            continue
        try:
            params = canon(ROUTES[name], params.items())
            row = core.cache.get(core.ck(name, params))
            fresh = row and not (ROUTES[name]["group"] and row[1] < core.run_at)
            if fresh and core.clock() - row[1] < min(every, ROUTES[name]["ttl"]) - 10 * MIN:
                continue
            with core.group_lock(name, params):
                ok = core.fetch(name, params, time.monotonic() + BG_WAIT)[1]
            done, failed = done + ok, failed + (not ok)
        except Refused as e:
            failed += 1
            log.warning("prefetch: %s", e)
            if e.status in (429, 503):  # 한도나 키는 자료마다 따로다
                skip.add(name)
    return done, failed


def prefetch_loop(core, path):
    while True:
        try:
            with open(path, encoding="utf-8") as f:
                cfg = json.load(f)
            log.info("prefetch done=%d failed=%d", *prefetch_once(core, cfg))
        except Exception as e:
            log.error("prefetch: %s", core.mask(repr(e)))
        time.sleep(30 * MIN)  # 새것은 건너뛰므로 자주 돌아도 호출은 늘지 않는다


def clean_loop(core):
    while True:
        try:
            core.cache.purge(core.clock() - 180 * DAY)
            core.cache.trim(500_000_000)
        except Exception as e:
            log.error("clean: %s", e)
        time.sleep(HOUR)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    core = Core(db=os.environ.get("CACHE_DB", "cache.sqlite"))
    threading.Thread(target=clean_loop, args=(core,), daemon=True).start()
    cfg = os.environ.get("PREFETCH", "prefetch.json")
    if os.path.exists(cfg):
        threading.Thread(target=prefetch_loop, args=(core, cfg), daemon=True).start()
    core.ocean = ocean.Ocean(os.path.join(os.path.dirname(os.path.abspath(os.environ.get("CACHE_DB", "cache.sqlite"))), "ocean.json"))
    threading.Thread(target=core.ocean.run_forever, daemon=True).start()
    srv = make_server(core, port=int(os.environ.get("PORT", "8080")))
    log.info("listening %s:%d", *srv.server_address[:2])
    srv.serve_forever()


if __name__ == "__main__":
    main()
