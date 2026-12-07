// 앱이 쓰는 네이티브 다리(window.AndroidBridge)를 가짜로 세우고, 바깥 API 응답까지 **브라우저 안에서** 만든다.
// 서버도 인터넷도 필요 없게 하려는 것이다 — 에뮬레이터와 데스크톱에 똑같은 페이지를 주려면 가로채기를 쓸 수 없다.
// 응답 모양은 test/qa_b43.py 가 쓰는 것과 같게 맞췄다.
(function () {
  var q = new URLSearchParams(location.search);

  // 시각을 **오늘 오전 10시**로 박는다. 앱의 '오늘 추천'은 오늘 남은 승부 시간을 보기 때문에,
  // 저녁에 돌리면 추천이 비어 자리 팝업까지 갈 수가 없다(qa_realshape 의 E-AE 와 같은 까닭).
  // 타이머는 건드리지 않는다 — 흐름선·재생·ResizeObserver 가 멈추면 안 된다.
  if (q.get('clock') !== '0') {
    var Real = Date;
    var FIXED = (function () { var d = new Real(); d.setHours(10, 0, 0, 0); return d.getTime(); })();
    function FakeDate(a, b, c, d, e, f, g) {
      if (!(this instanceof FakeDate)) return new Real(FIXED).toString();
      switch (arguments.length) {
        case 0: return new Real(FIXED);
        case 1: return new Real(a);
        case 2: return new Real(a, b);
        case 3: return new Real(a, b, c);
        case 4: return new Real(a, b, c, d);
        case 5: return new Real(a, b, c, d, e);
        case 6: return new Real(a, b, c, d, e, f);
        default: return new Real(a, b, c, d, e, f, g);
      }
    }
    FakeDate.prototype = Real.prototype;
    FakeDate.now = function () { return FIXED; };
    FakeDate.parse = Real.parse;
    FakeDate.UTC = Real.UTC;
    window.Date = FakeDate;
    window.__FIXED_NOW = FIXED;
  }
  // 기준 만조: 오늘 0시(KST) + 11시 41분
  window.__HI0 = (function () { var d = new Date(); d.setHours(0, 0, 0, 0); return d.getTime() + (11 * 60 + 41) * 60000; })();

  function p2(v) { return String(v).padStart(2, '0'); }

  function tideBody(url) {
    var sp = new URL(url).searchParams;
    if (sp.get('obsCode') !== 'DT_0061') {
      return JSON.stringify({ response: { header: { resultCode: '03', resultMsg: 'NODATA_ERROR' } } });
    }
    var rd = sp.get('reqDate'), y = +rd.slice(0, 4), m = +rd.slice(4, 6) - 1, d = +rd.slice(6, 8);
    var day0 = Date.UTC(y, m, d) - 9 * 3600e3, P = 12.42 * 3600e3, items = [];
    for (var k = -6; k <= 50; k++) {
      [true, false].forEach(function (hi) {
        var t = window.__HI0 + k * P + (hi ? 0 : P / 2);
        if (t < day0 || t >= day0 + 86400e3) return;
        var dt = new Date(t + 9 * 3600e3), pm = dt.getUTCHours() >= 12;
        items.push({
          obsvtrNm: '삼천포', lot: '128.0700', lat: '34.9250',
          predcDt: dt.getUTCFullYear() + '-' + p2(dt.getUTCMonth() + 1) + '-' + p2(dt.getUTCDate()) + ' ' + p2(dt.getUTCHours()) + ':' + p2(dt.getUTCMinutes()),
          predcTdlvVl: (150 + (hi ? 1 : -1) * 130 * (0.6 + 0.4 * Math.cos(2 * Math.PI * (t - window.__HI0) / (14.77 * 86400e3)))).toFixed(1),
          extrSe: String(hi ? (pm ? 3 : 1) : (pm ? 4 : 2))
        });
      });
    }
    items.sort(function (a, b) { return a.predcDt < b.predcDt ? -1 : 1; });
    var n = +sp.get('numOfRows') || 10;
    return JSON.stringify({ response: { header: { resultCode: '00', resultMsg: 'NORMAL_SERVICE' }, body: { items: { item: items.slice(0, n) }, totalCount: items.length } } });
  }

  function kmaBody() {
    var items = [];
    for (var h = -6; h < 60; h++) {
      var d = new Date(Date.now() + h * 3600e3);
      var fd = '' + d.getFullYear() + p2(d.getMonth() + 1) + p2(d.getDate()), ft = p2(d.getHours()) + '00';
      // 넉넉한 북동풍 3.4m/s · 파고 0.5m · 흐림 — 수온·바람 칩에 실제 글자가 들어가게 한다
      [['UUU', '-2.4'], ['VVV', '-2.4'], ['WAV', '0.5'], ['PCP', '강수없음'], ['SKY', '4'], ['PTY', '0'], ['TMP', '12'], ['REH', '60']]
        .forEach(function (cv) { items.push({ category: cv[0], fcstDate: fd, fcstTime: ft, fcstValue: cv[1] }); });
    }
    return JSON.stringify({ response: { header: { resultCode: '00' }, body: { items: { item: items }, totalCount: items.length } } });
  }

  function asosBody() {
    var items = [];
    for (var h = 0; h < 48; h++) items.push({ tm: 'x', stnId: '295', stnNm: '남해', rn: '', pa: '1012.0' });
    return JSON.stringify({ response: { header: { resultCode: '00' }, body: { items: { item: items }, totalCount: 48 } } });
  }

  function nifsBody(url) {
    var sp = new URL(url).searchParams, c = sp.get('obsCode');
    if (c !== 'DT_0061' && c !== 'DT_0014') {
      var la = 36 + (c.charCodeAt(6) % 9) * 0.1;
      return JSON.stringify({ response: { header: { resultCode: '00' }, body: { items: { item: [{ obsvtrNm: c, lat: String(la), lot: '126.5', obsrvnDt: '2026-11-20 00:00', atmpr: '1015.0', wtem: '14.0' }] } } } });
    }
    var n = +sp.get('numOfRows') || 10, rows = [];
    for (var h = 0; h < Math.min(n, 8); h++) {
      var d = new Date(Date.now() - (7 - h) * 3600e3);
      rows.push({
        obsvtrNm: c === 'DT_0061' ? '삼천포' : '통영',
        lat: c === 'DT_0061' ? '34.9250' : '34.8270', lot: c === 'DT_0061' ? '128.0700' : '128.4340',
        obsrvnDt: d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()) + ' ' + p2(d.getHours()) + ':00',
        atmpr: String(1013 - h * 0.5), wtem: '14.2'
      });
    }
    return JSON.stringify({ response: { header: { resultCode: '00' }, body: { items: { item: rows } } } });
  }

  var prefs = {
    onbSeen: '1',
    theme: 'dark',
    currentDisplayUnit: 'm/s',
    dataKey: 'K',
    windOn: '1',
    vworldKey: 'K',
    fontScale: q.get('fsapp') || 'm'
  };

  window.AndroidBridge = {
    _p: prefs,
    getPref: function (k) { return this._p[k] || ''; },
    setPref: function (k, v) { this._p[k] = v; },
    dropCache: function () {}, clearCache: function () {},
    haptic: function () {},
    shareText: function (t) { window.__shared = t; },
    openExt: function () { return 'ok'; },
    httpGet: function (url, id) {
      var reply = function (c, b) { setTimeout(function () { window.__nativeCb(id, c, b); }, 3); };
      try {
        if (url.includes('tideFcstHghLw')) return reply(200, tideBody(url));
        if (url.includes('getVilageFcst')) return reply(200, kmaBody());
        if (url.includes('AsosHourlyInfoService')) return reply(200, asosBody());
        if (url.includes('/dtRecent/')) return reply(200, nifsBody(url));
        if (url.includes('api.vworld.kr/req/address')) {
          return reply(200, JSON.stringify({ response: { status: 'OK', result: [
            { type: 'parcel', text: '경상남도 사천시 서포면 비토리 123' },
            { type: 'road', text: '경상남도 사천시 서포면 비토길 45' }] } }));
        }
        if (url.includes('/api/interpreter')) return reply(200, JSON.stringify({ elements: [] }));
      } catch (e) {}
      if (url.includes('/roms/GetRomsApiService')) {
        // 같은 출처의 /roms 로 돌린다 (서버가 가짜 ROMS(node)로 넘겨 준다)
        var mine = url.replace('https://apis.data.go.kr/1192136/roms/GetRomsApiService', 'roms');
        fetch(mine).then(function (r) {
          return r.text().then(function (t) { reply(r.status, t); });
        }).catch(function () { reply(-1, ''); });
        return;
      }
      return reply(200, JSON.stringify({ response: { header: { resultCode: '03' } } }));
    }
  };
})();
