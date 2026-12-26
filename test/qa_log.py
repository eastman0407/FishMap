# 조과 기록장 시험 (REQ-44). 가짜 응답은 출조 계획 시험과 같음. 조석 칩 시험의 가짜 응답을 3주로 늘리고 조차가 사리·조금으로 바뀌게 함
# 원래: 조석 칩 시험: 다가오는 만조/간조, 들물·날물 단계, 물때 이름, 오늘 조석 목록 (build-24)
# 조석예보(고,저조) 가짜 응답: 삼천포(DT_0061) 한 곳, 만조 280cm·간조 20cm, 주기 12.42시간 (활용가이드 261106 응답 모양)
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
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
assert 'tideFcstHghLw' in src
# E-W: 만조 4분 전으로 시계를 고정해 평상시 들물·날물로 우연히 통과하지 않게 한다.
src=src.replace("    pg.add_init_script(BRIDGE",
                "    pg.clock.set_fixed_time(__import__('datetime').datetime.now().strftime('%Y-%m-%d')+'T11:37:00+09:00')  # 가짜 예보가 오늘 날짜라 시계도 오늘로\n"
                "    pg.add_init_script(BRIDGE")
src=src.replace("br.new_page(viewport=", "br.new_page(timezone_id='Asia/Seoul',viewport=")
exec(src+'''
    go(13,34.92,128.07,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur"): break
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(6000)
    E("localStorage.removeItem('fishmap.log.v1')")
    E("__QA.select(34.92,128.07,'실안 바위')"); pg.wait_for_timeout(500)
    E("document.querySelector('#biteFab').click()")
    r=E("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')")
    r0=r[0] if r else {}
    check('L1 🎣 입질! 한 번에 시각·장소·물때·들물/날물·조차·유속 자동 저장', len(r)==1 and r0.get('name')=='실안 바위' and r0.get('mul') and r0.get('phase') and r0.get('rg') and r0.get('sp') is not None and abs(r0['t']/1000-E("Date.now()")/1000)<60, r0)
    E("document.querySelector('#planBtn').click()"); pg.wait_for_timeout(300)
    E("document.querySelector('.ptabs [data-tab=log]').click()"); pg.wait_for_timeout(200)
    items=E("[...document.querySelectorAll('#logList>li')].map(l=>l.textContent)"); sm=E("document.querySelector('#logCount').textContent+' '+document.querySelector('#logSum').textContent")
    # E-W 고침(2026-12-06): '물 멈춤'은 글자가 아니라 **저장된 유속**으로 가린다. 모의 조석(12.42h 고정)과
    #   모의 유속은 서로 무관하게 만든 자료라 '만조 무렵에 물이 멈추는지'는 **이 자리에서 잴 수 없다**
    #   (실제로도 해협에서는 만조에 물이 가장 세다). 그래서 들물/날물/멈춤 셈은 아래 L2b에서
    #   유속을 정해 놓고 잰다 — 느슨해진 것이 아니라 **잴 수 있는 자리로 옮긴 것**이다.
    check('L2 📓 기록 탭에 목록과 요약(입질 수·많이 온 물때)', len(items)==1 and '실안 바위' in items[0] and '잡은 기록 1건' in sm and '많이 온 물때' in sm, [items, sm])
    # 어종·메모는 카드의 [편집]에서 적고 [저장]을 눌러야 남는다(예전에는 카드 안 칸에서 바로 저장)
    E("document.querySelector('#logList>li [data-edit]').click()")
    E("document.querySelector('#logList [data-e=fish]').value='갑오징어'; document.querySelector('#logList [data-e=memo]').value='에기 3.0호'")
    E("document.querySelector('#logList [data-esave]').click()")
    r=E("JSON.parse(localStorage.getItem('fishmap.log.v1'))")
    check('L3 어종·메모 적으면 저장 (목록에 어종 사진과 이름 표시)', r[0]['fish']=='갑오징어' and r[0]['memo']=='에기 3.0호'
          and pg.locator('#logList .l1 .lcFish>:is(img,.fsNo)').count()==1
          and '갑오징어' in E("document.querySelector('#logList .l1').textContent"), r[0])
    E("document.querySelector('#logCsv').click()"); csv=E("window.__shared||''")
    lines=csv.lstrip(chr(0xfeff)).split(chr(10))
    check('L4 📤 CSV 보내기 (엑셀용 한글, 머리줄+기록)', csv.startswith(chr(0xfeff)) and '들물/날물' in lines[0] and len(lines)==2 and '갑오징어' in lines[1] and '실안 바위' in lines[1], lines)
    m0=E("window.__markers||0"); E("const c=document.querySelector('#logPins');c.checked=true;c.dispatchEvent(new Event('change'))"); m1=E("window.__markers||0")
    check('L5 지도에 기록 위치 표시 켜기', m1>m0 and E("AndroidBridge.getPref('logPins')")=='1', [m0,m1])
    E("document.querySelector('#biteFab').click()"); E("__QA.renderLog&&__QA.renderLog()")
    E("document.querySelector('.ptabs [data-tab=log]').click()"); pg.wait_for_timeout(100)
    n2=E("document.querySelectorAll('#logList>li').length")
    E("document.querySelector('#logList>li [data-edit]').click()"); E("document.querySelector('#logList>li [data-del]').click()")
    n3=E("JSON.parse(localStorage.getItem('fishmap.log.v1')).length")
    n4=n3; ut=E("document.querySelector('#toast').textContent")
    check('L6 새 기록이 맨 위, 지우기는 한 번에 + [되돌리기] (REQ-75, 두 번 누르기 확인 대신)', n2==2 and n3==1 and '되돌리기' in ut, [n2,n3,ut])
    E("document.querySelector('#logList>li').click()"); E("document.querySelector('#logList>li [data-go]').click()"); pg.wait_for_timeout(300)
    check('L7 🗺 지도에서 보기 → 패널 닫고 그 지점 선택', not E("document.querySelector('#planPanel').classList.contains('show')") and E("__QA.sel()&&__QA.sel().name")=='실안 바위', E("__QA.sel()&&__QA.sel().name"))
    # L2b (E-W): 같은 '만조 무렵'인데 유속만 다른 기록 둘을 넣는다. 느린 쪽만 '물 멈춤'으로 세어야 한다.
    #   build-109에서 저장하는 말이 '만조(정조)' → '만조 무렵'으로 바뀌었는데 세는 함수가 /정조/를 찾고 있어
    #   '물 멈춤'이 **늘 0**이었다. 글자를 넓히면 물이 가장 센 때까지 멈춤으로 세게 되므로 유속으로 가린다.
    E("""localStorage.setItem('fishmap.log.v1',JSON.stringify([
        {t:Date.now(),lat:34.92,lng:128.07,name:'느린 자리',mul:'다섯물',phase:'만조 무렵',sp:0.02,rg:2.6},
        {t:Date.now()-3600e3,lat:34.92,lng:128.07,name:'센 자리',mul:'다섯물',phase:'만조 무렵',sp:0.83,rg:2.6},
        {t:Date.now()-7200e3,lat:34.92,lng:128.07,name:'들물 자리',mul:'다섯물',phase:'중들물',sp:0.60,rg:2.6}]))""")
    E("__QA.renderLog&&__QA.renderLog()"); E("document.querySelector('.ptabs [data-tab=log]').click()"); pg.wait_for_timeout(150)
    sm2=E("document.querySelector('#logSum').textContent")
    check('L2b 물 멈춤은 저장된 유속으로 가린다 (만조 무렵이어도 물이 세면 안 센다)',
          '물 멈춤 1' in sm2 and '들물 1' in sm2 and '물 멈춤 2' not in sm2, sm2)
    check('L8 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
