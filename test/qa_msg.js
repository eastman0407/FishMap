// 알림·진동 규칙 시험(2026-12-17): 알림 문구가 규칙을 어기면 빨개진다. node test/qa_msg.js
const fs=require('fs');const s=fs.readFileSync(__dirname+'/../app/src/main/assets/index.html','utf8');
let bad=0;const fail=(m)=>{bad++;console.log('실패:',m)};
// 1) toast 호출의 글자(따옴표로 시작하는 것)만 읽는다
const re=/\btoast\(\s*(['`])((?:\\.|(?!\1).)*)\1/g;let m,n=0;
while((m=re.exec(s))){n++;const t=m[2];const line=s.slice(0,m.index).split('\n').length;
  if(/[\u{1F300}-\u{1FAFF}\u2600-\u27BF\u2B50]/u.test(t.replace(/🔔/g,'')))fail(`줄 ${line} 🔔 말고는 이모지 금지: ${t.slice(0,30)}`);
  if(/[요다]\.(\\n|$)/.test(t))fail(`줄 ${line} 마침표 금지: ${t.slice(0,30)}`);
  if(/(눌러요|보내세요|확인하세요|붙여넣어 보관하세요|복사하세요)['`]?$|(눌러요|보내세요|확인하세요|복사하세요)(\\n|\s)/.test(t))fail(`줄 ${line} 부탁은 "~해 주세요": ${t.slice(0,30)}`);
  if(/ — /.test(t)&&!/\$\{/.test(t))fail(`줄 ${line} 구분은 " · " 하나로: ${t.slice(0,30)}`);
  if(/현위치/.test(t))fail(`줄 ${line} "현위치" 대신 "내 위치": ${t.slice(0,30)}`);
}
// 2) 알림 종류는 4+2가지, 시간은 한 곳에서만 정한다
const kinds=s.match(/const TOAST_MS=\{([^}]*)\}/);
if(!kinds)fail('TOAST_MS 없음');else{const k=[...kinds[1].matchAll(/'([^']+)':(\d+)/g)].map(x=>x[1]+x[2]);
  if(k.join()!=='성공2000,안내3000,긴안내4500,실패5000,진행15000,되돌리기5000')fail('알림 종류·시간 변경됨: '+k.join());}
if(/toast\([^)]*,\s*\d{3,5}\s*\)/.test(s.replace(/toastKind[\s\S]*?return '안내';\}/,'')))console.log('참고: 숫자 시간 인자는 무시됨(종류가 정함)');
// 3) 같은 문구 복사 금지
for(const c of['되돌리지 못했어요 · 폰 저장 공간을 확인해 주세요','백업 글이 아니에요'])
  if((s.match(new RegExp(c,'g'))||[]).length>(c.startsWith('되돌')?1:1))fail('중복 문구: '+c);
// 4) 진동 규칙: 닫기 단추는 진동하지 않는다
for(const id of['fcClose','weekClose','tideClose','layerClose','planClose','favClose','compareClose','closeInfo']){
  const r=new RegExp("\\$\\('#"+id+"'\\)\\.onclick=[^\\n]*haptic\\(");if(r.test(s))fail('닫기에 진동: '+id);}
// 4-2) 창이 열려 있으면 알림은 창 위(2026-12-17: 지도 안쪽 알림이 시트 뒤에 가려졌다)
if(!/const overPanel=!!document\.querySelector\('\.panel\.show'\)/.test(s))fail('toast()에 창 위 알림(overPanel) 없음');
if(!/#toast\[data-over-panel\]\{[^}]*z-index:var\(--z-toast\)/.test(s)||!/--z-toast:\s*2100\s*;/.test(s))fail('창 위 알림 CSS(z-index:2100) 없음');
// 4-3) C1 낚시 중 화면 정리(2026-12-17): 사진·지도 단추 합침/제거, 도구 한 줄, 요약·물때 막대
for(const id of['fishPhoto','fishMap','fishTorchNote'])if(new RegExp('id=\"'+id+'\"').test(s))fail('C1에 없애기로 한 #'+id+' 가 남음');
for(const id of['fishCamera','fishTorch','fishRed','fishSummary','fishTideBar'])if(!new RegExp('id=\"'+id+'\"').test(s))fail('C1에 #'+id+' 없음');
if(!/class=\"fishTools\"/.test(s))fail('C1 도구 한 줄(fishTools) 없음');
// 4-4) 시트를 끌어 닫을 때 끌던 자리에서 이어 내려간다(2026-12-17: 놓으면 위로 튀었다 내려가던 문제) · 창 위 알림은 반전색+밤낚시 색
if(!/@keyframes sheetDown\{from\{transform:translateY\(var\(--dy,0px\)\)\}/.test(s))fail('sheetDown이 끌던 자리(--dy)에서 시작하지 않음');
if(!/style\.setProperty\('--dy'/.test(s))fail('끌어 닫기에서 --dy를 안 줌');
if(!/#toast\[data-over-panel\]\{[^}]*background:var\(--text\)/.test(s))fail('창 위 알림이 반전색이 아님');
if(!/html\[data-theme=night\] #toast\[data-over-panel\]\{/.test(s))fail('창 위 알림의 밤낚시 색 없음');
// 4-5) 낚시 화면 작은 지도: 화살표 대신 흐름선(2026-12-17 시안 A) — 바다만·30fps·화면 숨김 멈춤·움직임 줄이기
if(/class="fishArrow"/.test(s))fail('작은 지도에 옛 화살표가 남음');
for(const k of ['fmWater(','fmFrame','fmDrawStill','flowMotion.matches','document.hidden','t-FM.last<33'])if(!s.includes(k))fail('작은 지도 흐름선 구성 빠짐: '+k);
// 4-6) 낚시 화면: 물때 막대 → 높낮이 그래프 6칸 + 최근 입질 3개(2026-12-17 시안 ③)
if(/class="tbDot"|id="fishTideFrom"/.test(s))fail('옛 물때 막대(tbDot·fishTideFrom)가 남음');
for(const k of ['id="fishTideSvg"','function fishTideGraph','function fishRecentRender','id="fishRecentAll"','초들물','끝날물','tgBite'])if(!s.includes(k))fail('물때 그래프·최근 입질 구성 빠짐: '+k);
if(!/#fishRecentAll\{[^}]*min-height:48px/.test(s))fail('전체 기록 보기 단추가 48 미만');
// 5) 진동 목록 연결
if(!/const HAP_TAP='/.test(s))fail('HAP_TAP 없음');
console.log(`알림 ${n}곳 검사, 실패 ${bad}`);process.exit(bad?1:0);
