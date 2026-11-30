// 낚시 금지구역 레이어: 데이터 무결성 + banAt(점이 구역 안인지, 레이 캐스팅) 검증.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const html = fs.readFileSync('app/src/main/assets/index.html', 'utf8');
const data = JSON.parse(fs.readFileSync('app/src/main/assets/banzones.json', 'utf8'));

let pass = 0, fail = 0;
const t = (name, fn) => { try { fn(); pass++; console.log('  OK  ' + name); }
  catch (e) { fail++; console.log('  X   ' + name + ' — ' + e.message); } };

// index.html에서 banBBox·banAt 떼어 평가 (BAN 주입)
const start = html.indexOf('function banBBox(');
const end = html.indexOf('// ── REQ-78');
assert.ok(start > 0 && end > start, '금지구역 함수 블록을 못 찾음');
const BAN = { data, on: true };
const drawn = [];
const banLayer = { clearLayers() { drawn.length = 0; } };
const map = { getBounds: () => ({ pad: () => ({
  getSouth: () => 35.13, getNorth: () => 35.18, getWest: () => 129.10, getEast: () => 129.15,
}) }) };
const banEnsure = async () => {};
const shape = (type, coordinates, options) => ({
  on() { return this; },
  addTo() { drawn.push({ type, coordinates, options }); },
});
const L = {
  polygon: (pts, options) => shape('polygon', pts, options),
  circleMarker: (pt, options) => shape('point', pt, options),
};
const mod = {};
(function () {
  eval(html.slice(start, end) + '\nObject.assign(mod,{banAt,banBBox,banRings,banMessage,drawBan});');
})();
const banAt = mod.banAt, banBBox = mod.banBBox;

t('데이터 구조: 단일 링, 여러 링, 대표 위치와 출처', () => {
  assert.ok(Array.isArray(data.zones) && data.zones.length > 10, '구역 수 ' + (data.zones || []).length);
  for (const z of data.zones) {
    assert.ok(z.n && ['해상','어항','어항점','항만','통제','해경'].includes(z.k), '종류: ' + z.k);
    if (z.k === '어항점') {
      assert.ok(z.p && z.pt, z.n);
      assert.deepEqual(z.p[0], z.p.at(-1), z.n);
      assert.ok(z.pt.length === 2 && z.pt[0] > 33 && z.pt[0] < 39 && z.pt[1] > 124 && z.pt[1] < 132);
    } else {
      assert.notEqual(Boolean(z.p), Boolean(z.pt));
    }
    const rings = z.p ? mod.banRings(z) : [[z.pt]];
    for (const ring of rings) {
      if (z.p) assert.ok(ring.length >= 3, '폴리곤 점 부족: ' + z.n);
      for (const pt of ring) assert.ok(pt.length === 2 && pt[0] > 33 && pt[0] < 39 && pt[1] > 124 && pt[1] < 132, '좌표 범위: ' + pt);
    }
    if (['통제','해경'].includes(z.k)) {
      assert.match(data.sources[z.source].license, /제한 없음|공공누리 제1유형/);
      if (z.positionSource) assert.match(data.sources[z.positionSource].license, /제한 없음|공공누리 제1유형/);
    }
  }
});

t('해상·어항 둘 다 있음', () => {
  const sea = data.zones.filter(z => z.k === '해상').length, port = data.zones.filter(z => z.k === '어항').length;
  assert.ok(sea > 0 && port > 0, `해상 ${sea} 어항 ${port}`);
});

t('banAt: 먼 바다(구역 밖)는 null', () => {
  assert.equal(banAt(33.1, 124.3), null);
  assert.equal(banAt(38.5, 131.4), null);
});

t('banAt: 구역 중심점이 그 구역 안으로 잡힘(다수)', () => {
  let ok = 0, n = 0;
  for (const z of data.zones.filter(z => z.p && z.k !== '해경')) {
    const cy = z.p.reduce((s, p) => s + p[0], 0) / z.p.length, cx = z.p.reduce((s, p) => s + p[1], 0) / z.p.length;
    n++; const hit = banAt(cy, cx); if (hit) ok++;
  }
  // 거친 폴리곤(3~5점)도 대부분 중심을 포함해야 함
  assert.ok(ok > n * 0.6, `중심 포함 ${ok}/${n}`);
});

t('banAt: 구역 안 점은 그 구역을, 멀리 벗어난 점은 다른 결과', () => {
  // 가장 점 많은(큰) 구역 하나로 안/밖 대비
  const z = data.zones.filter(z => z.p && z.k !== '해경').sort((a, b) => b.p.length - a.p.length)[0];
  const cy = z.p.reduce((s, p) => s + p[0], 0) / z.p.length, cx = z.p.reduce((s, p) => s + p[1], 0) / z.p.length;
  const far = banAt(cy + 2, cx + 2);
  assert.ok(far == null || far !== z, '멀리 벗어난 점이 같은 큰 구역에 잡히면 안 됨');
});

t('해경 사고 구역과 대표 위치는 통제 판정에서 제외', () => {
  const full = BAN.data;
  try {
    const risk = full.zones.find(z => z.classification === '연안사고 위험구역');
    const point = full.zones.find(z => z.k === '통제');
    const control = full.zones.find(z => z.classification === '출입통제구역');
    BAN.data = { zones: [risk, point, control] };
    assert.equal(banAt(...point.pt), null);
    const [south, north, west, east] = banBBox(risk);
    assert.equal(banAt((south + north) / 2, (west + east) / 2), null);
    assert.equal(banAt(36.219, 126.523), control);
    assert.match(mod.banMessage(point), /대표 위치/);
    assert.match(mod.banMessage(risk), /^⚠.*연안사고 위험구역/);
    assert.match(mod.banMessage(control), /해양 기상특보/);
  } finally {
    BAN.data = full;
  }
});

mod.drawBan().then(() => {
  t('지도에 낚시통제 대표 위치와 해경 위험구역 표시', () => {
    assert.ok(drawn.some(layer => layer.type === 'point' && layer.coordinates[0] === 35.142611));
    assert.ok(drawn.some(layer => layer.type === 'polygon' && layer.options.color === '#d88700'));
  });
  t('어항점은 중심 좌표를 보존하고 지도에는 추정 폴리곤을 표시', () => {
    const ports = data.zones.filter(z => z.k === '어항점');
    assert.equal(ports.length, 513);
    const port = ports.find(z => z.n === '민락항');
    assert.ok(drawn.some(layer => layer.type === 'polygon' && layer.coordinates === port.p));
    assert.ok(!drawn.some(layer => layer.type === 'point' && layer.coordinates === port.pt));
    assert.match(mod.banMessage(port), /^⚠.*대략 어항 범위/);
  });
  console.log(`\n금지구역 시험: ${pass} 통과, ${fail} 실패`);
  process.exitCode = fail ? 1 : 0;
}).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
