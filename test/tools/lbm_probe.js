// 앱 워커를 읽어 같은 합성 수로에서 세 가지 조건을 잰다.
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../../app/src/main/assets/index.html'), 'utf8');
const match = html.match(/const WORKER_SRC=`([\s\S]*?)`;/);
if (!match) throw new Error('WORKER_SRC를 찾을 수 없다.');
const worker = match[1];

function replaceOnce(source, pattern, replacement) {
  const first = source.indexOf(pattern);
  if (first < 0 || source.includes(pattern, first + pattern.length)) {
    throw new Error('앱 워커에서 대상이 한 번 나와야 한다: ' + pattern);
  }
  return source.replace(pattern, replacement);
}

const length = 80;
const width = 8;
const gy = width + 2;
const steps = 3000;
const tail = 500;
const kfr = 0.003;
const inlet = 0.07;

function channel() {
  const solid = new Uint8Array(length * gy);
  const bcIdx = [], bcNb = [], bcIn = [], bcU = [];
  const throat = [], straight = [];
  for (let y = 0; y < gy; y++) {
    for (let x = 0; x < length; x++) {
      const i = y * length + x;
      const narrow = x >= 34 && x <= 45;
      if (y === 0 || y === gy - 1 || (narrow && (y < 3 || y > 6))) {
        solid[i] = 1;
        continue;
      }
      if (x === 0 || x === length - 1) {
        const inflow = x === 0;
        bcIdx.push(i);
        bcNb.push(i + (inflow ? 1 : -1));
        bcIn.push(Number(inflow));
        bcU.push(inflow ? inlet : 0);
      }
      if (x >= 36 && x <= 43) throat.push(i);
      if (x >= 10 && x <= 29) straight.push(i);
    }
  }
  return {
    init: {
      type: 'init', gx: length, gy, solid, kfr,
      bcIdx: Int32Array.from(bcIdx), bcNb: Int32Array.from(bcNb),
      bcIn: Uint8Array.from(bcIn), bcU: Float32Array.from(bcU),
      bcV: new Float32Array(bcIdx.length)
    },
    throat, straight, wet: solid.length - solid.reduce((total, cell) => total + cell, 0)
  };
}

function measure(source) {
  source = replaceOnce(source, 'if(!(r>0.2)){',
    'probe.density += r; probe.cells++; if(!(r>0.2)){probe.resets++;');
  source = replaceOnce(source, 'if(sp>0.03){', 'if(sp>0.03){probe.clamps++;');
  const {init, throat, straight, wet} = channel();
  const probe = {density: 0, cells: 0, resets: 0, clamps: 0};
  // 워커 init은 그대로 쓰고 예약된 run 대신 필요한 걸음 수만큼 직접 step을 부른다.
  const context = vm.createContext({probe, setTimeout: () => 1});
  vm.runInContext(source + '\nthis.advance = step; this.state = () => S;', context);
  context.onmessage({data: init});
  const {ux, uy} = context.state();
  const meanSpeed = cells => cells.reduce((sum, i) => sum + Math.hypot(ux[i], uy[i]), 0) / cells.length;
  const densities = [];
  let throatSpeed = 0, straightSpeed = 0;
  for (let n = 1; n <= steps; n++) {
    probe.density = 0;
    context.advance();
    const density = probe.density / wet;
    if (!Number.isFinite(density) || probe.cells !== n * wet) {
      throw new Error('밀도 계측 오류: 걸음 ' + n + ', 누적 칸 ' + probe.cells);
    }
    densities.push(density);
    if (n > steps - tail) {
      throatSpeed += meanSpeed(throat);
      straightSpeed += meanSpeed(straight);
    }
  }
  const average = values => values.reduce((sum, value) => sum + value, 0) / values.length;
  const earlyDensity = average(densities.slice(0, tail));
  const lateDensity = average(densities.slice(-tail));
  const fixed = value => value.toFixed(6);
  return {
    '클램프 건수': probe.clamps,
    '클램프 %': fixed(100 * probe.clamps / probe.cells),
    '목 속도': fixed(throatSpeed / tail),
    '직선 속도': fixed(straightSpeed / tail),
    '목/직선': fixed(throatSpeed / straightSpeed),
    ...Object.fromEntries([1, 500, 1000, 1500, 2000, 2500, 3000]
      .map(n => ['r@' + n, fixed(densities[n - 1])])),
    'r 최소': fixed(Math.min(...densities)),
    'r 최대': fixed(Math.max(...densities)),
    'r 후반−초반 500': fixed(lateDensity - earlyDensity),
    'r 마지막 500': fixed(lateDensity),
    '리셋': probe.resets
  };
}

const slowerRelaxation = replaceOnce(worker, 'tau:0.58', 'tau:0.7');
const interiorOutletDensity = replaceOnce(worker,
  'else feq(f,S.bcIdx[k],1,ux[nb],uy[nb]);',
  `else {
    let rho = 0;
    for (let q = 0; q < 9; q++) rho += f[nb*9+q];
    feq(f,S.bcIdx[k],rho,ux[nb],uy[nb]);
  }`);

const {wet} = channel();
console.log(`수로 ${length}×${width}, 목 폭 4·길이 12, K=${kfr}, 유입 u=${inlet}, ${steps}걸음, ${wet * steps} 물 칸×걸음`);
console.table({
  'a 기본 (τ=0.58)': measure(worker),
  'b τ=0.7': measure(slowerRelaxation),
  'c 안쪽 밀도 (τ=0.58)': measure(interiorOutletDensity)
});
