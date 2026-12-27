const assert = require('node:assert/strict');
const fs = require('node:fs');

const path = process.argv[2] ?? 'app/src/main/assets/index.html';
const mode = process.argv[3];
const opt = {Lk: 1500, LR: 450, NIT: 4, wmin: 1, dry: 1, rate: 1, bgPow: 0, cd: 0.0025, scr: 1500};
const html = fs.readFileSync(path, 'utf8');
const template = html.match(/^const SOLVER_SRC\s*=\s*(`(?:\\[\s\S]|[^`\\])*`)\s*;/m);
assert.ok(template, 'SOLVER_SRC 템플릿을 찾을 수 없음');
// Evaluate the template itself so JavaScript cooks escapes just as in the app.
const source = new Function('return ' + template[1])();
let instrumented = source;

function replaceOnce(original, replacement) {
    const position = instrumented.indexOf(original);
    assert.ok(position >= 0 && instrumented.indexOf(original, position + original.length) < 0,
        `계산기 코드에서 한 번만 나와야 함: ${original}`);
    instrumented = instrumented.replace(original, replacement);
}

if (mode === '--wall-leak') {
    replaceOnce('x + 1 < nx && wet[i + 1]', 'x + 1 < nx');
    replaceOnce('i + nx < size && wet[i + nx]', 'i + nx < size');
    replaceOnce('function face(i, j) {', 'function face(i, j) {\n        if (!wet[j]) return height[i];');
} else if (mode === '--reverse-rate') {
    replaceOnce('source[i] = -rate *', 'source[i] = rate *');
} else {
    assert.equal(mode, undefined, '알 수 없는 시험 옵션');
}

// Record the actual corrected face fluxes (m²/s) from the last measurement.
replaceOnce('function measure() {', `const fluxE = new Float64Array(size), fluxS = new Float64Array(size);
    function measure() {`);
replaceOnce('q = eastFlux(i) + fine.right[a] * (p - pressure[a + 1]);',
    '$&\n                fluxE[i] = q;');
replaceOnce('q = southFlux(i) + fine.down[a] * (p - pressure[a + nx]);',
    '$&\n                fluxS[i] = q;');
replaceOnce('return {u, v, iters, resid: metrics.resid, divMax: metrics.divMax};', `
    const fluxOpenE = (i) => height[i] * pressure[i + nx] + eastBoundary(i);
    return {u, v, iters, resid: metrics.resid, divMax: metrics.divMax, fluxE, fluxS, fluxOpenE};`);

const solveFlow = new Function(source + '\nreturn solveFlow;')();
const probedSolve = new Function(instrumented + '\nreturn solveFlow;')();
const createProjRun = new Function('postMessage', source + '\nreturn projRun;');

function fixture(nx, ny, {land = () => false, depthAt = () => 20,
    east = () => 0, north = () => 0, rate = 0, pts = []} = {}) {
    const size = nx * ny;
    const solid = new Uint8Array(size), depth = new Float32Array(size);
    const bgU = new Float32Array(size), bgV = new Float32Array(size);
    for (let y = 0; y < ny; y++) {
        for (let x = 0; x < nx; x++) {
            const i = y * nx + x;
            solid[i] = land(x, y);
            depth[i] = depthAt(x, y);
            bgU[i] = east(x, y);
            bgV[i] = north(x, y);
        }
    }
    return {nx, ny, cell: 47, solid, depth, bgU, bgV, eta: 0, rate, pts, opt};
}

const fmt = (value) => value.toPrecision(5);
const speed = (r, i) => Math.hypot(r.u[i], r.v[i]);
const channelWidth = (x) => 3 + Math.min(4, Math.max(0, Math.abs(x - 21) - 3));
const channel = fixture(43, 23, {
    land: (x, y) => Math.abs(y - 11) > channelWidth(x),
    east: () => 0.4,
    north: () => 0.08,
});
const bayMouth = {x: 11, y: 6, width: 9};
const bay = fixture(31, 25, {
    land: (x, y) => y >= bayMouth.y &&
        (x < bayMouth.x || x >= bayMouth.x + bayMouth.width || y >= 22),
    rate: 0.0002,
});

function maxWallFlux(domain, flow) {
    const {nx, ny, solid, cell} = domain;
    let max = 0;
    for (let y = 0; y < ny; y++) {
        for (let x = 0; x < nx; x++) {
            const i = y * nx + x;
            if (x + 1 < nx && solid[i] !== solid[i + 1]) {
                max = Math.max(max, Math.abs(flow.fluxE[i] * cell));
            }
            if (y + 1 < ny && solid[i] !== solid[i + nx]) {
                max = Math.max(max, Math.abs(flow.fluxS[i] * cell));
            }
        }
    }
    return max;
}

function sectionSpeed(flow, x) {
    let total = 0;
    for (let y = 11 - channelWidth(x); y <= 11 + channelWidth(x); y++) {
        total += flow.u[y * channel.nx + x];
    }
    return total / (2 * channelWidth(x) + 1);
}

const tests = [
    ['수로 유량과 좁은 곳 유속', () => {
        const {nx, ny, cell} = channel;
        const flow = probedSolve(channel);
        const sections = new Float64Array(nx + 1);
        for (let y = 0; y < ny; y++) {
            const start = y * nx;
            sections[0] -= flow.fluxOpenE(start) * cell;
            sections[nx] += flow.fluxOpenE(start + nx - 1) * cell;
            for (let x = 0; x < nx - 1; x++) sections[x + 1] += flow.fluxE[start + x] * cell;
        }
        const difference = (Math.max(...sections) - Math.min(...sections)) / sections[0];
        const wide = (sectionSpeed(flow, 6) + sectionSpeed(flow, 36)) / 2;
        const narrow = sectionSpeed(flow, 21);
        const details = `단면 차이 ${fmt(difference * 100)}%, 넓은 곳 ${fmt(wide)}, 좁은 곳 ${fmt(narrow)} m/s`;
        assert.ok(sections[0] > 0 && difference <= 0.01 && wide > 0 && narrow > wide, details);
        return details;
    }],
    ['해안 첫 칸 유속과 벽 유량', () => {
        const flow = probedSolve(channel);
        let ratio = Infinity;
        for (const x of [6, 21, 36]) {
            const center = speed(flow, 11 * channel.nx + x);
            assert.ok(center > 0, '수로 가운데 유속이 0');
            for (const y of [11 - channelWidth(x), 11 + channelWidth(x)]) {
                ratio = Math.min(ratio, speed(flow, y * channel.nx + x) / center);
            }
        }
        const leak = maxWallFlux(channel, flow);
        const details = `가운데 대비 최소 ${fmt(ratio * 100)}%, 벽 유량 최대 ${fmt(leak)} m³/s`;
        assert.ok(ratio >= 0.5 && leak === 0, details);
        return details;
    }],
    ['막힌 만의 조위 변화와 입구 유량', () => {
        const {x, y, width} = bayMouth;
        const atRest = solveFlow({...bay, rate: 0});
        let wetCells = 0, stillSpeed = 0;
        for (let j = y * bay.nx; j < bay.solid.length; j++) {
            if (!bay.solid[j]) {
                wetCells++;
                stillSpeed = Math.max(stillSpeed, speed(atRest, j));
            }
        }
        const area = wetCells * bay.cell ** 2;
        const measurements = [bay.rate, -bay.rate].map((rate) => {
            const flow = probedSolve({...bay, rate});
            let inflow = 0;
            for (let i = x; i < x + width; i++) {
                inflow += flow.fluxS[(y - 1) * bay.nx + i] * bay.cell;
            }
            const expected = area * rate;
            return {inflow, expected, error: Math.abs(inflow - expected) / Math.abs(expected)};
        });
        const details = measurements.map(({inflow, expected, error}) =>
            `${fmt(inflow)}/${fmt(expected)} m³/s (오차 ${fmt(error * 100)}%)`).join(', ') +
            `, 정조 최대 ${fmt(stillSpeed)} m/s`;
        assert.ok(measurements.every(({error}) => error <= 0.03) && stillSpeed <= 1e-6, details);
        return details;
    }],
    ['깊은 바다의 고른 바탕 흐름', () => {
        const flow = solveFlow(fixture(35, 29, {depthAt: () => 100, east: () => 0.31, north: () => -0.22}));
        const error = flow.u.reduce((max, u, i) => Math.max(max, Math.hypot(u - 0.31, flow.v[i] + 0.22)), 0);
        const details = `최대 변화 ${fmt(error)} m/s`;
        assert.ok(error <= 0.01, details);
        return details;
    }],
    ['예보점 보정', () => {
        const domain = fixture(39, 35, {east: () => 0.15, north: () => 0.03});
        const point = {x: 19.5, y: 17.5, vE: 0.47, vN: -0.12};
        const i = Math.floor(point.y) * domain.nx + Math.floor(point.x);
        const error = (flow) => Math.hypot(flow.u[i] - point.vE, flow.v[i] - point.vN);
        const before = error(solveFlow(domain));
        const after = error(solveFlow({...domain, pts: [point]}));
        const details = `예보점 오차 ${fmt(before)} → ${fmt(after)} m/s`;
        assert.ok(after < before, details);
        return details;
    }],
    ['겹친 두 구역 유속', () => {
        const halo = 85, coreWidth = 32, coreHeight = 24, offset = 16;
        const nx = coreWidth + 2 * halo, ny = coreHeight + 2 * halo;
        const coast = (x) => 10 + 8 * Math.sin(x / 19) + 4 * Math.cos(x / 8);
        const solveRegion = (originX) => solveFlow(fixture(nx, ny, {
            land: (x, y) => y - halo < coast(x + originX - halo),
            depthAt: (x, y) => 8 + 0.25 * Math.max(0, y - halo - coast(x + originX - halo)),
            east: (x, y) => 0.32 + 0.06 * Math.cos((x + originX - y) / 28),
            north: (x) => 0.09 * Math.sin((x + originX - halo) / 13),
        }));
        const a = solveRegion(0), b = solveRegion(offset);
        let total = 0, count = 0;
        for (let y = 0; y < coreHeight; y++) {
            for (let x = offset; x < coreWidth; x++) {
                if (y < coast(x)) continue;
                const i = (y + halo) * nx + x + halo;
                const j = i - offset;
                total += Math.hypot(a.u[i] - b.u[j], a.v[i] - b.v[j]);
                count++;
            }
        }
        const average = total / count;
        const details = `겹친 물 ${count}칸 평균 차이 ${fmt(average)} m/s`;
        assert.ok(count > 0 && average <= 0.05, details);
        return details;
    }],
    ['projRun 결측값·크기·남향 부호', () => {
        const gx = 7, gy = 5, H = 2, nx = gx + 2 * H, ny = gy + 2 * H, step = 3;
        const bw = Math.ceil((nx - 1) / step) + 1, bh = Math.ceil((ny - 1) / step) + 1;
        for (const caseName of ['바탕 일부 NaN', '바탕 전부 NaN', '수심 일부 NaN']) {
            const domain = fixture(nx, ny);
            const bgE = new Float32Array(bw * bh).fill(0.12);
            const bgN = new Float32Array(bw * bh).fill(-0.18);
            if (caseName === '바탕 일부 NaN') {
                bgE[0] = NaN;
                bgN[5] = NaN;
            } else if (caseName === '바탕 전부 NaN') {
                bgE.fill(NaN);
                bgN.fill(NaN);
            } else {
                domain.depth.fill(NaN, nx + 2, 3 * nx + 5);
                bgN.fill(0.18);
            }
            let message;
            createProjRun((value) => { message = value; })({
                ...domain, id: 1, gx, gy, H, step, bw, bh, bgE, bgN, scale: 1, LR: opt.LR, cd: opt.cd,
            });
            assert.ok(message?.done, caseName);
            for (const component of [message.u, message.v]) {
                assert.equal(component.length, gx * gy, caseName);
                assert.ok(component.every(Number.isFinite), caseName);
            }
            if (caseName === '바탕 전부 NaN') {
                assert.ok(message.u.every((u) => u === 0) && message.v.every((v) => v === 0), caseName);
            } else {
                const sign = caseName === '바탕 일부 NaN' ? 1 : -1;
                assert.ok(message.v.every((v) => v * sign > 0), `${caseName}: 남향/북향 부호`);
            }
        }
        return '세 결측 조건에서 35칸 유한, 남향 + / 북향 −';
    }],
    ['전부 육지·물 한 칸·끊긴 호수', () => {
        const nx = 19, ny = 15;
        const lake = (x, y) => x >= 7 && x <= 11 && y >= 6 && y <= 9;
        for (const [name, isWater] of [
            ['전부 육지', () => false],
            ['안쪽 물 한 칸', (x, y) => x === 9 && y === 7],
            ['가장자리 물 한 칸', (x, y) => x === 0 && y === 7],
            ['끊긴 호수와 열린 바다', (x, y) => lake(x, y) || y <= 2],
        ]) {
            const domain = fixture(nx, ny, {
                land: (x, y) => !isWater(x, y), east: () => 0.3, north: () => 0.13, rate: bay.rate,
            });
            const flow = solveFlow(domain);
            const hasSea = name === '끊긴 호수와 열린 바다';
            for (let i = hasSea ? 3 * nx : 0; i < nx * ny; i++) {
                assert.ok(flow.u[i] === 0 && flow.v[i] === 0, `${name}: ${i}번 칸 ${fmt(speed(flow, i))} m/s`);
            }
            if (hasSea) assert.ok(speed(flow, nx + 9) > 0, '열린 바다 유속이 0');
        }
        return '네 조건에서 대상 칸 모두 0 m/s';
    }],
    ['반복 계산의 결정성', () => {
        const point = {x: 21.5, y: 11.5, vE: 0.52, vN: 0.03};
        const first = solveFlow({...channel, pts: [point]});
        const second = solveFlow({...channel, pts: [{...point}], solid: channel.solid.slice(),
            depth: channel.depth.slice(), bgU: channel.bgU.slice(), bgV: channel.bgV.slice()});
        assert.ok(first.u.some((u) => u !== 0), '반복 결과가 모두 0');
        for (const key of ['u', 'v']) {
            assert.ok(Buffer.from(first[key].buffer).equals(Buffer.from(second[key].buffer)), `${key} 결과 불일치`);
        }
        for (const key of ['iters', 'resid', 'divMax']) assert.equal(first[key], second[key]);
        return '유속 배열 바이트 일치';
    }],
    ['지형상 흐를 수 없는 예보점이 옆 물목을 키우지 않음', () => {
        // 남북 물목(폭 3칸) 옆의 막힌 굴에 동쪽으로 1.75m/s라는 점
        const land = (x, y) => y >= 20 && y <= 40 && !(x >= 29 && x <= 31) && !(y >= 29 && y <= 31 && x >= 24 && x < 29);
        const base = {land, depthAt: () => 8, north: () => 0.6};
        const max = (r) => r.u.reduce((m, u, i) => Math.max(m, Math.hypot(u, r.v[i])), 0);
        const plain = max(solveFlow(fixture(61, 61, base)));
        const forced = max(solveFlow(fixture(61, 61, {...base, pts: [{x: 25.5, y: 30.5, vE: 1.75, vN: 0}]})));
        assert.ok(forced < plain * 1.2, `점 없이 ${plain.toFixed(2)}, 점 넣고 ${forced.toFixed(2)} m/s`);
        return `점 없이 ${plain.toFixed(2)}, 점 넣고 ${forced.toFixed(2)} m/s`;
    }],
    ['육지에서 먼 바다는 예보를 따름', () => {
        const f = fixture(200, 200, {land: (x) => x < 3, depthAt: () => 12, north: () => 0.5, rate: 1e-4});
        const worst = (r) => { let m = 0; for (let y = 20; y < 180; y++) for (let x = 130; x < 180; x++) { const i = y * 200 + x; m = Math.max(m, Math.hypot(r.u[i], r.v[i] - 0.5)); } return m; };
        const now = worst(solveFlow(f)), off = worst(solveFlow({...f, opt: {...opt, scr: 0}}));
        assert.ok(now < 0.05, `예보와 최대 ${now.toFixed(3)} m/s 차이`);
        assert.ok(off > now * 2, `끈 경우 ${off.toFixed(3)}와 구별되지 않음`);
        return `예보와 최대 ${now.toFixed(3)} m/s 차이 (끄면 ${off.toFixed(3)})`;
    }],
    ['포구 입구 열기: 12m 물길이 이어진 칸만 열고 둑은 그대로', () => {
        const a = html.indexOf('const RING8='), b = html.indexOf('async function osmMask');
        const openMouths = new Function(html.slice(a, b) + ';return openMouths;')();
        // 7×7칸(12m로 28×28) 가운데 줄이 세로 둑. gap이면 둑 가운데 칸에 12m 물길 한 줄
        const run = (gap) => { const solid = new Uint8Array(49), wet = (x, y) => x < 13 || x > 14 || (gap && y === 13); for (let y = 0; y < 7; y++) solid[y * 7 + 3] = 1; openMouths(solid, 7, 7, 4, [3, 10, 17, 24, 31, 38, 45], wet); return [...solid].filter(Boolean).length; };
        assert.deepStrictEqual([run(true), run(false)], [6, 7]);
        return '틈 있는 둑 7칸 중 1칸만 열림, 틈 없는 둑은 그대로';
    }],
];

let passed = 0;
for (const [i, [name, test]] of tests.entries()) {
    const label = `B${i + 1} ${name}`;
    try {
        console.log(`✅ ${label} — ${test()}`);
        passed++;
    } catch (error) {
        console.log(`❌ ${label} — ${error.message}`);
    }
}
console.log(`결과: ${passed}/${tests.length}`);
if (passed !== tests.length) process.exitCode = 1;
