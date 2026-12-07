// 낚시 금지구역: 데이터 무결성 + banMatches(점이 어느 통제구역들에 드는지 — 겹침 포함, 레이 캐스팅/300m 근접) 검증.
// 109(GPT)에서 banAt/banNearPort → banMatches(모든 매칭·안전순 정렬)로 리팩터됨. 이 시험은 새 API 기준.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const html = fs.readFileSync('app/src/main/assets/index.html', 'utf8');
const data = JSON.parse(fs.readFileSync('app/src/main/assets/banzones.json', 'utf8'));

let pass = 0, fail = 0;
const t = (name, fn) => { try { fn(); pass++; console.log('  OK  ' + name); }
  catch (e) { fail++; console.log('  X   ' + name + ' — ' + e.message); } };

// index.html에서 ban 함수 블록을 떼어 평가 (BAN·distM 주입)
const start = html.indexOf('function banBBox(');
const end = html.indexOf('// ── REQ-78');
assert.ok(start > 0 && end > start, '금지구역 함수 블록을 못 찾음');
// 점 어항(지방·정주) 한 곳을 합성으로 넣어 점(300m) 처리도 검증
const ptZone = { n: '테스트지방항', k: '어항점', b: '어촌·어항법 어항구역', e: '2027-04-22', pt: [34.9500, 128.1000] };
const BAN = { data: { zones: data.zones.concat([ptZone]) } };
const distM = (a, b, c, d) => { const R = 6371000, r = Math.PI / 180,
  dla = (c - a) * r, dlo = (d - b) * r, s = Math.sin(dla / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin(dlo / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s)); };
const mod = {};
(function () {
  eval(html.slice(start, end) + '\nmod.banMatches=banMatches;mod.banBBox=banBBox;mod.banStatusText=banStatusText;');
})();
const banMatches = mod.banMatches, banStatusText = mod.banStatusText;

t('데이터 구조: zones 배열·각 구역 n/k/(p 또는 pt)', () => {
  assert.ok(Array.isArray(data.zones) && data.zones.length > 10, '구역 수 ' + (data.zones || []).length);
  for (const z of data.zones) {
    if (z.pt) { assert.ok(z.pt.length === 2 && (z.k === '어항점' || z.k === '통제' || z.k === '해경'), '점: ' + z.n + '/' + z.k); continue; }
    assert.ok(z.p && z.p.length >= 3, '폴리곤 점 부족: ' + z.n);
    assert.ok(['해상','어항','항만','통제','해경','위험'].includes(z.k), '종류: ' + z.k);
    for (const pt of z.p) assert.ok(pt.length === 2 && pt[0] > 33 && pt[0] < 39 && pt[1] > 124 && pt[1] < 132, '좌표 범위: ' + pt);
  }
});

t('점 어항: banMatches가 300m 근처 점을 잡고, 멀면(수km) 제외', () => {
  const near = banMatches(34.9502, 128.1001);                              // ~25m
  assert.ok(near.some(z => z.n === '테스트지방항'), '근처 점 어항을 잡아야');
  const far = banMatches(34.9600, 128.2000);
  assert.ok(!far.some(z => z.n === '테스트지방항'), '멀면 제외');
});

t('해상·어항 둘 다 있음', () => {
  const sea = data.zones.filter(z => z.k === '해상').length, port = data.zones.filter(z => z.k === '어항').length;
  assert.ok(sea > 0 && port > 0, `해상 ${sea} 어항 ${port}`);
});

t('banMatches: 먼 바다(구역 밖)는 빈 배열', () => {
  assert.equal(banMatches(33.1, 124.3).length, 0);
  assert.equal(banMatches(38.5, 131.4).length, 0);
});

t('banMatches: 폴리곤 구역 중심점이 그 구역 안으로 잡힘(다수)', () => {
  let ok = 0, n = 0;
  for (const z of data.zones) {
    if (!z.p) continue;  // 점 어항은 건너뜀
    const cy = z.p.reduce((s, p) => s + p[0], 0) / z.p.length, cx = z.p.reduce((s, p) => s + p[1], 0) / z.p.length;
    n++; if (banMatches(cy, cx).some(m => m.n === z.n && m.k === z.k)) ok++;
  }
  assert.ok(ok > n * 0.6, `중심 포함 ${ok}/${n}`);
});

t('banMatches: 결과는 안전순 정렬(해상/해경/통제 먼저)', () => {
  // 합성 겹침: 같은 좌표에 해상 폴리곤 + 점 어항을 두고 순서 확인
  const cy = 34.9500, cx = 128.1000;
  const poly = { n: '테스트해상', k: '해상', p: [[cy-0.01,cx-0.01],[cy+0.01,cx-0.01],[cy+0.01,cx+0.01],[cy-0.01,cx+0.01]] };
  const BAN2 = { data: { zones: [poly, ptZone] } };
  // banMatches는 전역 BAN을 참조하므로 잠시 교체
  const save = BAN.data; BAN.data = BAN2.data;
  const r = banMatches(cy, cx);
  BAN.data = save;
  assert.ok(r.length >= 2, '겹침 2건 이상: ' + r.length);
  assert.equal(r[0].k, '해상', '해상이 먼저(안전 우선)');
});

t('banStatusText: 어항점 이름과 통제점 안전 문구', () => {
  assert.equal(banStatusText(ptZone), '테스트지방항 · 어항 위치');
  assert.equal(banStatusText({n: '테스트통제점', k: '해경'}),
    '테스트통제점 · 통제 위치 · 경계 현장 확인');
});

t('banStatusText: 구역·없음 문구 생성', () => {
  const s1 = banStatusText({ n: '테스트', k: '해상', p: [[1,1]] });
  assert.ok(typeof s1 === 'string' && s1.includes('테스트'), '구역 문구');
  const s0 = banStatusText(null);
  assert.ok(typeof s0 === 'string' && s0.length > 0, '없음 문구');
});

console.log(`\n금지구역 시험: ${pass} 통과, ${fail} 실패`);
process.exit(fail ? 1 : 0);
