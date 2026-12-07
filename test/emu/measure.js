// 데스크톱 크로미움과 안드로이드에서 **같은 코드로** 글자·칸 넘침을 재는 자막대.
// window.__MEASURE() 를 부르면 재어서 평범한 객체로 돌려준다.
(function () {
  var ROOTS = ['.top', '#nowCard', '.side', '#pinPop', '#info', '.legend', '#fCard', '#map'];
  var WATCH = ['#nowCard', '#wtChip', '#wvChip', '#windChip', '#skyChip', '#dataModeBadge',
               '#nowHead', '#nowSeg', '#ncPg2', '#pinPop', '#timeLabel', '#mnState'];
  var PROBE_KO = '수온 14.2° 바람 북동 3.4m/s 승부 시간 05:40~07:10';
  var PROBE_EN = 'The quick brown fox 0123456789';

  function cs(e) { return getComputedStyle(e); }
  function r4(v) { return Math.round(v * 100) / 100; }

  function path(e) {
    var out = [];
    for (var n = e; n && n.nodeType === 1 && out.length < 4; n = n.parentElement) {
      var s = n.tagName.toLowerCase();
      if (n.id) { out.unshift(s + '#' + n.id); break; }
      if (n.className && typeof n.className === 'string') {
        s += '.' + n.className.trim().split(/\s+/).slice(0, 2).join('.');
      }
      out.unshift(s);
    }
    return out.join('>');
  }

  function visible(e) {
    var st = cs(e);
    if (st.display === 'none' || st.visibility === 'hidden' || +st.opacity === 0) return false;
    var r = e.getBoundingClientRect();
    return r.width > 0.5 && r.height > 0.5;
  }

  // 글자가 잘렸는지는 **글자가 실제로 차지한 네모**를 재서 본다.
  // scrollHeight 만 보면 44px 터치 영역을 만드는 ::after 때문에 멀쩡한 칩도 잘렸다고 나온다.
  function unite(a, b) {
    if (!a) return b;
    return { left: Math.min(a.left, b.left), top: Math.min(a.top, b.top),
             right: Math.max(a.right, b.right), bottom: Math.max(a.bottom, b.bottom) };
  }

  function textRect(e) {
    var out = null;
    for (var n = e.firstChild; n; n = n.nextSibling) {
      if (n.nodeType !== 3 || !n.nodeValue.trim()) continue;
      var rg = document.createRange();
      rg.selectNodeContents(n);
      var list = rg.getClientRects();
      for (var i = 0; i < list.length; i++) {
        if (list[i].width > 0.5 && list[i].height > 0.5) out = unite(out, list[i]);
      }
    }
    return out;
  }

  function clientBox(e) {
    var b = e.getBoundingClientRect();
    var l = b.left + e.clientLeft, t = b.top + e.clientTop;
    return { left: l, top: t, right: l + e.clientWidth, bottom: t + e.clientHeight };
  }

  function hides(st, axis) {
    var v = axis === 'x' ? st.overflowX : st.overflowY;
    return v === 'hidden' || v === 'clip' || v === 'auto' || v === 'scroll';
  }

  function onScreen(box) {
    return box.right > 1 && box.left < innerWidth - 1 && box.bottom > 1 && box.top < innerHeight - 1;
  }

  function clipping(e) {
    if (e.closest('.srOnly') || (e.className && String(e.className).indexOf('srOnly') >= 0)) return null;
    var tr = textRect(e);
    if (!tr) return null;
    if (!onScreen(tr)) return null;       // 접힌 쪽(옆칸 carousel)은 설계대로 밖에 있다
    var st = cs(e), kinds = [], by = '', worstX = 0, worstY = 0;

    // 자기 칸과 '넘침을 숨기는' 윗칸들 모두에 대고 재 본다
    for (var n = e; n && n.nodeType === 1; n = n.parentElement) {
      var ns = n === e ? st : cs(n);
      if (n !== e && !(hides(ns, 'x') || hides(ns, 'y'))) continue;
      var box = clientBox(n);
      var dx = Math.max(tr.right - box.right, box.left - tr.left);
      var dy = Math.max(tr.bottom - box.bottom, box.top - tr.top);
      if (dx > 1 && (hides(ns, 'x') || ns.textOverflow === 'ellipsis')) {
        if (dx > worstX) { worstX = dx; by = path(n); }
        var k = ns.textOverflow === 'ellipsis' ? '말줄임' : '가로잘림';
        if (kinds.indexOf(k) < 0) kinds.push(k);
      }
      if (dy > 1 && hides(ns, 'y')) {
        if (dy > worstY) { worstY = dy; by = by || path(n); }
        if (kinds.indexOf('세로잘림') < 0) kinds.push('세로잘림');
      }
      if (n.tagName === 'BODY') break;
    }
    if (tr.right > innerWidth + 0.5) kinds.push('오른쪽밖');
    if (tr.left < -0.5) kinds.push('왼쪽밖');
    if (tr.bottom > innerHeight + 0.5) kinds.push('아래밖');
    if (!kinds.length) return null;

    var r = e.getBoundingClientRect();
    return { el: path(e), kinds: kinds, by: by,
             overX: r4(worstX), overY: r4(worstY),
             rect: [r4(r.left), r4(r.top), r4(r.width), r4(r.height)],
             textW: r4(tr.right - tr.left), textH: r4(tr.bottom - tr.top),
             fontSize: r4(parseFloat(st.fontSize)),
             text: (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 44) };
  }

  function probe() {
    var box = document.getElementById('__fsProbe');
    if (!box) {
      box = document.createElement('div');
      box.id = '__fsProbe';
      box.style.cssText = 'position:fixed;left:0;top:0;z-index:-1;visibility:hidden;white-space:nowrap;pointer-events:none';
      box.innerHTML =
        '<span id="__p400" style="font-size:14px;font-weight:400"></span>' +
        '<span id="__p700" style="font-size:14px;font-weight:700"></span>' +
        '<span id="__pEn" style="font-size:14px;font-weight:400"></span>' +
        '<span id="__p21" style="font-size:21px;font-weight:400"></span>';
      document.body.appendChild(box);
      document.getElementById('__p400').textContent = PROBE_KO;
      document.getElementById('__p700').textContent = PROBE_KO;
      document.getElementById('__pEn').textContent = PROBE_EN;
      document.getElementById('__p21').textContent = PROBE_KO;
    }
    function one(id) {
      var e = document.getElementById(id), st = cs(e), r = e.getBoundingClientRect();
      return { w: r4(r.width), h: r4(r.height), fontSize: r4(parseFloat(st.fontSize)),
               weight: st.fontWeight, family: st.fontFamily.split(',')[0].replace(/"/g, '') };
    }
    return { p400: one('__p400'), p700: one('__p700'), pEn: one('__pEn'), p21: one('__p21') };
  }

  window.__MEASURE = function () {
    var html = document.documentElement;
    var rep = {
      env: {
        innerWidth: innerWidth, innerHeight: innerHeight,
        dpr: devicePixelRatio,
        screenW: screen.width, screenH: screen.height,
        ua: navigator.userAgent,
        dark: matchMedia('(prefers-color-scheme: dark)').matches,
        htmlFontSize: r4(parseFloat(cs(html).fontSize)),
        fsVar: html.style.getPropertyValue('--fs') || cs(html).getPropertyValue('--fs').trim(),
        dataFs: html.dataset.fs || ''
      },
      probe: probe(),
      watch: {},
      clipped: []
    };

    WATCH.forEach(function (sel) {
      var e = document.querySelector(sel);
      if (!e) { rep.watch[sel] = null; return; }
      var st = cs(e), r = e.getBoundingClientRect();
      rep.watch[sel] = {
        rect: [r4(r.left), r4(r.top), r4(r.width), r4(r.height)],
        offsetH: e.offsetHeight, offsetW: e.offsetWidth,
        sw: e.scrollWidth, cw: e.clientWidth, sh: e.scrollHeight, ch: e.clientHeight,
        fontSize: r4(parseFloat(st.fontSize)), weight: st.fontWeight,
        shown: visible(e),
        text: (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60)
      };
    });

    var seen = [];
    ROOTS.forEach(function (sel) {
      var root = document.querySelector(sel);
      if (!root || !visible(root)) return;
      var all = [root].concat([].slice.call(root.querySelectorAll('*')));
      all.forEach(function (e) {
        if (seen.indexOf(e) >= 0) return;
        seen.push(e);
        if (e.id === '__fsProbe' || e.closest('#__fsProbe')) return;
        if (e.getAttribute('aria-hidden') === 'true') return;
        if (e.tagName === 'SVG' || e.tagName === 'svg' || e.closest('svg')) return;
        if (!visible(e)) return;
        var c = clipping(e);
        if (c) { c.root = sel; rep.clipped.push(c); }
      });
    });
    // '.pointMetric' 는 자리 팝업에서만 생기므로 따로 모은다.
    rep.pointMetrics = [].slice.call(document.querySelectorAll('.pointMetric')).filter(visible).map(function (e) {
      var r = e.getBoundingClientRect(), v = e.querySelector('.pointValue');
      return { el: path(e), rect: [r4(r.left), r4(r.top), r4(r.width), r4(r.height)],
               sw: e.scrollWidth, cw: e.clientWidth, sh: e.scrollHeight, ch: e.clientHeight,
               valueFontSize: v ? r4(parseFloat(cs(v).fontSize)) : null,
               valueSw: v ? v.scrollWidth : null, valueCw: v ? v.clientWidth : null,
               text: (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 44) };
    });
    return rep;
  };
})();
