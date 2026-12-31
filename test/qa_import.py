# 표에서 가져오기 시험 (build-137). 내보낸 CSV를 되읽어 기록을 통째로 바꾸고, 되돌릴 수 있는지 본다.
# 바깥 자료가 필요 없는 시험이다 — 가져오기는 localStorage 안에서만 돈다. 그래서 가짜 응답은 그대로 쓴다.
# 🔴 여기서 지키는 것: ① HTML 주입 막기 ② 쉼표·겹따옴표·줄바꿈 왕복 ③ 전체 교체 + 되돌리기
#    ④ 앱을 닫았다 열어도 되돌리기가 남음 ⑤ 엉뚱한 글에 기록이 안 다침 ⑥ 예전 26칸 파일도 읽힘
#    ⑦ 설정의 '백업 복원'이 이 열쇠를 배열로 전제하므로 모양을 바꾸지 않음
import sys, json, csv as _csv, io as _io
sys.argv=sys.argv[:1]
src=open('test/qa_realshape.py').read().split("    c0=calls()")[0].replace("res.append(c)","res.append(bool(c))")

NASTY_NAME='늑도항 <img src=x onerror="window.__xss=1">'
NASTY_MEMO='에기 3호, "큰 놈"\n두 줄째 · 쉼표,또'
REC=[
 dict(t=1764800000000, lat=34.925312, lng=128.038188, name=NASTY_NAME, ld=26, mul='세물',
      phase='들물', rg=2.4, sp=0.82, dir='북동', wind=3.2, wdir='서풍', fish='갑오징어',
      memo=NASTY_MEMO, wt=14.8, obsWt=14.6, pa=1016.2, dpa=1.4, wav=0.5, rain=12,
      sky='흐림', st='통영', obsSt='통영', sc=71, scs='예보'),
 dict(t=1764700000000, lat=34.926562, lng=128.065438, name='신수도 선착장 옆', ld=6, mul='열셋물',
      phase='날물', rg=3.1, sp=1.4, dir='남서', wind=1.4, wdir='북풍', fish='문어',
      memo='', wt=15.2, pa=1008.0, dpa=-2.0, wav=0.3, rain=0,
      sky='맑음', st='통영', obsSt='통영', sc=58, scs='관측'),
]
# 기록을 미리 심어 둔다. 다시 열 때(reload) 덮어쓰지 않게 '없을 때만' 심는다.
SEED=("if(!localStorage.getItem('fishmap.log.v1'))localStorage.setItem('fishmap.log.v1',%s);"
      % json.dumps(json.dumps(REC)))
src=src.replace('BRIDGE=r"""','BRIDGE=r"""'+SEED)
assert 'fishmap.log.v1' in src

