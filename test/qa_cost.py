# E-2 값 재기: 첫 화면 유속 줄(M12)이 유속 계산에 얼마나 얹히나 (2026-12-06)
#   M12는 flowAt()·nearFlow()를 **읽기만** 한다. 그래도 updateUI가 돌 때마다 부르므로
#   "읽기만 하면 공짜"라는 말을 숫자로 받쳐 둔다. 공짜가 아니면 줄을 다시 생각해야 한다.
#   재는 법: 이미 풀린 칸에서 flowAt을 1만 번 불러 한 번 값을 내고, mapNowLine 한 판도 잰다.
import sys
from qa_paths import shot
sys.argv=sys.argv[:2]
src=open('test/qa_realshape.py', encoding='utf-8').read().split("    c0=calls()")[0]
exec(src+r'''
    go(13,34.882,128.096,6000)
    one=E("""(()=>{const th=__QA.tH(), c=_map.getCenter();
      for(let i=0;i<2000;i++)__QA.flowAt(c.lat,c.lng,th);           // 덥히기
      const t=performance.now(); let s=0;
      for(let i=0;i<10000;i++){const v=__QA.flowAt(c.lat,c.lng,th); if(v)s+=v.vE;}
      return [(performance.now()-t)*1000/10000, s];})()""")
    print(f'flowAt 한 번 : {one[0]:.3f}\u00b5s')
    check('K1 flowAt 한 번이 10\u00b5s 아래', bool(one[0]<10), f'{one[0]:.3f}\u00b5s')

    line=E("""(()=>{const el=document.querySelector('#mnSpd');
      const t=performance.now();
      for(let i=0;i<200;i++)document.querySelector('#slider').dispatchEvent(new Event('input'));
      return [(performance.now()-t)/200, el.textContent];})()""")
    print(f'화면 한 판(시간 막대 움직임 1회) : {line[0]:.3f}ms · 줄에 뜬 값 {line[1]!r}')
    check('K2 유속 줄에 숫자가 실제로 들어간다(빈 줄이 아니다)',
          bool(line[1] and line[1] not in ('', '\u2014')), line[1])
    print('결과:',sum(res),'/',len(res))
''')
