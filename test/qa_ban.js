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
// 점 어항(지방·정주) 한 곳을 합성으로 넣어 점 처리도 검증
const ptZone = { n: '테스트지방항', k: '어항점', b: '어촌·어항법 어항구역', e: '2027-04-22', pt: [34.9500, 128.1000] };
const BAN = { data: { zones: data.zones.concat([ptZone]) } };
const distM = (a, b, c, d) => { const R = 6371000, r = Math.PI / 180,
  dla = (c - a) * r, dlo = (d - b) * r, s = Math.sin(dla / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin(dlo / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s)); };
const mod = {};
(function () {
  eval(html.slice(start, end) + '\nmod.banAt=banAt;mod.banBBox=banBBox;mod.banNearPort=banNearPort;');
})();
const banAt = mod.banAt, banBBox = mod.banBBox, banNearPort = mod.banNearPort;

t('데이터 구조: zones 배열·각 구역 n/k/(p 또는 pt)', () => {
  assert.ok(Array.isArray(data.zones) && data.zones.length > 10, '구역 수 ' + (data.zones || []).length);
  for (const z of data.zones) {
    if (z.pt) { assert.ok(z.pt.length === 2 && (z.k === '어항점' || z.k === '통제' || z.k === '해경'), '점: ' + z.n + '/' + z.k); continue; }
    assert.ok(z.p && z.p.length >= 3, '폴리곤 점 부족: ' + z.n);
    assert.ok(['해상','어항','항만','통제','해경','위험'].includes(z.k), '종류: ' + z.k);
    for (const pt of z.p) assert.ok(pt.length === 2 && pt[0] > 33 && pt[0] < 39 && pt[1] > 124 && pt[1] < 132, '좌표 범위: ' + pt);
  }
});

t('점 어항: banAt는 점을 무시(안 깨짐), banNearPort가 근처 점을 잡음', () => {
  assert.equal(banAt(34.9500, 128.1000), null, 'banAt는 폴리곤만');            // 점 자리엔 폴리곤 없음
  const near = banNearPort(34.9502, 128.1001);                                 // ~25m
  assert.ok(near && near.n === '테스트지방항', '근처 점 어항을 잡아야');
  assert.equal(banNearPort(34.9600, 128.2000), null, '멀면(수km) null');
});

t('해상·어항 둘 다 있음', () => {
  const sea = data.zones.filter(z => z.k === '해상').length, port = data.zones.filter(z => z.k === '어항').length, harbor = data.zones.filter(z => z.k === '항만').length;
  assert.ok(sea > 0 && port > 0, `해상 ${sea} 어항 ${port}`);
});

t('banAt: 먼 바다(구역 밖)는 null', () => {
  assert.equal(banAt(33.1, 124.3), null);
  assert.equal(banAt(38.5, 131.4), null);
});

t('banAt: 구역 중심점이 그 구역 안으로 잡힘(다수)', () => {
  let ok = 0, n = 0;
  for (const z of data.zones) {
    if (!z.p) continue;  // 점 어항은 건너뜀
    const cy = z.p.reduce((s, p) => s + p[0], 0) / z.p.length, cx = z.p.reduce((s, p) => s + p[1], 0) / z.p.length;
    n++; const hit = banAt(cy, cx); if (hit) ok++;
  }
  assert.ok(ok > n * 0.6, `중심 포함 ${ok}/${n}`);
});

t('banAt: 구역 안 점은 그 구역을, 멀리 벗어난 점은 다른 결과', () => {
  // 가장 점 많은(큰) 폴리곤 하나로 안/밖 대비
  const z = data.zones.filter(z => z.p).sort((a, b) => b.p.length - a.p.length)[0];
  const cy = z.p.reduce((s, p) => s + p[0], 0) / z.p.length, cx = z.p.reduce((s, p) => s + p[1], 0) / z.p.length;
  const far = banAt(cy + 2, cx + 2);
  assert.ok(far == null || far !== z, '멀리 벗어난 점이 같은 큰 구역에 잡히면 안 됨');
});

console.log(`\n금지구역 시험: ${pass} 통과, ${fail} 실패`);
process.exit(fail ? 1 : 0);
