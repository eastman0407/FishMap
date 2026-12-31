"""기록 탭(r15): 패턴·통계 스와이프 · 카드 편집/자세히 · 채비 3칸 · 사진으로 넣기 시험 (2026-12-14)."""
import sys, json, struct, tempfile, os
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)

BASE = int(datetime.fromisoformat('2026-12-08T10:00:00+09:00').timestamp() * 1000)
def rec(i, **kw):
    d = dict(t=BASE - i * 86400000, name='삼천포 대방', lat=34.92, lng=128.07, fish='갑오징어', memo='', mul='열두물', phase='중들물', rg=2.4,
             sp=1.2, dir='북동', wind=3.6, wdir='북풍', wt=14.2, pa=1018, wav=0.5)
    d.update(kw); return d
LOG3 = [rec(1, gear='에깅', lure=3, bc='빨강'), rec(3, name='사천 선구동 방파제', fish='', sp=None, dir='', phase='초날물'), rec(6, fish='쭈꾸미')]
LOG12 = [rec(i + 1, gear='에깅' if i < 6 else '', lure=3 if i < 5 else None, bc='빨강' if i < 4 else '', phase='중들물' if i % 2 else '중날물',
             ep=1 if i < 4 else None) for i in range(12)]

def make_jpeg(path, with_exif=True):
    def asc(s): return s.encode() + b'\0'
    if not with_exif:
        open(path, 'wb').write(b'\xff\xd8\xff\xdb\x00\x04\x00\x00\xff\xd9'); return
    dt = asc('2026:12:04 20:18:05')
    # TIFF (little endian). IFD0 at 8: 2 entries -> 8+2+24+4 = 38 ; ExifIFD at 38 ; GPS IFD after
    ifd0 = 8; exif_off = ifd0 + 2 + 2 * 12 + 4
    exif_len = 2 + 12 + 4; dt_off = exif_off + exif_len
    gps_off = dt_off + len(dt)
    gps_len = 2 + 4 * 12 + 4; rat_off = gps_off + gps_len
    def ent(tag, typ, cnt, val): return struct.pack('<HHII', tag, typ, cnt, val)
    t = b'II' + struct.pack('<HI', 42, 8)
    t += struct.pack('<H', 2) + ent(0x8769, 4, 1, exif_off) + ent(0x8825, 4, 1, gps_off) + struct.pack('<I', 0)
    t += struct.pack('<H', 1) + ent(0x9003, 2, len(dt), dt_off) + struct.pack('<I', 0)
    t += dt
    def rats(d, m, sx): return struct.pack('<IIIIII', d, 1, m, 1, sx, 100)
    lat = rats(34, 55, 3500); lng = rats(128, 4, 1100)
    t += struct.pack('<H', 4) + ent(1, 2, 2, int.from_bytes(b'N\0\0\0', 'little')) + ent(2, 5, 3, rat_off) + ent(3, 2, 2, int.from_bytes(b'E\0\0\0', 'little')) + ent(4, 5, 3, rat_off + 24) + struct.pack('<I', 0)
    t += lat + lng
    app1 = b'Exif\0\0' + t
    open(path, 'wb').write(b'\xff\xd8\xff\xe1' + struct.pack('>H', len(app1) + 2) + app1 + b'\xff\xd9')

def open_record(browser, width=390, big=False, log=None):
    page = page_for(browser, True)
    page.set_viewport_size({'width': width, 'height': 844}); page.wait_for_timeout(600)
    if log is not None: page.evaluate("(l)=>localStorage.setItem('fishmap.log.v1',JSON.stringify(l))", log)
    page.reload(); page.wait_for_timeout(1200)
    if big: page.locator('#fontSeg [data-fs=l]').evaluate('(b)=>b.click()')
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(700)
    return page

