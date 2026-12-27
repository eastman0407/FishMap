// 네이버 회원 정보 함수(server/supabase): 한 겹 풀어 주는지, 이메일을 넘기지 않는지, 잘못된 토큰을 거절하는지
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, '../server/supabase/functions/naver-userinfo/index.ts'), 'utf-8');
let handler, naver, asked;
new Function('Deno', 'fetch', src)({ serve: h => { handler = h; } },
  async (url, o) => { asked = [url, o.headers.Authorization]; return new Response(JSON.stringify(naver.body), { status: naver.status }); });
(async () => {
  let pass = 0, all = 0;
  const ok = (n, c) => { all++; pass += !!c; console.log(c ? '통과' : '실패', n); };
  const call = auth => handler(new Request('https://x', { headers: auth ? { Authorization: auth } : {} }));

  naver = { status: 200, body: { resultcode: '00', response: { id: 'abc', name: '홍길동', email: 'a@b.c' } } };
  let r = await call('Bearer t'), j = await r.json();
  ok('받은 토큰으로 네이버에 묻는다', asked[0] === 'https://openapi.naver.com/v1/nid/me' && asked[1] === 'Bearer t');
  ok('sub·name만 한 겹으로 준다(이메일 없음)', r.status === 200 && JSON.stringify(j) === '{"sub":"abc","name":"홍길동"}');
  ok('토큰이 없으면 401', (await call()).status === 401);
  naver = { status: 401, body: { resultcode: '024' } };
  ok('네이버가 거절하면 401', (await call('Bearer bad')).status === 401);
  naver = { status: 200, body: { resultcode: '00' } };
  ok('회원 번호가 없으면 401', (await call('Bearer t')).status === 401);
  console.log(`${pass}/${all}`); process.exit(pass === all ? 0 : 1);
})();
