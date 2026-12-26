# build-40 시험 (REQ-65~69): 지점 시트 끌어서 접기·근처 조류예보 지점·흐린 숫자(FE0F 전체 검사)·물길 전체 지점 값·지금 카드 폭 고정. 바탕은 qa_more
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
  if(url.includes('getVilageFcst')){window.__kmaCalls=(window.__kmaCalls||0)+1; const p2=v=>String(v).padStart(2,'0'), items=[];
    for(let h=-6;h<60;h++){const d=new Date(Date.now()+h*3600e3); const fd=`${d.getFullYear()}${p2(d.getMonth()+1)}${p2(d.getDate())}`, ft=p2(d.getHours())+'00';
      for(const [c,v] of [['UUU','2.0'],['VVV','-1.0'],['WAV',String(window.__wav||0.5)],['PCP',h<=0?(window.__pcp||'강수없음'):'강수없음'],['SKY','4'],['PTY','0']])items.push({category:c,fcstDate:fd,fcstTime:ft,fcstValue:v});}
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:items},totalCount:items.length}}}));}
  if(url.includes('AsosHourlyInfoService')){window.__asosCalls=(window.__asosCalls||0)+1; window.__asosUrl=url; const items=[];
    for(let h=0;h<48;h++)items.push({tm:'x',stnId:'295',stnNm:'남해',rn:h<6?String(window.__rn||0):'',pa:'1012.0'});
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:items},totalCount:48}}}));}
  if(url.includes('/dtRecent/')){window.__dtCalls=(window.__dtCalls||0)+1; const c=new URL(url).searchParams.get('obsCode'); const p2=v=>String(v).padStart(2,'0');
    if(c!=='DT_0061'&&c!=='DT_0014'){const la=36+(c.charCodeAt(6)%9)*0.1;return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:[{obsvtrNm:c,lat:String(la),lot:'126.5',obsrvnDt:'2026-11-20 00:00',atmpr:'1015.0',wtem:'14.0'}]}}}}));}
    const n=+new URL(url).searchParams.get('numOfRows')||10, rows=[]; for(let h=0;h<Math.min(n,8);h++){const d=new Date(Date.now()-(7-h)*3600e3);
      rows.push({obsvtrNm:c==='DT_0061'?'삼천포':'통영',lat:c==='DT_0061'?'34.9250':'34.8270',lot:c==='DT_0061'?'128.0700':'128.4340',obsrvnDt:`${d.getFullYear()}-${p2(d.getMonth()+1)}-${p2(d.getDate())} ${p2(d.getHours())}:00`,atmpr:String(1013-h*0.5),wtem:'15.2'});}
    return reply(200,JSON.stringify({response:{header:{resultCode:'00'},body:{items:{item:rows}}}}));}
  if(url.includes('/api/interpreter')){window.__ovpCalls=(window.__ovpCalls||0)+1; if(window.__ovpFail)return reply(-1,'x');
    return reply(200,JSON.stringify({elements:window.__ovp||[]}));}
  if(!url.includes('/roms/'))return reply(200,JSON.stringify({response:{header:{resultCode:'03'}}}));""")
# 기준 만조: 오늘 0시(KST)+11시41분
src=src.replace('BRIDGE=r"""','BRIDGE=r"""window.__HI0=(()=>{const d=new Date();d.setHours(0,0,0,0);return d.getTime()+(11*60+41)*60000;})();')
assert 'tideFcstHghLw' in src
exec(src+'''
    go(12,34.92,128.07,0)
    for _ in range(60):
        if E("!!__QA.TIDE.cur&&__QA.RD.pts.length>0&&!__QA.RD.loading"): break
        pg.wait_for_timeout(500)
    pg.set_viewport_size({'width':411,'height':860})
    E("_map.fire('moveend')"); pg.wait_for_timeout(2500)
    import re
    BG="document.querySelector('.samplebadge').textContent"
    b=E(BG)
    check('N1 배지는 상태만 (단계·칸 크기 없음), 단계는 진단에', '칸' not in b and '구역' not in b and '단계' in E("__QA.runDiag()"), b)
    R="(()=>{const r=document.querySelector('#nowCard').getBoundingClientRect();return [Math.round(r.left),Math.round(r.right),Math.round(r.bottom)];})()"
    w0=E(R); go(10,34.92,128.07,1500); w1=E(R); go(14,34.92,128.07,1500); w2=E(R)
    SIDE="(()=>{const r=document.querySelector('.side').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom].map(Math.round)})()"
    sd=E(SIDE)
    # N2는 확대에도 M3 폭이 고정되는지 본다. 오른쪽 여백은 이제 M2 세로줄에 준다.
    check('N2 확대 12·10·14에서 지금 카드 폭 고정, 오른쪽 도구와 10px 간격', all(w[:2]==[10,sd[0]-10] for w in (w0,w1,w2)) and sd[2]==401, [w0,w1,w2,sd])
    # N3의 목적은 M2가 따로 보이는 것이다. 세 버튼이 카드 오른쪽에서 위를 맞춰 세로로 서는지 잰다.
    stack=E("[...document.querySelectorAll('.side .ibtn')].map(b=>{const r=b.getBoundingClientRect();return [b.id,r.left,r.top,r.bottom]})")
    top=E("Math.round(document.querySelector('#nowCard').getBoundingClientRect().top)")
    check('N3 M2 세 버튼은 지금 카드 오른쪽에 세로로 나란함', [b[0] for b in stack]==['locBtn','planBtn','layersBtn'] and sd[1]==top and w2[1]<sd[0] and all(b[1]==sd[0] for b in stack) and all(a[3]<b[2] for a,b in zip(stack,stack[1:])), [w2,sd,stack])
    # N4는 카드 상태가 바뀌어도 M2가 가려지지 않는지 본다. 접기 대신 실제로 날씨 쪽으로 넘긴다.
    # build-138: 점 줄을 없애고 넘김 단추 하나로 돌려 쓴다(물때 → 바람·밀림 → 날씨).
    #   쪽 번호가 아니라 **주제**로 날씨 쪽까지 넘긴다 — 주제 수는 자료에 따라 둘이거나 셋이다.
    for _ in range(4):
        if E("(document.querySelector('#ncSlide>.ncpg:not([inert])')||{}).dataset?.topic")=='날씨': break
        E("{const b=document.querySelector('#ncNext'); if(b&&!b.hidden)b.click();}"); pg.wait_for_timeout(300)
    w4=E(R); sd2=E(SIDE)
    fab=E("Math.round(document.querySelector('#biteFab').getBoundingClientRect().top)")
    hits=E("[...document.querySelectorAll('.side .ibtn')].map(b=>{const r=b.getBoundingClientRect();return b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))})")
    check('N4 날씨 쪽에서도 오른쪽 세 버튼이 지금 카드·입질 버튼과 떨어져 닿음', E("(document.querySelector('#ncSlide>.ncpg:not([inert])')||{}).dataset?.topic")=='날씨' and sd2==sd and w4[1]<sd2[0] and sd2[3]<fab and hits==[True]*3, [w4,sd2,fab,hits])
    E("[...document.querySelectorAll('#ncDots button')].find(b=>b.dataset.ncp==='0')?.click()"); pg.wait_for_timeout(300)
    # N5는 긴 관측소 이름이 M3 폭이나 시각 표시를 밀지 않는지 본다. 이름은 한 줄 말줄임이 현행 규칙이다.
    E("document.querySelector('#tideChip').innerHTML='<span class=stn>'+ '아주긴관측소이름'.repeat(8)+'</span><span class=tmain>만조 05:26</span>'")
    lc=E("(()=>{const s=document.querySelector('#tideChip .stn'), t=document.querySelector('#tideChip .tmain');const p=document.querySelector('#ncPg1').getBoundingClientRect(), r=t.getBoundingClientRect();return [s.scrollWidth>s.clientWidth,getComputedStyle(s).textOverflow,r.right<=p.right,t.scrollWidth<=t.clientWidth,t.textContent]})()")
    w5=E(R)
    check('N5 아주 긴 관측소 이름만 말줄임, 같은 쪽의 시각과 카드 폭 유지', lc==[True,'ellipsis',True,True,'만조 05:26'] and w5[:2]==w4[:2], [lc,w5])
    E("__QA.updateTideChips()")
    TE='⚙⚠⛴🌬🗑🗺🛰🌡🌧☀☁'
    def bad(t): return [m.group(0)+'?' for m in re.finditer('['+TE+'](?!️)',t)]
    src=(QA_DIR / 'index.html').read_text(encoding='utf-8').replace('\\\\uFE0F','️')
    found=bad(src)
    texts=[]
    E("__QA.select(34.92,128.07,'시험 자리')"); pg.wait_for_timeout(600); texts.append(E("document.body.innerText"))
    for js in ["document.querySelector('#layersBtn').click()","document.querySelector('#setBtn').click()","document.querySelector('#tideChip').click()","document.querySelector('#planBtn').click()","document.querySelector('#favBtn').click()"]:
        E(js); pg.wait_for_timeout(700); texts.append(E("document.body.innerText")); E("while(window.__onBack&&window.__onBack()){}")
    for t in ['plan','log','rec']:
        E("document.querySelector('#planBtn').click()"); E(f"document.querySelector('.ptabs [data-tab={t}]').click()"); pg.wait_for_timeout(1200); texts.append(E("document.body.innerText")); E("while(window.__onBack&&window.__onBack()){}")
    fr=[x for t in texts for x in bad(t)]
    check('N6 FE0F 빠진 그림 글자 없음 (코드 전체 + 메인·시트·P1~P5·탭 화면 글 전체)', not found and not fr, [found[:5],fr[:5]])
    E("__QA.select(34.92,128.07,'시험 자리')"); pg.wait_for_timeout(600)
    weather=E("""['wind','moon'].map(symbol=>{
      const icon=document.querySelector('#iMore > div > i > svg[data-symbol="'+symbol+'"]');
      const cell=icon?.closest('#iMore > div');
      return [!!icon,[...(cell?.querySelectorAll(':scope > b.num')||[])].map(n=>n.textContent)];
    })""")
    check('N7 지점 시트 바람·달 줄: 그림·숫자를 따로 (흐림 방지)',
          all(icon and any(re.search(r'[0-9]',num) for num in numbers) for icon,numbers in weather), weather)
    E("""(()=>{const now=Date.now(); __QA.CF.on=true; __QA.CF.st=[{c:'TT01',n:'시험지점',la:34.9216,lo:128.07}]; __QA.CF.ser.set('TT01',{t:[now-7200e3,now+7200e3],vE:[-1,-1],vN:[1,1]});})()""")
    t1=E("__QA.cfNearText(34.92,128.07,__QA.tH())"); t2=E("__QA.cfNearText(34.928,128.07,__QA.tH())")
    check('N8 근처(500m 안) 조류예보 지점 값·방향·거리, 멀면 안 보임', '시험지점 0.73 m/s' in t1 and '북서쪽' in t1 and '180m' in t1 and t2=='', [t1,t2])
    E("__QA.updateUI()"); im=E("document.querySelector('#iMore').textContent")
    check('N9 지점 시트에 근처 지점 칸 표시 (build-49: 자리 정보 2×2의 "📍 조류 지점")', '가까운 유속 관측점' in im and '시험지점' in im, im[:120])
    ac=E("""(()=>{const gx=40,gy=40,ch=new Uint8Array(gx*gy).fill(1); for(let y=0;y<gy;y++)for(let x=15;x<=20;x++)ch[y*gx+x]=0;
      const T={gx,gy,solid:ch}, open={gx,gy,solid:new Uint8Array(gx*gy)};
      const a=__QA.anchorCells(T,{cx:17,cy:20,vE:0,vN:1.5},94), b=__QA.anchorCells(open,{cx:17,cy:20,vE:0,vN:1.5},94), c=__QA.anchorCells(T,{cx:17,cy:20,vE:0,vN:0},94);
      return [a.length, a.filter(z=>z[1]<1).length, b.length, c.length, Math.min(...a.map(z=>z[0]%gx)), Math.max(...a.map(z=>z[0]%gx))];})()""")
    check('N10 연결된 수로 안에서만 보정하고 한 칸에서만 가중치 최대', ac[0]>30 and ac[1]==ac[0]-1 and ac[2]>ac[0] and ac[3]==ac[0] and ac[4:]==[15,20], ac)
    diagnostic=E("__QA.runDiag()")
    check('항내 진단에 기본·항내 벡터, 예보 시각, 지점 앞뒤 포함',
          all(k in diagnostic for k in ['항내 추정 시각','기본 예보','-250m','250m',' · 기본 ',' · 항내 ','위성 수온 표시']), diagnostic[:220])
    # N11~N14(예전 M8 끌기)는 build-41 REQ-70에서 방식이 바뀌어 qa_b41로 옮김
    E("__QA.pointView('none')")
    go(13,34.882,128.096,6000)
    E("document.querySelector('#slider').dispatchEvent(new Event('input'))")
    line=E("document.querySelector('#mnSpd').textContent")
    check('K2 유속 줄에 숫자가 실제로 들어간다(빈 줄이 아니다)', bool(re.search(r'[0-9]',line)), line)
    check('N15 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
