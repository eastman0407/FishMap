"""화면 명세 자동 생성기.
화면마다 폰 화면 그림(번호표 포함)과 요소 목록(이름·아이콘·핸들러에서 읽은 진동/문구)을 만든다.
실행: PYTHONUTF8=1 python docs/명세/make_spec.py [화면코드 ...]
Chrome 경로는 환경변수 QA_CHROME 으로 바꿀 수 있다. 핸들러 분석은 '코드 직접 호출' 기준이라
함수 안에서 일어나는 진동·문구는 못 잡는다 → 명세에 '자동 추출'로 표시하고 사람이 확인한다."""
import os, sys, json, html, pathlib, subprocess, threading, functools, datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "명세"
ASSETS = ROOT / "app/src/main/assets"
SRC = None  # main()에서 로컬 서버 주소로 채운다(file://에서는 자료 파일을 못 읽어 장소 고르기가 안 된다)
MOCK = None  # 가짜 예보 서버(test/mock_roms_real.js)
CHROME = os.environ.get("QA_CHROME", "C:/Program Files/Google/Chrome/Application/chrome.exe")

TAB = lambda t: ("click", f"[data-main-tab={t}]")
VIEW = ("js", "map.setView([34.845,128.433],11,{animate:false})")
MAPTAP = ("tap", 195, 420)

FLOW_LINKS = {
    "A1": ["흐름_1_유속"], "A2": ["흐름_1_유속"],
    "B1": ["흐름_1_유속", "흐름_5_따라가기"],
    "B4": ["흐름_2_그래프"], "B5": ["흐름_2_그래프"],
    "C1": ["흐름_3_낚시", "흐름_4_기록"], "C2": ["흐름_3_낚시", "흐름_4_기록"],
    "D1": ["흐름_4_기록"],
}

BRIDGE = r"""window.AndroidBridge={_p:{dataKey:'K'},getPref(k){return this._p[k]||''},setPref(k,v){this._p[k]=v},dropCache(){},clearCache(){},shareText(t){window.__shared=t},
 httpGet(url,id,m){const reply=(c,b)=>setTimeout(()=>window.__nativeCb(id,c,b),3);
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));
  fetch(url.replace('https://apis.data.go.kr/1192136/roms/GetRomsApiService','__MOCK__/roms')).then(r=>r.text().then(t=>reply(r.status,t)));}};"""
# 조석예보(고·저조) 가짜 응답 — 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm (test/qa_tidechip.py와 같은 모양). tide=True 인 화면에만 쓴다.
TIDE_MOCK = r"""if(url.includes('tideFcstHghLw')){const q=new URL(url).searchParams;
    if(q.get('obsCode')!=='DT_0061')return reply(200,JSON.stringify({response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'}}}));
    const rd=q.get('reqDate'),y=+rd.slice(0,4),m=+rd.slice(4,6)-1,d=+rd.slice(6,8),day0=Date.UTC(y,m,d)-9*3600e3,P=12.42*3600e3,items=[],p2=v=>String(v).padStart(2,'0');
    for(let k=-6;k<=6;k++)for(const hi of [true,false]){const t=window.__HI0+k*P+(hi?0:P/2); if(t<day0||t>=day0+86400e3)continue;
      const dt=new Date(t+9*3600e3),pm=dt.getUTCHours()>=12;
      items.push({obsvtrNm:'삼천포',lot:'128.0700',lat:'34.9250',predcDt:`${dt.getUTCFullYear()}-${p2(dt.getUTCMonth()+1)}-${p2(dt.getUTCDate())} ${p2(dt.getUTCHours())}:${p2(dt.getUTCMinutes())}`,
        predcTdlvVl:(hi?280:20).toFixed(1),extrSe:String(hi?(pm?3:1):(pm?4:2))});}
    items.sort((a,b)=>a.predcDt<b.predcDt?-1:1); const n=+q.get('numOfRows')||10;
    return reply(200,JSON.stringify({response:{header:{resultCode:'00',resultMsg:'NORMAL_SERVICE'},body:{items:{item:items.slice(0,n)},totalCount:items.length}}}));}
  """
TIDE_HI0 = "window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();"
# 샘플 기록·사진(정상 그림용). 실제 기록이 아니라 그림을 채우려는 가짜 값이다.
SEED_LOG = r"""(()=>{const n=Date.now(),d=864e5,mk=(k,fish,sp,ph,mul,i)=>({t:n-k*d-i*3600e3,lat:34.925,lng:128.07,name:'삼천포항',ld:10,mul,phase:ph,st:'삼천포',rg:2.6,sp,dir:'동',wind:3.2,wdir:'남',fish,memo:'기록',wt:16.3,wav:null,sky:'',rain:null,sc:null,scs:'',src:'manual'});
localStorage.setItem('fishmap.log.v1',JSON.stringify([mk(1,'감성돔',0.3,'들물','2물',2),mk(3,'볼락',0.2,'날물','4물',5),mk(5,'감성돔',0.5,'들물','6물',1),mk(8,'학공치',0.1,'만조 무렵','9물',3),mk(12,'볼락',0.4,'날물','13물',4)]));
const svg='data:image/svg+xml;utf8,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="180"><rect width="240" height="180" fill="#5b8db8"/><rect y="110" width="240" height="70" fill="#2f5f86"/><circle cx="180" cy="50" r="22" fill="#f3d27a"/></svg>');
const L=JSON.parse(localStorage.getItem('fishmap.log.v1'));const ph={};ph[L[0].t]=svg;localStorage.setItem('fishmap.logph.v1',JSON.stringify(ph));})();"""
PICK = [("click", "#todayChoose"), ("js", "document.querySelectorAll('#todayPlacePanel summary').forEach(s=>s.click())"), ("js", "[...document.querySelectorAll('#todayPlacePanel button')].find(b=>b.innerText.includes('삼천포항')).click()"), ("wait", 6000)]
GALCHI_SPOT = [TAB("map"), ("js", "document.querySelector('#q').value='구미동방파제'; document.querySelector('#sform').requestSubmit()"), ("click", "#results [data-spot=namhae-gumidong]")]
SPECIES_SEARCH = [TAB("map"), ("js", "document.querySelector('#q').value='풀치'; document.querySelector('#sform').requestSubmit()")]

import tree as TREEMOD

