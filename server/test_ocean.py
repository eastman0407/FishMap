"""NOAA 예보 모으기 시험 (인터넷 없이): python3 -m unittest -v test_ocean"""
import datetime as dt
import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

import fishmap_server as fs
import ocean

GRID = dict(lat0=34.0, lon0=127.0, dlat=0.25, dlon=0.25, ny=5, nx=5)
NOW = dt.datetime(2026, 12, 30, 15, tzinfo=ocean.UTC)


def fake_read(body):
    kind = body.decode().split()[0]
    keys = ocean.WIND_KEYS if kind == "wind" else ocean.WAVE_KEYS
    out = []
    for key, name in keys.items():
        vals = [{"u": 3.0, "v": -4.0, "gust": 9.5, "hs": 1.2, "dir": 200.0}.get(name, 6.0)] * 25
        if kind == "wave":
            vals[12] = None   # 물어볼 자리의 칸은 육지
        out.append(dict(key=key, grid=GRID, values=vals))
    return out


class Test(unittest.TestCase):
    def setUp(self):
        self.real, ocean.read_grib = ocean.read_grib, fake_read
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path = os.path.join(self.dir.name, "ocean.json")

    def tearDown(self):
        ocean.read_grib = self.real
        self.dir.cleanup()

    def get(self, url):
        return (b"wave " if "gfswave" in url else b"wind ") + url.encode()

    def test_candidates_are_newest_first(self):
        c = ocean.candidates(NOW)
        self.assertEqual([x.strftime("%d%H") for x in c], ["3006", "3000", "2918"])

    def test_update_save_and_ask(self):
        o = ocean.Ocean(self.path)
        self.assertIsNone(o.point(34.5, 127.5))
        self.assertTrue(o.update(NOW, self.get, lambda s: None))
        p = ocean.Ocean(self.path).point(34.5, 127.5)
        self.assertEqual(p["cycle"], "2026-12-30T06:00Z")
        self.assertEqual((p["wind"]["u"][0], p["wind"]["gust"][-1], p["wind"]["km"]), (3.0, 9.5, 0.0))
        self.assertEqual(p["wave"]["hs"][0], 1.2)
        self.assertGreater(p["wave"]["km"], 0)          # 가까운 바다 칸으로
        self.assertEqual(len(p["wave"]["hs"]), len(ocean.HOURS))
        self.assertFalse(o.update(NOW, self.get, lambda s: None))   # 같은 회차는 다시 안 받는다

    def test_land_wind_uses_nearby_sea(self):
        g = dict(lat0=34.0, lon0=127.0, dlat=0.25, dlon=0.25, ny=5, nx=5)
        o = ocean.Ocean(self.path)
        wind = [[30 if k // 5 >= 2 else 120 for k in range(25)]]        # 위쪽 세 줄은 육지(3m/s), 아래 두 줄은 바다(12m/s)
        wave = [[None if k // 5 >= 2 else 5 for k in range(25)]]
        o.data = {"cycle": "c", "made": "m", "hours": [0], "source": "s", "scale": ocean.SCALE,
                  "wind": {"grid": g, "vars": {"u": wind, "v": [[0] * 25], "gust": wind}}, "wave": {"grid": g, "vars": {"hs": wave}}}
        self.assertEqual(o.point(34.5, 127.5)["wind"]["u"], [12.0])     # 해안 육지 칸 → 바다 칸
        self.assertEqual(o.point(35.0, 127.5)["wind"]["u"], [3.0])      # 바다에서 먼 내륙은 그대로
        self.assertEqual(o.wind_grid()["u"][0][12], 120)                # 지도도 같은 값

    def test_failed_cycle_keeps_old_table(self):
        o = ocean.Ocean(self.path)
        o.update(NOW, self.get, lambda s: None)

        def broken(url):
            raise OSError("down")
        self.assertFalse(o.update(NOW + dt.timedelta(hours=12), broken, lambda s: None))
        self.assertEqual(o.data["cycle"], "2026-12-30T06:00Z")

    def test_http(self):
        core = fs.Core(db=os.path.join(self.dir.name, "c.sqlite"))
        core.ocean = ocean.Ocean(self.path)
        srv = fs.make_server(core, host="127.0.0.1", port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/ocean/" % srv.server_address[1]

        def ask(path):
            try:
                with urllib.request.urlopen(base + path, timeout=10) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, None
        self.assertEqual(ask("point?lat=34.5&lon=127.5")[0], 503)
        core.ocean.update(NOW, self.get, lambda s: None)
        self.assertEqual(ask("point?lat=34.5&lon=127.5")[0], 200)
        self.assertEqual(ask("point?lat=x")[0], 400)
        self.assertEqual(ask("point?lat=10&lon=10")[0], 400)
        self.assertEqual(ask("wind")[1]["grid"]["nx"], 5)
        self.assertEqual(ask("other")[0], 404)
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    unittest.main()
