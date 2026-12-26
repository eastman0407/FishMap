"""r39 가장자리 감쇠(A8·A9): 점 하나/삼각형 경계에서 흐름선용 속도가 어떻게 줄어드는지 잰다.
A8 단일 점 0.300kn — 거리 0·0.015°·0.029°에서 표시 속도(=값×min(1,support)), 0.031°는 null
A9 삼각형 경계(변 0.04°) 안/밖 ±1e-6° 단차 ≤ 10% — 넘으면 ③ 적용 보류 신호"""
import json
from pathlib import Path

src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8')
exec(src.split('\nwith sync_playwright() as playwright:')[0])

MEASURE = r"""() => {
  const {ROMS, realAt, setPref} = __QA;
  setPref('speedUnit','kn'); setPref('dirIsFrom','false'); ROMS.run='qa-rim';
  const x=1280,y=348, b={s:y/10,n:(y+1)/10,w:x/10,e:(x+1)/10};
  const put=pts=>{ROMS.mem.clear(); ROMS.memRev++;
    const items=[]; for(const [lat,lon] of pts) for(const time of ['09:00','11:00'])
      items.push({lat,lon,dir:90,speed:0.3,time:'2026-12-08T'+time+':00+09:00'});
    ROMS.mem.set('p66_'+x+'_'+y,{items,b,at:1,run:ROMS.run}); ROMS.memRev++;};
  const disp=v=>v?Math.hypot(v.vE,v.vN)*(v.rim&&v.support<0.25?v.support/0.25:1):null;
  const at=(lat,lon)=>{const v=realAt(lat,lon,10); return v?{raw:Math.hypot(v.vE,v.vN),shown:disp(v),support:v.support??null}:null;};
  // A8: 점 하나
  const P=[34.855,128.055]; put([P]);
  const single=[0,0.015,0.029,0.031].map(d=>[d,at(P[0],P[1]+d/ Math.cos(34.855*Math.PI/180)*1)]);
  // A9: 변 0.04° 격자 3×3의 남쪽 가장자리 한가운데
  const pts=[]; for(let j=0;j<3;j++)for(let i=0;i<3;i++)pts.push([34.810+0.035*j,128.010+0.04*i]);
  put(pts);
  const lon=128.030, edgeLat=34.810;
  const inside=at(edgeLat+1e-6,lon), outside=at(edgeLat-1e-6,lon);
  const cornerOut=at(edgeLat-1e-6,128.010), cornerIn=at(edgeLat+1e-6,128.010);
  return {single,inside,outside,cornerIn,cornerOut};
}"""
with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = page_for(browser, False)
    data = page.evaluate(MEASURE)
    print(json.dumps(data, ensure_ascii=False))
    s = {d: v for d, v in data['single']}
    ok8 = (s[0] and abs(s[0]['shown']-0.3) < 1e-3 and s[0.015] and s[0.015]['shown'] < 0.3 and s[0.015]['shown'] > 0.05 and s[0.029] and s[0.029]['shown'] < 0.01
           and s[0.015]['shown'] > s[0.029]['shown'])
    print('✅' if ok8 else '❌', 'A8 단일 점: 감쇠가 거리에 따라 줄어듦', [(d, v and round(v['shown'], 4)) for d, v in data['single']])
    i, o = data['inside'], data['outside']
    jump = abs(i['shown']-o['shown'])/i['shown'] if i and o else None
    ok9 = jump is not None and jump <= 0.10
    print('✅' if ok9 else '❌', 'A9 삼각형 경계 단차 ≤ 10%', jump)
    browser.close()
print(f'결과: {bool(ok8)+bool(ok9)}/2')
raise SystemExit(0 if ok8 and ok9 else 1)
