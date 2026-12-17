"""동작 흐름도(시퀀스 다이어그램) 생성기 — 사용자·화면·껍데기·서버가 시간 순서로 주고받는 것을 그린다.
실행: python docs/명세/make_flow.py   → docs/명세/흐름_*.png  (동작_흐름도.md 가 이 그림을 쓴다)
그림 내용(DIAGRAMS)을 고치면 다시 돌린다. 코드 위치는 각 그림 설명(동작_흐름도.md)에 적는다."""
import html, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
# 종류: call 실선 화살표 · ret 점선(돌아옴) · self 자기 자신 · band 반복/조건 띠(글자만)
DIAGRAMS = {
 "흐름_1_유속": ("유속이 지도에 보이기까지", ["사용자", "화면", "안드로이드 껍데기", "예보 서버", "항내 계산(Worker)", "저장소(IndexedDB)"], [
  ("사용자", "화면", "지도를 열거나 움직임", "call"),
  ("화면", "안드로이드 껍데기", "앱에서는 httpGet 요청 (웹은 직접 요청)", "call"),
  ("안드로이드 껍데기", "예보 서버", "필요한 예보 자료 요청", "call"),
  ("예보 서버", "안드로이드 껍데기", "예보 자료", "ret"),
  ("안드로이드 껍데기", "화면", "자료 전달(콜백)", "ret"),
  ("화면", "화면", "buildMask: 지도 타일 물색으로 바다·육지 구분 → 물 위 가는 청록 선·다리 선 밑은 바다로 되돌림", "self"),
  ("화면", "화면", "realAt → interpAt: 삼각형 또는 주변점 보간", "self"),
  ("화면", "저장소(IndexedDB)", "이미 계산한 항내 결과가 있나?", "call"),
  ("저장소(IndexedDB)", "화면", "있으면 바로 사용", "ret"),
  ("화면", "항내 계산(Worker)", "없으면 항내 추정 요청(보는 칸·시각)", "call"),
  ("화면", "사용자", "계산 중에는 예보 기반 표시", "ret"),
  ("항내 계산(Worker)", "화면", "격자 유속(u, v)", "ret"),
  ("화면", "저장소(IndexedDB)", "결과 저장(8일 뒤 정리)", "call"),
  ("화면", "사용자", "계산 끝: 속도 색 흐름선으로 바뀜", "ret"),
 ]),
 "흐름_2_그래프": ("지점 상태창 그래프(물높이·유속 띠)가 그려지기까지", ["사용자", "지점 상태창", "조석 자료", "유속(flowAt)", "그래프 그리기(drawTide)"], [
  ("사용자", "지점 상태창", "지도의 바다 지점을 누름", "call"),
  ("지점 상태창", "조석 자료", "관측소의 조석 자료 준비", "call"),
  ("조석 자료", "지점 상태창", "물높이 자료 (없을 수 있음)", "ret"),
  ("지점 상태창", "그래프 그리기(drawTide)", "그래프 그려 줘(보고 있는 하루)", "call"),
  ("그래프 그리기(drawTide)", "조석 자료", "0~24시 145칸 물높이", "call"),
  ("그래프 그리기(drawTide)", "유속(flowAt)", "graphData: 저장된 유속 또는 baseAt", "call"),
  ("그래프 그리기(drawTide)", "그래프 그리기(drawTide)", "graphData: 만조·간조 찾기 → 조차 20% 넘는 것만 남기고 같은 종류는 하나로", "self"),
  ("그래프 그리기(drawTide)", "그래프 그리기(drawTide)", "기존 정조 시각과 구간별 최대 유속 표시", "self"),
  ("그래프 그리기(drawTide)", "사용자", "곡선·띠·정조 시각·들물/날물 최대 표시", "ret"),
  ("사용자", "지점 상태창", "시각 슬라이더를 움직임", "call"),
  ("지점 상태창", "사용자", "선택 시각에 맞춰 그래프 갱신", "ret"),
 ]),
 "흐름_3_낚시": ("낚시 시작부터 입질 기록까지(C1)", ["사용자", "낚시 화면(C1)", "유속(flowAt)", "휴대폰 저장", "안드로이드 껍데기"], [
  ("사용자", "낚시 화면(C1)", "자리를 골라 낚시 시작", "call"),
  ("낚시 화면(C1)", "안드로이드 껍데기", "조건 충족 시 안전 알림 예약", "call"),
  ("낚시 화면(C1)", "낚시 화면(C1)", "5초마다: 물때 그래프·작은 지도 흐름선·카운트다운 갱신", "self"),
  ("낚시 화면(C1)", "유속(flowAt)", "자리의 지금 유속·방향(읽기만)", "call"),
  ("유속(flowAt)", "낚시 화면(C1)", "유속·방향", "ret"),
  ("사용자", "낚시 화면(C1)", "입질! 누름", "call"),
  ("낚시 화면(C1)", "낚시 화면(C1)", "찍은 자리와 내 위치가 멀면 어디서 입질인지 물음", "self"),
  ("낚시 화면(C1)", "휴대폰 저장", "입질 기록을 맨 앞에 저장 biteSave", "call"),
  ("낚시 화면(C1)", "안드로이드 껍데기", "진동 haptic", "call"),
  ("낚시 화면(C1)", "사용자", "최근 입질 카드·그래프에 빨간 삼각형", "ret"),
  ("사용자", "낚시 화면(C1)", "끝내기", "call"),
  ("낚시 화면(C1)", "안드로이드 껍데기", "예약한 알림 취소", "call"),
 ]),
 "흐름_4_기록": ("기록 남기기(사진 / 사진 없이)", ["사용자", "기록 남기기 창", "사진 파일", "휴대폰 저장", "안드로이드 껍데기"], [
  ("사용자", "기록 남기기 창", "카메라로 찍기 / 앨범에서 고르기", "call"),
  ("기록 남기기 창", "안드로이드 껍데기", "카메라로 찍으면 원본을 갤러리에도 보관(안드로이드 10+)", "call"),
  ("기록 남기기 창", "사진 파일", "찍은 시각·위치(EXIF) 읽기", "call"),
  ("사진 파일", "기록 남기기 창", "시각·위치(없으면 직접 고르기)", "ret"),
  ("사용자", "기록 남기기 창", "사진 없이 넣기 → 시각은 지금·자리는 내 위치(없으면 지도 가운데)로 채움", "call"),
  ("사용자", "기록 남기기 창", "시각·자리·어종·메모 확인 후 기록 넣기", "call"),
  ("기록 남기기 창", "기록 남기기 창", "10분 미만·300m 미만 중복이면 막음", "self"),
  ("기록 남기기 창", "휴대폰 저장", "기록 저장(사진이면 작게 줄인 사진도)", "call"),
  ("기록 남기기 창", "사용자", "목록·지도 핀 갱신, 알림 한 줄", "ret"),
 ]),
 "흐름_5_따라가기": ("내 위치와 따라가기(B1-3)", ["사용자", "내 위치 단추", "GPS", "지도", "상태창"], [
  ("사용자", "내 위치 단추", "1번 누름", "call"),
  ("내 위치 단추", "GPS", "지금 위치 한 번 요청", "call"),
  ("GPS", "지도", "위치", "ret"),
  ("지도", "상태창", "‘내 위치’ 상태창 열기 · ‘한 번 더 누르면 따라가기’", "ret"),
  ("사용자", "내 위치 단추", "2번 누름", "call"),
  ("내 위치 단추", "GPS", "계속 받기 watchPosition", "call"),
  ("GPS", "지도", "점 이동·중앙 40% 밖이면 지도 이동", "ret"),
  ("지도", "상태창", "첫 위치에서만 상태창을 연다", "ret"),
  ("사용자", "상태창", "상태창을 닫음", "call"),
  ("GPS", "지도", "이후 새 위치: 점·지도만 갱신(상태창은 안 열림)", "ret"),
  ("사용자", "지도", "지도를 끌면(낚시 중이 아닐 때) 따라가기 꺼짐", "call"),
  ("지도", "내 위치 단추", "따라가기 끔", "call"),
  ("사용자", "지도", "낚시 중에 끌면: 지도 자동 이동만 멈춤(경고용 위치 추적은 유지)", "call"),
  ("사용자", "내 위치 단추", "내 위치 단추 → 다시 따라감", "call"),
 ]),
}
def svg(title, parts, msgs):
    n = len(parts); gap = 260
    X = {p: 180 + i * gap for i, p in enumerate(parts)}; W = 360 + gap * (n - 1)
    top, row = 80, 52; H = top + 70 + row * len(msgs) + 80
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Malgun Gothic,Noto Sans KR,sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fff"/><text x="{W/2}" y="30" text-anchor="middle" font-size="19" font-weight="700" fill="#17364a">{html.escape(title)}</text>',
         '<defs><marker id="a" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto"><path d="M0,0 L9,4.5 L0,9Z" fill="#17364a"/></marker></defs>']
    def box(p, y): o.append(f'<rect x="{X[p]-80}" y="{y}" width="160" height="40" rx="6" fill="#e9e6fb" stroke="#c9c3ee"/><text x="{X[p]}" y="{y+25}" text-anchor="middle" font-size="14" fill="#17364a">{html.escape(p)}</text>')
    yb = top + 70 + row * len(msgs)
    for p in parts: o.append(f'<line x1="{X[p]}" y1="{top+40}" x2="{X[p]}" y2="{yb}" stroke="#b7bdc6" stroke-width="1.3"/>'); box(p, top); box(p, yb)
    for i, (a, b, t, k) in enumerate(msgs):
        y = top + 70 + row * i + 22; xa, xb = X[a], X[b]
        if k == "self":
            o.append(f'<path d="M{xa},{y-10} H{xa+36} V{y+10} H{xa+2}" fill="none" stroke="#17364a" stroke-width="1.6" marker-end="url(#a)"/>')
            tx, an = xa + 46, "start"
            o.append(f'<text x="{tx}" y="{y+5}" text-anchor="{an}" font-size="13.5" fill="#17364a" paint-order="stroke" stroke="#fff" stroke-width="5">{html.escape(t)}</text>')
        else:
            d = ' stroke-dasharray="6 5"' if k == "ret" else ""
            s = 1 if xb > xa else -1
            o.append(f'<line x1="{xa}" y1="{y}" x2="{xb - s*2}" y2="{y}" stroke="#17364a" stroke-width="1.6"{d} marker-end="url(#a)"/>')
            o.append(f'<text x="{(xa+xb)/2}" y="{y-7}" text-anchor="middle" font-size="13.5" fill="#17364a" paint-order="stroke" stroke="#fff" stroke-width="5">{html.escape(t)}</text>')
    o.append("</svg>"); return "\n".join(o)

