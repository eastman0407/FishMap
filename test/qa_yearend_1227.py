"""해가 바뀔 때의 날짜별 달력·서해 물때 이름·비교의 비·초점 (2026-12-27 Codex 검토)."""
from pathlib import Path
exec(Path(__file__).with_name('qa_redesign_fishing.py').read_text(encoding='utf-8').split('with sync_playwright() as playwright:')[0])

with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errors = []
    page = open_page(browser, [], errors)

    r = page.evaluate("""()=>{const P=[['군산',35.97,126.71,1],['평택',36.981,126.802,1],['인천',37.45,126.6,1],['태안',36.75,126.13,1],['목포',34.78,126.38,1],['완도',34.31,126.75,0],['여수',34.74,127.74,0],['삼천포',34.92,128.07,0],['포항',36.03,129.38,0],['제주',33.52,126.54,0]];
      return P.filter(([n,la,lo,w])=>__QA.isWestSea(la,lo)!==!!w).map(x=>x[0]);}""")
    check('Y1 서해 안쪽 항구(군산·평택)는 7물때식, 남해·동해·제주는 8물때식', r == [], r)

    page.evaluate("""()=>{const D=864e5, t=__QA.tideDay(), mk=(d,wins)=>({d,md:__QA.mulddae(d+432e5,false),str:'',ex:[],wins,sun:null,rg:null});
      const w=d=>[{s:d+36e6,t:d+468e5,x:{hi:true,ms:d+414e5},gold:''}];
      __QA.PLAN.res={base:{la:34.92,lo:128.07,n:'시험'},st:{n:'삼천포',km:1},days:[mk(t,w(t)),mk(t+D,w(t+D)),mk(t+2*D,[])]}; __QA.PLAN.sel=2; document.querySelector('#planPanel').classList.add('show'); document.querySelector('.ptabs [data-tab=plan]').click(); __QA.renderPlan();}""")
    r = page.evaluate("()=>document.querySelector('#planDay').textContent")
    check("Y2 앞날의 조석이 비면 '오늘 남은 시간이 없다'고 하지 않는다", '이 날 조석 자료를 아직 못 받았어요' in r and '오늘 남은' not in r, r[:120])

    r = page.evaluate("()=>{const b=document.querySelector('#planCal [data-pi=\"1\"]'); b.focus(); b.click(); return document.activeElement?.dataset?.pi;}")
    check('Y3 달력에서 날짜를 고른 뒤 초점이 그 날짜에 남는다', r == '1', r)

    r = page.evaluate("""()=>{const R=Date, off=864e5; class S extends R{constructor(...a){a.length?super(...a):super(R.now()+off);} static now(){return R.now()+off;}} window.Date=S;
      try{document.querySelector('#pdRec').click(); return document.querySelector('#recDay').value;}finally{window.Date=R;}}""")
    check('Y4 자정을 넘긴 뒤 이 날 추천을 눌러도 화면에 보이는 날짜를 추천한다', r == '0', r)
    page.evaluate("()=>{__QA.PLAN.res=null; document.querySelector('#planPanel').classList.remove('show');}")

    r = page.evaluate("""()=>{const now=Date.now(), h=new Date(now).setMinutes(0,0,0), g=(nx)=>({nx,ny:70}), times=[h,h+36e5,h+72e5], D=nx=>({grid:g(nx),times,...Object.fromEntries(['wav','wsp','pcp','sky','pty','pop','tmp','vec','uuu','vvv','wsd','reh'].map(k=>[k,[1,1,1]]))});
      const was=AndroidBridge.getPref('rainMem'), w=[{wx:D(80),rain:{obs:null}},{wx:D(81),rain:{obs:null}}], at=[h,h], past=new Date(now).setHours(0,0,0,0);
      __QA.setPref('rainMem',JSON.stringify({'80,70':{[past]:12}})); const one=__QA.compareSame(w,at).map(x=>x.wx.grid);
      __QA.setPref('rainMem',JSON.stringify({'80,70':{[past]:12},'81,70':{[past]:3}})); const both=__QA.compareSame(w,at).map(x=>x.wx.grid?.nx); __QA.setPref('rainMem',was||'{}'); return [one,both];}""")
    check('Y5 적어 둔 비가 한쪽 자리에만 있으면 두 자리 모두 빼고 견준다', r == [[None, None], [80, 81]], r)

    r = page.evaluate("""async()=>{const i=document.createElement('input'); i.id='시험칸'; const b=document.createElement('button'); b.dataset.fishpick='시험칸'; b.textContent='목록'; document.body.append(i,b); b.click(); await new Promise(r=>setTimeout(r,300));
      document.querySelector('#fishPickClose').click(); const a=document.activeElement===b; b.click(); await new Promise(r=>setTimeout(r,300)); document.querySelector('#fpGrid [data-fpname]').click(); const c=document.activeElement===i&&!!i.value; i.remove(); b.remove(); return [a,c];}""")
    check('Y6 어종 목록을 그냥 닫으면 목록 단추로, 고르면 입력칸으로 초점이 간다', r == [True, True], r)
    check('Y7 화면 오류 없음', not errors, errors)
    browser.close()
