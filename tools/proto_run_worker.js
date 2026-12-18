// 앱의 WORKER_SRC를 index.html에서 그대로 꺼내(수정 없이) node에서 돌리는 시험 틀. 계산식은 건드리지 않는다.
// 사용: node proto_run_worker.js <index.html> <job.json>   job: {gx,gy,dir,u0?:true}  (dir 안의 *.bin을 읽고 u.bin/v.bin을 쓴다)
const fs=require('fs'),vm=require('vm');
const html=fs.readFileSync(process.argv[2],'utf8'), job=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const m=html.match(/const WORKER_SRC\s*=\s*`([\s\S]*?)`;\s*\n\s*let simWorker/); if(!m){console.error('WORKER_SRC 못 찾음');process.exit(2);}
const rd=(n,T)=>{const b=fs.readFileSync(job.dir+'/'+n);return new T(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength));};
const msg={type:'init',id:1,gx:job.gx,gy:job.gy,solid:rd('solid.bin',Uint8Array),bcIdx:rd('bcIdx.bin',Int32Array),bcNb:rd('bcNb.bin',Int32Array),
 bcIn:rd('bcIn.bin',Uint8Array),bcU:rd('bcU.bin',Float32Array),bcV:rd('bcV.bin',Float32Array),fwx:0,fwy:0,kfr:0,kz:null,anchor:null};
if(job.u0){msg.u0=rd('u0.bin',Float32Array);msg.v0=rd('v0.bin',Float32Array);}
const ctx={performance,setTimeout,clearTimeout,Float32Array,Int32Array,Uint8Array,Math,console};
ctx.self=ctx; let done=null,steps=0; ctx.postMessage=(d)=>{steps=d.steps; if(d.done){done=d;}};
vm.createContext(ctx); vm.runInContext(m[1],ctx);
const t0=Date.now(); ctx.onmessage({data:msg});
const iv=setInterval(()=>{ if(done){clearInterval(iv);
  fs.writeFileSync(job.dir+'/u.bin',Buffer.from(done.u.buffer));fs.writeFileSync(job.dir+'/v.bin',Buffer.from(done.v.buffer));
  console.log(JSON.stringify({steps:done.steps,sec:(Date.now()-t0)/1000}));process.exit(0);} },100);
setTimeout(()=>{console.error('시간 초과');process.exit(3);},300000);
