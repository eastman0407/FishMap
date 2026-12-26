"""가짜 원본 서버로 시험: python3 -m unittest -v test_server  (server/ 폴더에서)"""
import json
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

import fishmap_server as fs

KEY = "SECRET+key/=="
ROMS = "/data/1192136/roms/GetRomsApiService"
TIDE = "/data/1192136/tideFcstHghLw/GetTideFcstHghLwApiService"
BOX = [("type", "json"), ("numOfRows", "300"), ("ymin", "34.9"), ("ymax", "35"), ("xmin", "128"), ("xmax", "128.1")]


class Fake:
    def __init__(self):
        self.tiles = []
        self.calls, self.mode, self.run, self.total = [], "ok", 1, 700
        fake = self

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                if "/wmts/" in self.path:
                    fake.tiles.append(self.path)
                    self.send_response(500 if fake.mode == "down" else 200)
                    self.end_headers()
                    self.wfile.write(b"INVALID_KEY VKEY" if fake.mode in ("badkey", "down") else b"\xff\xd8\xffpicture")
                    return
                q = dict(parse_qsl(urlsplit(self.path).query))
                fake.calls.append(q)
                if fake.mode == "down" or (fake.mode == "page2" and q.get("pageNo") == "2"):
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(("fail " + q.get("serviceKey", "")).encode())
                    return
                code = {"quota": "22", "noplace": "10"}.get(fake.mode, "00")
                n = 0 if fake.mode == "empty" else max(0, min(300, fake.total - 300 * (int(q.get("pageNo", 1)) - 1)))
                run = fake.run + (1 if fake.mode == "mixed" and q.get("pageNo") == "2" else 0)
                body = json.dumps({"header": {"resultCode": code, "echo": q.get("serviceKey")},
                                   "body": {"totalCount": fake.total, "run": run, "page": q.get("pageNo"),
                                            "item": [{"predcDt": "2026-12-%02d 00:00:00" % (10 + run)}] * n}})
                if fake.mode == "noheader":
                    body = json.dumps({"oops": "internal"})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body.encode())

            def log_message(self, *a):
                pass
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.srv.server_address[1]


