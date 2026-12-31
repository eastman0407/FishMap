"""선상 점수의 앞바다 바람, 히트 기록의 화면 유속 (2026-12-31 사용자 결정)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

JS = r"""async()=>{const Q=__QA, W=Q.WINDMAP, now=Date.now(), cyc=new Date(now-3600e3*2).toISOString().slice(0,13)+':00:00Z';
  const g={lat0:34,dlat:1,ny:3,lon0:127,dlon:1,nx:3}, row=v=>Array(9).fill(v);
  W.data={cycle:cyc,hours:[0,24,48],grid:g,scale:10,u:[row(140),row(140),row(140)],v:[row(0),row(0),row(0)]}; W.at=Date.now(); W.fail=false;
  const mk=()=>({la:34.92,lo:128.07,best:{w:{s:now+3600e3,ms:now+7200e3,t:now+10800e3},sp:.6,f:1},base:.8,wav:0.3,wsp:3,r48:0});
  const out={off:Q.offWind(34.92,128.07,now)};
  Q.setPref('fishWay','w'); const a=mk(); Q.scoreWx(a,null); Q.setPref('fishWay','b'); const b=mk(); Q.scoreWx(b,null);
  out.walk=[a.pen,a.sea,a.score]; out.boat=[b.pen,b.sea,b.wxCap,b.score,b.wspUsed];
  W.data={...W.data,cycle:new Date(now-40*3600e3).toISOString()}; const c=mk(); Q.scoreWx(c,null); out.old=[c.pen,c.sea];
  const r=Q.biteRecord(34.92,128.07,'시험',null,now); out.rec={sp:r.sp,spb:r.spb,has:'spb' in r};
  return out;}"""

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(800)
    r = page.evaluate(JS)
    check('B1 앞바다 바람 14m/s를 읽는다', abs(r['off'] - 14) < 0.1, r['off'])
    check('B2 워킹은 앞바다 바람을 보지 않는다', r['walk'][0] == 0 and not r['walk'][1], r['walk'])
    check('B3 선상은 감점하고 상한을 건다', r['boat'][0] > 0.1 and r['boat'][1] and r['boat'][2] and abs(r['boat'][4] - 14) < 0.1, r['boat'])
    check('B4 하루 반 넘은 앞바다 예보는 쓰지 않는다', r['old'] == [0, False], r['old'])
    check('B5 히트 기록에 큰 바다 값 칸(spb)이 있다', r['rec']['has'], r['rec'])
    check('B6 오류 없음', not errors, errors)
    browser.close()
