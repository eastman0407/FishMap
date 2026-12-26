# 묶음제외: 시안 그림을 저장만 하고 판정이 없다
# 화면 재배치 시험 (build-36, REQ-57): 지금 카드·레이어 시트·큰 입질 버튼·추천 거리. 바탕은 섬 나누기 시험. 가짜 Overpass: 사천 육지에서 가장 가까운 섬 하나에만 다리. 바탕은 시·군·구 추천 시험(REQ-46). 가짜 응답은 출조 계획 시험과 같음. 조석 칩 시험의 가짜 응답을 3주로 늘리고 조차가 사리·조금으로 바뀌게 함
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
from qa_paths import shot
import sys, time, math, datetime
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
src=src.replace("""  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""",
"""  if(url.includes('tideFcstHghLw')){const q=new URL(url).searchParams; window.__tideCalls=(window.__tideCalls||0)+1;
    if(q.get('obsCode')!=='DT_0061')return reply(200,JSON.stringify({response:{header:{resultCode:'03',resultMsg:'NODATA_ERROR'}}}));
    const rd=q.get('reqDate'),y=+rd.slice(0,4),m=+rd.slice(4,6)-1,d=+rd.slice(6,8),day0=Date.UTC(y,m,d)-9*3600e3,P=12.42*3600e3,items=[],p2=v=>String(v).padStart(2,'0');
    for(let k=-6;k<=50;k++)for(const hi of [true,false]){const t=window.__HI0+k*P+(hi?0:P/2); if(t<day0||t>=day0+86400e3)continue;
      const dt=new Date(t+9*3600e3),pm=dt.getUTCHours()>=12;
      items.push({obsvtrNm:'삼천포',lot:'128.0700',lat:'34.9250',predcDt:`${dt.getUTCFullYear()}-${p2(dt.getUTCMonth()+1)}-${p2(dt.getUTCDate())} ${p2(dt.getUTCHours())}:${p2(dt.getUTCMinutes())}`,
        predcTdlvVl:(150+(hi?1:-1)*130*(0.6+0.4*Math.cos(2*Math.PI*(t-window.__HI0)/(14.77*86400e3)))).toFixed(1),extrSe:String(hi?(pm?3:1):(pm?4:2))});}
    items.sort((a,b)=>a.predcDt<b.predcDt?-1:1); const n=+q.get('numOfRows')||10;
    return reply(200,JSON.stringify({response:{header:{resultCode:'00',resultMsg:'NORMAL_SERVICE'},body:{items:{item:items.slice(0,n)},totalCount:items.length}}}));}
  if(url.includes('/api/interpreter')){window.__ovpCalls=(window.__ovpCalls||0)+1; if(window.__ovpFail)return reply(-1,'x');
    return reply(200,JSON.stringify({elements:window.__ovp||[]}));}
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
src=src.replace("dataKey:'K'", "dataKey:'K',todayPlaceV1:JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'})")
assert 'tideFcstHghLw' in src
exec(src+"""
    go(12,34.92,128.07,0)
    for _ in range(150):
        if E("!document.getElementById('boot')"): break
        pg.wait_for_timeout(200)
    pg.wait_for_timeout(1500)
    D='C:/Users/eastm/Desktop/FishMap-시안/앱색감/'
    CD=open(D+'초안-어두운.css',encoding='utf-8').read(); CL=open(D+'초안-밝은.css',encoding='utf-8').read()
    def snap(name): pg.screenshot(path=D+name+'.png')
    for th,css in (('dark',CD),('light',CL)):
        E("document.documentElement.dataset.theme='"+th+"'"); pg.wait_for_timeout(400)
        for tab in ('today','map'):
            E("document.body.dataset.main='"+tab+"'"); pg.wait_for_timeout(500)
            snap('현재-'+th+'-'+tab)
            E("(()=>{let s=document.getElementById('draft');if(!s){s=document.createElement('style');s.id='draft';document.head.appendChild(s)}s.textContent="+__import__('json').dumps(css)+"})()"); pg.wait_for_timeout(400)
            snap('초안-'+th+'-'+tab)
            E("document.getElementById('draft').textContent=''")
    check('D1 시안 그림 저장',True)
""")
