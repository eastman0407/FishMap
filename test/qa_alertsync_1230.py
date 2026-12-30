# 켜 둔 안전 알림은 새 예보의 시각을 따라가고, 예보가 끊기면 '다음 만조'로 치지 않는다
from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(2500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra)
    r = page.evaluate("""()=>{const H=3600e3, ex=(a)=>({ex:a.map(([h,hi])=>({ms:h*H,hi}))});
      return [__QA.tideJoined(ex([[0,true],[6,false],[12,true]]),3*H,12*H), __QA.tideJoined(ex([[0,true],[30,true]]),3*H,30*H)]}""")
    check('이어진 예보는 참, 하루가 빠지면 거짓', r == [True, False], r)
    r = page.evaluate("""async()=>{const at={lat:34.9283,lng:128.0700}, t=__QA.tideFor(at.lat,at.lng); if(!t)return 'no tide';
      const hi=(await __QA.alertEvents(at.lat,at.lng,t,{rock:null},0,'')).find(e=>e.kind==='hi'); if(!hi)return 'no hi';
      const old=hi.ms+3600e3; __QA.setPref('alertSet',JSON.stringify({...at,name:'시험',items:[{id:11,kind:'hi',ms:old,at:old-3600e3<Date.now()?Date.now()+600000:old-3600e3,deadline:old-3600e3,title:'t',text:'x'}]}));
      await __QA.alertResync(); return [__QA.loadAlert().items[0].ms-hi.ms, __QA.loadAlert().items.length]}""")
    check('한 시간 밀린 알림이 새 예보 시각으로 옮겨짐', r == [0, 1], r)
    check('오류 없음', not errors, str(errors[:3]))
    print(f'{ok}/{ok+fail}')
    browser.close()
    if fail: raise SystemExit(1)
