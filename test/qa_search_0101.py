"""이름 검색(1_66): 낱말·시군·번호로 찾기, 가까운 순서, 저장한 자리 겹침, 눌렀을 때와 닫았을 때"""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
R = []
def ok(name, good, got=''): R.append(bool(good)); print('통과' if good else '실패', name, '' if good else got)
READ = "()=>[...document.querySelectorAll('#results .hd,#results div[data-lat]')].map(e=>e.classList.contains('hd')?'## '+e.textContent:(e.dataset.name+' | '+(e.querySelector('small')?.textContent||'')).replace(/\\u00a0/g,' '))"
with sync_playwright() as pw:
    br = launch_chromium(pw); errs = []
    pg = br.new_context(viewport=dict(width=360,height=780),device_scale_factor=1,has_touch=True,is_mobile=True).new_page(); pg.on('pageerror',lambda e: errs.append(str(e)))
    open_page(pg); pg.clock.set_system_time(FIXED_TIME); pg.wait_for_timeout(600); E = pg.evaluate
    home = "()=>{__QA.setPref('mapOnlyTold','1'); __QA.map.setView([34.92,128.07],12,{animate:false})}"; E(home)
    def typ(q):
        E("q=>{const i=document.querySelector('#q'); i.focus(); i.value=q; i.dispatchEvent(new Event('input',{bubbles:true}));}",q); pg.wait_for_timeout(700); return E(READ)
    def go(q):
        E("q=>{const i=document.querySelector('#q'); i.focus(); i.value=q; document.querySelector('#sform').requestSubmit();}",q); pg.wait_for_timeout(700); return E(READ)
    def tap(n): E("n=>[...document.querySelectorAll('#results div[data-lat]')].find(d=>d.dataset.name.replace(/\\u00a0/g,' ')===n).click()",n); pg.wait_for_timeout(1200)
    r = typ('방파제'); ok('방파제: 가장 가까운 곳이 맨 위', len(r)>1 and r[1].startswith('삼천포 구항 동방파제 |'), r[:3])
    ok('방파제: 후기 자리도 그대로', sum('방파제 주변' in x or x.startswith(('남해 물건방파제','거제 성포방파제')) for x in r)>=3, r)
    ok('삼천포 방파제', any(x.startswith('삼천포항 방파제 |') for x in typ('삼천포 방파제')), E(READ))
    r = typ('경남 사천 방파제'); ok('경남 사천 방파제', any(x.startswith('늑도항 방파제 1 |') for x in r), r)
    r = typ('제주 방파제'); ok('제주 방파제', len(r)==21, r)
    r = typ('어항'); ok('어항', len(r)==21 and all('어항 ·' in x for x in r[1:]), r)
    r = typ('욕지항'); ok('욕지항: 딱 맞는 이름, 번호 차례', [x.split(' |')[0] for x in r[1:]]==['욕지항','욕지항 파제제']+[f'욕지항 방파제 {i}' for i in range(1,6)]+['욕지항 서방파제','욕지항 남방파제','욕지항 동방파제'], r)
    r = typ('욕지항 방파제 5'); ok('번호까지 침', r[1:2] and r[1].startswith('욕지항 방파제 5 |') and len(r)==2, r)
    r = typ('제주 방파제 2'); ok('번호는 그 번호만', len(r)>5 and all(x.split(' |')[0].endswith(' 2') for x in r[1:]), r)
    r = typ('만재도 갯바위'); ok('섬 이름으로 갯바위', len(r)>1, r)
    ok('좌표를 치는 동안은 비움', typ('35.1')==[] , E(READ))
    r = go('제주 신양항 방파제 1'); ok('주소로 읽지 않음', len(r)>1 and r[1].startswith('서귀포 신양항 방파제 1 |'), r)
    r = go('경남 사천시 서동 12'); ok('진짜 주소는 공유 글로', not any('|' in x for x in r), r)
    E("()=>{const g=n=>__QA.FISHING.all.find(p=>p.name.replace(/\\u00a0/g,' ')===n), a=g('삼천포항 방파제'), b=g('욕지항 방파제 5'); __QA.saveFavs([{lat:a.lat,lng:a.lng,name:a.name},{lat:b.lat,lng:b.lng,name:'우리 자리'}]);}")
    r = typ('삼천포'); ok('저장한 자리는 한 번만', sum(x.startswith('삼천포항 방파제 |') for x in r)==1, r)
    typ('욕지항'); tap('욕지항 방파제 2'); ok('누르면 설명 창', '욕지항 방파제' in E("()=>document.querySelector('#fishingPanel').classList.contains('show')?document.querySelector('#fishingName').textContent:''"))
    pg.locator('#fishingClose').click(); pg.wait_for_timeout(300); ok('닫으면 검색칸으로 안 돌아감', E("()=>document.activeElement.id!=='q'&&!document.body.classList.contains('srchOpen')"), E("()=>document.activeElement.id"))
    E("()=>__QA.mapTodayPick({kind:'search',returnToToday:true})"); typ('욕지항'); tap('욕지항 방파제 5')
    ok('오늘 자리로 고르면 저장한 이름', '우리 자리' in E("()=>document.querySelector('#toast').textContent") and E("()=>document.body.dataset.main")=='today', E("()=>document.querySelector('#toast').textContent"))
    ok('화면 오류 없음', not errs, errs[:2]); br.close()
print(f'결과 {sum(R)}/{len(R)}'); raise SystemExit(0 if all(R) else 1)
