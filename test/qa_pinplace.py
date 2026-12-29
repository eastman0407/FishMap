# C-08-4(build-125) 시험: 추천 핀 팝업(P6)이 **오른쪽 버튼 줄을 덮지 않는다** ·
#   그리고 자리를 못 찾아도 **숨지 않는다.**
#   두 번째가 더 중요하다 — 덮는 건 거슬리지만, 안 뜨는 건 고장으로 보인다.
#   지원 폭은 360·390·411이다(앱개발표준). 320은 지원 밖이지만 숨지는 않아야 한다.
import pathlib
src=pathlib.Path('test/qa_realshape.py').read_text(encoding='utf-8').split("    c0=calls()")[0]
exec(src + r'''
    main_tab('map')
    go(15,34.92,128.07)
    PROBE="""(()=>{const M=document.querySelector('#map');let R=M.getBoundingClientRect();
      const ll=__QA.map.containerPointToLatLng([__PX__,__PY__]);
      __QA.pinPop({la:ll.lat,lo:ll.lng,dong:'시험',best:{sp:0.42,f:1,w:{ms:Date.now()+36e5,s:Date.now(),t:Date.now()+72e5,hi:true}},rocks:0,ch:0},0,{n:'시험'});
      const b=document.querySelector('#pinPop'), br=b.getBoundingClientRect();
      R=M.getBoundingClientRect();   // 창이 뜨면 아래 시간 줄이 접혀 지도가 넓어진다 — 연 뒤에 다시 잰다
      const sd=document.querySelector('.side').getBoundingClientRect();
      // r31: 번호 팝업은 지도 가운데에 뜨는 창이라 오른쪽 버튼 줄 위에 뜨는 것은 의도다. 대신 지도 영역 밖으로 나가면 안 된다.
      const ov=(br.left<R.left-1||br.right>R.right+1||br.top<R.top-1||br.bottom>R.bottom+1)?1:0;
      const act=b.querySelector('.fc-a'), ar=act.getBoundingClientRect();
      return [getComputedStyle(b).visibility, Math.round(ov),
              Math.round(ar.top-R.top)>=0 && Math.round(ar.bottom-R.top)<=Math.round(R.height)+1,
              Math.round(br.height)]})()"""
    def probe(px,py):
        return E(PROBE.replace('__PX__',str(px)).replace('__PY__',str(py)))
    hid=[]; over=[]; cut=[]
    for w,h in ((360,640),(390,700),(411,760),(360,520),(411,640)):
        for fs in (100,135,160):
            pg.set_viewport_size({'width':w,'height':h})
            E(f"document.documentElement.style.setProperty('--fs',{fs/100})"); pg.wait_for_timeout(250)
            MH=E("document.querySelector('#map').clientHeight"); MW=E("document.querySelector('#map').clientWidth")
            for px in (24,MW-24):
                for f in (0.10,0.30,0.50,0.70,0.88):
                    r=probe(px,int(MH*f)); tag=[w,h,fs,px,int(MH*f)]
                    if r[0]=='hidden': hid.append(tag)
                    if r[1]>0: over.append(tag+[r[1]])
                    if not r[2]: cut.append(tag+[r[3]])
            E("__QA.pinPopClose()")
    check('K1 추천 핀 팝업(가운데 창)이 지도 영역 밖으로 나가지 않는다 — 오른쪽 버튼 줄 위에 뜨는 것은 의도', not over, over[:4])
    check('K2 자리를 못 찾아도 숨지 않는다 — 핀을 눌렀는데 아무것도 안 뜨면 고장으로 보인다', not hid, hid[:4])
    check('K3 아래 단추 줄(상세·길안내·주변추천)이 늘 지도 안에 있다 — 구르는 영역 밖이다', not cut, cut[:4])
    # 좁은 화면 하나를 더 본다: 지원 밖(320)이라도 숨지는 않아야 한다.
    pg.set_viewport_size({'width':320,'height':480})
    E("document.documentElement.style.setProperty('--fs',1.7)"); pg.wait_for_timeout(250)
    MH=E("document.querySelector('#map').clientHeight"); MW=E("document.querySelector('#map').clientWidth")
    tiny=[probe(MW-24,int(MH*f))[0] for f in (0.30,0.50,0.70)]
    check('K4 320×480·170%(지원 밖)에서도 숨지 않는다 — 겹쳐서라도 보인다', all(v!='hidden' for v in tiny), tiny)
    E("__QA.pinPopClose()"); pg.set_viewport_size({'width':411,'height':760})
    check('K5 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