# 각 줄은 그림의 화살표 순서와 같다. 외부 API는 브리지의 Java 위치를 밝힌다.
LOCATIONS = {
 "흐름_1_유속": ["ROMS (index.html:2421)", "nget (index.html:2398)", "httpGet (MainActivity.java:396)", "httpGet (MainActivity.java:396)", "nget (index.html:2398)", "buildMaskNow (index.html), bridgeCarve (index.html)", "realAt (index.html:2670), interpAt (index.html:2686)", "simTimeChanged (index.html:3708)", "SIMDB.get (index.html:3285)", "simPump (index.html:3799)", "flowAt (index.html:3122)", "simWorker.onmessage (index.html:3360)", "SIMDB.put (index.html:3286), SIMDB.clean (index.html:3301)", "flowAt (index.html:3122)"],
 "흐름_2_그래프": ["select (index.html:6740)", "tideEnsure (index.html:4624)", "tideSeries (index.html:4597)", "drawTide (index.html:6882)", "graphData (index.html:6874)", "graphData (index.html:6874)", "graphData (index.html:6874)", "graphData (index.html:6874), drawTide (index.html:6882)", "drawTide (index.html:6882)", "setT (index.html:7143)", "drawTide (index.html:6882)"],
 "흐름_3_낚시": ["startFish (index.html:8896)", "syncFishAlerts (index.html:8562), scheduleAlarm (MainActivity.java:319)", "renderFish (index.html:8823), setInterval (index.html:9387)", "renderFish (index.html:8823), flowAt (index.html:3122)", "flowAt (index.html:3122)", "fishBite.onclick (index.html:8937)", "biteAsk (index.html:5191)", "biteSave (index.html:5197)", "biteSave (index.html:5197)", "fishRecentRender (index.html:8813), fishTideGraph (index.html:8782)", "fishEnd.onclick (index.html:8923)", "fishEnd.onclick (index.html:8923)"],
 "흐름_4_기록": ["photoOpen (index.html:5505), photoPick.onclick (index.html:5539)", "photoShoot.onclick (index.html:5542)", "photoFile.onchange (index.html:5543)", "photoBuildBody (index.html:5507)", "photoManual.onclick (index.html)", "photoSave (index.html:5522)", "photoSave (index.html:5522)", "photoSave (index.html:5522)", "photoSave (index.html:5522), drawLogPins (index.html:5561)"],
 "흐름_5_따라가기": ["locBtn.onclick (index.html:7203)", "locBtn.onclick (index.html:7203)", "placeMe (index.html:7159)", "locBtn.onclick (index.html:7203), select (index.html:6740)", "locBtn.onclick (index.html:7203)", "followStart (index.html:7171)", "followStart (index.html:7171)", "followStart (index.html:7171)", "followStart (index.html:7171)", "followStart (index.html:7171)", "mapDragFeedback (index.html)", "followStop (index.html)", "mapDragFeedback (index.html)", "locBtn.onclick (index.html)"],
}

