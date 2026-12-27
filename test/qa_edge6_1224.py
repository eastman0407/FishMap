"""codex 7차 검토: 같은 날 조석의 신선도, 주간 다시 받기, 비교 빼기, 빈 추천, 기록 바꿔치기, 숨은 기록의 초안, 키 바꾸기, 갯벌 자료 실패, 오래된 위치, 손전등, 링크 기한, 호수."""
import sys
from datetime import timedelta
from pathlib import Path

exec(Path(__file__).with_name('qa_edge4_1224.py').read_text(encoding='utf-8').split("    page = opened()\n    # 1. 늦게 온 응답")[0] + r'''
    page = opened("AndroidBridge.clearCache=()=>{}; AndroidBridge.takePickLost=()=>{const w=window.__lost||''; window.__lost=''; return w;}; AndroidBridge.lostPhotoDone=()=>{window.__done=(window.__done||0)+1;};")
    ev = page.evaluate
    def safe(js):
        try:
            return ev(js)
        except Exception as e:
            return str(e)[:300]
    page.evaluate = safe
    # A5 같은 날 조석을 다른 신선도로 함께 물음 · 다시 묻기의 실패
    r = page.evaluate("""async()=>{__reset('auto'); const day=__QA.tideDay(), TB=__QA.TB, ages=[], real=AndroidBridge.httpGet; AndroidBridge.httpGet=function(u,id,m){if(u.includes('/tidebed/'))ages.push(m); return real.call(AndroidBridge,u,id,m);};
      const a=__QA.tbDay('TB0.05:34.900,128.050',day,300), b=__QA.tbDay('TB0.05:34.900,128.050',day,720), c=__QA.tbDay('TB0.05:34.900,128.050',day,720); await Promise.all([a,b,c]); const both=ages.splice(0).sort();
      const url=__net.log.at(-1); TB.hole.set(url,Date.now()-20*6e4); __net.code=-1; await __QA.tbDay('TB0.05:34.900,128.050',day,720); const first=ages.splice(0); __net.code=200; await __QA.tbDay('TB0.05:34.900,128.050',day,720); const second=ages.splice(0); TB.hole.clear(); AndroidBridge.httpGet=real; return [both,first,second];}""")
    check('A5 신선도가 다른 요청은 따로 받고, 다시 묻다 실패해도 10분은 쉰다', r == [[300, 720], [0], [720]], r)

    # A7 이번 주 실패 → 다음 주를 받는 중
    r = page.evaluate("""async()=>{__reset('hl'); const W=__QA.WEEK, body=()=>__net.log.length; document.querySelector('[data-main-tab=today]').click(); __QA.saveTodayPlace({lat:34.925,lng:128.07,name:'자리'}); await __w(50); __reset('hl'); W.cache.clear(); __net.obs=()=>'no'; document.querySelector('#todayWeek').click(); await __w(400);
      const failed=W.err; __QA.TIDE.fail.clear(); __net.obs=()=>'ok'; __net.hold=true; document.querySelector('#weekNext').click(); await __w(60); const moved=W.err, req=W.req; W.errAt=0; __QA.weekRetry(true); W.err=1; __QA.weekRetry(true); const same=W.req===req; W.err=0; __net.free(); await __w(400);
      const shown=!!document.querySelector('#weekBody .pcal'); document.querySelector('#weekClose').click(); return [failed,moved,same,shown];}""")
    check('A7 주를 넘기면 앞 주의 실패는 잊고, 받는 중에는 다시 시작하지 않는다', r == [1, 0, True, True], r)

    # A8 비교 알림의 '빼기'
    r = page.evaluate("""async()=>{const C=__QA.comparePoints, b=document.querySelector('#compareAdd'), t=document.querySelector('#toast'); C.length=0; document.querySelector('[data-main-tab=map]').click(); __QA.select(34.92,128.07,'가'); b.click(); b.click(); const drop=t.querySelector('button');
      __QA.select(34.80,128.40,'나'); b.click(); document.querySelector('#compareClose').click(); drop.onclick(new Event('click')); const left=C.map(p=>p.name); __QA.select(34.70,128.30,'다'); b.click(); const two=C.map(p=>p.name); document.querySelector('#compareClear').click(); const undo=t.querySelector('button'); __QA.select(34.60,128.20,'라'); b.click(); const n=C.map(p=>p.name); C.length=0; return [left,two,n];}""")
    check('A8 빼기는 알림이 가리킨 자리만 뺀다', r == [['나'], ['나', '다'], ['라']], r)

    # A9 0건으로 끝난 반경 추천
    r = page.evaluate("""()=>{const R=__QA.REC, keep=R.res, today=R.today; R.res={pick:[],err:'없음',Q:{type:'radius',la:34.9,lo:128,km:5}}; R.today=null; let drew=0; const add=R.layer.addLayer; R.layer.addLayer=function(l){drew++; return add.call(this,l);}; __QA.openPlan('rec'); R.layer.addLayer=add; const n=drew; R.res=keep; R.today=today; document.querySelector('#planPanel').classList.remove('show'); return n;}""")
    check('A9 결과가 없던 추천을 다시 열어도 지도에 원을 그리지 않는다', r == 0, r)

    # B3 조석을 채우는 사이 목록이 바뀜 · B5 숨은 기록의 초안 · A3 사진을 붙이던 기록
    r = page.evaluate("""async()=>{__reset('hl'); const L='fishmap.log.v1', t=__QA.tideDay()+9*36e5, a={t,lat:34.925,lng:128.07,name:'가',fish:'감성돔',memo:''}, b={t,lat:36.0,lng:129.5,name:'나',fish:'감성돔',memo:''}; localStorage.setItem(L,JSON.stringify([a])); __net.hold=true; const p=__QA.logBackfill(); await __w(40); localStorage.setItem(L,JSON.stringify([b])); __net.free(); await p; const got=JSON.parse(localStorage.getItem(L))[0]; return [got.name,got.phase??null,got.st??null,__net.log.length>0];}""")
    check('B3 받는 사이 바뀐 목록에 앞 기록의 조석을 붙이지 않는다', r == ['나', None, None, True], r)
    r = page.evaluate("""async()=>{const L='fishmap.log.v1', t=__QA.tideDay()+9*36e5; localStorage.setItem(L,JSON.stringify([{t,lat:34.925,lng:128.07,name:'가',fish:'감성돔',memo:'',estTry:Date.now()},{t:t-36e5,lat:34.925,lng:128.07,name:'나',fish:'볼락',memo:'',estTry:Date.now()}])); __QA.fltSet([]); document.querySelector('[data-main-tab=record]').click(); __QA.renderLog();
      const li=()=>[...document.querySelectorAll('#logList>li')].find(l=>l.dataset.t===String(t)); li().querySelector('[data-edit]').click(); const memo=()=>[...li().querySelectorAll('.edt input[type=text]')].at(-1); memo().value='쓰던 메모'; __QA.fltSet(['볼락']); const hidden=!li(); __QA.renderLog(); __QA.fltSet([]); const back=!!li()?.classList.contains('editing')&&memo().value;
      li().querySelector('[data-phfile]').click=()=>{}; li().querySelector('[data-phpick]').click(); const mark=JSON.parse(localStorage.getItem('fishmap.pickfor.v1')||'null'); __QA.renderLog(); document.querySelectorAll('#logList>li.editing').forEach(l=>l.classList.remove('editing')); __QA.renderLog(); document.querySelector('[data-main-tab=today]').click();
      window.__lost='photo'; window.__pickLost(); await __w(30); document.querySelector('#toast button').click(); await __w(60); const on=[document.body.dataset.main,li().classList.contains('editing'),document.querySelector('#photoPanel').classList.contains('show')];
      window.__lost='photo'; window.__pickLost(); await __w(30); document.querySelector('#toast button').click(); await __w(60); const fresh=document.querySelector('#photoPanel').classList.contains('show'); document.querySelector('#photoClose').click(); localStorage.removeItem(L); __QA.renderLog(); return [hidden,back,!!mark,on,fresh];}""")
    check('B5 거르기로 숨은 기록의 쓰던 내용은 다시 보일 때 돌아온다', r[:2] == [True, '쓰던 메모'], r)
    check('A3 기록에 사진을 붙이던 중 앱이 정리됐으면 그 기록 편집으로 돌아간다', r[2:] == [True, ['record', True, False], True], r)

    # B4 거르기에 고를 수 있는 어종 · B13 호수
    r = page.evaluate("""()=>{const L='fishmap.log.v1', now=Date.now(); localStorage.setItem(L,JSON.stringify([...Array(16)].map((_,i)=>({t:now-i*6e4,lat:34.9,lng:128,name:'자리',fish:'직접어종'+i,memo:'',estTry:now})))); __QA.renderLog(); document.querySelector('[data-main-tab=record]').click(); document.querySelector('[data-fishflt]').click(); const n=[...document.querySelectorAll('#fpGrid [data-fpname]')].filter(b=>b.dataset.fpname.startsWith('직접어종')).length; window.__onBack(); localStorage.removeItem(L); __QA.renderLog(); return n;}""")
    check('B4 직접 적은 어종은 몇 가지든 거르기에서 고를 수 있다', r == 16, r)
    r = page.evaluate("()=>['-2.5','2.5.7','2.5','3,0호','에기 3.5호','2.5-3.0'].map(__QA.normLure)")
    check('B13 부호가 붙거나 점이 둘인 호수는 숫자로 받지 않는다', r == [None, None, 2.5, 3, 3.5, 2.5], r)

    # B7 키 바꾸기 · B8 갯벌 자료 실패
    r = page.evaluate("""async()=>{const k=document.querySelector('#keyIn'), o=document.querySelector('#testOut'), g=__QA.TIDE.gen; document.querySelector('#setBtn').click(); await __w(50); const old=k.value; document.querySelector('#keySave').click(); const same=__QA.TIDE.gen===g; document.querySelector('#setBtn').click(); o.textContent='✅ 성공'; k.value='새열쇠'; k.dispatchEvent(new Event('input')); const cleared=o.textContent===''; __QA.TIDE.fail.set('x',{n:3,until:Date.now()+9e5}); document.querySelector('#keySave').click(); const renewed=__QA.TIDE.gen===g+1&&!__QA.TIDE.fail.has('x');
      document.querySelector('#setBtn').click(); k.value=old; document.querySelector('#keySave').click(); return [same,cleared,renewed];}""")
    check('B7 키를 고치면 앞 시험 결과를 지우고, 바꿔 저장하면 조석을 새 키로 다시 받는다', r == [True, True, True], r)
    r = page.evaluate("""async()=>{const T=__QA.TIDAL, c=document.querySelector('#tidalChk'), f=window.fetch, d=T.data, E=window.__EMBED; window.__EMBED=null; T.data=null; T.loading=false; T.MIN=0; let n=0, bad=true; window.fetch=(u,...a)=>{if(String(u).includes('tidal.json')){n++; if(bad)return Promise.reject(new Error('x')); return Promise.resolve(new Response(JSON.stringify([])));} return f(u,...a);};
      c.checked=true; c.onchange(); await __w(60); const off=[T.on,c.checked,n]; bad=false; c.checked=true; c.onchange(); await __w(60); const on=[T.on,Array.isArray(T.data),n]; window.fetch=f; window.__EMBED=E; T.data=d; return [off,on];}""")
    check('B8 갯벌 자료를 못 읽으면 끄고 알리며, 다시 켜면 다시 읽는다', r == [[False, False, 1], [True, True, 2]], r)

    # B10 오래된 위치 · B11 손전등 · B12 링크 기한
    r = page.evaluate("""()=>{const F=__QA.FOLLOW, go=()=>document.dispatchEvent(new Event('visibilitychange')); F.fix={lat:34.9,lng:128,ac:5,at:Date.now()-20000}; go(); const near=!!F.fix; F.fix={lat:34.9,lng:128,ac:5,at:Date.now()-90000}; go(); const far=F.fix; F.fix=null; return [near,far];}""")
    check('B10 1분 넘게 내렸다 돌아오면 앞 위치를 지금 위치로 쓰지 않는다', r == [True, None], r)
    r = page.evaluate("""()=>{const A=AndroidBridge, t=A.torch, on=()=>document.querySelector('#torchBtn').classList.contains('on'), msg=()=>document.querySelector('#toast').innerText; A.torch=()=>'ok'; __QA.torchSet(true); const a=on(); A.torch=()=>'err:busy'; __QA.torchSet(false); const b=[on(),msg()]; window.__torchIs(false); const c=on(); __QA.torchSet(true); const d=on(); A.torch=t; return [a,b[0],b[1].includes('끌 수 없어요'),c,d];}""")
    check('B11 손전등을 끄지 못하면 켜진 채로 알리고, 밖에서 끄면 단추도 꺼진다', r == [True, True, True, False, False], r)
    r = page.evaluate("""()=>{const before=__QA.loadFavs().length; __QA.xferAsk({v:1,exp:Date.now()-1,p:{},f:[{n:'링크 자리',a:34.5,o:128.1}]}); document.querySelector('#xferYes').click(); return [__QA.loadFavs().length-before,document.querySelector('#toast').innerText.includes('기한이 지났어요')];}""")
    check('B12 확인 창을 열어 둔 사이 기한이 지난 링크는 저장하지 않는다', r == [0, True], r)
    # A2 이어받은 사진을 화면이 넣었을 때만 앱이 잊는다
    r = page.evaluate("""async()=>{const cv=document.createElement('canvas'); cv.width=cv.height=40; const b64=cv.toDataURL('image/jpeg').split(',')[1], b=()=>document.querySelector('#toast button'); window.__done=0; AndroidBridge.lostPhoto=()=>''; window.__lost='cam'; window.__pickLost(); await __w(20); b().click(); await __w(50); const miss=window.__done; document.querySelector('#photoClose').click();
      AndroidBridge.lostPhoto=()=>b64; window.__lost='cam'; window.__pickLost(); await __w(20); b().click(); await __w(400); const kept=window.__done; document.querySelector('#photoClose').click(); return [miss,kept,window.__done];}""")
    check('A2 사진을 읽지 못했거나 아직 기록에 넣지 않았으면 앱이 그 사진을 잊지 않는다', r == [0, 0, 1], r)
    # 상세를 접는 중에 뒤로 가기를 또 누르면 처음부터 다시 접지 않고 바로 닫는다 (2026-12-28)
    r = page.evaluate("""async()=>{while(window.__onBack()){} __QA.showMain('map',true); __QA.select(34.93,128.05,'뒤로 자리'); await __w(300); document.querySelector('#fcGraph').click(); await __w(700); const I=document.querySelector('#info'), open=I.classList.contains('show'); __onBack(); __onBack(); await __w(50); return [open,I.classList.contains('show'),!!__QA.sel()];}""")
    check('C1 상세에서 뒤로 가기를 빠르게 두 번 눌러도 접힌다', r == [True, False, True], r)
    # 가로로 눕히면 검색칸이 '내 위치'를 덮고, 처음 안내 창이 비춘 곳을 가리던 것 (2026-12-28)
    keep = page.viewport_size; page.set_viewport_size({'width': 780, 'height': 360}); page.wait_for_timeout(500)
    r = page.evaluate("""()=>{__QA.showMain('map',true); const t=document.querySelector('.top').getBoundingClientRect(), s=document.querySelector('.side.under').getBoundingClientRect(); return [Math.round(t.right),Math.round(s.left)];}""")
    check('C2 가로 화면에서 검색칸과 지도 단추가 겹치지 않는다', r[0] <= r[1], r)
    page.set_viewport_size(keep); page.wait_for_timeout(300)
    check('99 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'결과: {sum(results)}/{len(results)}')
sys.exit(0 if all(results) else 1)
'''.rstrip())
