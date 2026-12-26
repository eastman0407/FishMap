// 앱의 서버 연결 코드(index.html)를 진짜 server/fishmap_server.py에 붙여 시험: node test/qa_server.js
const fs=require('fs'), path=require('path'), http=require('http'), {spawn}=require('child_process');
const root=path.join(__dirname,'..'), html=fs.readFileSync(path.join(root,'app/src/main/assets/index.html'),'utf8');
const cut=html.slice(html.indexOf('// ── 중계 서버(server/)'), html.indexOf('async function webGet(')).replace(/SERVER_DEF='[^']*'/,"SERVER_DEF=''");
const prefs={}, seen=[], direct=[];
const pref=(k,d)=>k in prefs?prefs[k]:d;
let fail=false;
async function rawGet(url){ if(url.startsWith('https://')){direct.push(url); return {status:200,text:'direct'};}
  if(fail)return {status:-1,text:'x'}; const r=await fetch(url); seen.push(url); return {status:r.status,text:await r.text()}; }
const app=new Function('pref','rawGet','NATIVE','WEBCACHE',cut+';return {nget,serverRoute,NOKEY};')(pref,rawGet,null,{del(){}});
let bad=0; const ok=(n,c)=>{console.log((c?'PASS ':'FAIL ')+n); if(!c)bad++;};
(async()=>{
  const got=[];
  const fake=http.createServer((q,r)=>{got.push(q.url); r.end(JSON.stringify({header:{resultCode:'00'},body:{totalCount:1}}));});
  await new Promise(r=>fake.listen(0,'127.0.0.1',r));
  const boot=`import os,fishmap_server as f
c=f.Core(env={'DATA_KEY':'K','NIFS_KEY':'N','VWORLD_KEY':'V'},bases={k:'http://127.0.0.1:${fake.address().port}' for k in f.BASES})
s=f.make_server(c,port=0); print(s.server_address[1],flush=True); s.serve_forever()`;
  const py=spawn(process.env.PYTHON||'python3',['-B','-c',boot],{cwd:path.join(root,'server'),stdio:['ignore','pipe','inherit']});
  const port=await new Promise(r=>py.stdout.once('data',d=>r(+String(d))));
  const roms='https://apis.data.go.kr/1192136/roms/GetRomsApiService?serviceKey=';
  const tail='&type=json&numOfRows=300&pageNo=1&ymin=34.9&ymax=35&xmin=128&xmax=128.1';
  ok('주소 없으면 그대로 원본', (await app.nget(roms+'mine'+tail,0)).text==='direct');
  prefs.serverUrl='http://127.0.0.1:'+port+'/'; direct.length=0;
  const K=app.NOKEY, D='https://apis.data.go.kr/';
  // index.html이 실제로 만드는 요청 모양
  const urls={
    roms:roms+K+tail,
    depth:D+`1192136/waterDepth/GetWaterDepthApiService?serviceKey=${K}&type=json&numOfRows=300&ymin=34.900&ymax=34.950&xmin=128.000&xmax=128.050&pageNo=1`,
    wind:D+`1360000/VilageFcstInfoService_2.0/getVilageFcst?serviceKey=${K}&dataType=JSON&numOfRows=1000&pageNo=1&base_date=20261226&base_time=0500&nx=80&ny=70`,
    rain:D+`1360000/AsosHourlyInfoService/getWthrDataList?serviceKey=${K}&dataType=JSON&numOfRows=60&pageNo=1&dataCd=ASOS&dateCd=HR&startDt=20261224&startHh=00&endDt=20261225&endHh=23&stnIds=192`,
    dt:D+`1192136/dtRecent/GetDTRecentApiService?serviceKey=${K}&type=json&numOfRows=30&min=60&obsCode=DT_0061`,
    hl:D+`1192136/tideFcstHghLw/GetTideFcstHghLwApiService?serviceKey=${K}&type=json&numOfRows=10&obsCode=DT_0061&reqDate=20261226`,
    bed:D+`1192136/tidebed/GetTidebedApiService?serviceKey=${K}&type=json&numOfRows=300&pageNo=1&min=10&lat=34.9000&lot=128.0000&reqDate=20261226`,
    cur:D+`1192136/crntFcstTime/GetCrntFcstTimeApiService?serviceKey=${K}&type=json&numOfRows=300&min=60&obsCode=07TS01&reqDate=20261226`,
    nifs:`https://www.nifs.go.kr/OpenAPI_json?id=risaCode&key=${K}&use_yn=Y`,
    addr:`https://api.vworld.kr/req/address?service=address&request=getAddress&version=2.0&crs=epsg:4326&point=128.000000,34.900000&format=json&type=both&zipcode=false&simple=true&key=${K}`,
    coord:`https://api.vworld.kr/req/address?service=address&request=getcoord&version=2.0&crs=epsg:4326&refine=true&simple=false&format=json&type=road&address=${encodeURIComponent('경남 사천시')}&key=${K}`,
    place:`https://api.vworld.kr/req/search?service=search&request=search&version=2.0&crs=EPSG:4326&size=1&page=1&type=place&format=json&query=${encodeURIComponent('삼천포항')}&key=${K}`};
  for(const [n,u] of Object.entries(urls)){const r=await app.nget(u,0); ok(n+' 서버 통과 '+r.status+(r.status===200?'':' '+r.text), r.status===200);}
  ok('서버로 키를 안 보냄', !seen.some(u=>/[?&](serviceKey|key)=/.test(u)) && !direct.length);
  ok('원본엔 서버 키', got.every(u=>/serviceKey=K|key=[NV]/.test(u)));
  fail=true;
  ok('서버 실패 + 키 없음 → 원본 안 감', (await app.nget(roms+K+tail,0)).status===-1 && !direct.length);
  ok('서버 실패 + 내 키 → 원본 직접', (await app.nget(roms+'mine'+tail,0)).text==='direct');
  ok('타일 주소는 안 바꿈', app.serverRoute('https://api.vworld.kr/req/wmts/1.0.0/KEY/Satellite/1/2/3.jpeg')===null);
  py.kill(); fake.close(); process.exit(bad?1:0);
})();
