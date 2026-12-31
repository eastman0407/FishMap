"""NOAA 바람·돌풍·파도 예보를 한반도 부분만 받아 작은 표로 저장한다. 파이썬 표준 라이브러리만 쓴다.

- 바람·돌풍: GFS 대기 0.25° (육지도 값이 있다) · 파도: GFS-Wave 0.16° (바다만)
- NOMADS 안내대로 요청 사이에 10초를 둔다. 받지 못하면 앞 회차 표를 그대로 둔다.
"""
import datetime as dt
import json
import logging
import math
import os
import struct
import time
import urllib.request

log = logging.getLogger("fishmap.ocean")
BASE = "https://nomads.ncep.noaa.gov/cgi-bin/"
AREA = "&subregion=&leftlon=123&rightlon=132&bottomlat=32&toplat=39"
HOURS = list(range(0, 121, 3)) + list(range(126, 241, 6))   # 5일은 3시간, 10일까지는 6시간
WAIT = 10
UTC = dt.timezone.utc


# ── GRIB2 읽기 (정규 위경도 격자, 압축 5.0 / 5.2 / 5.3) ─────────────────
def _sm(v, bits):   # GRIB의 부호-크기 정수
    return -(v & ((1 << (bits - 1)) - 1)) if v >> (bits - 1) else v


def _u(b, a, n):
    return int.from_bytes(b[a:a + n], "big")


class _Bits:
    def __init__(self, b):
        self.b, self.p = b, 0

    def get(self, k):
        if not k:
            return 0
        a, e = self.p // 8, (self.p + k + 7) // 8
        v = int.from_bytes(self.b[a:e], "big") >> (e * 8 - self.p - k)
        self.p += k
        return v & ((1 << k) - 1)

    def align(self):
        self.p = (self.p + 7) // 8 * 8


def _sections(buf):
    i = 0
    while buf[i:i + 4] == b"GRIB":
        end, j, m = i + _u(buf, i + 8, 8), i + 16, {}
        while j < end - 4:
            n = _u(buf, j, 4)
            m[buf[j + 4]] = buf[j:j + n]
            j += n
        yield buf[i + 6], m
        i = end


def decode(discipline, m):
    g, p, r = m[3], m[4], m[5]
    ni, nj = _u(g, 30, 4), _u(g, 34, 4)
    la1, lo1 = _sm(_u(g, 46, 4), 32) / 1e6, _u(g, 50, 4) / 1e6
    di, dj = _u(g, 63, 4) / 1e6, _u(g, 67, 4) / 1e6
    scan = g[71]
    n, tmpl = _u(r, 5, 4), _u(r, 9, 2)
    ref = struct.unpack(">f", r[11:15])[0]
    e, d, nb = _sm(_u(r, 15, 2), 16), _sm(_u(r, 17, 2), 16), r[19]
    data = _Bits(m[7][5:])
    miss = [False] * n
    if tmpl == 0:
        x = [data.get(nb) for _ in range(n)]
    elif tmpl in (2, 3):
        mv, ng = r[22], _u(r, 31, 4)
        wref, wbits, lref, linc, lastl, lbits = r[35], r[36], _u(r, 37, 4), r[41], _u(r, 42, 4), r[46]
        order, first, gmin = 0, [], 0
        if tmpl == 3:
            order, extra = r[47], r[48]
            first = [data.get(extra * 8) for _ in range(order)]
            gmin = _sm(data.get(extra * 8), extra * 8)
        refs = [data.get(nb) for _ in range(ng)]
        data.align()
        widths = [wref + data.get(wbits) for _ in range(ng)]
        data.align()
        lens = [lref + linc * data.get(lbits) for _ in range(ng)]
        data.align()
        lens[-1] = lastl
        x, miss = [], []
        for gr, w, size in zip(refs, widths, lens):
            for _ in range(size):
                v = data.get(w)
                bad = bool(mv) and ((w and v >= (1 << w) - mv) or (not w and nb and gr >= (1 << nb) - mv))
                miss.append(bool(bad))
                x.append(0 if bad else gr + v)
        if order:
            idx = [k for k in range(len(x)) if not miss[k]]
            vals = [x[k] for k in idx]
            vals[:order] = first
            for k in range(order, len(vals)):
                step = vals[k] + gmin
                vals[k] = step + vals[k - 1] if order == 1 else step + 2 * vals[k - 1] - vals[k - 2]
            for k, v in zip(idx, vals):
                x[k] = v
    else:
        raise ValueError("모르는 압축 %d" % tmpl)
    vals = [None if bad else (ref + v * 2.0 ** e) / 10 ** d for v, bad in zip(x, miss)]
    if m[6][5] == 0:   # 비트맵: 값이 없는 칸(육지)
        bm, it = _Bits(m[6][6:]), iter(vals)
        vals = [next(it) if bm.get(1) else None for _ in range(ni * nj)]
    # 언제나 남→북, 서→동 순서로 맞춘다
    if not scan & 64:
        vals = [v for j in range(nj - 1, -1, -1) for v in vals[j * ni:(j + 1) * ni]]
        la1 -= (nj - 1) * dj
    return dict(key=(discipline, p[9], p[10]), grid=dict(lat0=la1, lon0=lo1, dlat=dj, dlon=di, ny=nj, nx=ni), values=vals)