def edit(li):
    """펼친 카드의 [편집]을 누른다(접혀 있으면 먼저 펼친다)"""
    b = li.locator('[data-edit]')
    if not b.is_visible():
        li.locator('[data-more]').click()
    b.click()


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    errs = []
    # ── 값 정리 ──
    page = open_record(browser, 390, False, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
    E = page.evaluate
    check('S1 값 정리: 에깅낚시→에깅, 3.0호→3, 빨간색→빨강, abc→없음, 처음 보는 이름은 그대로',
          E("[__QA.normGear('에깅낚시'),__QA.normGear('샤브샤브'),__QA.normLure('3.0호'),__QA.normLure('2,5'),__QA.normLure('abc'),__QA.normColor('빨간색'),__QA.normColor('핑크'),__QA.normGear(' 갯바위  견지 ')]")
          == ['에깅', '다단(샤브샤브) 채비', 3, 2.5, None, '빨강', '분홍', '갯바위 견지'])
    # 조석 계산: 만조 06:00(3.0m) 간조 12:00(0.5m) 만조 18:00
    r = E("""()=>{const d0=new Date(2026,11,4).getTime(),t=[],h=[];for(let ms=d0;ms<=d0+30*3600e3;ms+=600000){t.push(ms);h.push(1.75+1.25*Math.cos(2*Math.PI*((ms-d0)/3600e3-6)/12));}
      const ser={t,h,unit:1}; const a=__QA.tideDerive(ser,d0+7*3600e3), b=__QA.tideDerive(ser,d0+10*3600e3), c=__QA.tideDerive(ser,d0+15.5*3600e3); return [a,b,c];}""")
    check('S2 조석 계산: 만조 후 한 시간 뒤는 날물, 낮은 물 쪽은 날물 끝, 간조 뒤는 들물, 조차 2.5m', r[0]['phase'].endswith('날물') and r[1]['phase'].endswith('날물') and r[2]['phase'].endswith('들물') and abs(r[0]['rg'] - 2.5) < 0.05, r)
    # ── 카드 ──
    for w, big in ((390, False), (360, True)):
        page = open_record(browser, w, big, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
        li = page.locator('#logList>li').first
        b2 = li.locator('[data-more]').bounding_box(); hid = not li.locator('[data-edit]').is_visible()
        li.locator('[data-more]').click(); page.wait_for_timeout(200); b1 = li.locator('[data-edit]').bounding_box()
        check(f'S3[{w}] 접힌 카드에는 펼치기만, 펼치면 [편집][지도에서 보기], 모두 44px 이상', hid and b1['height'] >= 44 and b2['height'] >= 44 and b2['width'] >= 44 and li.locator('[data-go]').is_visible(), [b1, b2])
        check(f'S4[{w}] 채비 줄(에깅 · 3호 · 빨강)이 카드에 보임', '에깅 · 3호 · 빨강' in li.inner_text())
        edit(li); page.wait_for_timeout(250)
        check(f'S5[{w}] 편집: 어종·낚시 방식·호수·색·메모 입력칸 + 취소/저장 + 지우기',
              all(page.locator(s).first.is_visible() for s in ('#eF0', '#eG0', '#eL0', '#eC0', '#eM0', '#logEdt0 [data-ecancel]', '#logEdt0 [data-esave]', '#logEdt0 [data-del]')) and page.locator('#eG0').input_value() == '에깅' and page.locator('#eL0').input_value() == '3')
        page.locator('#logEdt0 [aria-controls=eG0List]').click(); page.wait_for_timeout(150)
        items = page.locator('#eG0List li').all_inner_texts()
        check(f'S6[{w}] 목록 단추: 같은 칸 바로 아래에 7줄(안 적음·5개·직접 쓰기), 별도 창 없음',
              items == ['안 적음', '에깅', '다단(샤브샤브) 채비', '문어 전용 채비', '찌낚시', '기타 루어', '직접 쓰기'] and page.locator('#eG0List').is_visible() and page.locator('[role=dialog]:visible').count() == 0 and page.locator('#logEdt0 [aria-controls=eG0List]').get_attribute('aria-expanded') == 'true', items)
        hs = page.locator('#eG0List li').evaluate_all('(l)=>l.map(x=>x.getBoundingClientRect().height)')
        check(f'S7[{w}] 목록 줄 높이 44px 이상', min(hs) >= 44, hs)
        page.locator('#eG0List li', has_text='직접 쓰기').click(); page.wait_for_timeout(150)
        check(f'S8[{w}] 직접 쓰기: 목록이 닫히고 같은 칸에 바로 글쓰기(포커스)', not page.locator('#eG0List').is_visible() and page.evaluate("document.activeElement.id") == 'eG0')
        page.locator('#eG0').fill('갯바위 견지'); page.locator('#eL0').fill('3.0호'); page.locator('#eC0').fill('빨간색'); page.locator('#eM0').fill('새벽 입질')
        page.locator('#logEdt0 [data-esave]').click(); page.wait_for_timeout(300)
        saved = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))[0]")
        check(f'S9[{w}] 저장: 낚시 방식·호수(숫자)·색이 메모와 따로 저장됨',
              saved.get('gear') == '갯바위 견지' and saved.get('lure') == 3 and saved.get('bc') == '빨강' and saved.get('memo') == '새벽 입질', saved)
        edit(page.locator('#logList>li').first); page.wait_for_timeout(200)
        page.locator('#eL0').fill('abc'); page.locator('#logEdt0 [data-esave]').click(); page.wait_for_timeout(200)
        check(f'S10[{w}] 호수에 숫자 아닌 글: 저장 막고 그 칸에 안내', page.locator('#logEdt0 .eErr').is_visible() and '숫자' in page.locator('#logEdt0 .eErr').inner_text() and page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))[0].lure") == 3)
        page.locator('#logEdt0 [data-ecancel]').click(); page.wait_for_timeout(150)
        if page.locator('#logList>li').first.locator('[data-more]').get_attribute('aria-expanded') == 'true': page.locator('#logList>li').first.locator('[data-more]').click()
        check(f'S11[{w}] 취소하면 접힘', not page.locator('#logEdt0').is_visible())
        # 자세히
        li = page.locator('#logList>li').nth(0); li.locator('[data-more]').click(); page.wait_for_timeout(400)
        g = page.evaluate("""()=>{const d=document.querySelector('#logList>li .dtl'),f=[...d.querySelectorAll('figure')].map(x=>x.getBoundingClientRect());return {cap:[...d.querySelectorAll('figcaption')].map(x=>x.textContent),n:f.length,same:f.length==2&&Math.abs(f[0].top-f[1].top)<4,sat:!!d.querySelector('.sat svg[role=img]'),aria:(d.querySelector('.sat svg')||{getAttribute:()=>''}).getAttribute('aria-label')}}""")
        check(f'S12[{w}] 자세히: 그날 물높이 + 그때 유속 두 칸, 유속 그림에 읽는 이름',
              g['cap'] == ['그날 물높이', '그때 유속'] and g['sat'] and '유속' in (g['aria'] or '') and (g['same'] == (not big)), g)
        li2 = page.locator('#logList>li').nth(1); li2.locator('[data-more]').click(); page.wait_for_timeout(300)
        check(f'S13[{w}] 유속 자료가 없으면 지어내지 않고 안내', page.locator('#logList>li').nth(1).locator('.flowNo').inner_text() == '그때 유속 자료가 없어요' and page.locator('#logList>li').nth(1).locator('.sat').count() == 0)
        check(f'S14[{w}] 다른 기록을 펼치면 앞의 것은 접힘(하나만 펼침)', page.locator('#logList>li.open').count() == 1 and page.locator('#logList>li').nth(1).evaluate("e=>e.classList.contains('open')"))
        check(f'S14b[{w}] 뒤로 가기는 펼친 기록부터 접고, 탭을 나가면 접힘', back(page) and page.locator('#logList>li.open').count() == 0 and active(page).strip().endswith('기록'))
        edit(page.locator('#logList>li').nth(1)); page.locator('#eM1').fill('쓰던 글'); page.locator('#logList>li').nth(0).locator('[data-more]').click(); page.wait_for_timeout(150)
        check(f'S14c[{w}] 고치던 글이 있는 카드는 다른 기록을 펼쳐도 닫지 않음', page.locator('#eM1').is_visible() and page.locator('#eM1').input_value() == '쓰던 글')
        page.close()
    # ── 패턴·통계 스와이프 ──
    for w, big in ((390, False), (360, True)):
        page = open_record(browser, w, big, LOG12); page.on('pageerror', lambda e: errs.append(str(e)))
        tabs = page.locator('.insTabs [role=tab]')
        check(f'S15[{w}] 위쪽에 [기록][잘 잡힌 때][통계] 탭(44px), 처음은 기록 목록만 보임',
              tabs.count() == 3 and tabs.nth(0).get_attribute('aria-selected') == 'true' and tabs.nth(1).bounding_box()['height'] >= 44 and page.locator('#logList').is_visible() and not page.locator('#logInsight').is_visible())
        tabs.nth(2).click(); page.wait_for_timeout(700)
        st = page.evaluate("""()=>{const t=document.querySelector('#insTrack'),p=document.querySelector('#logStatsBox').getBoundingClientRect();return {sl:t.scrollLeft,cw:t.clientWidth,inL:p.left>=0&&p.right<=innerWidth+1,patInert:document.querySelector('#logPat').inert}}""")
        check(f'S16[{w}] 통계 탭을 누르면 통계 칸이 화면에 꽉 차게 옆으로 넘어감', st['inL'] and abs(st['sl'] - st['cw']) <= 16 and st['patInert'] is True and tabs.nth(2).get_attribute('aria-selected') == 'true' and not page.locator('#logList').is_visible(), st)
        txt = page.locator('#catchStats').inner_text()
        check(f'S17[{w}] 통계: 전체 중 채비 적은 기록 수 + 항목별 몇 건 중', '전체 12건 중 6건에 적음' in txt and '낚시 방식 · 6건 중' in txt and '에기 호수 · 5건 중' in txt and '3호' in txt and '에기·미끼 색 · 4건 중' in txt, txt)
        page.evaluate("document.querySelector('#insTrack').scrollTo({left:0})"); page.wait_for_timeout(500)
        check(f'S18[{w}] 손으로 밀어 되돌아오면 패턴 탭이 다시 선택됨', tabs.nth(1).get_attribute('aria-selected') == 'true' and page.evaluate("document.querySelector('#logStatsBox').inert") is True)
        pt = page.locator('#logPat').inner_text()
        check(f'S19[{w}] 패턴: 자주 적은 낚시 방식·호수 한 줄(몇 건 중) + 추정 4건은 빼고 셌다는 안내',
              '자주 쓴 채비' in pt and '낚시 방식' in pt and '6건 중 6번' in pt and '에기 호수' in pt and '들물·날물을 짐작한 4건은 뺐어요' in pt, pt)
        bars = page.evaluate("[...document.querySelectorAll('#logPat .bar em')].map(e=>e.textContent)")
        check(f'S20[{w}] 추정 들·날물 4건은 막대에서 제외(8건만)', sum(int(b.split('번')[0]) for b in bars) == 8, bars)
        page.evaluate("localStorage.setItem('fishmap.pref.patEst','1')"); page.close()
    # 설정에서 켜면 포함
    page = open_record(browser, 390, False, LOG12); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#patEstChk').evaluate('(c)=>{c.checked=true;c.dispatchEvent(new Event("change",{bubbles:true}))}'); page.wait_for_timeout(300)
    bars = page.evaluate("[...document.querySelectorAll('#logPat .bar em')].map(e=>e.textContent)")
    check('S21 설정 ‘추정값도 쓰기’를 켜면 12건 모두 센다 + 안내가 사라짐', sum(int(b.split('번')[0]) for b in bars) == 12 and '추정' not in page.locator('#logPat').inner_text().replace('추천', ''), bars)
    cards = page.locator('#logList>li').first.inner_text()
    check('S22 추정 값은 카드에 (추정)으로 표시', '(추정)' in cards, cards)
    page.close()
    # ── CSV 오가기 ──
    page = open_record(browser, 390, False, LOG12); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#dataMove').click(); page.wait_for_timeout(200); page.locator('#logCsv').click(); page.wait_for_timeout(500)
    csv = page.evaluate("window.__shared||window.__csv||''"); head = csv.split('\n')[0]
    check('S23 CSV: 기존 27칸 뒤에 낚시 방식·에기 호수·색·추정 항목이 끝에 붙음', head.rstrip().endswith('"기록 열쇠","낚시 방식","에기 호수(호)","에기·미끼 색","추정 항목","사진 있음","점수 버전","기록 방식","줄 길이(m)","바닥 줄 길이(m)","낚시 열쇠","워킹/선상","추천 비교 유속(노트)"') and len(head.split('","')) == 39, head[-120:])
    page.evaluate("localStorage.removeItem('fishmap.log.v1')"); page.reload(); page.wait_for_timeout(800)
    page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(400)
    page.locator('#dataMove').click(); page.locator('#logPasteSum').click(); page.locator('#logPasteBox').fill(csv); page.locator('#logPaste').click(); page.wait_for_timeout(700)
    a = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))")
    check('S24 내보낸 파일을 다시 불러오면 채비 3칸과 추정 표시가 그대로', len(a) == 12 and sum(1 for r in a if r.get('gear') == '에깅') == 6 and sum(1 for r in a if r.get('lure') == 3) == 5 and sum(1 for r in a if r.get('bc') == '빨강') == 4 and sum(1 for r in a if r.get('ep')) == 4, [len(a)])
    old = '"날짜","시각","장소","위도","경도","음력","물때","들물/날물","조차(m)","유속(m/s)","유향","바람(m/s)","풍향","어종","메모"\n"2026-11-11","00:58","삼천포항","34.9263","128.0691","3","열물","","","","","","","문어","사진 기록"'
    page.locator('#dataMove').click(); page.wait_for_timeout(200); page.evaluate("document.querySelector('#toast').style.display='none'")
    if not page.locator('#logPasteBox').is_visible(): page.locator('#logPasteSum').click()
    page.locator('#logPasteBox').fill(old); page.evaluate("document.querySelector('#toast').style.display='none'"); page.locator('#logPaste').click(); page.wait_for_timeout(300)
    check('S25a 기록이 있으면 바꾸기 전에 건수를 보여 주고 묻는다', '지금 기록 12건' in page.locator('#toast').inner_text() and page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')).length") == 12, page.locator('#toast').inner_text())
    page.locator('#toast button').click(); page.wait_for_timeout(500)
    a = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))")
    check('S25 예전 파일(채비 칸 없음)도 그대로 읽힘', len(a) == 1 and a[0]['fish'] == '문어' and 'gear' not in a[0], a)
    page.close()
    # ── 사진으로 넣기 ──
    tmp = tempfile.mkdtemp(); jp = os.path.join(tmp, 'a.jpg'); jn = os.path.join(tmp, 'b.jpg'); make_jpeg(jp); make_jpeg(jn, False)
    info = None
    page = open_record(browser, 390, False, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
    check('S26 목록 머리에 ‘사진으로 넣기’ 단추(44px)', page.locator('#photoAdd').bounding_box()['height'] >= 44)
    page.locator('#photoAdd').click(); page.wait_for_timeout(300)
    check('S27 시트가 열리고 사진 고르기만 보임, 뒤로가기로 닫힘', page.locator('#photoPick').is_visible() and not page.locator('#photoBody').is_visible() and back(page) and not page.locator('#photoPanel').evaluate("e=>e.classList.contains('show')"))
    page.locator('#photoAdd').click(); page.wait_for_timeout(200)
    page.set_input_files('#photoFile', jp); page.wait_for_timeout(600)
    check('S28 사진의 찍은 시각·위치를 읽어 넣음(12/4 20:18, 사진 위치 선택)', page.locator('#photoTime').input_value() == '2026-12-04T20:18' and page.locator('#photoPlace').input_value() == 'gps' and page.locator('#photoThumb').is_visible(), [page.locator('#photoTime').input_value(), page.locator('#photoPlace').input_value()])
    page.locator('#photoFishChips [data-fish]').first.click(); page.locator('#photoExtra summary').click(); page.locator('#photoCombos .cbBtn').first.click(); page.locator('#pGList li', has_text='에깅').click(); page.locator('#pL').fill('2.5호')
    page.locator('#photoSave').click(); page.wait_for_timeout(600)
    a = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))")
    new = [r for r in a if r.get('src') == 'photo']
    check('S29 기록 넣기: 1건 늘고 시각·위치·어종·채비·물때가 들어감, 사진 파일은 저장 안 함',
          len(a) == 4 and len(new) == 1 and abs(new[0]['lat'] - 34.9264) < 0.001 and abs(new[0]['lng'] - 128.0697) < 0.001 and new[0]['gear'] == '에깅' and new[0]['lure'] == 2.5 and new[0]['fish'] and new[0]['mul'] and new[0]['memo'] == '사진 기록' and 'data:' not in json.dumps(a), new)
    page.locator('#photoAdd').click(); page.set_input_files('#photoFile', jp); page.wait_for_timeout(500); page.locator('#photoSave').click(); page.wait_for_timeout(300)
    check('S30 같은 시각·자리를 또 넣으면 막고 안내', page.locator('#photoErr').is_visible() and '이미' in page.locator('#photoErr').inner_text() and len(page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))")) == 4)
    page.locator('#photoClose').click(); page.wait_for_timeout(200)
    page.locator('#photoAdd').click(); page.set_input_files('#photoFile', jn); page.wait_for_timeout(500)
    check('S31 찍은 시각·위치가 없는 사진: 직접 고르라고 안내 + 자리 고르기', page.locator('#photoTime').input_value() == '' and page.locator('#photoPlace').input_value() == '' and '직접' in page.locator('#photoTimeMsg').inner_text())
    page.locator('#photoSave').click(); page.wait_for_timeout(200)
    check('S32 시각을 안 넣으면 저장 막고 안내', page.locator('#photoErr').is_visible() and '시각' in page.locator('#photoErr').inner_text())
    page.locator('#photoTime').fill('2026-12-01T21:10'); page.locator('#photoSave').click(); page.wait_for_timeout(200)
    check('S33 자리를 안 고르면 저장 막고 안내', '자리' in page.locator('#photoPlaceErr').inner_text() and page.evaluate("document.activeElement.id") == 'photoPlace')
    page.locator('#photoPlace').select_option('p0'); page.locator('#photoSave').click(); page.wait_for_timeout(500)
    check('S34 지난 기록 자리를 고르면 그 이름·좌표로 저장', page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')).length") == 5)
    page.close()
    # 0건에서도 사진으로 넣기
    page = open_record(browser, 390, False, []); 
    check('S35 0건 안내 카드에도 ‘사진으로 넣기’ 단추', page.locator('#photoAdd2').is_visible() and page.locator('#photoAdd2').bounding_box()['height'] >= 44)
    page.close()
    # ── r15b: 카드 구분 · 추정 유속 · 사진 썸네일 ──
    from PIL import Image as _Im
    big_jpg = os.path.join(tmp, 'big.jpg'); _Im.effect_noise((800, 600), 80).convert('RGB').save(big_jpg, quality=95)
    page = open_record(browser, 390, False, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
    g = page.evaluate("""()=>{const c=[...document.querySelectorAll('#logList>li')].map(l=>l.getBoundingClientRect()),cs=getComputedStyle(document.querySelector('#logList>li'));return {bw:parseFloat(cs.borderTopWidth),gap:c[1].top-c[0].bottom,r:parseFloat(cs.borderTopLeftRadius)}}""")
    check('S37 카드마다 테두리 상자 + 카드 사이 12px 이상', g['bw'] >= 1 and g['gap'] >= 11.5 and g['r'] >= 8, g)
    page.locator('#logList>li').first.locator('[data-more]').click(); page.wait_for_timeout(300)
    bw = page.evaluate("parseFloat(getComputedStyle(document.querySelector('#logList>li.open')).borderTopWidth)")
    check('S38 펼친 카드는 굵은(2px) 테두리', bw >= 2, bw)
    page.close()
    NEAR = [rec(i + 2, phase='중날물', dir='북동', sp=1.0, name='삼천포 대방', lat=34.92, lng=128.07) for i in range(3)]
    T0 = rec(1, phase='중날물', sp=None, dir='', name='삼천포 대방', ep=1)
    page = open_record(browser, 390, False, [T0] + NEAR); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#logList>li').first.locator('[data-more]').click(); page.wait_for_timeout(400)
    fg = page.evaluate("""()=>{const d=document.querySelector('#logList>li .dtl');return {tag:(d.querySelector('.satTag')||{}).textContent,aria:(d.querySelector('.sat svg')||{getAttribute:()=>''}).getAttribute('aria-label'),txt:d.querySelectorAll('figure')[1].innerText}}""")
    check('S39 근처 같은 물때 내 기록 3건 → 추정 화살표 + 추정 꼬리표 + 북동 + 짐작했다는 글', fg['tag'] == '추정' and '추정' in fg['aria'] and '북동' in fg['txt'] and '짐작했어요' in fg['txt'], fg)
    sv = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1'))[0]")
    check('S40 추정 유속은 저장하지 않음(기록은 그대로 유속 없음)', sv.get('sp') is None and not sv.get('dir'), sv)
    page.locator('#dataMove').click(); page.wait_for_timeout(200); page.locator('#logCsv').click(); page.wait_for_timeout(400)
    csvx = page.evaluate("window.__shared||window.__csv||''"); lines = [l for l in csvx.split('\n') if l.strip()]
    check('S41 내보낸 파일에는 추정 유속이 없음(그 기록의 유속·유향 칸이 비어 있음)', '"북동"' not in lines[1], lines[1][:160])
    page.close()
    LONE = [rec(1, phase='중날물', sp=None, dir='', name='늑도항', lat=34.9253, lng=128.0382, ep=1)]
    page = open_record(browser, 390, False, LONE); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#logList>li').first.locator('[data-more]').click(); page.wait_for_timeout(400)
    check('S42 근처 기록이 없으면 지어내지 않고 자료 없음', page.locator('#logList>li .flowNo').inner_text() == '그때 유속 자료가 없어요' and page.locator('#logList>li .satTag').count() == 0)
    NEAR2 = [rec(2, phase='중날물', dir='북동', sp=1.0, name='가', lat=34.92, lng=128.07), rec(3, phase='중날물', dir='남서', sp=1.0, name='나', lat=34.92, lng=128.07), T0]
    page.close()
    page = open_record(browser, 390, False, NEAR2); page.on('pageerror', lambda e: errs.append(str(e)))
    li = page.locator('#logList>li').nth(2); li.locator('[data-more]').click(); page.wait_for_timeout(400)
    check('S43 방향이 서로 반대인 기록만 있으면 추정하지 않음', page.locator('#logList>li').nth(2).locator('.flowNo').count() == 1)
    page.close()
    # 썸네일
    page = open_record(browser, 390, False, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#photoAdd').click(); page.set_input_files('#photoFile', jp); page.wait_for_timeout(900)
    page.locator('#photoSave').click(); page.wait_for_timeout(600)
    err1 = page.locator('#photoErr').inner_text() if page.locator('#photoErr').is_visible() else ''
    page.locator('#photoPlace').select_option('p0') if err1 else None
    if err1: page.locator('#photoSave').click(); page.wait_for_timeout(600)
    page.close()
    page = open_record(browser, 390, False, LOG3); page.on('pageerror', lambda e: errs.append(str(e)))
    page.locator('#photoAdd').click(); page.set_input_files('#photoFile', big_jpg); page.wait_for_timeout(900)
    page.locator('#photoTime').fill('2026-12-05T21:10'); page.locator('#photoPlace').select_option('p0'); page.locator('#photoSave').click(); page.wait_for_timeout(700)
    ph = page.evaluate("JSON.parse(localStorage.getItem('fishmap.logph.v1')||'{}')")
    vals = list(ph.values())
    check('S44 사진으로 넣으면 작은 썸네일만 저장(JPEG, 14000자 이하, 원본 크기 아님)', len(vals) == 1 and vals[0].startswith('data:image/jpeg') and len(vals[0]) <= 14000, [len(v) for v in vals])
    check('S45 카드 머리에 64px 썸네일 단추', page.locator('#logList>li .phBtn img').count() == 1 and abs(page.locator('#logList>li .phBtn').bounding_box()['width'] - 64) < 1)
    page.locator('#logList>li .phBtn').click(); page.wait_for_timeout(250)
    check('S46 썸네일을 누르면 사진 보기 시트, 뒤로가기로 닫힘', page.locator('#phView').is_visible() and page.locator('#phViewImg').get_attribute('src').startswith(('data:image/jpeg', 'blob:')) and back(page) and not page.locator('#phView').evaluate("e=>e.classList.contains('show')"))
    page.locator('#dataMove').click(); page.wait_for_timeout(200); page.locator('#logCsv').click(); page.wait_for_timeout(400)
    cx = page.evaluate("window.__shared||window.__csv||''")
    check('S47 파일에는 사진 대신 ‘사진 있음’ 표시만(이미지 글자 없음)', cx.split('\n')[0].rstrip().endswith('"사진 있음","점수 버전","기록 방식","줄 길이(m)","바닥 줄 길이(m)","낚시 열쇠","워킹/선상","추천 비교 유속(노트)"') and sum(1 for l in cx.split('\n')[1:] if '"있음",' in l) == 1 and 'data:image' not in cx)
    page.locator('#movePanel #moveClose').click()
    # 편집에서 사진 붙이기 / 지우기
    edit(page.locator('#logList>li').nth(2)); page.wait_for_timeout(250)
    check('S48 편집에 ‘사진 붙이기’ 단추(사진 없는 기록)', page.locator('#logList>li').nth(2).locator('[data-phpick]').inner_text() == '사진 붙이기')
    page.locator('#logList>li').nth(2).locator('[data-phfile]').set_input_files(big_jpg); page.wait_for_timeout(900)
    check('S49 사진을 붙이면 ‘사진 바꾸기’ + 저장 전에는 저장소에 1장', page.locator('#logList>li').nth(2).locator('[data-phpick]').inner_text() == '사진 바꾸기' and len(page.evaluate("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')))")) == 1)
    # 2026-12-23: 사진도 글자처럼 '저장'을 눌러야 남는다(취소·편집 닫기는 되돌린다).
    page.locator('#logList>li').nth(2).locator('[data-esave]').click(); page.wait_for_timeout(300)
    check('S50 저장하면 카드에 썸네일이 나타남', page.locator('#logList>li .phBtn img').count() == 2 and len(page.evaluate("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')))")) == 2)
    edit(page.locator('#logList>li').nth(2)); page.wait_for_timeout(250)
    page.locator('#logList>li').nth(2).locator('[data-phdel]').click(); page.wait_for_timeout(200); page.locator('#logList>li').nth(2).locator('[data-esave]').click(); page.wait_for_timeout(300)
    check('S51 사진 지우기', page.locator('#logList>li .phBtn img').count() == 1 and len(page.evaluate("Object.keys(JSON.parse(localStorage.getItem('fishmap.logph.v1')))")) == 1)
    page.close()
    # ── r18: 어종 고르기 · 어종별 통계 ──
    FS = [rec(i + 1, fish='갑오징어', mul='열두물', phase='중들물') for i in range(4)] + [rec(6, fish='문어', mul='세물', phase='중날물'), rec(7, fish='문어'), rec(8, fish='')]
    page = open_record(browser, 390, False, FS); page.on('pageerror', lambda e: errs.append(str(e)))
    ft = page.evaluate("[...document.querySelectorAll('#catchStats .fsRow')].map(r=>r.innerText)")
    check('S52 어종별 막대: 갑오징어 4건·문어 2건, 3건 이상이면 많이 나온 물때, 미만이면 안내', len(ft) == 2 and '갑오징어' in ft[0] and '4건' in ft[0] and '열두물' in ft[0] and '3건부터' in ft[1], ft)
    check('S53 어종 안 적은 기록은 세지 않는다고 알림', '어종을 안 적은 기록 1건' in page.locator('#catchStats').inner_text())
    check('S54 갑오징어 막대에 사진(웹피) 썸네일', page.locator('#catchStats .fsRow img').count() >= 2)
    edit(page.locator('#logList>li').first); page.wait_for_timeout(250)
    looks = page.evaluate("()=>{const li=document.querySelector('#logList>li'); return [li.querySelector('[data-fishpick]'),li.querySelector('.cbBtn')].map(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect(); return [c.backgroundColor,c.borderColor,c.borderRadius,c.fontWeight,c.fontSize,Math.round(r.height),Math.round(r.width)]})}")
    check('S54b 어종의 목록 단추와 아래 줄의 목록 단추가 같은 모양·크기', looks[0] == looks[1], looks)
    page.locator('#logList>li').first.locator('[data-fishpick]').click(); page.wait_for_timeout(300)
    check('S55 ‘목록 ▾’을 누르면 어종 고르기 시트, 검색 칸과 묶음 탭', page.locator('#fishPick').is_visible() and page.locator('#fpQ').is_visible() and [t.strip() for t in page.locator('#fpTabs button').all_inner_texts()] == ['모든 종류', '돔·갯바위', '암초·연안', '모래·펄', '회유·표층', '깊은 바다', '오징어·문어'], page.locator('#fpTabs').inner_text())
    check('S56 처음은 ‘모든 종류’ 탭이고 맨 위에 최근 잡은 어종', page.locator('#fpTabs .on').inner_text() == '모든 종류' and page.locator('#fpGrid .fpSec').first.inner_text() == '최근 잡은 어종')
    page.locator('#fpTabs button', has_text='오징어').click(); page.wait_for_timeout(200)
    sq = page.locator('#fpGrid .fpCard', has_text='갑오징어')
    check('S57 오징어·문어 탭: 9종 모두 사진이나 물고기 아이콘, 갑오징어 줄에 내 기록 건수', page.locator('#fpGrid .fpCard').count() == 9 and page.locator('#fpGrid .fpCard .fpPic :is(img,svg)').count() == 9 and '내 기록 4건' in sq.inner_text(), sq.inner_text())
    bb = page.locator('#fpGrid .fpCard').first.bounding_box()
    check('S58 카드 터치 크기 44 이상', bb['height'] >= 44 and bb['width'] >= 44, bb)
    page.locator('[data-fpwb=w]').click(); n_walk = page.locator('#fpGrid .fpCard').count()
    page.locator('#fpQ').fill('ㅇㄹ'); page.wait_for_timeout(150)
    check('S59 워킹 거르기로 줄고(대문어 빠짐), 초성 검색은 거르기와 상관없이 우럭을 찾음', n_walk == 8 and page.locator('#fpGrid .fpCard b').first.inner_text() == '우럭', [n_walk, page.locator('#fpGrid .fpCard b').all_inner_texts()[:3]])
    page.locator('#fpGrid .fpCard').first.click(); page.wait_for_timeout(250)
    check('S60 카드를 누르면 어종 칸이 채워지고 시트가 닫힘', page.locator('#fishPick').evaluate("e=>!e.classList.contains('show')") and page.locator('#logList>li').first.locator('[data-e=fish]').input_value() == '우럭', page.locator('#logList>li').first.locator('[data-e=fish]').input_value())
    page.locator('#logList>li').first.locator('[data-fishpick]').click(); page.wait_for_timeout(250)
    check('S61 뒤로가기로 어종 고르기 시트 닫힘', back(page) and page.locator('#fishPick').evaluate("e=>!e.classList.contains('show')"))
    page.close()
    for w, big in ((360, True), (411, False)):
        page = open_record(browser, w, big, FS); edit(page.locator('#logList>li').first); page.wait_for_timeout(250)
        page.locator('#logList>li').first.locator('[data-fishpick]').click(); page.wait_for_timeout(300)
        ov = page.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth || [...document.querySelectorAll('#fishPick .fpCard')].some(c=>c.getBoundingClientRect().right>innerWidth+1)")
        check(f'S62[{w}{"·130%" if big else ""}] 어종 고르기 가로 넘침 없음', not ov)
        page.close()
    # ── r19: 어종 필터(목록·지도 복수 / 통계·패턴 한 종) ──
    FL = [rec(i + 1, fish='갑오징어', mul='열두물', phase='중들물') for i in range(4)] + [rec(6, fish='문어'), rec(7, fish='문어'), rec(8, fish='쭈꾸미')]
    page = open_record(browser, 390, False, FL); page.on('pageerror', lambda e: errs.append(str(e)))
    bt = [page.locator('#fishFlt [data-fishflt]').bounding_box()]; one = not page.locator('#statFlt').is_visible()
    page.locator('#insTabStat').click(); page.wait_for_timeout(300); bt.append(page.locator('#statFlt [data-fishstat]').bounding_box()); one = one and not page.locator('#fishFlt').is_visible(); page.locator('#insTabList').click()
    check('S63 어종 거르기는 보는 탭 것 하나만 나오고 44px 이상, 처음은 ‘모든 어종’', one and all(b and b['height'] >= 44 for b in bt) and '모든 어종' in page.locator('#statFlt').inner_text() and '모든 어종' in page.locator('#fishFlt').inner_text(), bt)
    page.locator('#fishFlt [data-fishflt]').click(); page.wait_for_timeout(250)
    check('S64 목록 필터: 창 제목·체크 칸 카드(복수 선택 안내)', page.locator('#fishPick h3').inner_text().startswith('어종 고르기') and page.locator('#fpGrid .fpChk').count() >= 3 and '여러 종' in page.locator('#fpLead').inner_text())
    page.locator('#fpGrid .fpCard', has_text='갑오징어').first.click(); page.wait_for_timeout(150)
    page.locator('#fpGrid .fpCard', has_text='문어').first.click(); page.wait_for_timeout(150)
    check('S65 여러 종을 함께 고르고 적용 단추에 합계(기록에 있는 어종만 보임)', page.locator('#fpGrid .fpCard').count() == 3 and not page.locator('#fpTabs').is_visible() and '2종 적용 (6건)' in page.locator('#fpApply').inner_text(), page.locator('#fpApply').inner_text())
    page.locator('#fpApply').click(); page.wait_for_timeout(300)
    lbl = page.locator('#fishFlt [data-fishflt]').inner_text()
    check('S66 적용: 목록 6건만, 버튼 ‘필터 · 갑오징어 외 1’, ‘전체 7건 중 6건’', page.locator('#logList>li').count() == 6 and '갑오징어 외 1' in lbl and '전체 7건 중 6건' in page.locator('#fishFlt').inner_text(), lbl)
    check('S67 목록 필터는 통계·패턴에 영향 없음(통계에 어종 3종)', page.locator('#statFlt .fltBand').count() == 0 and page.locator('#catchStats .fsRow').count() == 3)
    page.reload(); page.wait_for_timeout(1200); page.locator('[data-main-tab=record]').click(); page.wait_for_timeout(500)
    check('S68 마지막에 고른 필터를 기억(다시 열어도 6건)', page.locator('#logList>li').count() == 6 and '갑오징어 외 1' in page.locator('#fishFlt [data-fishflt]').inner_text())
    page.locator('#fishFlt [data-fishflt]').click(); page.wait_for_timeout(250); page.locator('#fpClear').click()
    page.locator('#fpGrid .fpCard', has_text='문어').first.click(); page.locator('#fpApply').click(); page.wait_for_timeout(300)
    li = page.locator('#logList>li').first; edit(li); page.wait_for_timeout(250)
    li.locator('[data-e=memo]').fill('필터메모'); li.locator('[data-esave]').click(); page.wait_for_timeout(400)
    sv = page.evaluate("JSON.parse(localStorage.getItem('fishmap.log.v1')).filter(r=>r.memo==='필터메모').map(r=>r.fish)")
    check('S69 필터 중 편집 저장이 알맞은 기록에 들어감(문어 기록만 바뀜)', sv == ['문어'], sv)
    page.locator('#fishFlt [data-fishflt]').click(); page.wait_for_timeout(250); page.locator('#fpClear').click(); page.locator('#fpApply').click(); page.wait_for_timeout(300)
    check('S70 모두 해제 → 전체 보기(7건, 버튼 ‘모든 어종’)', page.locator('#logList>li').count() == 7 and page.locator('#fishFlt [data-fishflt]').inner_text().strip() == '모든 어종')
    page.locator('#insTabStat').click(); page.wait_for_timeout(300)
    page.locator('#statFlt [data-fishstat]').click(); page.wait_for_timeout(250)
    rad = page.locator('#fpGrid [role=radio]').count()
    check('S71 통계·패턴 필터: 한 종만(라디오), 첫 카드 ‘전체’, 창 제목', page.locator('#fishPick h3').inner_text().startswith('어종 고르기') and rad >= 4 and page.locator('#fpGrid .fpCard').first.inner_text().startswith('전체') and page.locator('#fpGrid .fpChk').count() == 0, rad)
    page.locator('#fpGrid .fpCard', has_text='갑오징어').first.click(); page.locator('#fpGrid .fpCard', has_text='쭈꾸미').first.click(); page.wait_for_timeout(150)
    check('S72 하나만 선택됨(쭈꾸미 고르면 갑오징어 해제), 적용 단추에 어종과 건수', page.locator('#fpGrid .fpCard.sel').count() == 1 and '쭈꾸미 적용 (1건)' in page.locator('#fpApply').inner_text(), page.locator('#fpApply').inner_text())
    page.locator('#fpGrid .fpCard', has_text='갑오징어').first.click(); page.locator('#fpApply').click(); page.wait_for_timeout(300)
    check('S73 적용 후 표시 3곳: 버튼 ‘갑오징어’, 띠 ‘갑오징어 기록 4건만으로 계산했어요’, 탭 이름', '갑오징어' in page.locator('#statFlt [data-fishstat]').inner_text() and '갑오징어 기록 4건만으로 계산했어요' in page.locator('#statFlt .fltBand').inner_text() and '갑오징어' in page.locator('#insTabPat').inner_text() and '갑오징어' in page.locator('#insTabStat').inner_text())
    check('S74 통계가 갑오징어만(어종 막대 1개), 목록은 그대로 7건', page.locator('#catchStats .fsRow').count() == 1 and page.locator('#logList>li').count() == 7)
    page.locator('#statFlt [data-statall]').click(); page.wait_for_timeout(300)
    check('S75 ‘전체 보기’로 해제(띠 사라짐, 막대 3개)', page.locator('#statFlt .fltBand').count() == 0 and page.locator('#catchStats .fsRow').count() == 3, [page.locator('#statFlt').inner_text(), page.locator('#catchStats .fsRow b').all_inner_texts()])
    page.locator('#statFlt [data-fishstat]').click(); page.wait_for_timeout(250)
    check('S76 뒤로가기로 필터 창 닫힘', back(page) and page.locator('#fishPick').evaluate("e=>!e.classList.contains('show')"))
    page.locator('#insTabList').click(); page.wait_for_timeout(200)
    page.locator('#logPins').check(); page.wait_for_timeout(300); page.locator('[data-main-tab=map]').click(); page.wait_for_timeout(700)
    mf = page.locator('#mapFishFlt')
    check('S77 지도: 기록 위치를 켜면 ‘필터’ 버튼이 보이고 44px', mf.is_visible() and '필터' in mf.inner_text() and mf.locator('[data-fishflt]').bounding_box()['height'] >= 44)
    page.locator('#q').focus(); page.wait_for_timeout(200)
    check('S79 검색 칸에 커서가 있으면 지도 위 ‘필터’ 버튼이 숨어 결과 목록을 안 가림', not mf.is_visible())
    shown=page.evaluate("getComputedStyle(document.querySelector('#results')).display")
    page.mouse.click(200, 430); page.wait_for_timeout(400)
    check('S80 검색 칸 밖(지도)을 누르면 결과 목록이 닫히고 필터 버튼이 돌아옴', mf.is_visible() and page.evaluate("getComputedStyle(document.querySelector('#results')).display")=='none', shown)
    FLT_C = """(th)=>{document.documentElement.dataset.theme=th;
      const b=document.querySelector('#mapFishFlt [data-fishflt]'); b.classList.add('on'); const cs=getComputedStyle(b);
      const px=c=>c.match(/[\d.]+/g).map(Number).slice(0,3);
      const L=c=>{const [r,g,bl]=px(c).map(v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)});return .2126*r+.7152*g+.0722*bl};
      const a=L(cs.color), z=L(cs.backgroundColor), hi=Math.max(a,z), lo=Math.min(a,z); return [+((hi+.05)/(lo+.05)).toFixed(2), cs.color, cs.backgroundColor]}"""
    c_l = page.evaluate(FLT_C, 'light'); c_n = page.evaluate(FLT_C, 'night'); page.evaluate("document.documentElement.dataset.theme='light'")
    check('S81 지도 위 필터 버튼이 적용 중(어종 고름)일 때 글자·바탕 대비 4.5 이상 — 밝은/밤낚시 모두', c_l[0] >= 4.5 and c_n[0] >= 4.5, [c_l, c_n])
    page.close()
    for w, big in ((360, True), (411, False)):
        page = open_record(browser, w, big, FL); page.locator('#fishFlt [data-fishflt]').click(); page.wait_for_timeout(300)
        ov = page.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth || [...document.querySelectorAll('#fishPick .fpCard,#fpFoot .btn')].some(c=>c.getBoundingClientRect().right>innerWidth+1)")
        page.locator('#fpClose').click() if page.locator('#fpClose').count() else page.locator('#fishPickClose').click(); page.wait_for_timeout(200)
        page.locator('#insTabStat').click(); page.wait_for_timeout(300)
        page.locator('#statFlt [data-fishstat]').click(); page.wait_for_timeout(200); page.locator('#fpGrid .fpCard', has_text='갑오징어').first.click(); page.locator('#fpApply').click(); page.wait_for_timeout(300)
        ov2 = page.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth || [...document.querySelectorAll('#statFlt *')].some(c=>c.getBoundingClientRect().right>innerWidth+1)")
        check(f'S78[{w}{"·130%" if big else ""}] 필터 창·띠 가로 넘침 없음', not ov and not ov2, [ov, ov2])
        page.close()
    check('S36 페이지 오류 없음', not errs, errs)
    print(f'결과: {sum(results)}/{len(results)}')
    browser.close()
raise SystemExit(0 if all(results) else 1)