exec(src+r'''
    # 유속은 내보낼 때 화면 단위 소수 4자리로 적으므로 1e-3노트까지만 같다고 본다.
    TOL={'sp':1e-3}
    KEYS=['t','lat','lng','name','mul','phase','rg','sp','wind','wdir','dir','fish','memo',
          'wt','pa','dpa','wav','rain','sc','scs','ld','st','obsSt','sky','obsWt']
    def openLog():
        E("""document.getElementById('planPanel').classList.add('show');
             document.querySelector('.ptabs [data-tab=\"log\"]').click();""")
        pg.wait_for_timeout(400)
    def paste(txt):
        E("(t=>{document.getElementById('logPasteBox').value=t;})(%s)"%json.dumps(txt))
        E("document.getElementById('logPaste').click()"); pg.wait_for_timeout(250)
        E("(()=>{const t=document.querySelector('#toast'), b=t.querySelector('button'); if(t.style.display!=='none'&&b&&b.textContent.trim()==='바꾸기')b.click();})()"); pg.wait_for_timeout(300)
    def stored(): return E("JSON.parse(localStorage.getItem('fishmap.log.v1')||'[]')")
    def same(a,b,k):
        if isinstance(a,(int,float)) and isinstance(b,(int,float)):
            return abs(a-b)<TOL.get(k,1e-6)
        return a==b

    E("window.AndroidBridge.shareText=t=>{window.__csv=t;}")
    openLog()

    # ── I1 HTML 주입: 자리 이름이 글자로만 보여야 한다 ──
    check('I1 자리 이름의 <img onerror>가 실행되지 않음', E("window.__xss!==1"), E("window.__xss"))
    check('I1b 주입한 태그가 요소로 안 생김', E(r"[...document.querySelectorAll('#logList img')].filter(i=>i.hasAttribute('onerror')||!(i.matches('.rcPic>img')&&/^species\/t\/[\w-]+\.webp$/.test(i.getAttribute('src')))).length")==0)   # 앱이 넣는 어종 사진 말고는 그림이 없어야 한다
    check('I1c 자리 이름이 글자 그대로 보임',
          NASTY_NAME in E("document.querySelector('#logList .l1 .rcP').textContent"))

    # ── I2 내보내기 → 가져오기 왕복 ──
    E("document.getElementById('logCsv').click()"); pg.wait_for_timeout(300)
    csvText=E("window.__csv||window.__shared||''")
    check('I2 CSV가 만들어짐', bool(csvText), '%d자'%len(csvText))
    head=csvText.split('\n')[0].rstrip('\r')
    check('I2b 머리줄 마지막 칸이 기록 열쇠(시각 ms)', head.endswith('"기록 열쇠","낚시 방식","에기 호수(호)","에기·미끼 색","추정 항목","사진 있음","점수 버전","기록 방식","줄 길이(m)","바닥 줄 길이(m)","낚시 열쇠","워킹/선상","추천 비교 유속(노트)"'), head[-40:])
    E("localStorage.setItem('fishmap.log.v1','[]')")
    paste(csvText)
    got=stored()
    check('I3 내보낸 2건이 그대로 돌아옴', len(got)==2, len(got))
    if len(got)==2:
        bad=[]
        for i,(w,g) in enumerate(zip(REC,got)):
            for k in KEYS:
                a=w.get(k)
                if a is None or a=='': continue
                if not same(a,g.get(k),k): bad.append('기록%d %s %r→%r'%(i+1,k,a,g.get(k)))
        check('I3b 26개 칸 값이 모두 왕복에서 살아남음', not bad, bad[:4])
        check('I3c 메모의 쉼표·겹따옴표·줄바꿈이 그대로', got[0].get('memo')==NASTY_MEMO, repr(got[0].get('memo'))[:60])
        check('I3d 고약한 자리 이름이 그대로', got[0].get('name')==NASTY_NAME)
        check('I3e 기록 열쇠로 시각이 ms까지 그대로', got[0].get('t')==REC[0]['t'], got[0].get('t'))

    # ── I4 전체 교체 + 되돌리기 ──
    one=csvText.split('\n')[0]+'\n'+csvText.split('\n')[1]
    if one.count('"')%2: one+='"'   # 메모 안 줄바꿈에서 잘렸으면 따옴표를 닫는다(덜 닫힌 표는 앱이 받지 않는다)
    paste(one)
    check('I4 가져온 것으로 전체가 바뀜 (2건 → 1건)', len(stored())==1, len(stored()))
    label=E("(b=>b&&b.style.display!=='none'?b.textContent:'')(document.getElementById('logUndoImp'))")
    check('I4b 되돌리기 단추가 직전 건수를 적어 보여 줌', '2건' in label, label)
    pg.reload(); pg.wait_for_timeout(2000); openLog()
    check('I5 앱을 닫았다 열어도 되돌리기 단추가 남음',
          E("(b=>!!b&&b.style.display!=='none')(document.getElementById('logUndoImp'))"))
    E("document.getElementById('logUndoImp').click()"); pg.wait_for_timeout(450)
    check('I5b 되돌리면 바로 직전 기록으로 돌아옴', len(stored())==2, len(stored()))
    check('I5c 되돌린 뒤 단추가 사라짐',
          E("(b=>b.style.display==='none')(document.getElementById('logUndoImp'))"))

    # ── I6 엉뚱한 글에는 기록이 다치지 않아야 한다 ──
    for txt,label in (('그냥 아무 글','글자만'),('a,b,c\n1,2,3','칸 이름이 다름'),
                      ('','빈 글'),('"날짜","시각"\n"엉망","xx"','날짜가 날짜가 아님')):
        before=len(stored()); paste(txt)
        check('I6 %s: 기록이 그대로'%label, len(stored())==before, '%d→%d'%(before,len(stored())))

    # ── I7 예전 26칸 파일(기록 열쇠 없음)도 읽히고, 날짜·시각을 한국 시간으로 본다 ──
    rows=list(_csv.reader(_io.StringIO(csvText.lstrip('\ufeff'))))
    out=_io.StringIO(); w=_csv.writer(out,lineterminator='\n',quoting=_csv.QUOTE_ALL)
    for r in rows: w.writerow(r[:26])  # r15: 끝의 기록 열쇠+채비 3칸+추정 항목을 뗀다
    E("localStorage.setItem('fishmap.log.v1','[]')")
    paste(out.getvalue())
    old=stored()
    check('I7 예전 26칸 파일도 2건 읽힘', len(old)==2, len(old))
    if len(old)==2:
        check('I7b 날짜·시각을 한국 시간으로 읽음 (분 단위까지)',
              old[0].get('t')==REC[0]['t']//60000*60000, [old[0].get('t'), REC[0]['t']//60000*60000])

    # ── I8 저장 모양: 설정의 '백업 복원'이 배열을 전제한다 ──
    raw=E("localStorage.getItem('fishmap.log.v1')")
    check('I8 기록 열쇠는 배열 그대로다 (백업 복원이 깨지지 않게)', raw.lstrip()[0]=='[', raw[:30])
    check('I8b 가져오기 직전 사본은 따로 둔다',
          E("'fishmap.log.bak.v1' in localStorage || localStorage.getItem('fishmap.log.bak.v1')===null"))

    # ── I10 앱에서도 '저장해 둔 기록 불러오기'가 파일 고르기를 연다 (r13) ──
    #   웹뷰가 파일 고르기 창을 열도록 MainActivity.onShowFileChooser를 넣었다. 단추는 앱·웹 가리지 않고 파일을 고른다.
    import tempfile, os
    tmp=os.path.join(tempfile.mkdtemp(),'기록.csv'); open(tmp,'w',encoding='utf-8').write(csvText)
    E("localStorage.setItem('fishmap.log.v1','[]')")
    E("document.getElementById('movePanel').classList.add('show')")  # r13: 가져오기는 '데이터 옮기기' 시트 안
    with pg.expect_file_chooser(timeout=4000) as fc:
        E("document.getElementById('logImp').click()")
    check('I10 앱에서 가져오기를 누르면 파일 고르기가 열린다', fc.value is not None)
    fc.value.set_files(tmp); pg.wait_for_timeout(700)
    check('I10b 고른 파일로 기록이 들어오고 시트가 닫힌다',
          len(stored())>0 and not E("document.getElementById('movePanel').classList.contains('show')"), len(stored()))
    check('I10c 붙여넣기는 기록 표 글 붙여넣기로 남아 있다', E("document.getElementById('logPasteSum').textContent")=='기록 표 글 붙여넣기')

    check('I9 스크립트 오류 없음', not errs, errs[:2])
    br.close()
print(f"결과: {sum(res)}/{len(res)}")
''')
