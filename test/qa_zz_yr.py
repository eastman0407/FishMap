# 해 넘김(12/31→1/1)과 저장 공간 없음 (2026-12-31 점검 3)
import json, sys, urllib.parse as up
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright
from qa_browser import launch_chromium
from qa_paths import QA_DIR, APP_URL
res=[]; errs=[]; KST=timezone(timedelta(hours=9)); when=lambda *a: datetime(*a,tzinfo=KST); ms=lambda *a:int(when(*a).timestamp()*1000)
J=lambda o:json.dumps(o,ensure_ascii=False)
def ok(n,c,x=''): res.append(bool(c)); print('PASS' if c else 'FAIL',n,x,flush=True)
only=set(sys.argv[1:]) or set('ABCDEF')
R=lambda t,**k:{'t':t,'lat':34.92,'lng':128.07,'name':'갯바위','fish':'감성돔','memo':'','mul':'7물','phase':'들물','rg':1.2,'sp':.5,'dir':'북',**k}
OLD=[R(ms(2026,12,31,23,40))]+[R(ms(2026,12,30-i,9,0)) for i in range(24)]
def api(route):
    u=route.request.url; H={'access-control-allow-origin':'*'}
    if 'getWthrDataList' in u:
        q=dict(up.parse_qsl(up.urlsplit(u).query)); a=q['startDt'],q['endDt']; it=[{'tm':f'{d[:4]}-{d[4:6]}-{d[6:]} 12:00','rn':'1'} for d in a]
        return route.fulfill(headers=H,content_type='application/json',body=J({'response':{'header':{'resultCode':'00'},'body':{'items':{'item':it}}}}))
    if 'GetDTRecent' in u:
        t0=when(2026,12,31,14,0); it=[{'lat':'34.92416','lot':'128.06972','obsrvnDt':(t0+timedelta(hours=i)).strftime('%Y-%m-%d %H:%M'),'wtem':str(i),'atmpr':str(1000+i)} for i in range(11)]
        return route.fulfill(headers=H,content_type='application/json',body=J({'response':{'header':{'resultCode':'00'},'body':{'items':{'item':it}}}}))
    if u.endswith('/stations.json'): return route.fulfill(path='app/src/main/assets/stations.json',content_type='application/json')
    if u.startswith(APP_URL.rsplit('/',1)[0]): return route.continue_()
    return route.abort()
