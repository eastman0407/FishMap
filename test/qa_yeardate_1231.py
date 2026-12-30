# 고른 출조 날짜는 자정이 지나도 그 날짜, 사진에 시간대가 있으면 그 시간대로 읽는다
from pathlib import Path
src = (Path(__file__).parent / 'qa_away_1228.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
with sync_playwright() as playwright:
    browser = launch_chromium(playwright); errors = []
    page = open_page(browser, [], errors); page.wait_for_timeout(1500)
    ok = fail = 0
    def check(n, v, extra=''):
        global ok, fail
        ok += bool(v); fail += not v; print(('PASS' if v else 'FAIL'), n, extra)
    r = page.evaluate("""()=>{const s=document.querySelector('#recDay'); __QA.recDayOpts(); s.value='2'; const d=+s.selectedOptions[0].dataset.d;
      for(const o of s.options)o.dataset.d=+o.dataset.d-86400000; s.value='3';   // 어제 만든 목록에서 같은 날을 고른 상태
      __QA.recDayOpts(); return [d,+s.selectedOptions[0].dataset.d];}""")
    check('목록을 다시 만들어도 고른 날짜 유지', r[0] == r[1], r)
    photo = """off=>{const t='2026:12:31 23:55:00', z=off?off+'\\0':'', n=off?2:1, ex=8+18, data=ex+2+12*n+4;
      const b=new Uint8Array(data+20+z.length+8), v=new DataView(b.buffer); b.set([0x4D,0x4D,0,42]); v.setUint32(4,8);
      v.setUint16(8,1); v.setUint16(10,0x8769); v.setUint16(12,4); v.setUint32(14,1); v.setUint32(18,ex);
      v.setUint16(ex,n); const ent=(i,tag,len,at)=>{const e=ex+2+12*i; v.setUint16(e,tag); v.setUint16(e+2,2); v.setUint32(e+4,len); v.setUint32(e+8,at);};
      ent(0,0x9003,20,data); [...t].forEach((c,i)=>b[data+i]=c.charCodeAt(0));
      if(off){ent(1,0x9011,z.length,data+20); [...z].forEach((c,i)=>b[data+20+i]=c.charCodeAt(0));}
      const j=new Uint8Array(12+b.length); j.set([0xFF,0xD8,0xFF,0xE1,(b.length+8)>>8,(b.length+8)&255,69,120,105,102,0,0]); j.set(b,12);
      return __QA.exifRead(j.buffer)?.t;}"""
    utc = page.evaluate("()=>Date.UTC(2026,11,31,23,55)")
    local = page.evaluate("()=>new Date(2026,11,31,23,55).getTime()")
    r = page.evaluate(photo, '+00:00'); check('사진 시간대 +00:00을 따름', r == utc, [r, utc])
    r = page.evaluate(photo, '+09:00'); check('사진 시간대 +09:00', r == utc - 9 * 3600000, r)
    r = page.evaluate(photo, ''); check('시간대 없으면 폰 시간', r == local, [r, local])
    check('오류 없음', not errors, str(errors[:3]))
    print(f'결과 {ok}/{ok+fail}')
    browser.close()
    if fail: raise SystemExit(1)
