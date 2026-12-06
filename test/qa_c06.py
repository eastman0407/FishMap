# build-119 C-06 정리분 지키기: C-06-6 가림막 하나 · C-06-8 밝은 모드 죽은 토큰 · C-06-9 떠 있는 판 몸통 통일
#   · C-05-1 겉에서 색 빼기 · C-05-4 글자 단계 · C-05-6 그림자 둘
# 왜 시험으로 남기나: 이 여섯은 전부 '값을 한 군데로 모은 것'이다. 모아 둔 것은
#   다음에 누가 한 군데만 고치면 소리 없이 다시 갈라진다. 갈라지는 순간을 잡는 시험이다.
from qa_paths import shot
import math, sys
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0]
exec(src+r'''
    go(13,34.92,128.07,1200)
    G=r"""const g=(s,p)=>getComputedStyle(document.querySelector(s)).getPropertyValue(p).trim();
           const T=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();"""

    # ---- C-06-6 가림막 ----
    E("document.querySelector('#xferAsk').style.display='flex';document.querySelector('#biteAsk').style.display='flex';document.querySelector('#favPanel').classList.add('show')")
    pg.wait_for_timeout(200)
    v=E("(()=>{"+G+"return [g('#xferAsk','background-color'),g('#biteAsk','background-color'),g('#favPanel','background-color'),T('--scrim')]})()")
    check('C1 뒤를 가리는 짙기가 한 값 (.panel·입질 묻기·넘겨받기)', len(set(v[:3]))==1 and '0.5' in v[0] and v[3]!='', v)

    v=E("(()=>{"+G+"const r=document.querySelector('#biteAsk').getBoundingClientRect();"
        "return [Math.round(r.width),Math.round(r.height),g('#biteAsk','align-items'),g('#biteAsk','justify-content'),g('#biteAsk','position'),g('#biteAsk','z-index'),innerWidth,innerHeight]})()")
    check('C2 묻는 모달이 화면을 다 덮고 가운데 (class로 뺀 뒤에도)',
          v[0]==v[6] and v[1]==v[7] and v[2]=='center' and v[3]=='center' and v[4]=='fixed' and v[5]=='3000', v)

    # display를 class로 내렸으니 JS가 여닫는 길이 살아 있어야 한다
    E("document.querySelector('#biteAsk').style.display='none'"); pg.wait_for_timeout(80)
    a=E("(()=>{"+G+"return g('#biteAsk','display')})()")
    E("document.querySelector('#biteAsk').style.display='flex'"); pg.wait_for_timeout(80)
    b=E("(()=>{"+G+"return g('#biteAsk','display')})()")
    check('C3 JS로 여닫는 길이 그대로 (인라인이 class를 덮는다)', a=='none' and b=='flex', [a,b])
    E("document.querySelector('#xferAsk').style.display='none';document.querySelector('#biteAsk').style.display='none';document.querySelector('#favPanel').classList.remove('show')")

    # ---- C-05-4·6: 처음 안내가 글자·둥글기 체계 안에 있나 (13px/15px/14px/16px/10px가 날값으로 박혀 있었다) ----
    E("document.querySelector('#onb').hidden=false"); pg.wait_for_timeout(200)
    v=E("(()=>{"+G+"const r=document.querySelector('#onb').getBoundingClientRect();"
        "return [g('#onb','font-size'),g('#onb','border-radius'),g('#onb .onbH','font-size'),g('#onbX','min-height'),g('#onbX','border-radius'),"
        "r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,g('#onb','box-shadow'),T('--shadow-2')]})()")
    # 그림자는 토큰 값과 같은지 본다 (.pbox는 시트라 그림자가 없다 — 비교 대상이 아니다)
    # 브라우저가 돌려주는 모양은 'rgba(..) 0px 6px 18px 0px', 토큰은 '0 6px 18px rgba(..)'다.
    # 적는 순서와 0의 단위가 달라 글자로는 못 비교한다 — 길이(0 제외)와 투명도만 뽑아 맞춘다.
    import re as _re
    px=lambda s:([int(x) for x in _re.findall(r'(\d+)px',s) if int(x)]+
                 [float(x) for x in _re.findall(r'rgba?\([^)]*?([.\d]+)\)',s)])
    check('C4 처음 안내가 글자 단계·둥글기·그림자 토큰을 쓴다 (12·16·15·44·12, 화면 안, --shadow-2)',
          v[0]=='12px' and v[1]=='16px' and v[2]=='15px' and v[3]=='44px' and v[4]=='12px' and v[5]
          and px(v[6])==px(v[7]), v)
    E("document.querySelector('#onb').hidden=true")

    # ---- C-06-9 떠 있는 판 몸통 통일 ----
    E("document.querySelector('#layerPanel').classList.add('show')"); pg.wait_for_timeout(400)
    v=E("(()=>{"+G+"const s=document.querySelector('#layerPanel .pbox'),r=s.getBoundingClientRect();"
        "return [!!s,!document.querySelector('.lsheet'),g('#layerPanel .pbox','max-height'),g('#layerPanel .pbox','overflow-y'),"
        "g('#layerPanel .pbox','border-top-left-radius'),Math.round(r.width),Math.round(innerHeight-r.bottom),Math.round(innerHeight*0.85)]})()")
    check('C5 지도 보기 시트도 .pbox다 (.lsheet 없음, 높이만 85vh로 따로)',
          v[0] and v[1] and math.floor(float(v[2][:-2])+0.5)==v[7] and v[3]=='auto' and v[4]=='16px' and v[5]==E("innerWidth") and v[6]==0, v)
    pg.screenshot(path=shot('shot_layer_pbox.png'))
    E("document.querySelector('#layerPanel').classList.remove('show')")

    # ---- C-06-8 밝은 모드에 밤낚시 토큰을 덧칠하지 않는다 ----
    E("__QA.setTheme('light')"); pg.wait_for_timeout(300)
    lightv=E("(()=>{"+G+"return ['--night-active','--night-backdrop','--night-control','--night-surface'].map(T)})()")
    E("__QA.setTheme('dark')"); pg.wait_for_timeout(200)
    darkv=E("(()=>{"+G+"return ['--night-active','--night-backdrop','--night-control','--night-surface'].map(T)})()")
    check('C6 밝은 모드가 밤낚시 토큰을 회색으로 덧칠하지 않는다 (어두운 값 그대로)',
          lightv==darkv and lightv[3]=='#140505', [lightv,darkv])

    # 지우고 나서 밤낚시가 멀쩡한지
    E("__QA.setTheme('night')"); pg.wait_for_timeout(500)
    v=E("(()=>{"+G+"return [T('--night-surface'),getComputedStyle(document.documentElement).backgroundColor,"
        "getComputedStyle(document.querySelector('.legend')).backgroundColor,"
        "(document.querySelector('meta[name=theme-color]')||{content:'없음'}).content]})()")
    # 테마색 메타는 시험 페이지에 없을 수 있다 — 있으면 따라가는지만 본다
    check('C7 밤낚시 모드가 멀쩡하다 (바탕 검정·범례 #140505)',
          v[0]=='#140505' and v[1]=='rgb(0, 0, 0)' and v[2]=='rgb(20, 5, 5)'
          and (v[3]=='없음' or v[3].lower() in ('#140505','rgb(20, 5, 5)')), v)
    pg.screenshot(path=shot('shot_night.png'))

    # ---- C-05-1 겉에서 색 빼기: 밝은 모드 고른 칸이 청록이면 안 된다 ----
    E("__QA.setTheme('light')"); pg.wait_for_timeout(300)
    v=E("(()=>{"+G+"const c=T('--panel-selected-light').replace('#','');"
        "const r=parseInt(c.slice(0,2),16),gg=parseInt(c.slice(2,4),16),bb=parseInt(c.slice(4,6),16);"
        "return [T('--panel-selected-light'),Math.max(r,gg,bb)-Math.min(r,gg,bb)]})()")
    check('C8 밝은 모드 고른 칸이 중성색이다 (색 치우침 16 이하 — 색은 지도 것이다)', v[1]<=16, v)

    # ---- C-05-4 글자 단계가 고른 비율인가 ----
    v=E("(()=>{"+G+"const n=['--fs-caption','--fs-body','--fs-title','--fs-lg','--fs-hero'].map(x=>parseFloat(T(x)));"
        "return [n,n.slice(1).map((x,i)=>+(x/n[i]).toFixed(2))]})()")
    ratios=v[1]
    check('C9 글자 단계가 1.2~1.33배로 고르다 (전에는 1.18·1.23 뒤 1.54로 튀었다)',
          v[0][0]>=12 and all(1.19<=r<=1.34 for r in ratios), v)

    # ---- C-05-6 그림자가 둘뿐인가 ----
    v=E("(()=>{"+G+"return [T('--shadow-1'),T('--shadow-2'),T('--shadow-3'),T('--shadow-4')]})()")
    check('C10 그림자 토큰이 둘뿐이다 (붙어 있는 것 / 떠 있는 것)', v[0]!='' and v[1]!='' and v[2]=='' and v[3]=='', v)

    E("__QA.setTheme('dark')")
    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
    print(f'결과 {sum(res)}/{len(res)}')
''')