def read_grib(buf):
    return [decode(disc, m) for disc, m in _sections(buf)]


# ── 받기 ────────────────────────────────────────────────────────
def url_for(kind, date, cc, hour):
    if kind == "wind":
        return (BASE + f"filter_gfs_0p25.pl?dir=%2Fgfs.{date}%2F{cc}%2Fatmos&file=gfs.t{cc}z.pgrb2.0p25.f{hour:03d}"
                "&var_UGRD=on&var_VGRD=on&var_GUST=on&lev_10_m_above_ground=on&lev_surface=on" + AREA)
    return (BASE + f"filter_gfswave.pl?dir=%2Fgfs.{date}%2F{cc}%2Fwave%2Fgridded&file=gfswave.t{cc}z.global.0p16.f{hour:03d}.grib2"
            "&var_HTSGW=on&var_PERPW=on&var_DIRPW=on&var_SWELL=on&var_SWPER=on&var_SWDIR=on&lev_surface=on&lev_1_in_sequence=on" + AREA)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "fishmap-server"})
    with urllib.request.urlopen(req, timeout=90) as r:
        body = r.read(4_000_000)
    if body[:4] != b"GRIB":
        raise ValueError("GRIB가 아닌 응답")
    return body


WIND_KEYS = {(0, 2, 2): "u", (0, 2, 3): "v", (0, 2, 22): "gust"}
WAVE_KEYS = {(10, 0, 3): "hs", (10, 0, 11): "tp", (10, 0, 10): "dir", (10, 0, 8): "swell", (10, 0, 9): "swellT", (10, 0, 7): "swellDir"}
SCALE = {"u": 10, "v": 10, "gust": 10, "hs": 10, "tp": 10, "dir": 1, "swell": 10, "swellT": 10, "swellDir": 1}


