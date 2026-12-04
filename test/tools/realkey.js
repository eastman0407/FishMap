// 실 공공데이터 API 테스트 키 로더 (node). 키는 test/.datakey(gitignore)에만 있음.
// 사용:  const KEY = require('./tools/realkey.js')();   // test/ 기준 경로는 상황에 맞게
const fs = require('node:fs'), path = require('node:path');
module.exports = function realkey() {
  const p = path.join(__dirname, '..', '.datakey');          // test/.datakey
  try {
    const k = fs.readFileSync(p, 'utf8').trim();
    if (k) return k;
  } catch (e) {}
  throw new Error('실 API 키 없음: test/.datakey 파일에 공공데이터 Decoding 키를 넣으세요(저장소 공개라 커밋 금지).');
};
