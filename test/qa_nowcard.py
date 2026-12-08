# -*- coding: utf-8 -*-
# 지금 카드 주제 쪽 시험 (build-138). 큰글씨에서 한 줄에 값을 다 넣는 것이 폭으로 불가능해
# 쪽을 주제(물때 / 바람·밀림 / 날씨)로 고정하고 칩을 두 줄로 눕혔다. 여기서 지키는 것:
#  ① 값이 있는 주제만 쪽이 된다(제목만 있는 빈 쪽이 뜨지 않는다)
#  ② 넘김 단추가 44px이고 제 가운데에서 집힌다 — 옛 점 줄은 실제 누름이 11×9px이었다
#  ③ 넘김 단추가 글을 덮지 않는다(0px²)
#  ④ 쪽을 넘겨도 카드 높이가 그대로다(지도 가림 면적이 쪽마다 달라지지 않게)
#  ⑤ 글씨 배수가 커지면 틀 높이를 다시 잰다 — 안 그러면 줄이 틀 밖으로 나가 단추가 묻힌다
#  ⑥ 칩을 가운데로 맞추지 않는다 — 가운데 맞춤이 14.8℃의 앞글자를 먹었다(build-138 이전)
import sys, json
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py',encoding='utf-8').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")
exec(src+r'''
    def clean():
        pg.evaluate("{const o=document.querySelector('#onb'); if(o)o.remove();}")
    def fs(v):
        pg.evaluate("v=>{document.documentElement.style.setProperty('--fs',v); window.dispatchEvent(new Event('resize'));}", v)
        pg.wait_for_timeout(500)
    STATE="""(()=>{
      const c=document.querySelector('#nowCard'), f=document.querySelector('#ncFrame');
      const pgs=[...document.querySelectorAll('#ncSlide>.ncpg')];
      const seen=pgs.filter(p=>!p.inert);
      const fr=f&&!f.hidden?f.getBoundingClientRect():null;
      const clip=[], outside=[];
      c.querySelectorAll('.ncpg:not([inert]) .ncline, .ncpg:not([inert]) .tchip, .ncpg:not([inert]) .windchip').forEach(el=>{
        if(String(el.className).includes('srOnly'))return;
        if(el.scrollWidth>el.clientWidth+1)clip.push([el.id||String(el.className),(el.textContent||'').trim().slice(0,16)]);
        if(fr){const u=el.getBoundingClientRect();
          if(u.height&&(u.bottom>fr.bottom+1||u.top<fr.top-1))outside.push(el.id||String(el.className));}});
      const b=c.querySelector('.ncnav:not([hidden])'); let nav=null, cover=0;
      if(b){const q=b.getBoundingClientRect();
        const e=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);
        nav={w:+q.width.toFixed(1),h:+q.height.toFixed(1),hit:b===e||b.contains(e),label:b.getAttribute('aria-label')||''};
        c.querySelectorAll('.ncpg:not([inert]) .ncline').forEach(t=>{const u=t.getBoundingClientRect();
          const w=Math.min(q.right,u.right)-Math.max(q.left,u.left), h=Math.min(q.bottom,u.bottom)-Math.max(q.top,u.top);
          if(w>0&&h>0)cover+=w*h;});}
      // 🔴 제목만 남은 빈 쪽을 찾는다. 2026-12-08에 바람을 끄고도 '바람·밀림' 쪽이 제목만
      //   들고 떠 있었다 — 주제 제목을 넣자 쪽마다 글자가 생겨 '글자 있으면 값 있다'는 셈이
      //   무너진 탓이다. 그래서 **값(칩)이 보이는가**로만 잰다.
      const vis=(e,root)=>{for(let x=e;x&&x!==root;x=x.parentElement)
        if(x.hidden||getComputedStyle(x).display==='none')return false; return true;};
      const empty=pgs.filter(p=>![...p.querySelectorAll('.tchip,.windchip')]
        .some(e=>(e.textContent||'').trim()&&vis(e,p))).map(p=>p.dataset.topic);
      const chip=c.querySelector('.ncpg .tchip.wx');
      return {n:pgs.length, topics:pgs.map(p=>p.dataset.topic), seen:seen.map(p=>p.dataset.topic),
        cardH:+c.getBoundingClientRect().height.toFixed(1), frameH:fr?+fr.height.toFixed(1):null,
        clip:clip, outside:outside, nav:nav, cover:+cover.toFixed(0),
        empty:empty, align:chip?getComputedStyle(chip).textAlign:null,
        grp:getComputedStyle(document.querySelector('.ncgrp')).justifyContent};})()"""

    pg.set_viewport_size({'width':390,'height':844}); pg.reload(); pg.wait_for_timeout(2600); clean()
    s0=pg.evaluate(STATE)

    # ① 제목만 있는 빈 쪽은 안 뜬다 (자료가 없는 주제는 접힌다)
    check('C1 값이 있는 주제만 쪽이 된다 (제목만 남은 빈 쪽 없음)',
          s0['n']>=1 and s0['n']<=3 and not s0['empty']
          and all(t in ('물때','바람·밀림','날씨') for t in s0['topics']), [s0['topics'],s0['empty']])
    check('C1b 보이는 쪽은 언제나 하나', len(s0['seen'])==1, s0['seen'])

    # ⑥ 가운데 맞춤이 아니다 — 앞글자를 먹던 원인
    check('C2 칩을 가운데로 맞추지 않는다 (앞글자 잘림의 원인)', s0['align']=='left' and s0['grp'] in ('flex-start','start','normal','flow-start'), [s0['align'],s0['grp']])

    bad=[]
    for W in (360,390,411):
        for v in ('0.9','1.0','1.7'):
            pg.set_viewport_size({'width':W,'height':844}); pg.reload(); pg.wait_for_timeout(2600); clean(); fs(v)
            seq=[]
            for _ in range(4):
                st=pg.evaluate(STATE); seq.append(st)
                pg.evaluate("{const b=document.querySelector('#ncNext'); if(b&&!b.hidden)b.click();}")
                pg.wait_for_timeout(300)
            for st in seq:
                if st['clip']: bad.append([W,v,'잘림',st['clip']])
                if st['outside']: bad.append([W,v,'틀밖',st['outside']])
                if st['cover']: bad.append([W,v,'글덮음',st['cover']])
                if st['nav'] and not (st['nav']['w']>=44 and st['nav']['h']>=44 and st['nav']['hit']): bad.append([W,v,'단추',st['nav']])
                if st['nav'] and not any(t in st['nav']['label'] for t in ('물때','바람','날씨')): bad.append([W,v,'이름',st['nav']['label']])
            hs=set(x['cardH'] for x in seq)
            if len(hs)>1: bad.append([W,v,'높이가 쪽마다 다름',sorted(hs)])
            if len(set(x['frameH'] for x in seq))>1: bad.append([W,v,'틀 높이가 쪽마다 다름',[x['frameH'] for x in seq]])
    check('C3 아홉 조합 × 네 쪽: 잘림·틀밖·글덮음 0, 단추 44px·집힘, 높이 고정', not bad, bad[:4])

    # ⑤ 글씨를 키우면 틀 높이를 다시 잰다
    pg.set_viewport_size({'width':360,'height':844}); pg.reload(); pg.wait_for_timeout(2600); clean()
    fs('1.0'); a=pg.evaluate(STATE); fs('1.7'); b=pg.evaluate(STATE)
    check('C4 글씨를 키우면 틀 높이를 다시 잰다', a['frameH'] and b['frameH'] and b['frameH']>a['frameH']+8, [a['frameH'],b['frameH']])
    check('C4b 그때도 줄이 틀 밖으로 안 나간다', not b['outside'] and b['nav'] and b['nav']['hit'], [b['outside'],b['nav']])

    # ② 옛 점 줄은 없다 (11×9px짜리가 되살아나지 않게)
    check('C5 점 줄은 없앴다 (누름 범위가 11×9px이었다)',
          pg.evaluate("()=>{const d=document.querySelector('#ncDots'); return !d || getComputedStyle(d).display==='none';}"))

    check('C6 페이지 오류 없음', not errs, errs[:2])
    print(f"결과: {sum(res)}/{len(res)}")
''')