def candidates(now):
    """받아 볼 회차를 새것부터. 올라오는 데 4~5시간 걸린다."""
    t = now.astimezone(UTC) - dt.timedelta(hours=4, minutes=30)
    t = t.replace(hour=t.hour // 6 * 6, minute=0, second=0, microsecond=0)
    return [t - dt.timedelta(hours=6 * k) for k in range(3)]


def build(cycle, get=fetch, sleep=time.sleep):
    date, cc = cycle.strftime("%Y%m%d"), cycle.strftime("%H")
    out = {"cycle": cycle.strftime("%Y-%m-%dT%H:00Z"), "hours": HOURS, "source": "NOAA/NWS GFS", "wind": None, "wave": None}
    # 마지막 시각부터 확인: 아직 다 안 올라온 회차면 바로 다음 후보로 넘어간다
    last = {"wind": get(url_for("wind", date, cc, HOURS[-1]))}
    sleep(WAIT)
    last["wave"] = get(url_for("wave", date, cc, HOURS[-1]))
    for kind, keys in (("wind", WIND_KEYS), ("wave", WAVE_KEYS)):
        table = {"grid": None, "vars": {name: [] for name in keys.values()}}
        for hour in HOURS:
            if hour == HOURS[-1]:
                body = last[kind]
            else:
                sleep(WAIT)
                body = get(url_for(kind, date, cc, hour))
            found = {}
            for f in read_grib(body):
                name = keys.get(f["key"])
                if name and name not in found:
                    found[name] = f
            if not found:
                raise ValueError(f"{kind} f{hour:03d}에 값이 없음")
            table["grid"] = table["grid"] or next(iter(found.values()))["grid"]
            size = table["grid"]["nx"] * table["grid"]["ny"]
            for name, rows in table["vars"].items():
                f = found.get(name)
                vals = f["values"] if f and len(f["values"]) == size else [None] * size
                rows.append([None if v is None or math.isnan(v) else round(v * SCALE[name]) for v in vals])
        out[kind] = table
    out["scale"] = SCALE
    out["made"] = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ")
    return out


def backfill(data, now, get=fetch, sleep=time.sleep):
    """오늘 0시(KST)부터 이 회차 앞까지를 바로 앞 회차들의 0·3시간 값으로 채운다. 새 회차는 낮 9시 뒤에 시작해 새벽이 비었다."""
    cycle = dt.datetime.strptime(data["cycle"], "%Y-%m-%dT%H:00Z").replace(tzinfo=UTC)
    k = now.astimezone(UTC) + dt.timedelta(hours=9)
    t = dt.datetime(k.year, k.month, k.day, tzinfo=UTC) - dt.timedelta(hours=9)
    hours, rows = [], {(kind, n): [] for kind in ("wind", "wave") for n in data[kind]["vars"]}
    while t < cycle:
        src = t.replace(hour=t.hour // 6 * 6)
        date, cc, ahead = src.strftime("%Y%m%d"), src.strftime("%H"), int((t - src).total_seconds() // 3600)
        for kind, keys in (("wind", WIND_KEYS), ("wave", WAVE_KEYS)):
            sleep(WAIT)
            found = {}
            for f in read_grib(get(url_for(kind, date, cc, ahead))):
                name = keys.get(f["key"])
                if name and name not in found:
                    found[name] = f
            if not found:
                raise ValueError(f"{kind} {date}{cc} f{ahead:03d}에 값이 없음")
            size = data[kind]["grid"]["nx"] * data[kind]["grid"]["ny"]
            for name in data[kind]["vars"]:
                f = found.get(name)
                vals = f["values"] if f and len(f["values"]) == size else [None] * size
                rows[kind, name].append([None if v is None or math.isnan(v) else round(v * SCALE[name]) for v in vals])
        hours.append(int((t - cycle).total_seconds() // 3600))
        t += dt.timedelta(hours=3)
    for (kind, name), r in rows.items():
        data[kind]["vars"][name][:0] = r
    data["hours"] = hours + list(data["hours"])
    data["past"] = len(hours)
    return data


# ── 저장·묻기 ───────────────────────────────────────────────────
class Ocean:
    def __init__(self, path):
        self.path, self.data, self._sea = path, None, None
        try:
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)
        except (OSError, ValueError):
            pass

    def update(self, now=None, get=fetch, sleep=time.sleep):
        now = now or dt.datetime.now(UTC)
        for cycle in candidates(now):
            stamp = cycle.strftime("%Y-%m-%dT%H:00Z")
            if self.data and self.data["cycle"] >= stamp and "past" in self.data:
                return False
            try:
                data = build(cycle, get, sleep)
            except Exception as e:   # 아직 안 올라온 회차·잠깐의 장애: 앞 표를 지킨다
                log.info("NOAA %s 못 받음: %s", stamp, e)
                sleep(WAIT)
                continue
            try:
                backfill(data, now, get, sleep)
            except Exception as e:   # 지난 시각을 못 채워도 새 예보는 쓴다
                log.info("NOAA 지난 시각 못 채움: %s", e)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(tmp, self.path)
            self.data = data
            log.info("NOAA %s 받음", stamp)
            return True
        return False

    def run_forever(self, every=1800, sleep=time.sleep):
        while True:
            began = time.monotonic()
            try:
                self.update()
            except Exception:
                log.exception("NOAA 갱신 실패")
            sleep(max(60, every - (time.monotonic() - began)))

    def _nearest(self, table, lat, lon, var, limit_km):
        """값이 있는 가장 가까운 칸 (번호, 거리km)."""
        g, first = table["grid"], table["vars"][var][0]
        best = None
        cj, ci = (lat - g["lat0"]) / g["dlat"], (lon - g["lon0"]) / g["dlon"]
        reach_j, reach_i = int(limit_km / (111 * g["dlat"])) + 1, int(limit_km / (88 * g["dlon"])) + 1
        for j in range(max(0, int(cj) - reach_j), min(g["ny"], int(cj) + reach_j + 2)):
            for i in range(max(0, int(ci) - reach_i), min(g["nx"], int(ci) + reach_i + 2)):
                k = j * g["nx"] + i
                if first[k] is None:
                    continue
                km = math.hypot((g["lat0"] + j * g["dlat"] - lat) * 111,
                                (g["lon0"] + i * g["dlon"] - lon) * 111 * math.cos(math.radians(lat)))
                if km <= limit_km and (best is None or km < best[1]):
                    best = (k, km)
        return best

    def _sea_cells(self, d):
        """바람 칸마다 읽을 칸 번호. 해안의 육지 칸은 바람이 약하게 나와, 40km 안의 가장 가까운 바다 칸으로 바꾼다."""
        if self._sea and self._sea[0] is d:
            return self._sea[1]
        g, w = d["wind"]["grid"], d["wave"]["grid"]
        hs = d["wave"]["vars"]["hs"][0]
        at = [(g["lat0"] + j * g["dlat"], g["lon0"] + i * g["dlon"]) for j in range(g["ny"]) for i in range(g["nx"])]
        wave = [(w["lat0"] + k // w["nx"] * w["dlat"], w["lon0"] + k % w["nx"] * w["dlon"]) for k, v in enumerate(hs) if v is not None]

        def km(a, b):
            return math.hypot((a[0] - b[0]) * 111, (a[1] - b[1]) * 111 * math.cos(math.radians(a[0])))
        sea = [k for k, a in enumerate(at) if any(abs(a[0] - b[0]) < .13 and abs(a[1] - b[1]) < .16 and km(a, b) <= 14 for b in wave)]
        is_sea, pick = set(sea), list(range(len(at)))
        for k, a in enumerate(at):
            if k not in is_sea and sea:
                best = min(sea, key=lambda s: km(a, at[s]))
                if km(a, at[best]) <= 40:
                    pick[k] = best
        self._sea = (d, pick)
        return pick

    def point(self, lat, lon):
        d = self.data
        if not d:
            return None
        out = {"cycle": d["cycle"], "made": d["made"], "hours": d["hours"], "source": d["source"]}
        at = (lat, lon)
        for kind, var, limit in (("wave", "hs", 25), ("wind", "u", 40)):
            table = d[kind]
            hit = self._nearest(table, at[0], at[1], var, limit)
            if kind == "wave" and hit:   # 바람도 파도와 같은 바다 자리에서 읽는다. 해안에 걸친 칸은 약하게 나온다
                g = table["grid"]
                at = (g["lat0"] + hit[0] // g["nx"] * g["dlat"], g["lon0"] + hit[0] % g["nx"] * g["dlon"])
            if not hit:
                out[kind] = None
                continue
            k, km = hit
            if kind == "wind":
                k = self._sea_cells(d)[k]
            out[kind] = {"km": round(km, 1), **{
                name: [None if row[k] is None else row[k] / d["scale"][name] for row in rows]
                for name, rows in table["vars"].items()}}
        return out

    def wind_grid(self):
        d = self.data
        if not d:
            return None
        return {"cycle": d["cycle"], "made": d["made"], "hours": d["hours"], "source": d["source"],
                "grid": d["wind"]["grid"], "scale": 10,
                **{name: [[row[k] for k in self._sea_cells(d)] for row in d["wind"]["vars"][name]] for name in ("u", "v")}}
