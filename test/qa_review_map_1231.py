from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [[34.925, 128.07, 1, -1.2]], errors); page.wait_for_timeout(1500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra, flush=True)
    page.evaluate("()=>{__QA.setPref('serverUrl','http://ocean.test');}")
    r = page.evaluate("""async()=>{const real=window.fetch; let bad=false; const O=__QA.OCEAN, A={lat:35.1,lng:129.1}, hours=[0,3,6], pt={cycle:new Date(Date.now()-36e5).toISOString(),hours,wind:{u:[4,4,4],v:[0,0,0],gust:[5,5,5]},wave:null}, w=ms=>new Promise(r=>setTimeout(r,ms)), out={};
      window.fetch=(u,o)=>String(u).includes('/ocean/point')?w(150).then(()=>{if(bad)throw new Error('x'); return new Response(JSON.stringify(pt),{status:200});}):real(u,o);
      localStorage.removeItem('oceanLast'); O.key=''; O.at=0; __QA.oceanLoad(A,()=>{},false); await w(300); out.first=!!O.data;
      O.at=Date.now()-31*60e3; bad=true; __QA.oceanLoad(A,()=>{},false); out.during=!!O.data; await w(300); out.after=!!O.data; out.old=O.old; out.next=Math.round((1800e3-(Date.now()-O.at))/1000);
      O.at=0; O.data&&(O.data={...O.data,cycle:new Date(Date.now()-80*36e5).toISOString()}); __QA.oceanLoad(A,()=>{},false); await w(300); out.tooOld=!!O.data; window.fetch=real; return out;}""")
    check('1 다시 받다 끊겨도 보이던 10일 예보 유지', r['first'] and r['during'] and r['after'] and r['old'] and 55 <= r['next'] <= 61 and not r['tooOld'], r)
    page.evaluate("()=>{document.querySelector('[data-main-tab=map]').click();}")
    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), b={la:33.3,lo:126.9}, P=__QA.PLAN, real=AndroidBridge.httpGet; let n=0; P.wx=null;
      AndroidBridge.httpGet=(u,id)=>{if(String(u).includes('getVilageFcst'))n++; setTimeout(()=>window.__nativeCb(id,500,'x'),5);}; __QA.planWx(b); await w(400); const a=n; if(P.wx)P.wx.at=Date.now()-2*60e3; __QA.planWx(b); await w(400); AndroidBridge.httpGet=real; return [a,n];}""")
    check('2 날짜별 날씨를 못 받으면 1분 뒤 다시 묻는다', r[0] > 0 and r[1] > r[0], r)
    r = page.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)), out={}; let hit; const real=L.circleMarker; L.circleMarker=()=>({on(e,f){hit=f;return this;},addTo(){return this;}});
      __QA.ROCK.on=true; __QA.ROCK.data=[[34.925,128.07,1,-1.2]]; __QA.map.getZoom=()=>14; __QA.map.getBounds=()=>({pad(){return this;},getSouth:()=>34,getNorth:()=>36,getWest:()=>127,getEast:()=>129});
      const tap=async()=>{await __QA.drawRocks(); hit&&hit({}); await w(60); return document.querySelector('#toast').innerText;}; out.tide=!!__QA.TIDE.cur;
      __QA.NOWF.on=true; __QA.setT(__QA.nowMin()); out.now=await tap(); __QA.NOWF.on=false; __QA.setT(1440+300); out.tomorrow=await tap(); L.circleMarker=real; __QA.ROCK.on=false; out.tags=[60,1500,2940,1440*5].map(__QA.dayTag); return out;}""")
    check('3 막대가 내일이면 바위를 지금이라 하지 않는다', '지금은' in r['now'] and '지금은' not in r['tomorrow'] and '내일 05:00에는' in r['tomorrow'], r)
    check('3b 사흘 뒤부터 날짜', r['tags'][:3] == ['오늘', '내일', '모레'] and '/' in r['tags'][3], r['tags'])
    page.evaluate("()=>document.querySelector('#planBtn').click()"); page.wait_for_function("()=>__QA.PLAN.res&&!__QA.PLAN.busy", timeout=9000)
    page.evaluate("()=>document.querySelector('.ptabs [data-tab=plan]').click()"); page.wait_for_timeout(300)
    r = page.evaluate("""()=>{const c=[...document.querySelectorAll('#planCal .pc')], i=c.findIndex(e=>e.classList.contains('today')); c[i+9].click(); const P=__QA.PLAN; return [P.sel,P.res.days[P.sel].d,P.res.days[0].d+7*864e5];}""")
    page.clock.set_fixed_time((r[2] + 10 * 3600e3) / 1000)
    q = page.evaluate("async()=>{await __QA.buildPlan(); const P=__QA.PLAN; return [P.sel,P.res?.days[P.sel]?.d,P.res?.days[0].d];}")
    check('4 주가 바뀌어도 고른 날짜 그대로', q[2] == r[2] and q[1] == r[1], [r, q])
    check('오류 없음', not errors, errors[:3])
    print(f'결과 {ok}/{ok + fail}', flush=True); browser.close()
