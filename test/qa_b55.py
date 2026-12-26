# build-55 시험 (3묶음): U-48 지금 카드 쪽 넘기기 + 날씨 그림, U-45 추천 목록 카드
import sys
_c=open('test/qa_b49.py').read()
head=_c.split("    # ── U-10 상태창 ──")[0]
body=r'''
    go(13,34.92,128.07,0); pg.wait_for_timeout(1800)
    pg.locator('#todayMapDetails summary').click()
    pg.locator('#nowCard').scroll_into_view_if_needed()
    E("__QA.nowView('now')"); pg.wait_for_timeout(400)
    R=lambda q:E(f"(()=>{{const e=document.querySelector('{q}'); if(!e)return null; const b=e.getBoundingClientRect(); return [Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)];}})()")
    check('C1 접기·끌기 손잡이 없어짐 + 탭 줄 + 쪽 영역', E("!document.querySelector('#nowFold')&&!document.querySelector('#nowGrip')&&!!document.querySelector('#ncPages')&&!!document.querySelector('#nowSeg')"), None)
    h=E("document.querySelector('#nowCard').offsetHeight")
    check('C2 지금 카드 높이 ≤ 125px (시안 97)', h<=125, h)
    # 🔴 2026-12-08 (build-138): 점 줄(`#ncDots`)은 누름 범위가 11×9px밖에 안 돼 **없앴다.**
    #   넘김은 오른쪽 넘김 단추(`#ncNext`)와 쓸기로 한다. 재던 뜻(1쪽에 물때 칩이 보이고
    #   넘길 길이 있다)은 그대로라 **지금 길**로 잰다. 칩 속도 `.tmain` → `.ncline.top`으로 바뀌었다.
    sty=E("[document.querySelector('#tideChip').offsetParent!==null, document.querySelector('#tideChip .ncline.top')?.textContent, !document.querySelector('#ncNext').hidden, window.__QA.NCP.n]")
    check('C3 1쪽: 물때 칩 보임, 넘길 길 있음', sty[0] and sty[2], sty)
    # 쪽이 셋(물때·바람밀림·날씨)이 되어 날씨는 더 이상 1번이 아니다. 주제로 찾아간다.
    E("(()=>{const ps=[...document.querySelector('#ncSlide').children]; const i=ps.findIndex(p=>p.dataset.topic==='날씨'); __QA.ncGo(i<0?ps.length-1:i,true);})()"); pg.wait_for_timeout(300)
    # 🔴 2026-12-08 (build-138): 날씨 값이 `#wxChip` 한 곳에 있지 않다. 큰글씨에서 한 줄이
    #   모자라 **하늘·내일을 `#ncPg3`(주제 '하늘')으로 분리**했다. 재던 뜻은 그대로이므로
    #   날씨·하늘 **두 쪽을 함께** 읽는다.
    wt=E("(()=>{const t=['#ncPg2','#ncPg3'].map(s=>document.querySelector(s)).filter(Boolean).map(e=>e.textContent).join(' ');return t;})()")
    ov=E("[...document.querySelectorAll('.ncpg')].map(p=>p.scrollWidth<=p.clientWidth+1)")
    check("C4 2쪽: 수온 칩에 '내일 ±0.0' 글자 + 칩이 안 잘림", ('내일' in (wt or '') and re.search(r'[+−]\d\.\d',wt or '')) and all(ov), [wt,ov])
    E("__QA.ncGo(0,true)"); pg.wait_for_timeout(250)
    box=R('#ncPages')
    c0=E("[__QA.map.getCenter().lat,__QA.map.getCenter().lng]")
    def drag(dx,dur):
        x,y,w,h=R('#ncPages'); cx,cy=x+w/2,y+h/2
        pg.mouse.move(cx,cy); pg.mouse.down(); n=6 if dur else 1
        for k in range(1,n+1):
            pg.mouse.move(cx+dx*k/n,cy)
            if dur: pg.wait_for_timeout(int(dur/n))
        pg.mouse.up(); pg.wait_for_timeout(350)
    drag(-30,700); i1=E("__QA.NCP.i")      # 짧고 느림 (폭 10% 안팎) → 제자리
    check('S1 조금만(30px) 천천히 밀면 제자리', i1==0, i1)
    drag(-int(box[2]*0.4),700); i2=E("__QA.NCP.i")
    check('S2 폭 30% 넘게 밀면 다음 쪽으로 딱 넘어감', i2==1, [i2,box[2]])
    drag(80,0); i3=E("__QA.NCP.i")
    check('S3 짧아도 빠르게 튕기면 이전 쪽', i3==0, i3)
    c1=E("[__QA.map.getCenter().lat,__QA.map.getCenter().lng]")
    check('S4 카드 위에서 밀어도 지도는 안 움직임', c0==c1, [c0,c1])
    # 칩 눌림은 살아 있음
    E("__QA.ncGo(0,true)"); pg.wait_for_timeout(200)
    # 날씨 그림
    # build-127: 같은 기상 분류에 날씨 SVG가 쓰인다.
    ic=E("""(()=>{const out={}; for(const [k,w] of Object.entries({sun:{sky:1,pty:0},cloud:{sky:3,pty:0},grey:{sky:4,pty:0},rain:{sky:4,pty:1},shower:{sky:3,pty:4},sleet:{sky:4,pty:2},snow:{sky:4,pty:3}})){const r=__QA.wxIcon(w,12); out[k]=[r.e,r.t];} const n=__QA.wxIcon({sky:1,pty:0},23); out.night=[n.e,n.t]; return out;})()""")
    want={'sun':['sun',''],'cloud':['partly-cloud',''],'grey':['cloud',''],'rain':['rain','비'],'shower':['shower','소나기'],'sleet':['sleet','비/눈'],'snow':['snow','눈'],'night':['moon','']}
    check('W1 날씨 그림: 맑음·구름많음·흐림·맑은 밤은 그림만, 비·소나기·비/눈·눈은 그림과 글자', ic==want, ic)
    # 큰 글씨: 최대 두 쪽에서 줄바꿈
    E("document.documentElement.style.fontSize='130%'; __QA.ncRepage()"); pg.wait_for_timeout(300)
    r130=E("[__QA.NCP.n,[...document.querySelectorAll('.ncpg')].every(p=>p.scrollWidth<=p.clientWidth+1)]")
    E("document.documentElement.style.fontSize='200%'; __QA.ncRepage()"); pg.wait_for_timeout(300)
    r200=E("[__QA.NCP.n,[...document.querySelectorAll('.ncpg')].every(p=>p.scrollWidth<=p.clientWidth+1)]")
    # 🔴 2026-12-08 (build-138): 쪽을 **주제**로 나눴다(물때·바람·밀림·날씨·하늘). 큰글씨에서
    #   한 줄 폭이 모자라 생긴 변경이다 — 쪽 수가 둘로 고정일 수 없다. 재던 뜻 둘은 그대로다:
    #   ①칩이 안 잘린다 ②**글씨를 키워도 쪽 수가 안 변한다**(값으로 정하지 배수로 정하지 않는다).
    check('B1 큰 글씨(130%·200%)에서도 칩이 안 잘리고, 쪽 수가 안 변한다',
          r130[1] and r200[1] and r200[0]==r130[0] and 1<=r130[0]<=4, [r130,r200])
    E("document.documentElement.style.fontSize=''; __QA.ncRepage()")
    # 오늘 추천 보기 ↔ 지금
    E("__QA.nowView('rec')"); pg.wait_for_timeout(300)
    v1=E("[getComputedStyle(document.querySelector('#ncPages')).display,getComputedStyle(document.querySelector('#nowRec')).display]")
    E("__QA.nowView('now')"); pg.wait_for_timeout(300)
    v2=E("getComputedStyle(document.querySelector('#ncPages')).display")
    check('V1 ⭐ 오늘 추천으로 바꾸면 쪽 영역 숨고, 지금으로 돌아오면 다시 보임', v1[0]=='none' and v1[1]!='none' and v2!='none', [v1,v2])
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
'''
pre,inner=head.split("exec(src+r'''")
exec(pre+"exec(src+r'''"+inner+body+"''')")