def page(name, title, msgs):
    refs = [re.sub(r' \((index\.html|MainActivity\.java):\d+\)', lambda m: ' (' + m.group(1) + ')', r) for r in LOCATIONS[name]]   # 줄 번호는 코드가 바뀌면 틀려서 파일 이름까지만
    assert len(refs) == len(msgs), name
    rows = [(str(i), f'{a} → {b}', t, ref) for i, ((a, b, t, _), ref) in enumerate(zip(msgs, refs), 1)]
    esc = html.escape
    table = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in row) + '</tr>' for row in rows)
    doc = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>body{{font:16px/1.6 sans-serif;color:#17364a;margin:0}}main{{max-width:1200px;margin:auto;padding:16px}}img{{width:100%;height:auto}}.table{{overflow-x:auto}}table{{border-collapse:collapse;min-width:700px}}th,td{{border:1px solid #aab5bd;padding:8px;text-align:left}}a{{display:inline-block;padding:12px 0;color:#00546c}}</style></head><body><main><a href="index.html">← 전체 목록</a><h1>{esc(title)}</h1><p>유속 계산식은 읽기만 한다.</p><figure><img src="{name}.svg" alt="{esc(title)} 시퀀스 다이어그램"></figure><h2>단계</h2><div class="table"><table><thead><tr><th>번호</th><th>누가 → 누구에게</th><th>무엇을</th><th>코드 위치</th></tr></thead><tbody>{table}</tbody></table></div></main></body></html>'''
    (HERE / f'{name}.html').write_text(doc, encoding='utf-8')
    md = [f'# {title}', '', '[← 전체 목록](index.md)', '', '유속 계산식은 읽기만 한다.', '', f'![{title}]({name}.svg)', '', '## 단계', '', '| 번호 | 누가 → 누구에게 | 무엇을 | 코드 위치 |', '| --- | --- | --- | --- |']
    md += ['| ' + ' | '.join(c.replace('|', '\\|') for c in row) + ' |' for row in rows]
    (HERE / f'{name}.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

def main():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=next((c for c in ["C:/Program Files/Google/Chrome/Application/chrome.exe", "/opt/pw-browsers/chromium"] if pathlib.Path(c).exists()), None))
        for name, (title, parts, msgs) in DIAGRAMS.items():
            s = svg(title, parts, msgs); (HERE / f"{name}.svg").write_text(s, encoding="utf-8"); page(name, title, msgs)
            w = int(s.split('width="')[1].split('"')[0]); h = int(s.split('height="')[1].split('"')[0])
            pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.5); pg.set_content(f'<body style="margin:0">{s}</body>'); pg.screenshot(path=str(HERE / f"{name}.png")); pg.close(); print(name, w, h)
        b.close()
if __name__ == "__main__": main()
