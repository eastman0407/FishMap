const assert = require('node:assert/strict');
const fs = require('node:fs');
const html = fs.readFileSync('app/src/main/assets/index.html','utf8');
const start = html.indexOf('function anchorCells('), end = html.indexOf('function simBC(', start);
const {anchorCells,stationForcing} = new Function(html.slice(start,end)+'\nreturn {anchorCells,stationForcing}')();
const gx=55,gy=31,solid=new Uint8Array(gx*gy);
for (const y of [8,22]) solid.fill(1,y*gx,(y+1)*gx);
const tile={gx,gy,solid}, station={cx:27,cy:15,vE:1,vN:0};
const cells=new Map(anchorCells(tile,station,47));
const idx=(x,y)=>y*gx+x;
assert.equal(cells.get(idx(27,15)),1);
for(let offset=1;offset<=12;offset++){ // 반경 1100m≈23칸, 12칸은 안쪽
  assert.ok(cells.get(idx(27+offset,15))<cells.get(idx(26+offset,15)));
  assert.equal(cells.get(idx(27+offset,15)),cells.get(idx(27-offset,15)));
}
assert.ok(!cells.has(idx(27,23)));
assert.ok(cells.has(idx(40,15)));   // REQ-104: 반경 1100으로 넓어져 13칸(611m)은 이제 포함
assert.ok(!cells.has(idx(52,15)));  // 25칸(1175m)은 반경 밖
const field=stationForcing(tile,[station],47,0.07);
assert.ok(field.rate[idx(27,15)]<0.05); // REQ-104: 세기 0.008→0.04
assert.ok(Math.abs(field.east[idx(30,15)]-.07)<1e-7);
assert.equal(field.rate[idx(27,23)],0);
// 흐름선 이동(build-65 방식 flowStep): √속도 보정 + dt 기준이라 주사율이 달라도 초당 이동량이 같다.
const PXK=eval(html.match(/const PXK=([0-9.]+)/)[1]);
const flowStep=eval('('+html.match(/function flowStep\(vE,vN,sp,dt\)\{[\s\S]*?\}/)[0]+')');
for(const [vE,vN,sp] of [[0.5,0,0.5],[-0.3,0.4,0.5],[0.08,0,0.08]]){
  const ref=60*flowStep(vE,vN,sp,1/60)[0];
  for(const fps of [30,120]) assert.ok(Math.abs(fps*flowStep(vE,vN,sp,1/fps)[0]-ref)<1e-9);
}
// 약한 물살이 빠른 물살보다 상대적으로 더 움직인다(√ 보정: 느린 물도 보이게)
const slow=flowStep(0.1,0,0.1,1/60)[0]/0.1, fast=flowStep(1,0,1,1/60)[0]/1;
assert.ok(slow>fast);
console.log('통과: 물길 안 점진적 보정, 방파제 너머 차단, 주사율과 무관한 이동량(flowStep)');

// Run the production solver with and without a station on the same channel.
const vm=require('node:vm');
const worker=html.split('const WORKER_SRC=SOLVER_SRC+`')[1].split('`;')[0];
function solve(anchor) {
  const bcIdx=[],bcNb=[],bcIn=[],bcU=[],bcV=[];
  for(let y=0;y<gy;y++)for(const x of [0,gx-1]){
    if(solid[idx(x,y)])continue;
    bcIdx.push(idx(x,y)); bcNb.push(idx(x===0?1:gx-2,y));
    bcIn.push(x===0?1:0); bcU.push(.025); bcV.push(0);
  }
  const context=vm.createContext({onmessage:null,setTimeout:()=>1,
    fixture:{type:'init',gx,gy,solid,bcIdx,bcNb,bcIn,bcU,bcV,anchor}});
  vm.runInContext(worker+'\nonmessage({data:fixture});for(let i=0;i<2600;i++)step();',context);
  return vm.runInContext('Array.from(S.au,v=>v/S.avgN)',context);
}
const baseline=solve(null), corrected=solve(field);
const stationDelta=corrected[idx(27,15)]-baseline[idx(27,15)];
assert.ok(stationDelta>0);
assert.ok(corrected[idx(27,15)]<0.07);
const grad=Math.max(...Array.from({length:20},(_,i)=>Math.abs(corrected[idx(18+i,15)]-corrected[idx(17+i,15)])));
assert.ok(grad<stationDelta*0.4);
console.log('통과: 실제 계산기에서 지점 보정이 전달되며 이웃 셀 사이 속도가 급변하지 않음');
