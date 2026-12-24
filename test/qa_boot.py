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
import re
exec(src+'''
    pg.add_init_script('window.__BOOT_TEST=1')
    go(12,34.92,128.07,0)
    seen=[]; shotdone=False
    for _ in range(260):
        st=E("(()=>{const b=document.getElementById('boot'); return b?[document.getElementById('bCnt').textContent,document.getElementById('bStep').textContent,b.classList.contains('slow')]:null})()")
        if st is None: break
        if not seen or seen[-1][0]!=st[0]: seen.append(st)
        if not shotdone and E("document.body.contains(document.getElementById('boot'))"):
            pg.screenshot(path=shot('boot_now.png')); shotdone=True
        pg.wait_for_timeout(100)
    gone=E("!document.getElementById('boot')")
    check('B1 시작 화면은 현재/전체 표시를 거쳐 끝나면 사라짐', gone, seen)
    check('B2 표시한 단계 숫자는 1/4~4/4 안에서 줄어들지 않음', all(re.fullmatch(r'[1-4]/4',x[0]) for x in seen) and [x[0] for x in seen]==sorted(x[0] for x in seen), seen)
    check('B3 사라진 뒤 화면 조작 가능(오늘 탭 보임)', E("!!document.querySelector('#todayOpenMap')") and not E("document.elementFromPoint(200,300)?.closest('#boot')"))
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
