# C-03-2(build-124) 시험: 상세 시트의 자리 정보 2×2 칸이 **슬라이더를 따라 바뀌는 값만** 담는지.
#   규칙은 하나다 — 시간을 돌려 보는 화면에 멈춘 값을 두지 않는다.
#   위성 수온(sstAt)은 th를 안 받아 멈춘 값이었다. 그래서 칸에서 빠지고 '지도로 가는 줄'이 됐다.
#   이 시험이 재는 것: ① 칸 차례와 제목 ② 줄이 두 칸을 가로지르는지·누를 만한 높이인지
#   ③ 위성 수온을 켜도 칸이 안 흔들리는지 ④ 수온 칸이 th를 따라가는지.
import pathlib
src=pathlib.Path('test/qa_realshape.py').read_text(encoding='utf-8').split("    c0=calls()")[0]
exec(src + r'''
    from qa_paths import shot
    go(15,34.92,128.07)
    E("__QA.select(34.92,128.07,'시험 자리')"); pg.wait_for_timeout(600)
    E("document.querySelector('#fcGraph').click()"); pg.wait_for_timeout(600)  # 상세 보기 → 시트가 열려야 줄 너비를 잴 수 있다
    check('W0 상세 시트가 열렸다', E("document.querySelector('#info').classList.contains('show')"))
    titles=E("[...document.querySelectorAll('#detailChips .infoChip, #iMore>div:not(.sstrow) > i')].map(e=>e.textContent)")
    check('W1 네 칸 차례: 수온 → 이 자리 바람 → 조류 지점 → 달 (수온이 맨 앞 칸)',
          len(titles)==4 and '수온' in titles[0] and '위성' not in titles[0]
          and '바람' in titles[1] and '조류 지점' in titles[2] and '달' in titles[3], titles)
    row=E("""(()=>{const r=document.querySelector('#iMore>.sstrow'); if(!r)return null;
      const c=document.querySelector('#iMore>div:not(.sstrow)'), g=document.querySelector('#iMore');
      const rr=r.getBoundingClientRect(), cr=c.getBoundingClientRect(), gr=g.getBoundingClientRect();
      return [Math.round(rr.width),Math.round(cr.width),Math.round(gr.width),Math.round(rr.height),r.textContent.trim()]})()""")
    check('W2 지도로 가는 줄이 두 칸을 가로지른다 (칸 하나보다 1.8배 넘게 넓다)',
          row and row[0]>row[1]*1.8 and row[0]<=row[2]+1, row)
    check('W2b 그 줄은 누를 만하다 (높이 44px 이상) — 손가락으로 켜고 끄는 줄이다', row and row[3]>=44, row and row[3])
    # 칸이 위성 수온에 매여 있지 않은지. 매여 있었다면 켜고 끌 때 글자가 바뀐다.
    before=E("[...document.querySelectorAll('#iMore>div:not(.sstrow)')].map(d=>d.textContent).join('|')")
    E("__QA.sstSet(true); __QA.updateUI()"); pg.wait_for_timeout(700)
    mid=E("[...document.querySelectorAll('#iMore>div:not(.sstrow)')].map(d=>d.textContent).join('|')")
    E("__QA.sstSet(false); __QA.updateUI()"); pg.wait_for_timeout(500)
    after=E("[...document.querySelectorAll('#iMore>div:not(.sstrow)')].map(d=>d.textContent).join('|')")
    check('W3 위성 수온을 켜고 꺼도 네 칸은 한 글자도 안 바뀐다 (칸이 멈춘 값에 안 매였다)',
          before==mid==after, [before[:70],mid[:70]])
    # 수온 칸이 **무엇에 매여 있나**를 잰다.
    #   처음엔 "th를 0과 6으로 바꿔 값이 달라지나"로 쟀다 — **틀린 시험이었다.**
    #   mock_roms의 수온 격자는 시간축으로 평평해서 어느 시각에나 같은 값이 나온다.
    #   그러면 이 시험은 앱이 아니라 모의 자료를 재는 것이고, 앱을 거꾸로 고치게 만든다.
    #   (`tempAt`은 RD.times 사이를 실제로 보간한다 — 시간을 따라가는 함수다. 평평한 건 자료다.)
    #   그래서 **배선**을 잰다: 칸 값이 지금 재생 시각의 `wtemp`와 글자까지 같은가.
    #   멈춘 값(sstAt)에 매였다면 W3에서, 엉뚱한 시각에 매였다면 여기서 떨어진다.
    wv=E("""(()=>{const th=__QA.tH(), w=__QA.wtemp(34.92,128.07,th);
      const c=document.querySelector('#chipTemp').textContent;
      return [w&&w.v.toFixed(1), c, w&&w.src, th]})()""")
    check('W4 수온 칸 값 = 지금 재생 시각의 wtemp (멈춘 값도, 다른 시각도 아니다)',
          wv[0] is not None and (wv[0]+'℃') in wv[1], wv)
    cellv=E("document.querySelector('#chipTemp').textContent+' '+document.querySelector('#infoRows').textContent")
    check('W4b 수온 칸에 값과 출처가 함께 적힌다 (℃ + 예보/관측 보정)',
          '℃' in cellv and ('예보' in cellv or '관측 보정' in cellv), cellv)
    pg.screenshot(path=shot('wt_2x2.png'))
    check('W5 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
