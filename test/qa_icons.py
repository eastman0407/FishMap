# C-05-3 해도 기호 어휘 지키기 (build-120, 1차 다섯)
# 왜 시험으로 남기나: 이 항목이 build-119에서 막힌 이유가 둘이었다 —
#   (가) "가는 획이 24px에서 사라지면 전부 다시 그려야 한다"는 되돌리기 비용,
#   (나) 시안의 path가 어디에도 안 남아 처음부터 다시 그려야 했던 것.
# (가)는 굵기를 토큰 둘로 뺐으므로 **토큰을 안 쓰는 획이 하나라도 생기면** 다시 살아난다 → I1·I4가 잡는다.
# (나)는 docs/아이콘_해도기호_path.md에 사본을 뒀으므로 **둘이 어긋나면** 또 잃는다 → I7이 잡는다.
from qa_paths import shot
import sys
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0]
exec(src+r'''
    go(13,34.92,128.07,1200)
    G=r"""const g=(s,p)=>getComputedStyle(document.querySelector(s)).getPropertyValue(p).trim();
           const T=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();"""

    # ---- I1 굵기가 토큰 둘에만 적혀 있나 ----
    v=E("(()=>{"+G+"return [T('--ink-bold'),T('--ink-hair'),g('#planBtn .navIcon','stroke-width'),g('#biteFab .fishmapIcon','stroke-width')]})()")
    check('I1 획 굵기가 --ink-bold/--ink-hair 토큰에서 온다 (전에는 1.8px이 class에 박혀 있었다)',
          v[0]=='2.1px' and v[1]=='1.2px' and v[2]=='2.1px' and v[3]=='2.1px', v)

    # ---- I2 끝 각지게·꺾임 miter (어휘 규칙 3) ----
    v=E("(()=>{"+G+"return [g('#planBtn .navIcon','stroke-linecap'),g('#planBtn .navIcon','stroke-linejoin'),"
        "g('#biteFab .fishmapIcon','stroke-linecap'),g('#biteFab .fishmapIcon','stroke-linejoin')]})()")
    check('I2 끝은 butt, 꺾임은 miter (둥근 끝이 기성 묶음 티를 낸다)',
          v==['butt','miter','butt','miter'], v)

    # ---- I3 다섯이 다 그려지나 (빈 path를 넣고도 시험이 통과하면 안 된다) ----
    pg.locator('#layersBtn').click()
    five=['#nightBtn .navIcon','#locBtn .navIcon','#planBtn .navIcon','#layersBtn .navIcon','#biteFab .fishmapIcon']
    v=E("(()=>{return "+str(five).replace("'",'"')+".map(s=>{const e=document.querySelector(s);"
        "if(!e)return null;const b=e.getBBox();"
        "return [Math.round(b.width),Math.round(b.height),e.querySelectorAll('.hair').length,e.querySelectorAll('path,circle,rect').length]})})()")
    check('I3 1차 다섯이 다 그려지고 저마다 가는 획을 가진다',
          len(v)==5 and all(x and x[0]>=10 and x[1]>=10 and x[2]>=1 and x[3]>=2 for x in v), v)
    pg.locator('#layerClose').click()

    # ---- I4 아이콘 안의 획 굵기가 딱 두 가지인가 (어휘 규칙 2) ----
    v=E("(()=>{const o={};document.querySelectorAll('.navIcon,.fishmapIcon').forEach(s=>{"
        "[s,...s.querySelectorAll('*')].forEach(e=>{const w=getComputedStyle(e).strokeWidth;"
        "if(getComputedStyle(e).stroke!=='none')o[w]=(o[w]||0)+1})});return o})()")
    ws=sorted(float(k.replace('px','')) for k in v)
    check('I4 획 굵기가 두 가지뿐이다 (2.1 뜻 / 1.2 둘레)', ws==[1.2,2.1], v)

    # ---- I5 내 위치 네 상태가 서로 갈리나 ----
    def loc():
        return E("(()=>{"+G+"return [g('#locBtn .navIcon .hair','stroke-width'),g('#locBtn .navIcon .crs','display'),"
                 "!!document.querySelector('#locBtn.locating')]})()")
    E("document.querySelector('#locBtn').className='ibtn btn btn--icon'"); base=loc()
    E("document.querySelector('#locBtn').classList.add('on')"); on=loc()
    E("document.querySelector('#locBtn').classList.remove('on');document.querySelector('#locBtn').classList.add('follow')"); fol=loc()
    E("document.querySelector('#locBtn').classList.remove('follow');document.querySelector('#locBtn').classList.add('locating')"); lcg=loc()
    E("document.querySelector('#locBtn').classList.remove('locating')")
    check('I5 내 위치 네 상태가 다 다르다 (기본/찾는 중/현위치 이동/따라가기)',
          base==['1.2px','none',False] and on==['2.1px','none',False] and
          fol==['2.1px','inline',False] and lcg==['1.2px','none',True], [base,lcg,on,fol])

    # ---- I6 채운 점만 채운다 (어휘 규칙 4) ----
    v=E("(()=>{const bad=[];document.querySelectorAll('.navIcon,.fishmapIcon').forEach(s=>{"
        "[...s.querySelectorAll('path,circle,rect')].forEach(e=>{const f=getComputedStyle(e).fill;"
        "const dot=e.classList.contains('dot');if(dot!==(f!=='none'))bad.push([e.tagName,f,dot])})});return bad})()")
    check('I6 .dot만 채우고 나머지는 윤곽뿐이다', v==[], v)

    # ---- I7 문서의 path 사본이 앱과 같은가 ----
    import re as _re
    doc=open('docs/아이콘_해도기호_path.md',encoding='utf-8').read()
    app=open('app/src/main/assets/index.html',encoding='utf-8').read()
    ds=[d for d in _re.findall(r'\bd="([^"]+)"',doc)]
    missing=[d for d in ds if ('d="'+d+'"') not in app]
    check('I7 docs/아이콘_해도기호_path.md의 path가 앱과 같다 (시안을 또 잃지 않게)',
          len(ds)>=8 and missing==[], {'문서 path 수':len(ds),'앱에 없는 것':missing})

    check('Z 스크립트 오류 없음', E("window.__qaErrors||[]")==[], E("window.__qaErrors||[]"))
''')