with sync_playwright() as p:
    br=launch_chromium(p)
    def page(ls,at=None):
        cx=br.new_context(viewport={'width':390,'height':800},timezone_id='Asia/Seoul'); pg=cx.new_page(); pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.route('**/*',api); pg.route('**/leaflet*.js',lambda r:r.fulfill(path=str(QA_DIR/'stub.js')))
        pg.add_init_script("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('onbSeen','1');for(const [k,v] of Object.entries(%s))localStorage.setItem(k,v);}"%J(ls))
        if at: pg.clock.set_fixed_time(at)
        pg.goto(APP_URL); pg.wait_for_timeout(1500); return cx,pg
    toast="()=>{const t=document.querySelector('#toast'); return t.style.display==='none'?'':t.innerText}"
    HEAD="()=>{__QA.renderLog(); return [[...document.querySelectorAll('#logList .mHead')].map(h=>h.innerText.trim()+'|'+h.querySelector('button').getAttribute('aria-expanded')),[...document.querySelectorAll('#logList li[data-t]')].slice(0,3).map(l=>l.querySelector('.rcD').textContent),document.querySelector('#logCount').textContent]}"
    if 'A' in only:   # 목록·달 묶음
        cx,pg=page({'fishmap.log.v1':J(OLD)},when(2026,12,31,23,50)); a=pg.evaluate(HEAD)
        ok('A1 연말에는 달 하나, 해 표시 없음',a[0]==['2026년 12월 · 25건|true'] or a[0]==[] ,a)
        pg.clock.set_fixed_time(when(2027,1,1,0,10)); pg.evaluate("t=>{__QA.saveLog([{t,lat:34.92,lng:128.07,name:'갯바위',fish:'볼락'},...__QA.loadLog()])}",ms(2027,1,1,0,8)); b=pg.evaluate(HEAD)
        ok('A2 새해 기록이 1월 묶음, 지난해 것에 해를 적음',b[0]==['2027년 1월 · 1건|true','2026년 12월 · 25건|false'] and b[1][0].startswith('1/1(금)') and b[1][1].startswith('2026/12/31(목)') and '26건' in b[2],b)
        c=pg.evaluate("()=>{const L=__QA.loadLog(), d=__QA.bakRead(__QA.bakMake()); return [d.records.get('fishmap.log.v1').length,L.length]}"); ok('A3 백업에 두 해 모두',c==[26,26],c); cx.close()
    if 'B' in only:   # 기록에 붙는 날씨의 날짜
        cx,pg=page({},when(2026,12,31,23,50))
        r=pg.evaluate("""([d0,now])=>{const Q=__QA, h=36e5, g=Q.kmaGrid(34.92,128.07), T=[...Array(30)].map((_,i)=>d0+i*h);
          Q.WIND.data={times:T,u:T.map((_,i)=>-i),v:T.map(()=>0),grid:g,at:d0}; Q.WX.data={grid:g,at:d0,times:T,wav:T.map((_,i)=>i/10),pcp:T.map(()=>0),sky:T.map((_,i)=>i<24?1:4),pty:T.map(()=>0),wsp:T.map((_,i)=>i)}; Q.RAIN.obs=null;
          const f=t=>{const r=Q.biteRecord(34.92,128.07,'시험',undefined,t); return [r.wind,r.wdir,r.wav,r.sky,r.ld,r.mul]}; return [f(now),f(now+20*6e4),f(d0+34*h),f(d0+60*h)];}""",[ms(2026,12,31,0,0),ms(2026,12,31,23,50)])
        ok('B1 23:50은 그 시각 값',abs(r[0][0]-23.8)<.1 and r[0][2]==2.4,r[0]); ok('B2 00:10은 새해 값, 하늘도',abs(r[1][0]-24.2)<.1 and r[1][3]=='흐림' and r[1][4]!=r[0][4],r[1])
        ok('B3 예보가 끝난 뒤에는 옛 바람을 지금 것으로 적지 않음',r[2][0] is None and r[3][0] is None and r[3][2] is None,(r[2],r[3])); cx.close()
    if 'D' in only:   # 늦게 채우는 관측값
        cx,pg=page({'fishmap.log.v1':J([R(ms(2026,12,31,23,40),lat=34.924,lng=128.069)])},when(2027,1,1,0,20))
        pg.evaluate("async()=>{const Q=__QA; Q.CONF.realData=true; Q.ROMS.key=()=>'k'; await Q.obsResume();}"); pg.wait_for_timeout(600)
        r=pg.evaluate("()=>{const r=__QA.loadLog()[0]; return [r.obsWt,r.pa,r.dpa,r.obsSt]}"); ok('D 새해에 채운 지난해 기록의 관측값은 그 시각 것(0시 관측, 3시간 전과 비교)',r[:3]==[10,1010,3],r); cx.close()
    FILL="""k=>{for(const q of ['fishmap.log.v1','fishmap.favs.v1'])try{localStorage.setItem(q,JSON.stringify(JSON.parse(localStorage.getItem(q))));}catch(e){} let pad=0; localStorage.removeItem('zpad'); localStorage.setItem('zpad',''); for(let s=1<<22;s>=1;s>>=1)for(;;){try{localStorage.setItem('zpad','x'.repeat(pad+s)); pad+=s;}catch(e){break;}} localStorage.setItem('zpad','x'.repeat(Math.max(0,pad-k))); return pad;}"""
    if 'E' in only:   # 저장 공간 없음, 멀쩡한 기록
        cx,pg=page({'fishmap.log.v1':J(OLD),'fishmap.favs.v1':J([{'name':'가','lat':34.9,'lng':128,'at':1}])}); pad=pg.evaluate(FILL,20)
        r=pg.evaluate("""()=>{const Q=__QA, was=localStorage.getItem('fishmap.log.v1'); const h=Q.biteSave(34.92,128.07,'시험'); return [h===null,localStorage.getItem('fishmap.log.v1')===was,document.querySelector('#toast').innerText,Q.loadLog().length]}""")
        ok('E1 꽉 찼을 때 히트는 실패라고 말하고 앞 기록은 그대로',r[0] and r[1] and '못했어요' in r[2] and r[3]==25,(pad,r))
        r=pg.evaluate("""()=>{const Q=__QA, was=localStorage.getItem('fishmap.log.v1'), wf=localStorage.getItem('fishmap.favs.v1'); let e=''; const d={prefs:{},records:new Map([['fishmap.favs.v1',[{name:'나',lat:35,lng:128.2}]],['fishmap.log.v1',Array.from({length:300},(_,i)=>({t:1760000000000+i*1000,lat:34.9,lng:128,name:'새',memo:'가'.repeat(50)}))]]),photos:{},gone:{}};
          const o=[]; for(const m of ['합치기','교체']){try{Q.bakApply(d,m); o.push('성공');}catch(x){o.push(String(x.message).slice(0,40));} o.push(localStorage.getItem('fishmap.log.v1')===was,localStorage.getItem('fishmap.favs.v1')===wf);} return o;}""")
        ok('E2 꽉 찼을 때 백업 복원은 멈추고 기록·자리 모두 앞 그대로',r[0]!='성공' and r[3]!='성공' and r[1:3]==[True,True] and r[4:]==[True,True],r); cx.close()
    if 'F' in only:   # 깨진 데다 꽉 참
        t=J([R(ms(2026,12,30,9,0)-i*36e5,memo='메모') for i in range(200)])
        cx,pg=page({'fishmap.log.v1':t,'fishmap.favs.v1':J([{'name':f'자리{i}','lat':34.9+i/100,'lng':128,'at':1} for i in range(20)])}); 
        pg.evaluate("()=>{for(const k of ['fishmap.log.v1','fishmap.favs.v1'])localStorage.setItem(k,localStorage.getItem(k).slice(0,-40));}"); pg.evaluate(FILL,5); pg.reload(); pg.wait_for_timeout(2600)
        r=pg.evaluate("t=>[localStorage.getItem('fishmap.log.v1')===t,localStorage.getItem('fishmap.log.broken.v1'),__QA.loadLog().length,document.querySelector('#toast').innerText,getComputedStyle(document.querySelector('#toast')).display]",t[:-40]); ok('F1 원본은 그대로 남음',r[0] and r[1] is None,r[:3])
        ok('F2 기록을 못 읽었고 공간을 비우라고 알림',r[4]!='none' and '저장 공간' in r[3],r[3:])
        b=pg.evaluate("()=>{const o=[]; try{const d=__QA.bakRead(__QA.bakMake()); o.push(d.records.get('fishmap.log.v1')?.length,d.records.get('fishmap.favs.v1')?.length);}catch(e){o.push(String(e.message).slice(0,60));} return o}"); ok('F3 이때 만든 백업도 읽힌다',b==[199,19],b)
        s=pg.evaluate("()=>{const h=__QA.biteSave(34.92,128.07,'시험'); return [h,document.querySelector('#toast').innerText]}"); ok('F4 새 기록은 실패라고 말함',s[0] is None and '못했어요' in s[1],s)
        pg.evaluate("()=>localStorage.removeItem('zpad')"); pg.reload(); pg.wait_for_timeout(1500); r=pg.evaluate("()=>[__QA.loadLog().length,__QA.loadFavs().length,!!localStorage.getItem('fishmap.log.broken.v1')]"); ok('F5 공간을 비우고 다시 열면 되살아남',r==[199,19,True],r); cx.close()
    ok('오류 없음',not errs,errs[:3]); print(f'결과 {sum(res)}/{len(res)}'); br.close()