class Test(unittest.TestCase):
    def setUp(self):
        self.fake, self.now = Fake(), 1_800_000_000.0
        self.core = fs.Core(env={"DATA_KEY": KEY}, bases={"data": self.fake.url}, daily_limit=50,
                            clock=lambda: self.now)

    def tearDown(self):
        self.fake.srv.shutdown()
        self.fake.srv.server_close()

    def get(self, name=ROMS, query=BOX):
        return self.core.get(name, list(query))

    def settle(self):
        self.core.bg.shutdown(wait=True)
        self.core.bg = fs.ThreadPoolExecutor(2)

    def run_of(self, res):
        return json.loads(res[1])["body"]["run"]

    def test_key_injected_and_masked(self):
        body = self.get(query=BOX + [("serviceKey", "client-junk")])[1].decode()
        self.assertEqual(self.fake.calls[0]["serviceKey"], KEY)
        self.assertNotIn("SECRET", body)
        self.fake.mode = "down"
        with self.assertRaises(fs.Refused) as e:  # 원본 오류 본문은 내보내지 않는다
            self.get(TIDE, [("obsCode", "DT_0001")])
        self.assertNotIn("SECRET", str(e.exception))

    def test_all_pages_then_hits(self):
        self.assertEqual(self.get()[2], "MISS")
        self.assertEqual(len(self.fake.calls), 3)
        for p in "123":
            self.assertEqual(self.get(query=BOX + [("pageNo", p)])[2], "HIT")
        same = [(k, {"ymax": "35.0000", "xmin": "128.0"}.get(k, v)) for k, v in BOX]
        self.assertEqual(self.get(query=same)[2], "HIT")
        self.assertEqual(len(self.fake.calls), 3)

    def test_stale_first_then_refresh(self):
        q = [("obsCode", "DT_0001")]
        self.get(TIDE, q)
        self.fake.run, self.now = 2, self.now + 13 * fs.HOUR
        res = self.get(TIDE, q)
        self.assertEqual((res[2], self.run_of(res)), ("STALE", 1))
        self.settle()
        res = self.get(TIDE, q)
        self.assertEqual((res[2], self.run_of(res)), ("HIT", 2))

    def test_roms_never_serves_old_run_while_upstream_ok(self):
        self.get()
        self.fake.run, self.now = 2, self.now + 7 * fs.HOUR
        for p in "123":
            self.assertEqual(self.run_of(self.get(query=BOX + [("pageNo", p)])), 2)

    def test_partial_refresh_keeps_old_run(self):
        self.get()
        self.fake.run, self.fake.mode, self.now = 2, "page2", self.now + 7 * fs.HOUR
        for p in "123":
            res = self.get(query=BOX + [("pageNo", p)])
            self.assertEqual((res[2], self.run_of(res)), ("OLD", 1))

    def test_failed_save_keeps_old_copy(self):
        """저장 도중 멈추면 옛것이 남고, 받은 자료는 내준다."""
        self.get()
        k = self.core.ck(ROMS, fs.canon(fs.ROUTES[ROMS], BOX + [("pageNo", "1")]))
        with self.assertRaises(fs.sqlite3.Error):
            self.core.cache.swap([k], [("only-two", 1)])
        self.assertIsNotNone(self.core.cache.get(k))

        def full(*a):
            raise fs.sqlite3.OperationalError("database or disk is full")
        swap, count = self.core.cache.swap, self.core.cache.count
        self.core.cache.swap = self.core.cache.count = full
        self.fake.run, self.now = 2, self.now + 7 * fs.HOUR
        self.assertEqual(self.run_of(self.get()), 2)
        self.core.cache.swap, self.core.cache.count = swap, count

    def test_answers_before_app_gives_up(self):
        """원본이 느리면 앱이 끊기 전에 저장본이나 오류로 답하고, 뒤에서 마저 받는다."""
        real, wait, slow = fs.urllib.request.urlopen, fs.WAIT, [True]

        def stuck(url, timeout):
            if slow[0]:
                fs.time.sleep(min(timeout, 1))
                raise TimeoutError("slow")
            return real(url, timeout=timeout)
        self.get()
        self.now += 7 * fs.HOUR
        fs.urllib.request.urlopen, fs.WAIT = stuck, 1.2
        try:
            t = fs.time.monotonic()
            self.assertEqual(self.get()[2], "OLD")
            with self.assertRaises(fs.Refused):
                self.get(TIDE, [("numOfRows", "1"), ("obsCode", "DT_0001")])
            self.assertLess(fs.time.monotonic() - t, 6)
            slow[0], self.fake.run = False, 2
            self.settle()
            self.assertEqual((self.get()[2], self.run_of(self.get())), ("HIT", 2))
        finally:
            fs.urllib.request.urlopen, fs.WAIT = real, wait

    def test_bundle_gives_every_page_of_one_run(self):
        """한 칸의 모든 쪽을 한 번에 준다. 쪽 본문은 따로 받을 때와 같다."""
        def pages(res):
            return [(p["body"]["page"], p["body"]["run"]) for p in json.loads(res[1])["pages"]]
        res = self.core.bundle(BOX)
        self.assertEqual((res[2], pages(res)), ("MISS", [("1", 1), ("2", 1), ("3", 1)]))
        self.assertEqual(json.loads(res[1])["pages"][1], json.loads(self.get(query=BOX + [("pageNo", "2")])[1]))
        self.assertEqual((self.core.bundle(BOX)[2], len(self.fake.calls)), ("HIT", 3))
        self.fake.mode, self.now = "down", self.now + 7 * fs.HOUR
        self.assertEqual((self.core.bundle(BOX)[2], len(pages(self.core.bundle(BOX)))), ("OLD", 3))
        self.fake.mode = "quota"
        self.now += 40 * fs.HOUR
        self.assertIn(b'"22"', self.core.bundle(BOX)[1])
        self.fake.mode, self.fake.total, self.now = "ok", 200, self.now + fs.HOUR
        self.assertEqual(pages(self.core.bundle(BOX)), [("1", 1)])

    def test_trickling_answer_is_cut(self):
        real, wait = fs.urllib.request.urlopen, fs.WAIT

        class Drip:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass

            def read1(self, n):
                fs.time.sleep(0.1)
                return b"x"
        fs.urllib.request.urlopen, fs.WAIT = lambda url, timeout: Drip(), 1
        try:
            t = fs.time.monotonic()
            with self.assertRaises(fs.Refused):
                self.core.fetch(TIDE, {"obsCode": "DT_0001"}, t + 1)
            self.assertLess(fs.time.monotonic() - t, 3)
        finally:
            fs.urllib.request.urlopen, fs.WAIT = real, wait

    def test_page_past_end(self):
        res = self.get(query=BOX + [("pageNo", "5")])
        self.assertEqual(json.loads(res[1])["body"]["page"], "5")

    def test_small_rows_refused(self):
        with self.assertRaises(fs.Refused):
            self.get(query=[(k, "1" if k == "numOfRows" else v) for k, v in BOX])

    def test_old_copy_when_upstream_down(self):
        self.get()
        self.fake.mode, self.now = "down", self.now + 20 * fs.HOUR
        self.assertEqual(self.get()[::2], (200, "OLD"))

    def test_too_old_copy_is_not_served(self):
        self.get()
        self.fake.mode, self.now = "down", self.now + 25 * fs.HOUR
        with self.assertRaises(fs.Refused):
            self.assertEqual(self.get()[0], 200)

    def test_mixed_runs_rejected(self):
        self.fake.mode = "mixed"
        with self.assertRaises(fs.Refused):
            self.get()

    def test_empty_success_does_not_replace_saved_copy(self):
        self.get()
        self.now += 7 * 3600
        self.fake.mode = "empty"
        res = self.get()
        self.assertEqual(res[2], "OLD")
        self.assertEqual(self.run_of(res), 1)
        self.assertTrue(json.loads(res[1])["body"]["item"])

    def test_same_cell_crowd_leaves_room_for_others(self):
        lock = self.core.group_lock(ROMS, fs.canon(fs.ROUTES[ROMS], BOX + [("pageNo", "1")]))
        with lock:
            crowd = [threading.Thread(target=self.get) for _ in range(60)]
            for t in crowd:
                t.start()
            threading.Event().wait(0.5)
            if self.core.group_lock(TIDE, {"obsCode": "DT_0001"}) is not lock:
                self.assertEqual(self.get(TIDE, [("obsCode", "DT_0001")])[2], "MISS")
        for t in crowd:
            t.join()

    def test_unknown_body_hidden(self):
        self.fake.mode = "noheader"
        with self.assertRaises(fs.Refused):
            self.get(TIDE, [("obsCode", "DT_0001")])

    def test_count_survives_restart(self):
        self.get(TIDE, [("obsCode", "DT_0001")])
        other = fs.Core(env={"DATA_KEY": KEY}, bases={"data": self.fake.url}, daily_limit=1,
                        clock=lambda: self.now)
        other.cache = self.core.cache
        with self.assertRaises(fs.Refused):
            other.get(TIDE, [("obsCode", "DT_0002")])

    def test_miss_limit_and_trim(self):
        with self.assertRaises(fs.Refused):
            self.core.get(TIDE, [("obsCode", "DT_0001")], lambda: False)
        self.get(TIDE, [("obsCode", "DT_0001")])
        self.assertEqual(self.core.get(TIDE, [("obsCode", "DT_0001")], lambda: False)[2], "HIT")
        self.core.cache.trim(0)
        self.assertEqual(self.get(TIDE, [("obsCode", "DT_0001")])[2], "MISS")

    def test_errors_not_cached(self):
        self.fake.mode = "quota"
        self.get()
        self.fake.mode = "ok"
        self.assertEqual(self.get()[2], "MISS")

    def test_retry_after_dropped_connection(self):
        real, left = fs.urllib.request.urlopen, [2]

        def flaky(*a, **k):
            if left[0]:
                left[0] -= 1
                raise ConnectionResetError("reset")
            return real(*a, **k)
        fs.urllib.request.urlopen = flaky
        try:
            self.assertEqual(self.get(TIDE, [("obsCode", "DT_0001")])[0], 200)
        finally:
            fs.urllib.request.urlopen = real

    def test_hyphen_station_code(self):
        self.assertEqual(self.get(TIDE, [("obsCode", "01MP-2")])[0], 200)

    def test_refuses(self):
        for name, query in [("/data/../etc", []), (ROMS, BOX + [("url", "x")]), (ROMS, []),
                            (ROMS, [(k, "130" if k == "xmax" else v) for k, v in BOX]),
                            (TIDE, [("numOfRows", "5000")])]:
            with self.assertRaises(fs.Refused):
                self.get(name, query)
        self.assertEqual(self.fake.calls, [])

    def test_daily_limit(self):
        self.core.limit = 2
        for c in ("DT_0001", "DT_0002"):
            self.get(TIDE, [("obsCode", c)])
        with self.assertRaises(fs.Refused) as e:
            self.get(TIDE, [("obsCode", "DT_0003")])
        self.assertEqual(e.exception.status, 429)

    def test_prefetch_matches_app_request(self):
        cfg = {"areas": [[128.0, 34.9, 128.2, 35.0]], "tide_stations": ["DT_0001"], "days": 2}
        self.assertEqual(fs.prefetch_once(self.core, cfg), (4, 0))
        n = len(self.fake.calls)
        self.assertEqual(self.get()[2], "HIT")
        self.assertEqual(fs.prefetch_once(self.core, cfg), (0, 0))
        self.assertEqual(len(self.fake.calls), n)

    def test_map_tiles_pass_through(self):
        """배경 지도: 키를 숨기고 넘겨만 준다. 저장하지 않고, 우리 바다 밖·없는 층·그림이 아닌 답은 거절한다."""
        core = fs.Core(env={"VWORLD_KEY": "VKEY", "TILE_MAX": "5"}, bases={"vworld": self.fake.url}, clock=lambda: self.now)
        srv = fs.make_server(core, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def ask(path):
            try:
                r = urllib.request.urlopen("http://127.0.0.1:%d%s" % (srv.server_address[1], path))
                return r.status, r.read(), r.headers["Content-Type"], r.headers["Cache-Control"]
            except urllib.error.HTTPError as e:
                return e.code, e.read()
        ok = "/tile/Satellite/14/6494/14018"
        self.assertEqual(ask(ok), (200, b"\xff\xd8\xffpicture", "image/jpeg", "public, max-age=259200"))
        self.assertEqual(self.fake.tiles, ["/req/wmts/1.0.0/VKEY/Satellite/14/6494/14018.jpeg"])
        self.assertEqual(core.cache.db.execute("SELECT COUNT(*) FROM c").fetchone()[0], 0)
        for bad in ("/tile/Satellite/14/100/100", "/tile/Satellite/5/12/27", "/tile/midnight/14/6494/14018", "/tile/Satellite/14/../../x"):
            self.assertEqual(ask(bad)[0], 404, bad)
        self.assertEqual(len(self.fake.tiles), 1)
        for mode in ("badkey", "down"):
            self.fake.mode = mode
            status, body = ask(ok)[:2]
            self.assertEqual(status, 502)
            self.assertNotIn(b"VKEY", body)
        self.fake.mode = "ok"
        self.assertEqual([ask(ok)[0] for _ in range(3)], [200, 200, 429])  # 하루 한도
        self.now += 86400
        self.assertEqual(ask(ok)[0], 200)
        srv.shutdown()
        srv.server_close()

    def test_new_run_replaces_saved_cells(self):
        """새 회차가 나오면, 6시간이 안 지난 앞 회차 칸도 새것으로 주지 않는다. 앱은 두 회차를 섞지 못한다."""
        other = [*BOX[:4], ("xmin", "128.1"), ("xmax", "128.2")]
        self.get()
        self.get(query=other)
        self.now += fs.HOUR
        self.assertEqual(self.get()[2], "HIT")
        self.fake.run = 2
        third = [*BOX[:4], ("xmin", "128.2"), ("xmax", "128.3")]
        self.assertEqual(self.run_of(self.get(query=third)), 2)
        for q in (BOX, other):
            res = self.get(query=q)
            self.assertEqual((res[2], self.run_of(res)), ("MISS", 2))
            self.assertEqual(self.get(query=q)[2], "HIT")

    def test_prefetch_notices_new_run(self):
        """미리 받기는 30분마다 한 쪽만 물어 새 회차를 알아채고, 정해 둔 바다를 바로 새로 받는다."""
        cfg = {"areas": [[128.0, 34.9, 128.2, 35.0]]}
        self.assertEqual(fs.prefetch_once(self.core, cfg), (2, 0))
        self.now += 30 * fs.MIN
        n = len(self.fake.calls)
        self.assertEqual(fs.prefetch_once(self.core, cfg), (0, 0))
        self.assertEqual(len(self.fake.calls), n + 1)
        self.fake.run, self.now = 2, self.now + 30 * fs.MIN
        self.assertEqual(fs.prefetch_once(self.core, cfg), (2, 0))
        self.assertEqual((self.get()[2], self.run_of(self.get())), ("HIT", 2))

    def test_run_is_remembered_after_restart(self):
        """다시 켜도 저장된 칸에서 가장 새 회차를 알아내, 앞 회차 칸을 새것으로 주지 않는다."""
        import os
        import tempfile
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            make = lambda: fs.Core(db=os.path.join(d, "c.sqlite"), env={"DATA_KEY": KEY}, bases={"data": self.fake.url},
                                   daily_limit=50, clock=lambda: self.now)
            self.core = make()
            self.get()
            self.fake.run, self.now = 2, self.now + fs.HOUR
            self.get(query=[*BOX[:4], ("xmin", "128.2"), ("xmax", "128.3")])
            self.core.cache.db.close()
            self.core = make()
            self.assertEqual(self.core.run, "2026-12-12 00:00:00")
            self.assertEqual(self.get()[2], "MISS")
            self.core.cache.db.close()

    def test_unreadable_store_still_serves(self):
        """저장소를 못 읽어도 원본에서 받아 준다."""
        self.get()
        self.core.cache.db.close()
        res = self.get(TIDE, [("obsCode", "DT_0001")])
        self.assertEqual((res[0], res[2]), (200, "MISS"))

    def test_saved_copy_when_share_is_used_up(self):
        """새로 받을 몫을 다 쓴 접속자에게도 저장본은 준다."""
        self.get()
        self.now += 7 * fs.HOUR
        res = self.core.get(ROMS, list(BOX), allow=lambda: False)
        self.assertEqual((res[0], res[2]), (200, "OLD"))

    def test_one_limit_does_not_stop_other_prefetch(self):
        """조류 예보의 하루 한도를 다 써도 조석은 미리 받는다."""
        day = fs.dt.datetime.fromtimestamp(self.now, fs.KST).strftime("%Y%m%d")
        for _ in range(50):
            self.core.cache.count(day, ROMS)
        done, failed = fs.prefetch_once(self.core, {"areas": [[128.0, 34.9, 128.2, 35.0]], "tide_stations": ["DT_0001"], "days": 2})
        self.assertEqual((done, failed), (2, 1))

    def test_popular_places_are_prefetched(self):
        """앱이 어제 본 바다를 서버가 오늘 미리 받아 두면, 앱은 기다리지 않고 저장본을 받는다. 미리 받기 자신은 세지 않는다."""
        tide = [("type", "json"), ("numOfRows", "10"), ("obsCode", "DT_0061"), ("reqDate", "20270115")]
        self.core.get(ROMS, BOX, allow=lambda: True)
        self.core.get(TIDE, tide, allow=lambda: True)
        self.core.get(TIDE, [("type", "json"), ("numOfRows", "1"), ("obsCode", "DT_0001"), ("reqDate", "20270115")], allow=lambda: True)
        fs.prefetch_once(self.core, {"days": 2})
        self.now += 86400
        n = len(self.fake.calls)
        self.assertEqual(fs.prefetch_once(self.core, {"days": 2})[1], 0)
        self.assertNotIn("DT_0001", [c.get("obsCode") for c in self.fake.calls[n:]])
        n = len(self.fake.calls)
        day = fs.dt.datetime.fromtimestamp(self.now, fs.KST).strftime("%Y%m%d")
        self.assertEqual(self.core.get(ROMS, BOX)[2], "HIT")
        self.assertEqual(self.core.get(TIDE, [*tide[:3], ("reqDate", day)])[2], "HIT")
        self.assertEqual(len(self.fake.calls), n)
        self.now += 5 * 86400  # 아무도 안 보면 더 받지 않는다
        self.assertEqual(fs.prefetch_once(self.core, {}), (0, 0))

    def test_gzip_only_when_asked(self):
        srv = fs.make_server(self.core, port=0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d%s?%s" % (srv.server_address[1], ROMS, urllib.parse.urlencode(BOX))
        plain = urllib.request.urlopen(url)
        body = plain.read()
        self.assertIsNone(plain.headers["Content-Encoding"])
        z = urllib.request.urlopen(urllib.request.Request(url, headers={"Accept-Encoding": "gzip"}))
        packed = z.read()
        self.assertEqual(z.headers["Content-Encoding"], "gzip")
        self.assertEqual(fs.gzip.decompress(packed), body)
        self.assertLess(len(packed), len(body) / 5)
        srv.shutdown()
        srv.server_close()

    def test_saved_copy_served_while_upstream_is_stuck(self):
        """원본이 느려 기다리는 요청이 꽉 차도, 저장된 자료는 바로 준다."""
        self.get()
        taken = 0
        while self.core.waiting.acquire(blocking=False):
            taken += 1
        self.assertEqual(self.get()[2], "HIT")
        with self.assertRaises(fs.Refused) as e:
            self.get(TIDE, [("numOfRows", "1"), ("obsCode", "DT_0001")])
        self.assertEqual(e.exception.status, 503)
        self.now += 7 * fs.HOUR
        self.assertEqual(self.get()[2], "OLD")
        for _ in range(taken):
            self.core.waiting.release()
        self.assertEqual(self.get()[2], "MISS")

    def test_place_without_precise_tide_is_remembered(self):
        """정밀 조위가 없는 자리는 6시간 동안 되묻지 않는다. 다른 자료의 같은 오류는 기억하지 않는다."""
        bed, q = "/data/1192136/tidebed/GetTidebedApiService", [("lat", "35.5"), ("lot", "127.6"), ("reqDate", "20261227")]
        self.fake.mode = "noplace"
        self.assertEqual([self.get(bed, q)[2] for _ in range(3)], ["MISS", "HIT", "HIT"])
        self.assertEqual(len(self.fake.calls), 1)
        self.now += 7 * fs.HOUR
        self.fake.mode = "down"
        with self.assertRaises(fs.Refused):
            self.get(bed, q)
        self.fake.mode = "noplace"
        self.assertEqual(self.get(bed, q)[2], "MISS")
        self.assertEqual([self.get()[2] for _ in range(2)], ["MISS", "MISS"])

    def test_upstream_not_flooded(self):
        """한꺼번에 많은 요청이 와도 원본에는 여덟 개씩만 보낸다."""
        real, now, peak, lock = fs.urllib.request.urlopen, [0], [0], threading.Lock()

        def slow(*a, **k):
            with lock:
                now[0] += 1
                peak[0] = max(peak[0], now[0])
            fs.time.sleep(0.05)
            with lock:
                now[0] -= 1
            return real(*a, **k)
        fs.urllib.request.urlopen = slow
        try:
            with fs.ThreadPoolExecutor(30) as ex:
                res = list(ex.map(lambda i: self.core.get(TIDE, [("numOfRows", "1"), ("obsCode", "DT_%04d" % i)])[0], range(30)))
        finally:
            fs.urllib.request.urlopen = real
        self.assertEqual(res, [200] * 30)
        self.assertLessEqual(peak[0], 8)

    def test_offline_does_not_use_up_the_day(self):
        """인터넷이 끊겨 보내지 못한 요청은 하루 한도에서 빼고, 지난 날짜의 수는 지운다."""
        real, sleep = fs.urllib.request.urlopen, fs.time.sleep

        def offline(*a, **k):
            raise urllib.error.URLError(fs.socket.gaierror(-3, "no dns"))
        fs.urllib.request.urlopen, fs.time.sleep = offline, lambda s: None
        try:
            for _ in range(5):
                with self.assertRaises(fs.Refused):
                    self.get()
        finally:
            fs.urllib.request.urlopen, fs.time.sleep = real, sleep
        rows = lambda: self.core.cache.db.execute("SELECT SUM(n), COUNT(*) FROM q").fetchone()
        self.assertEqual(rows()[0], 0)
        self.assertEqual(self.get()[2], "MISS")
        self.assertEqual(rows(), (len(self.fake.calls), 1))  # 실제로 보낸 수만 센다
        self.now += 9 * fs.DAY
        self.core.flush_use()
        self.assertEqual(rows()[1], 0)

    def test_http_and_rate_limit(self):
        srv = fs.make_server(self.core, port=0, bucket=fs.Bucket(rate=0, burst=1))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % srv.server_address[1]
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(base + TIDE + "?obsCode=DT_0001") as r:
                self.assertEqual(r.headers["X-Cache"], "MISS")
                self.assertEqual(r.headers["Access-Control-Allow-Origin"], "*")
            with self.assertRaises(urllib.error.HTTPError) as e:
                opener.open(base + TIDE + "?obsCode=DT_0001")
            self.assertEqual(e.exception.code, 429)
            e.exception.close()
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