SCREENS = [
    dict(code="A1", name="오늘 (장소 없음)", pre=[], root="#todayPage", mode="page"),
    dict(code="A6", name="장소 고르기", pre=[("click", "#todayChoose")], root="#todayPlacePanel", mode="panel"),
    dict(code="A2", name="오늘 (자리를 정한 뒤)", fc=True, pre=PICK, root="#todayPage", mode="page"),
    dict(code="A5", name="이번 주 보기", fc=True, tide=True, pre=PICK + [("click", "#todayWeek"), ("wait", 5000)], root="#weekPanel", mode="panel", note="맨 아래 '바람·파도 10일' 표(.ocBox)는 누르는 것이 없어 카드에 없다. 오전 6–12시·오후 12–18시·밤 18–24시마다 앞바다에서 가장 센 바람(m/s)과 가장 높은 파도(m)를 적는다. 색은 보이는 숫자로 정한다: 바람 14m/s·파도 3m부터 빨강, 9m/s·1.5m부터 노랑, 나머지 초록, 값이 하나라도 빠졌고 거칠지 않으면 색 없음. 예보는 NOAA GFS를 라즈베리파이 서버(/ocean/point)가 받아 나눠 준다. 해안 자리의 바람은 파도와 같은 바다 칸에서 읽는다. 받은 표는 폰에 남아 통신이 끊겨도 보이고, 하루가 넘으면 '하루 넘게 지난 예보예요', 사흘이 넘으면 숨긴다. 파도가 0.05m보다 낮으면 0.0m 대신 \'잔잔\'이다. 밤낚시(붉은) 화면은 색이 지워지므로 거칠수록 칸이 밝다. 못 받았거나 지난 표를 보이는 동안은 1분마다, 통신이 돌아오면 바로 다시 받는다. 고른 날에는 돌풍과 너울(높이·간격)도 적는다. 고른 날의 바람·파도 칸은 기상청 예보(항구 쪽)이고 그 위에 앞바다 값을 표와 같은 색 칩으로 붙인다. 기상청 예보 기간 밖이면 칩 대신 칸에 \'앞바다\' 값을 적는다. \'점수 높은 날\'은 고른 날 카드 바로 아래, 표보다 위에 둔다. \'점수 높은 날\' 줄에는 그 승부시간의 앞바다 바람·파도를 같은 색으로 붙이며 점수에는 넣지 않는다. 그림의 바람·파도는 찍은 날의 실제 예보다."),
    dict(code="A7", name="출조 도우미 (오늘에서)", fc=True, pre=PICK + [("click", "#todayPlan")], root="#planPanel", mode="panel"),
    dict(code="C1", name="낚시 중", fc=True, pre=PICK + [("click", "#fishStart"), ("wait", 1500), ("click", "#fishBite"), ("wait", 900)], root="#fishPage", mode="page"),
    dict(code="C2", name="밤낚시 (빨간 화면)", fc=True, pre=PICK + [("click", "#fishStart"), ("wait", 1500), ("click", "#fishRed"), ("wait", 800), ("js", "document.querySelector('#fishTorch').hidden=false")], root="#fishPage", mode="page", note="손전등 단추(#fishTorch)는 폰이 손전등을 쓸 수 있을 때만 보인다. 브라우저에는 없어 숨김을 풀어서 찍었다.", nonormal="손전등 단추는 폰이 손전등을 쓸 수 있을 때만 보이고 브라우저에는 손전등이 없어 정상 모습을 만들 수 없다. 켜고 끄는 모습은 실기기 확인 필요."),
    dict(code="E1", name="처음 안내", fc=True, pre=[TAB("map")], root="#onb", mode="page"),
    dict(code="C4", name="물 차오름 큰 경고", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#riseWarn').hidden=false")], root="#riseWarn", mode="page", note="경고가 뜨는 조건(해안 조위 예보로 잠김 예상)을 만들 수 없어 숨김을 풀어서 찍었다. 안의 시각·거리 글자는 값이 채워지기 전의 틀이다.", normal=dict(pre=[TAB("map"), ("js", "document.querySelector('#onb').style.display='none'"), ("js", "(()=>{document.querySelector('#riseMin').textContent='약 24';document.querySelector('#riseTide').innerHTML='🌊 지금 물높이 <b>1.6m</b> 들어오는 중 · 만조 <b>14:20</b>';document.querySelector('#riseShore').innerHTML='🧭 가장 가까운 뭍까지 <b>약 40m · 북쪽</b>';document.querySelector('#riseEst').textContent='ℹ️ 삼천포 조위 예보로 계산한 추정이에요. 실제 물이 더 빨리 찰 수 있어요.';document.querySelector('#riseWarn').hidden=false})()")], label="샘플 값을 넣은 모습 — 실제 계산 결과가 아님")),
    dict(code="C5", name="물 차오름 경고 띠", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#riseBand').hidden=false")], root="#riseBand", mode="page", note="경고 띠도 숨김을 풀어서 찍었다. 알약(#risePill)은 같은 경고를 접은 모양이다.", normal=dict(pre=[TAB("map"), ("js", "document.querySelector('#onb').style.display='none'"), ("js", "(()=>{document.querySelector('#riseBandT').textContent='잠기기 24분 전';document.querySelector('#riseBandS').textContent='가까운 뭍 40m · 북쪽 · 만조 14:20';document.querySelector('#riseBand').hidden=false})()")], label="샘플 값을 넣은 모습 — 실제 계산 결과가 아님")),
    dict(code="A4", name="오늘 조석 창", fc=True, pre=PICK + [("js", "document.querySelector('#tidePanel').classList.add('show')")], root="#tidePanel", mode="panel", note="조석 자료를 가짜 서버가 주지 않아 창 틀만 열었다. 목록 줄(만조·간조 시각)은 자료가 있을 때 채워진다.", normal=dict(pre=PICK + [("click", "#todayTide"), ("wait", 800)], tide=True, label="정상 — 조석 자료가 와서 만조·간조 목록이 찬 모습")),
    dict(code="B9", name="두 자리 비교 창", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#comparePanel').classList.add('show')")], root="#comparePanel", mode="panel", note="비교할 두 자리가 없어 창 틀만 열었다. 두 자리가 5km 안(같은 구역)이면 예보 시각·유속·조석·승부 시간과 추천 점수, 항목별 5단계 말(아주 좋음~나쁨, 방파제·항구 자리의 암초 줄은 '해당 없음', 숫자·가중치는 안 보임)을 A·B 나란히 보이고 맨 아래에 한 줄 결론을 쓴다. 5km를 넘으면 점수를 견주지 않고 '물때·물골: 구역이 달라 견줄 수 없어요'와 실제 값만 보인다(물때·물골은 같은 구역 안의 상대 비교라서). 표는 스크린리더가 '항목, A, B' 순으로 읽도록 table·row·columnheader·rowheader·cell 역할을 붙였다.", normal=dict(pre=PICK + [TAB("map"), ("wait", 1500), MAPTAP, ("wait", 1200), ("click", "#fcGraph"), ("wait", 1500), ("click", "#compareAdd"), ("wait", 800), ("click", "#closeInfo"), ("wait", 800), ("tap", 120, 300), ("wait", 1500), ("click", "#fcGraph"), ("wait", 1200), ("click", "#compareAdd"), ("wait", 4000)], tide=True, short=True, label="정상 — 삼천포항과 사천 동서동 앞바다를 담아 같은 시각 값을 견준 모습")),
    dict(code="F29", name="입질 기록 위치 묻기", fc=True, geo=True, pre=[TAB("map"), ("click", "#locBtn"), ("wait", 2500), ("click", "#fcClose"), ("wait", 500), ("tap", 195, 520), ("wait", 1200), ("click", "#biteFab"), ("wait", 800)], root="#biteAsk", mode="page", note="내 위치를 서울로 가짜로 정하고 멀리 있는 자리를 찍은 뒤 입질을 누르면 뜨는 창."),
    dict(code="F17", name="입질 기록 완료 알림", fc=True, geo=True, pre=[TAB("map"), ("click", "#locBtn"), ("wait", 2500), ("click", "#biteFab"), ("wait", 700)], root="#toast", mode="page", note="내 위치에서 입질을 눌러 저장한 직후 아래에 잠깐 뜨는 알림(기록 보기 단추 포함)."),
    dict(code="F18", name="지도 기록 카드", fc=True, pre=[TAB("map"), ("js", "(()=>{const c=document.querySelector('#recCard');c.hidden=false;if(!c.innerHTML)c.innerHTML='<div class=\\'rcHead\\'><div class=\\'rcName\\'><h2 id=\\'recCardTitle\\'>잡은 기록</h2></div><button class=\\'btn rcClose\\' aria-label=\\'닫기\\'>✕</button></div><button class=\\'btn rcGo\\'>기록에서 보기</button>'})()")], root="#recCard", mode="page", note="지도의 잡은 기록 표시를 누르면 뜬다. 누른 표시의 반대쪽에 뜨고 ×나 지도를 눌러 닫는다."),
    dict(code="D2", name="기록 남기기 (사진 창)", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#photoPanel').classList.add('show')"), ("js", "(()=>{const b=document.querySelector('#photoBack');if(b){let e=b;while(e&&e.id!=='photoPanel'){e.hidden=false;e.style.display='';e=e.parentElement}}})()")], root="#photoPanel", mode="panel", note="기록 탭·지도의 사진 넣기 단추(#photoAdd·#photoAdd2)로 여는 창. 사진 없이 넣기(A안) 단추 포함."),
    dict(code="B11", name="길 안내 앱 선택", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#navDlg').showModal()")], root="#navDlg", mode="page", note="자리 카드의 길 안내 단추로 여는 대화상자."),
    dict(code="B12", name="포인트(낚시 자리) 창", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#pointDlg').showModal()"), ("js", "(()=>{const b=document.querySelector('#pointRemove');if(b){b.hidden=false;b.style.display=''}})()")], root="#pointDlg", mode="page", note="지도에서 포인트를 추가·고칠 때 여는 대화상자. 값은 비어 있는 상태."),
    dict(code="C3", name="낚시 화면 (시작 전, 열쇠 카드)", fc=True, pre=PICK + [("js", "(()=>{document.querySelector('#fishPage').hidden=false;document.querySelector('#todayPage').hidden=true;const k=document.querySelector('#fishKey');if(k)k.hidden=false})()")], root="#fishPage", mode="page", note="'키 넣기' 단추가 있는 카드는 예보 열쇠가 없을 때만 보여 숨김을 풀어서 찍었다.", normal=dict(pre=PICK + [("click", "#fishStart"), ("wait", 1800)], tide=True, label="정상 — 예보 열쇠가 있고 낚시를 시작한 모습")),
    dict(code="C7", name="쉬어간 날 창", fc=True, pre=PICK + [("js", "document.querySelector('#restPanel').classList.add('show')")], root="#restPanel", mode="panel", note="낚시를 10분 넘게 하고 입질 기록 없이 끝내기를 누르면 뜨는 창. 여기서는 창 틀만 열었다.", nonormal="칩 목록은 끝내기를 눌렀을 때 채워진다. 값이 찬 모습은 C7_폰.png."),
    dict(code="C6", name="낚시 중 화면으로 돌아가기 띠", fc=True, pre=PICK + [("js", "(()=>{const b=document.querySelector('#fishResume');b.hidden=false;const w=document.createElement('div');w.id='fishResumeBox';w.style.cssText='position:fixed;left:0;right:0;bottom:0;height:60px;z-index:99998';document.body.appendChild(w);w.appendChild(b);b.style.position='absolute';b.style.inset='auto 0 0 0'})()")], root="#fishResumeBox", mode="page", note="낚시를 시작한 뒤 오늘·지도 등 다른 화면으로 나가면 아래에 뜨는 띠.", normal=dict(pre=PICK + [("click", "#fishStart"), ("wait", 1800)] + [TAB("today"), ("wait", 800)], tide=True, label="정상 — 낚시 중에 오늘 탭으로 나간 모습(아래 띠)")),
    dict(code="P3", name="설정 안쪽 (키·백업·옮기기·문제 해결)", fc=True, seed="window.__ACCT={url:'https://acct.test',key:'anon',providers:['google','kakao'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'};", pre=[TAB("map"), ("js", "document.querySelector('#setBtn').click()"), ("js", "(()=>{document.querySelectorAll('#setPanel details').forEach(d=>d.open=true);const s=(q,v)=>{const e=document.querySelector(q);if(e)e.style.display=v};s('#bakBox','block');s('#xferBox','block');const c=document.querySelector('#bakChoices');if(c)c.hidden=false;})()")], root="#setPanel", mode="panel", note="설정 창의 묶음 4개와 '고급·개발용'을 모두 열고, 백업 가져오기 상자·설정 옮기기 상자·합치기/교체 선택 줄의 숨김을 풀어서 찍었다. 위쪽 15칸은 P2 설정 참고.", nonormal="묶음을 모두 연 그림 하나뿐이다. 평소(묶음이 접힌) 모습은 P2 설정 그림을 보라. 키는 가짜 값이라 실제 연결 시험·백업·옮기기 결과는 실기기 확인 필요."),
    dict(code="E9", name="회원 로그인", fc=True, seed="window.__ACCT={url:'https://acct.test',key:'anon',providers:['google','kakao'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'};", pre=[TAB("map"), ("js", "document.querySelector('#setBtn').click()"), ("wait", 600), ("click", "#acctEntry")], root="#acctPanel", mode="panel", note="설정 맨 위 '내 계정'에서 연다. 그림은 시험용 값을 넣어 찍었고 네이버는 서버에 등록한 뒤에 켠다.", nonormal="실제 계정으로 로그인해야 이어지는 화면이라 시험용 값으로 찍었다."),
    dict(code="E10", name="내 계정", fc=True, seed="window.__ACCT={url:'https://acct.test',key:'anon',providers:['google','kakao'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'};window.AndroidBridge._p.acct=JSON.stringify({at:'a',rt:'r',exp:9e12,uid:'u',name:'홍길동',via:'kakao',ok:1});", pre=[TAB("map"), ("js", "document.querySelector('#setBtn').click()"), ("wait", 600), ("click", "#acctEntry")], root="#acctPanel", mode="panel", note="로그인한 뒤. 이름은 예시.", nonormal="실제 계정으로 로그인해야 이어지는 화면이라 시험용 값으로 찍었다."),
    dict(code="E11", name="가입 동의", fc=True, seed="window.__ACCT={url:'https://acct.test',key:'anon',providers:['google','kakao'],terms:'https://acct.test/terms',privacy:'https://acct.test/privacy'};window.AndroidBridge._p.acct=JSON.stringify({at:'a',rt:'r',exp:9e12,uid:'u',name:'홍길동',via:'kakao',ask:true});", pre=[TAB("map"), ("js", "document.querySelector('#setBtn').click()"), ("wait", 600), ("click", "#acctEntry")], root="#acctPanel", mode="panel", note="처음 로그인한 직후. 세 항목에 모두 동의해야 저장이 시작된다.", nonormal="실제 계정으로 로그인해야 이어지는 화면이라 시험용 값으로 찍었다."),
    dict(code="E8", name="설정 옮겨 오기 묻기", fc=True, pre=[TAB("map"), ("js", "(()=>{document.querySelector('#xferMsg').textContent='옮겨 올 것: 공공데이터 키 · ★ 저장한 자리 3곳 / 이 브라우저에 저장할까요? (링크 남은 기간 7일)';document.querySelector('#xferAsk').style.display='flex'})()")], root="#xferAsk", mode="page", note="설정 옮기기 링크로 앱을 열면 뜨는 확인 창. 안의 글은 코드가 채우는 문장의 틀이다.", nonormal="설정 옮기기 링크를 열어야 뜨는 창이라 브라우저에서는 샘플 문장을 넣은 모습만 만들 수 있다(위 그림). 실제 링크로 열기는 실기기 확인 필요."),
    dict(code="B2", name="지도 (숨은 단추가 다 보일 때)", fc=True, pre=[TAB("map"), ("js", "(()=>{['.zoomb','#backToday','#timeBack','#mapWxWarning','#torchBtn','#nowBtn'].forEach(q=>{const e=document.querySelector(q);if(e)e.hidden=false});document.querySelector('#backToday').classList.add('show');const o=document.querySelector('#onb');if(o)o.style.display='none'})()")], root=".app", mode="page", note="확대·축소(설정에서 켤 때), 오늘로 돌아가기(날짜를 옮겼을 때), 자리 보기(다른 곳을 볼 때), 파고·비 경고 보기(경고가 있을 때), 손전등(폰이 지원할 때)은 평소 숨어 있어 숨김을 풀어서 찍었다.", normal=dict(pre=PICK + [TAB("map"), ("js", "document.querySelector('#onb').style.display='none'"), ("wait", 1500), MAPTAP, ("wait", 1500), ("js", "(()=>{const s=document.querySelector('#slider');s.value=840;s.dispatchEvent(new Event('input'))})()"), ("drag", 200, 300, 200, 200), ("wait", 1500)], label="정상 — 자리를 고르고 시간을 14:00으로 옮기고 지도를 밀었을 때")),
    dict(code="A8", name="오늘 (안내·열쇠 카드가 다 보일 때)", fc=True, pre=PICK + [("js", "(()=>{['#todayNearby','#todayAlert','#todayWinScore','#todayWxWarning'].forEach(q=>{let e=document.querySelector(q);while(e&&e.id!=='todayPage'){e.hidden=false;e=e.parentElement}})})()")], root="#todayPage", mode="page", note="근처 안내·키 넣기·낚시 중 화면으로 돌아가기·추천 점수 근거는 조건이 맞을 때만 보여 숨김을 풀어서 찍었다.", normal=dict(pre=PICK, tide=True, label="정상 — 장소를 정하고 조석 자료가 온 모습")),
    dict(code="A9", name="추천 점수 근거 펼침", fc=True, pre=PICK + [("js", "(()=>{let e=document.querySelector('#todayWinScore');while(e&&e.id!=='todayPage'){e.hidden=false;e=e.parentElement}})()"), ("click", "#todayWinScore"), ("wait", 600)], root="#todayScoreBox", mode="page", note="'추천 점수' 딱지를 누르면 점수의 근거 줄이 펼쳐진다. 자리가 방파제·항구(전국 항구·방파제 점이 200m 안)이면 암초 줄은 '해당 없음'(점수 버전 3). 항목마다 숫자 대신 5단계 말(아주 좋음·좋음·보통·아쉬움·나쁨, 만점 대비 80/60/40/20% 경계는 화면에 안 씀)로 보이고, 파고 2.5m 이상·바람 10m/s 이상이면 점수를 44점(약함) 이하로 제한하고 '위험한 날씨라 점수를 낮게 제한했어요'를 덧붙인다(원점수·제한값은 안 보임). 칩 글자색은 색 토큰(어두운 테마의 '나쁨'은 밝은 빨강 --lvl-bad, 대비 4.5:1 이상)이고 단계 말이 함께 있어 색에만 의존하지 않는다. 예보 값이 있어야 줄이 채워진다.", tide=True),
    dict(code="B13", name="낚시 안내 창", fc=True, pre=GALCHI_SPOT, root="#fishingPanel", mode="panel", note="지도 핀 또는 자리 검색 결과로 연다. 노려볼 어종 중 카드 자료가 있는 칩을 누르면 어종 카드가 열린다. 앞·뒤 단추는 과거 조과의 달을 바꾼다."),
    dict(code="B14", name="어종 카드", fc=True, pre=GALCHI_SPOT + [("click", "#fishingTargets .speciesChip")], root="#speciesSheet", mode="panel", short=True, note="제목 위 사진은 비율에 맞춰 자리를 잡고 높이는 폭의 75%까지로 제한한다. 사진을 0.5초 누르거나 ⓘ를 한 번 누르면 원본으로 연결되는 출처 띠가 뜬다. 길게 누르기 전 8px 넘게 움직이거나 손을 떼면 취소한다. 띠는 손을 뗀 뒤 3초간 보인다. 카드 맨 아래에는 사진 출처를 항상 표시한다. 24px 제목 아래에 ‘다른 이름 · …’을 표시한다. 제철·입질·자리·채비 순으로 왼쪽에 라벨, 오른쪽에 두 문장을 놓는다. 첫 문장은 16px 굵게, 둘째는 4px 아래에 13px 보조색으로 표시한다. 글씨 130%부터 라벨을 문장 위에 놓는다. 닫으면 열었던 칩이나 검색 결과에 초점이 돌아간다."),
    dict(code="B15", name="어종 검색 결과", fc=True, pre=SPECIES_SEARCH, root=".search", mode="page", note="검색창에서 '풀치'처럼 별칭을 입력하고 검색하면 '어종 카드'가 낚시 자리보다 위에 나온다."),
    dict(code="B16", name="어종 도감 입구", fc=True, pre=[TAB("map"), ("click", "#onbX"), ("js", "document.querySelector('#q').focus()")], root=".search", mode="page", note="빈 검색창에 초점을 두면 저장한 자리와 주요 낚시 자리 위에 도감 칩 9개가 자료 순서대로 나타난다. 칩을 누르면 어종 카드를 열고, 닫으면 칩에 초점이 돌아간다. 입력이 시작되거나 자료를 읽지 못하면 도감 묶음이 보이지 않는다."),
    dict(code="D3", name="기록 (패턴·통계·핀 보기가 보일 때)", fc=True, pre=[TAB("record"), ("js", "(()=>{['#logSumCard','#logHead','#statFlt','#fishFlt','#logListRow','#logInsight','#logPinRow'].forEach(q=>{const e=document.querySelector(q);if(e){e.hidden=false;e.style.display=''}});})()")], root="#recordPage", mode="page", note="기록이 쌓였을 때 나오는 '내 입질 패턴·기록 통계' 탭은 숨김을 풀어서 찍었다.", normal=dict(pre=[TAB("record"), ("wait", 600)], seed=SEED_LOG, label="정상 — 기록이 5건 쌓인 모습(샘플 기록)")),
    dict(code="D4", name="기록 옮기기·저장 창", fc=True, pre=[TAB("record"), ("js", "document.querySelector('#movePanel').classList.add('show')"), ("js", "['#logCsv','#logUndoImp'].forEach(q=>{const e=document.querySelector(q);if(e){e.hidden=false;e.style.display=''}})")], root="#movePanel", mode="panel", note="기록 탭의 '데이터 옮기기'로 여는 창.", normal=dict(pre=[TAB("record"), ("click", "#dataMove"), ("wait", 800)], seed=SEED_LOG, label="정상 — 기록이 있을 때 옮기기 창(샘플 기록)")),
    dict(code="D5", name="어종 고르기 창", fc=True, pre=[TAB("record"), ("js", "document.querySelector('#fishPick').classList.add('show')"), ("js", "['#fpFoot','#fpClear'].forEach(q=>{const e=document.querySelector(q);if(e)e.hidden=false});document.querySelector('#fpApply').textContent='적용'")], root="#fishPick", mode="panel", note="기록·목록 필터에서 어종을 고를 때 여는 창."),
    dict(code="D6", name="사진 보기 창", fc=True, pre=[TAB("record"), ("js", "document.querySelector('#phView').classList.add('show')")], root="#phView", mode="panel", note="기록의 사진을 눌러 크게 보는 창. 사진은 비어 있는 틀이다.", normal=dict(pre=[TAB("record"), ("wait", 600), ("js", "document.querySelector('[data-ph]').click()"), ("wait", 600)], seed=SEED_LOG, label="정상 — 사진 기록을 눌러 크게 본 모습(샘플 그림)")),
    dict(code="B1", name="지도", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#onb').style.display='none';document.querySelector('#todayPlacePanel').classList.remove('show')")], root=".app", mode="page", note="'바람 지도'를 켜면 바다에 바람 세기를 색으로 깔고 화살표와 숫자(바람 m/s)를 적으며, 왼쪽 아래 유속 색 설명 밑에 바람 색 설명(0·5·10·15·20+ m/s)을 붙인다. 누르는 것은 아니라 카드에 없다. 유속 흐름선은 그대로 위에 그린다."),
    dict(code="B7", name="범례 펼침", fc=True, pre=[TAB("map"), ("js", "document.querySelector('#onb').style.display='none'"), ("click", "#legendToggle"), ("wait", 600)], root=".legend", mode="page", note="범례를 누르면 색 띠 아래에 설명이 펼쳐진다."),
    dict(code="B3", name="지도 보기", fc=True, pre=[TAB("map"), ("click", "#layersBtn")], root="#layerPanel", mode="panel"),
    dict(code="B4", name="자리 카드", fc=True, pre=[TAB("map"), MAPTAP], root="#fCard", mode="page"),
    dict(code="B5", name="자리 상세", fc=True, pre=[TAB("map"), MAPTAP, ("click", "#fcGraph")], root="#info", mode="page"),
    dict(code="B10", name="저장한 자리", fc=True, pre=[TAB("map"), ("click", "#mapFavBtn"), ("js", "(()=>{const b=document.querySelector('#favImportBox');if(b)b.style.display='block'})()")], root="#favPanel", mode="panel"),
    dict(code="B6", name="자리 추천", fc=True, pre=[TAB("map"), ("click", "#planBtn"), ("js", "(()=>{const e=document.querySelector('#recShow');if(e)e.style.display='';let r=document.querySelector('#recRad');while(r&&r.id!=='planPanel'){r.hidden=false;if(r.style.display==='none')r.style.display='';r=r.parentElement}})()")], root="#planPanel", mode="panel"),
    dict(code="D1", name="기록", pre=[TAB("record")], root="#recordPage", mode="page"),
]

INIT = """(()=>{const o=EventTarget.prototype.addEventListener;
EventTarget.prototype.addEventListener=function(t,f,op){try{if(typeof f==='function'&&this.nodeType===1){(this.__L=this.__L||[]).push([t,f.toString().slice(0,1500)]);}}catch(e){}return o.call(this,t,f,op);};})();"""

EXTRACT = r"""(root)=>{
const R=document.querySelector(root); if(!R) return [];
const KW=new Set(['if','for','while','switch','catch','function','return','typeof','await','async','new','setTimeout','$','pref','setPref','Number','String','Math','parseInt','parseFloat','JSON','isFinite','Array','Object']);
const visible=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>4&&r.height>4&&s.visibility!=='hidden'&&s.display!=='none'&&e.closest('[hidden]')==null;};
const els=[...R.querySelectorAll('button,a[href],input,select,textarea,summary,[role=button],[role=tab],[onclick]')].filter(visible);
const seen=new Set();const out=[];
for(const e of els){
  const lab=(e.getAttribute('aria-label')||e.title||e.innerText||e.placeholder||'').trim().replace(/\s+/g,' ').slice(0,40);
  const ic=e.querySelector('[data-chart-icon]');const icon=(e.dataset&&e.dataset.chartIcon)||(ic&&ic.dataset.chartIcon)||(e.querySelector('svg')?'svg':'');
  const srcs=[];if(typeof e.onclick==='function')srcs.push(e.onclick.toString().slice(0,1500));
  for(const [t,s] of (e.__L||[]))if(/click|change|input|pointer|touch/.test(t))srcs.push(s);
  const code=srcs.join('\n');
  const hap=[...code.matchAll(/haptic\(\s*['"`](\w+)['"`]?/g)].map(m=>m[1]);
  const toast=[...code.matchAll(/toast\(\s*([`'"])([\s\S]*?)\1/g)].map(m=>m[2].replace(/\s+/g,' ').slice(0,80));
  const calls=[...new Set([...code.matchAll(/\b([A-Za-z_][A-Za-z0-9_]{3,})\(/g)].map(m=>m[1]).filter(n=>!KW.has(n)&&n!=='haptic'&&n!=='toast'&&n!=='stopPropagation'&&n!=='preventDefault'))].slice(0,6);
  const key=(e.id||'')+'|'+lab+'|'+e.tagName;if(seen.has(key))continue;seen.add(key);
  const r=e.getBoundingClientRect();
  out.push({id:e.id||'',tag:e.tagName.toLowerCase(),type:e.type||'',label:lab,icon,hap,toast,calls,hasCode:!!code,x:r.left,y:r.top,w:r.width,h:r.height});
}
return out;}"""

BADGE = r"""([items,code])=>{document.querySelectorAll('.nobadge').forEach(x=>x.remove());
items.forEach((it,i)=>{const b=document.createElement('div');b.className='nobadge';b.textContent=code+'-'+(i+1);
b.style.cssText='position:fixed;z-index:99999;left:'+Math.max(0,it.x-2)+'px;top:'+Math.max(0,it.y-9)+'px;background:#d6336c;color:#fff;font:700 11px/1 sans-serif;padding:3px 5px;border-radius:6px;pointer-events:none';document.body.appendChild(b);});}"""


def run_pre(pg, pre):
    for a in pre:
        if a[0] == "click":
            pg.evaluate("s=>{const e=document.querySelector(s); if(e) e.click();}", a[1])
        elif a[0] == "wait":
            pg.wait_for_timeout(a[1])
        elif a[0] == "js":
            pg.evaluate(a[1])
        elif a[0] == "drag":
            pg.mouse.move(a[1], a[2]); pg.mouse.down(); pg.mouse.move(a[3], a[4], steps=12); pg.mouse.up()
        elif a[0] == "tap":
            pg.mouse.click(a[1], a[2])
        pg.wait_for_timeout(900)


def shoot(b, sc, dev, normal=False):
    if normal:
        sc = {**sc, **{k: v for k, v in sc["normal"].items() if k in ("pre", "tide", "fc", "geo", "seed", "short")}}
    vw, vh, scale, tall = (390, 844, 2, 3000) if dev == "폰" else (1280, 800, 1, 2600)
    kw = dict(viewport={"width": vw, "height": tall if sc["mode"] == "panel" and not sc.get("short") else vh}, device_scale_factor=scale)
    if sc.get("geo"):  # 내 위치를 서울 쪽으로 가짜로 정해 '찍은 자리와 멀다'는 상황을 만든다
        kw.update(geolocation={"latitude": 37.5, "longitude": 127.0}, permissions=["geolocation"])
    pg = b.new_context(**kw).new_page()
    pg.add_init_script(INIT)
    if sc.get("fc"):
        pg.clock.set_fixed_time(datetime.datetime.now().replace(hour=10, minute=0, second=0, microsecond=0))
        br = BRIDGE.replace("__MOCK__", MOCK)
        if sc.get("tide"):
            br = TIDE_HI0 + br.replace("  if(!url.includes('/roms/'))", "  " + TIDE_MOCK + "if(!url.includes('/roms/'))", 1)
        pg.add_init_script(br)
    if sc.get("seed"):
        pg.add_init_script(sc["seed"])
    pg.goto(SRC); pg.wait_for_timeout(2500)
    run_pre(pg, sc["pre"]); pg.wait_for_timeout(500)
    items = pg.evaluate(EXTRACT, sc["root"])
    items = [i for i in items if i["w"] < vw * 0.99 or i["tag"] != "div"]
    name = f"{sc['code']}_{'정상_' if normal else ''}{dev}.png"
    if not normal:
        pg.evaluate(BADGE, [items, sc["code"]])
    if sc["mode"] == "panel":
        try:
            pg.locator(sc["root"] + " .pbox").screenshot(path=str(OUT / name), timeout=8000)
        except Exception as ex:  # 창이 안 열렸으면 화면 전체를 찍어 무엇이 막혔는지 보이게 한다
            bb = pg.evaluate("(r)=>{const e=document.querySelector(r+' .pbox');if(!e)return null;const b=e.getBoundingClientRect();return b.width>10&&b.height>10?{x:b.x,y:b.y,width:b.width,height:b.height}:null}", sc["root"])
            if bb:  # 움직임 때문에 요소 찍기가 시간 초과면, 같은 자리를 잘라서 찍는다
                pg.screenshot(path=str(OUT / name), clip=bb)
            else:
                print("  ⚠ 창을 못 찾아 전체 화면으로 찍음:", sc["code"], str(ex)[:60])
                pg.screenshot(path=str(OUT / name))
        pg.evaluate("document.querySelectorAll('.nobadge').forEach(x=>x.remove())")
    else:
        pg.screenshot(path=str(OUT / name))
    pg.close()
    return items, name


import re
_SRC = None
_FN = {}


def fn_index():
    """index.html 에서 이름 있는 함수 본문을 모은다(괄호 맞추기). 한 줄짜리 화살표 함수는 그 줄만."""
    global _SRC
    if _SRC is None:
        _SRC = (ASSETS / "index.html").read_text(encoding="utf-8")
        for m in re.finditer(r"(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>\s*(\{)?", _SRC):
            name = m.group(1) or m.group(2)
            if name in _FN:
                continue
            if m.group(1) or m.group(3):
                i = m.end() - 1; d = 0; j = i
                while j < len(_SRC) and j - i < 6000:
                    c = _SRC[j]
                    d += c == "{"; d -= c == "}"
                    j += 1
                    if d == 0:
                        break
                _FN[name] = _SRC[i:j]
            else:
                _FN[name] = _SRC[m.end(): _SRC.find("\n", m.end())]
    return _FN


def indirect(calls, depth=2):
    """호출한 함수 본문(최대 depth단계)에서 진동·토스트를 찾는다. '함수 안(간접)' 표시용."""
    fn = fn_index(); hap, toast, seen, front = [], [], set(), list(calls)
    for _ in range(depth):
        nxt = []
        for n in front:
            if n in seen or n not in fn:
                continue
            seen.add(n); b = fn[n]
            hap += re.findall(r"haptic\(\s*['\"`](\w+)", b)
            toast += [t.replace("\n", " ")[:70] for t in re.findall(r"toast\(\s*['\"`]([^'\"`]{2,}?)['\"`]", b)][:3]
            nxt += [c for c in re.findall(r"\b([A-Za-z_$][\w$]{3,})\(", b) if c not in seen][:12]
        front = nxt
    return sorted(set(hap)), list(dict.fromkeys(toast))[:4]


MEASURED = json.loads((OUT / "measured.json").read_text(encoding="utf-8")) if (OUT / "measured.json").exists() else {}
CONFIRMED = json.loads((OUT / "confirmed.json").read_text(encoding="utf-8")) if (OUT / "confirmed.json").exists() else {}


# 가이드 낱말(UX용어와_적용.md) — 화면의 보이는 방식. 코드로 못 읽는 곳은 폰으로 확인.
FORM = {"A1": "Full screen(탭)", "A2": "Full screen(탭)", "A4": "모달 시트", "A5": "모달 시트", "A6": "모달 시트", "A7": "모달 시트 + 윗 탭",
        "B6": "모달 시트 + 윗 탭", "B1": "Full screen + 도구 모음 + FAB", "B3": "모달 시트(레이어)", "B4": "논모달 하단 카드(Peek)",
        "B5": "Expanded 시트", "B9": "모달 시트", "B10": "모달 시트", "C1": "Full screen", "C2": "Full screen(밤낚시 테마)",
        "C4": "Modal dialog(경고)", "C5": "Banner", "E1": "Modal dialog(온보딩)", "F29": "선택 대화상자", "F17": "Toast/Snackbar", "D1": "Full screen(탭)", "C3": "Full screen(탭)", "C6": "Bottom bar(상태 띠)", "B7": "Disclosure(펼침)", "A9": "Disclosure(펼침)", "P3": "모달 시트(설정)", "E8": "선택 대화상자", "B2": "Full screen + 도구 모음", "A8": "Full screen(탭)", "B13": "모달 시트", "D3": "Full screen(탭)", "D4": "모달 시트", "D5": "모달 시트", "D6": "전체 화면 사진 뷰어", "D2": "모달 시트", "B11": "선택 대화상자", "B12": "모달 대화상자"}
GUIDE_INPUT = {"체크 상자": "Checkbox", "선택 상자": "Dropdown", "조절 막대": "Slider", "입력칸": "Text field", "접는 제목": "Accordion"}


def guide_word(code, it, kind):
    if kind in GUIDE_INPUT:
        return GUIDE_INPUT[kind]
    i = (it.get("id") or "")
    if code == "B3" and i.endswith("Btn") and i not in ("layerBtn", "setBtn"):
        return "Switch(켜기·끄기)"
    if code in ("A7", "B6") and kind == "단추" and not i:
        return "Tab / Segmented"
    if i in ("fishBite", "biteFab"):
        return "FAB"
    if i.endswith("Close") or i in ("layerClose", "closeInfo", "fcClose"):
        return "닫기(Icon button)"
    return "Button" if kind == "단추" else ""


def where_html(code):
    w = TREEMOD.lookup(code)
    if not w:
        return ""
    via, anc, grp = w
    path = " > ".join([grp] + [a for a in anc])
    also = TREEMOD.ALSO.get(code)
    return f'<p class="where">📍 위치: {html.escape(path)} · 여는 방법: {html.escape(via)}' + (f" · 도: {html.escape(also)}" if also else "") + "</p>"


def card(code, i, it):
    n = f"{code}-{i+1}"
    name = html.escape(it["label"] or it["id"] or it["tag"])
    kind = {"button": "단추", "a": "링크", "select": "선택 상자", "input": "입력칸" if it["type"] not in ("checkbox", "radio", "range") else {"checkbox": "체크 상자", "radio": "선택 단추", "range": "조절 막대"}[it["type"]], "summary": "접는 제목", "textarea": "입력칸"}.get(it["tag"], "누르는 곳")
    rows = [("종류", kind + (f" · id <code>{it['id']}</code>" if it["id"] else "")), ("아이콘", html.escape(it["icon"]) or "없음")]
    gw = guide_word(code, it, kind.split(" ·")[0])
    if gw:
        rows.append(("가이드 낱말", f"{FORM.get(code, '')} 안의 {gw}" if code in FORM else gw))
    m = MEASURED.get(n)
    if m and "n" in m:  # 실제로 눌러서 잰 값이 있으면 그것을 앞에 둔다(코드를 글로 읽은 추정보다 정확)
        hap = (f'<span class="vib">측정: 진동 요청 {m["n"]}회 ({", ".join(m["kinds"])})</span>' if m["n"] else "측정: 진동 요청 없음")
        rows.append(("진동", hap + " <small>(브라우저에서 탭해 잰 값 — 폰이 실제로 울리는지는 실기기 확인)</small>"))
        rows.append(("문구", ("측정: " + html.escape(m["toast"])) if m["toast"] else "측정: 새로 뜨는 토스트 없음"))
        if it["hasCode"] and it["calls"]:
            rows.append(("호출", ", ".join(f"<code>{html.escape(c)}</code>" for c in it["calls"])))
    elif it["hasCode"]:
        ih, it_ = indirect(it["calls"])
        if it["hap"]:
            hap = "<span class=\"vib\">" + ", ".join(it["hap"]) + "</span>"
        elif ih:
            hap = "<span class=\"vib\">" + ", ".join(ih) + "</span> <small>(부르는 함수 안에서 · 조건에 따라 안 울릴 수 있음)</small>"
        else:
            hap = "코드상 없음 <small>(실기기로 최종 확인)</small>"
        rows.append(("진동", hap))
        ts = it["toast"] or it_
        rows.append(("문구", html.escape(" / ".join(ts)) + ("" if it["toast"] else " <small>(함수 안 · 조건에 따라 안 뜰 수 있음)</small>") if ts else "토스트 없음 <small>(코드상)</small>"))
        rows.append(("호출", ", ".join(f"<code>{html.escape(c)}</code>" for c in it["calls"]) or "-"))
    else:
        rows.append(("진동·동작", "<span class=\"todo\">자동으로 못 읽음 — 확인 필요</span>"))
    if n in CONFIRMED:
        rows.append(("실기기", f'<span class="vib">✅ 확인 {html.escape(CONFIRMED[n])}</span>'))
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return f'<div class="it"><h3><span class="no">{n}</span>{name}</h3><dl>{dl}</dl></div>'


CSS = (OUT / "P2_설정.html").read_text(encoding="utf-8").split("<style>")[1].split("</style>")[0]


def page(sc, shots, items):
    cards = "".join(card(sc["code"], i, it) for i, it in enumerate(items))
    figs = "".join(f'<figure><img src="{n}" alt="{sc["name"]} {d}"><figcaption>{d}</figcaption></figure>' for d, n in shots)
    links = " · ".join(f'<a href="{n}.html">{n.replace("_", " ")}</a>' for n in FLOW_LINKS.get(sc["code"], []))
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{sc['code']} {sc['name']} — 화면 명세</title><style>{CSS}</style></head><body><main>
<h1>{sc['code']} {sc['name']}</h1>
<p class="sub">자동 생성 명세(<code>make_spec.py</code>) · 요소 목록은 화면에서 읽은 것, 진동·문구는 핸들러 코드를 직접 읽은 것. <span class="todo">확인 필요</span>는 사람이 확인하기 전 칸. <a href="README.md">작성 규칙</a> · <a href="index.html">전체 목록</a></p>
{f'<p class="flow-links">동작 흐름 보기 → {links}</p>' if links else ''}
{where_html(sc['code'])}
{('<p class="note">'+html.escape(sc['note'])+'</p>') if sc.get('note') else ''}
{('<p class="note">정상 그림 없음: '+html.escape(sc['nonormal'])+'</p>') if sc.get('nonormal') else ''}
<h2>화면 그림 (분홍 번호표 = 아래 카드 번호)</h2><div class="shots">{figs}</div>
<h2>요소 {len(items)}개</h2><div class="items">{cards}</div></main></body></html>"""


def main():
    global SRC, MOCK
    want = set(sys.argv[1:])
    done = []

    class H(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(ASSETS)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    SRC = f"http://127.0.0.1:{srv.server_port}/index.html"
    mock = subprocess.Popen(["node", "test/mock_roms_real.js"], cwd=ROOT, stdout=subprocess.PIPE, env={**os.environ, "QA_EPHEMERAL_MOCK": "1"})
    MOCK = f"http://127.0.0.1:{mock.stdout.readline().decode().strip()}"
    try:
        _run(want, done)
    finally:
        mock.terminate()
        srv.shutdown()
    _finish(done)


def _run(want, done):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for sc in SCREENS:
            if want and sc["code"] not in want:
                continue
            shots = []
            for dev in ("폰",):
                items, n = shoot(b, sc, dev)
                shots.append(("값 없음·틀만 보임 (분홍 번호표 = 아래 카드 번호)" if sc.get("normal") else dev, n))
                phone_items = items
                if sc.get("normal"):
                    _, n2 = shoot(b, sc, dev, normal=True)
                    shots.append((sc["normal"].get("label", "정상 — 값이 채워진 모습") + " (번호표 없음)", n2))
            fn = f"{sc['code']}_{sc['name'].split(' (')[0].replace(' ', '')}.html"
            (OUT / fn).write_text(page(sc, shots, phone_items), encoding="utf-8")
            done.append((sc["code"], sc["name"], fn, len(phone_items)))
            print(sc["code"], sc["name"], len(phone_items))
        b.close()


def _finish(done):
    meta = OUT / "_screens.json"
    old = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    for c, nm, fn, n in done:
        old[c] = [nm, fn, n]
    meta.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = "".join(f'<li><a href="{v[1]}">{k} {html.escape(v[0])}</a> · 요소 {v[2]}개</li>' for k, v in old.items())
    flows = "".join(f'<li><a href="{n}.html">{n.replace("_", " ")}</a></li>' for n in dict.fromkeys(n for names in FLOW_LINKS.values() for n in names))
    (OUT / "index.html").write_text(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>화면 명세 목록</title><style>{CSS}</style></head><body><main><h1>화면 명세 목록</h1><ul><li><a href="P2_설정.html">P2 설정</a> · 손으로 확인한 시범</li>{rows}</ul><h2>동작 흐름</h2><ul>{flows}</ul></main></body></html>', encoding="utf-8")


if __name__ == "__main__":
    main()
