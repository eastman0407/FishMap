// 페이지를 정해진 상태까지 몰고 가서 __MEASURE()를 재고 결과를 서버로 보낸다.
// URL 물음표: ?auto=1&case=<이름>&stage=card|pin&fsapp=s|m|l
(function () {
  var q = new URLSearchParams(location.search);
  if (q.get('auto') !== '1') return;
  var NAME = q.get('case') || 'x', STAGE = q.get('stage') || 'card';
  var log = [];
  var sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };

  function until(fn, ms, tag) {
    var t0 = Date.now();
    return (function loop() {
      var ok = false;
      try { ok = !!fn(); } catch (e) {}
      if (ok) return Promise.resolve(true);
      if (Date.now() - t0 > ms) { log.push('시간초과: ' + tag); return Promise.resolve(false); }
      return sleep(120).then(loop);
    })();
  }

  function send(rep) {
    rep.stage = STAGE; rep.case = NAME; rep.log = log;
    var body = JSON.stringify(rep);
    return fetch('report?case=' + encodeURIComponent(NAME) + '&stage=' + encodeURIComponent(STAGE),
                 { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body })
      .then(function () { document.title = 'DONE:' + NAME + ':' + STAGE; })
      .catch(function (e) { document.title = 'FAIL:' + e; });
  }

  (async function () {
    try {
      await until(function () { return window.__QA && window.__QA.map; }, 30000, '__QA');
      var onb = document.querySelector('#onbX');
      if (onb && onb.offsetParent) { onb.click(); await sleep(250); }
      // 지도를 삼천포 앞바다 12단계로 (qa_b43과 같은 자리)
      var m = window._map;
      if (m) { m._z = 12; m._c = { lat: 34.92, lng: 128.07 }; m.fire('movestart'); m.fire('moveend'); }
      await sleep(600);
      __QA.setT(600);               // 오늘 오전 10시
      await sleep(400);
      await until(function () { return __QA.TIDE && __QA.TIDE.cur; }, 25000, '조석');
      await until(function () { return !__QA.RD.loading; }, 25000, '예보');
      await sleep(2500);            // 칩·카드가 다 그려질 틈
      log.push('maskState=' + (window.__QA.SIM ? 'ok' : '?'));

      if (STAGE === 'pin') {
        var rec = document.querySelector('#nowCard [data-v=rec]');
        if (rec) { rec.click(); await sleep(500); }
        // 추천 계산이 끝나면 '지금 카드' 안에 .rr 줄 세 개가 생긴다
        await until(function () { return document.querySelector('#nowRec .rr'); }, 90000, '추천 목록');
        var rows = document.querySelectorAll('#nowRec .rr');
        log.push('추천 ' + rows.length + '줄');
        if (rows.length) {
          rows[0].querySelector('.nm').click();   // → pinPop(c,i,sg)
          await sleep(2600);
        }
        var pp = document.querySelector('#pinPop');
        log.push('pinPop=' + !!(pp && pp.classList.contains('show')));
        // 주소까지 들어온 뒤에 재야 줄 수가 실제와 같다
        await until(function () {
          var a = document.querySelector('#ppAddr');
          return a && a.textContent.indexOf('찾는 중') < 0;
        }, 8000, '주소');
        await sleep(600);
      }
    } catch (e) {
      log.push('오류: ' + (e && e.message ? e.message : e));
    }
    await send(window.__MEASURE());
  })();
})();
