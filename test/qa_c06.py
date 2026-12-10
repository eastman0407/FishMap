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

    # 2026-12-07 build-133: 0.9·1.0·1.7배를 도입하고 큰 글씨 잘림을 줄이도록 글자 토큰을 바꿨다.
    # T-R06에서 크게를 1.3배로 바꿨다.
    # 안내는 세 배수에서 공통 토큰을 따르고 본문에는 12px 바닥을 적용한다.
    E("document.querySelector('#onb').hidden=false")
    previous=E("document.documentElement.dataset.fs")
    samples=[]
    for scale, factor in [('s',0.9),('m',1.0),('l',1.3)]:
        pg.locator(f'#fontSeg button[data-fs={scale}]').evaluate('b=>b.click()')
        v=E("(()=>{"+G+"""
            const r=document.querySelector('#onb').getBoundingClientRect();
            const button=document.querySelector('#onbX').getBoundingClientRect();
            const probe=document.createElement('span');
            probe.style.boxShadow='var(--shadow-2)';
            document.body.append(probe);
            const shadow=getComputedStyle(probe).boxShadow;
            probe.remove();
            return {body:parseFloat(g('#onb','font-size')), title:parseFloat(g('#onb .onbH','font-size')),
                    captionToken:parseFloat(T('--fs-caption')), bodyToken:parseFloat(T('--fs-body')),
                    scale:Number(T('--fs')), radius:g('#onb','border-radius'),
                    buttonRadius:g('#onbX','border-radius'), buttonMin:g('#onbX','min-height'),
                    buttonHeight:button.height, inside:r.width>0&&r.height>0&&r.left>=0&&r.top>=0&&
                        r.right<=innerWidth&&r.bottom<=innerHeight,
                    shadow:g('#onb','box-shadow'), expectedShadow:shadow};
        })()""")
        samples.append((factor,v))
    pg.locator(f'#fontSeg button[data-fs={previous}]').evaluate('b=>b.click()')
    check('C4 처음 안내 세 배수의 토큰·본문 12px 바닥·둥글기·44px 단추·화면 안·그림자',
          all(v['scale']==factor and v['body']>=12
              and math.isclose(v['body'],max(12,v['captionToken']*factor),abs_tol=1e-6)
              and math.isclose(v['title'],v['bodyToken']*factor,abs_tol=1e-6)
              and v['radius']=='16px' and v['buttonRadius']=='12px'
              and v['buttonMin']=='44px' and v['buttonHeight']>=44 and v['inside']
              and v['shadow']==v['expectedShadow']!='none' for factor,v in samples), samples)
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
    # 🔴 2026-12-08 (build-133 재설계 받기, 사용자 결정 ㄱ): 글자 단계가 `12·15·19·24·30`에서
    #   `13·14·17·21·26`으로 **바뀌었다**(세 배수 0.9·1.0·1.7에서 큰글씨 잘림을 막으면서
    #   보조 글자 12px 바닥을 지키려고). 느슨하게 푸는 대신 **다섯 값을 그대로 못박아**
    #   몰래 바뀌는 것을 잡는다. 본문부터 위로는 1.19~1.34 조건을 **그대로 둔다.**
    #   🔴 갚을 빚: 설명 13 → 본문 14는 **1.08배라 눈으로 거의 구별이 안 된다.**
    #   글자 체계를 다음에 손볼 때 같이 본다(백로그 E-OLD).
    check('C9 글자 단계 다섯 값이 설계대로이고, 본문 위로는 1.19~1.34배로 고르다',
          v[0]==[13,14,17,21,26] and all(1.19<=r<=1.34 for r in ratios[1:]), v)

    # ---- C-05-6 그림자가 둘뿐인가 ----
    v=E("(()=>{"+G+"return [T('--shadow-1'),T('--shadow-2'),T('--shadow-3'),T('--shadow-4')]})()")
    check('C10 그림자 토큰이 둘뿐이다 (붙어 있는 것 / 떠 있는 것)', v[0]!='' and v[1]!='' and v[2]=='' and v[3]=='', v)

    E("__QA.setTheme('dark')")
    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
    print(f'결과 {sum(res)}/{len(res)}')
''')
