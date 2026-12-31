"""T-W46 — 저장한 자리 모달의 저장·닫기·백업과 화면 조건을 확인한다."""
import re
import json
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR, shot


LAT, LNG, NAME = 34.90342, 128.05713, '사천 동서금동 앞바다'
MEMO = ('썰물, "선착장"\n<바위> ' + '문어 자리 ' * 20)[:100]
KEY = 'fishmap.favs.v1'
PREFIX = '바다흐름지도-즐겨찾기:'
OLD_PREFIX = '물흐름지도-즐겨찾기:'

GEOMETRY = r"""() => {
  const d=document.querySelector('#pointDlg'), form=d.querySelector('form');
  const v=window.visualViewport, f=form.getBoundingClientRect();
  const text=[...d.querySelectorAll('h2,p,label,input,textarea,button')].filter(e=>!e.hidden);
  const level=c=>{
    const rgb=c.match(/[\d.]+/g).slice(0,3).map(n=>Number(n)/255);
    return rgb.map(n=>n<=.04045?n/12.92:((n+.055)/1.055)**2.4)
      .reduce((sum,n,i)=>sum+n*[.2126,.7152,.0722][i],0);
  };
  const ratios=text.map(e=>{
    const css=getComputedStyle(e);
    const a=level(css.color), b=level(css.backgroundColor==='rgba(0, 0, 0, 0)'
      ? getComputedStyle(form).backgroundColor : css.backgroundColor);
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  });
  const buttons=text.filter(e=>e.tagName==='BUTTON').map(e=>{
    const r=e.getBoundingClientRect(), center=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);
    return {id:e.id,w:r.width,h:r.height,top:r.top,bottom:r.bottom,hit:e===center||e.contains(center)};
  });
  const fields=d.querySelector('.pointFields').getBoundingClientRect(), memo=d.querySelector('textarea').getBoundingClientRect();
  const counter=d.querySelector('#pointCount').getBoundingClientRect();
  return {buttons, contrast:Math.min(...ratios), above:v.offsetTop, below:v.offsetTop+v.height,
    memoVisible:memo.top>=fields.top && counter.bottom<=fields.bottom,
    overflow:Math.max(0,v.offsetLeft-f.left,f.right-v.offsetLeft-v.width,
      form.scrollWidth-form.clientWidth,d.scrollWidth-d.clientWidth,
      ...[...d.querySelectorAll('.pointFields,.pointFooter')].map(e=>e.scrollWidth-e.clientWidth)),
    animations:d.getAnimations({subtree:true}).length};
}"""

results = []


def check(name, ok, detail=''):
    results.append(bool(ok))
    print('✅' if ok else '❌', name, detail)


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce', has_touch=True)
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.route('**/*', lambda route: route.continue_() if urlsplit(route.request.url).netloc
               == urlsplit(APP_URL).netloc else route.abort())
    page.route('**/leaflet.min.js', lambda route: route.fulfill(
        body=(QA_DIR / 'stub.js').read_text(encoding='utf-8'), content_type='text/javascript'))
    page.add_init_script("""window.AndroidBridge={
      getPref:k=>k==='theme'?'light':'', setPref(){},
      shareText:t=>window.exportedPointText=t,
      httpGet(url,id){setTimeout(()=>window.__nativeCb(id,200,'{}'),0);}
    };""")
    page.goto(APP_URL)
    page.wait_for_function('!!window.__QA')
    page.locator('[data-main-tab=map]').click()
    evaluate = page.evaluate
    evaluate('args=>__QA.select(...args)', [LAT, LNG, NAME])
    star = page.locator('#fcStar')
    dialog = page.get_by_role('dialog', name=re.compile(r'^(자리 저장|이름·메모 고치기)$'))
    name = dialog.get_by_label('자리 이름', exact=True)
    memo = dialog.get_by_label('메모 (선택)', exact=True)
    save = dialog.get_by_role('button', name='저장', exact=True)
    cancel = dialog.get_by_role('button', name='취소', exact=True)
    remove = dialog.get_by_role('button', name='저장한 자리에서 빼기', exact=True)
    stored = lambda: evaluate('key=>JSON.parse(localStorage.getItem(key)||"[]")', KEY)

    toast = page.locator('#toast')
    favs_open = lambda: page.locator('#favPanel').is_visible()
    pressed = lambda: star.get_attribute('aria-pressed') == 'true' and 'on' in (star.get_attribute('class') or '').split()

    def edit():   # 저장 목록 → 관리 → 이름·메모 고치기 (맨 위 자리)
        if not favs_open():
            evaluate("document.querySelector('#mapFavBtn').click()")
        row = page.locator('#favList [data-i="0"]')
        if row.locator('.favMore').get_attribute('aria-expanded') == 'false':
            row.locator('.favMore').tap()
        row.locator('[data-fav-edit]').tap()

    more_focused = "document.activeElement.classList.contains('favMore')"

    # 2026-12-31: 카드·상세의 ☆은 창 없이 바로 저장하고 다시 누르면 뺀다
    star.tap()
    quick = stored()
    check('P0a ☆ 한 번 → 창 없이 저장, 별이 켜지고 카드는 그대로', len(quick) == 1 and not dialog.is_visible()
          and {k: v for k, v in quick[0].items() if k != 'at'} == {'name': NAME, 'lat': LAT, 'lng': LNG} and pressed()
          and evaluate("__QA.PV.mode==='card'") and '자리를 저장했어요' in toast.inner_text(), quick)
    toast.get_by_role('button', name='되돌리기').tap()
    check('P0b 저장 되돌리기', not stored() and not pressed())
    star.tap()
    quick = stored()
    star.tap()
    gone = not stored() and not pressed() and not dialog.is_visible() and '저장한 자리에서 뺐어요' in toast.inner_text()
    toast.get_by_role('button', name='되돌리기').tap()
    check('P0c 켜진 ☆을 누르면 바로 빼고, 되돌리면 그대로', gone and stored() == quick and pressed(), stored())
    evaluate('__QA.saveFavs([])')

    # 2026-12-31: 낚시 자리 창의 저장도 창 없이 바로 저장한다. 이름·메모 창은 저장 목록의 고치기에서만 연다
    spot_save = "([lat,lng,name])=>{__QA.FISHING.point={lat,lng,name};document.querySelector('#fishingSave').click();}"
    evaluate(spot_save, [LAT, LNG, NAME])
    saved = stored()
    check('P1 낚시 자리 저장 → 창·시트 없이 바로 저장, 빈 메모 생략·별 켜짐', len(saved) == 1 and not dialog.is_visible()
          and not page.locator('#info').is_visible() and {k: v for k, v in saved[0].items() if k != 'at'} == {'name': NAME, 'lat': LAT, 'lng': LNG}
          and pressed() and '자리를 저장했어요' in toast.inner_text(), saved)
    toast.get_by_role('button', name='되돌리기').tap()
    undone = not stored() and not pressed()
    evaluate(spot_save, [LAT, LNG, NAME])
    saved = stored()
    evaluate(spot_save, [LAT, LNG, NAME])
    check('P2 낚시 자리 저장 되돌리기, 이미 저장한 자리는 다시 눌려도 빼거나 겹치지 않음', undone and len(saved) == 1 and stored() == saved, [undone, stored()])

    edit()
    selected = name.evaluate('e=>[document.activeElement===e,e.selectionStart,e.selectionEnd]')
    check('P3 메모 없는 기존 항목도 수정 모드', name.input_value() == NAME and memo.input_value() == ''
          and dialog.locator('#pointDlgTitle').inner_text().strip() == '이름·메모 고치기'
          and remove.is_visible())
    check('P3b 이름·메모 창은 모달, 이름 전체 선택·좌표·글자 수 제한', dialog.is_visible() and dialog.get_attribute('aria-modal') == 'true'
          and selected == [True, 0, len(NAME)] and name.get_attribute('maxlength') == '30'
          and dialog.locator('#pointCoords').inner_text() == f'{LAT:.5f}, {LNG:.5f}', selected)
    dialog.locator('form').screenshot(path=shot('point_dialog_new.png'))
    memo.focus()
    page.keyboard.insert_text('가' * 110)
    check('P4 메모 100자 제한과 글자 수', memo.input_value() == '가' * 100
          and dialog.locator('#pointCount').inner_text() == '100 / 100')
    name.fill('저장 안 할 이름')
    cancel.tap()
    check('P5 취소는 저장하지 않고 목록의 관리 단추로 초점 복귀', stored() == saved and not dialog.is_visible()
          and favs_open() and evaluate(more_focused))

    edit()
    name.fill('동서금동 문어 자리')
    memo.fill(MEMO)
    save.tap()
    edited = stored()
    check('P6 같은 항목의 이름·메모 수정', edited == [{**saved[0], 'name': '동서금동 문어 자리', 'memo': MEMO}]
          and '고쳤어요' in page.locator('#toast').inner_text() and favs_open() and evaluate(more_focused)
          and '동서금동 문어 자리' in page.locator('#favList').inner_text())

    edit()
    check('P7 저장한 이름·메모를 다시 채움', name.input_value() == '동서금동 문어 자리'
          and memo.input_value() == MEMO and dialog.locator('#pointCount').inner_text() == '100 / 100')
    remove.tap()
    undone = page.locator('#toast').get_by_role('button', name='되돌리기')
    check('P8 빼기 → 삭제·토스트·빈 목록', not stored() and not dialog.is_visible()
          and '저장한 자리에서 뺐어요' in page.locator('#toast').inner_text() and undone.is_visible()
          and favs_open() and page.locator('#favList .fav').count() == 0 and not pressed())
    undone.tap()
    check('P9 되돌리면 메모와 별도 돌아옴', stored() == edited and pressed()
          and page.locator('#favList .fav').count() == 1)

    for label, close in (
        ('Esc', lambda: page.keyboard.press('Escape')),
        ('폰 뒤로가기', lambda: evaluate('window.__onBack()')),
        ('바깥 탭', lambda: page.touchscreen.tap(4, 80)),
    ):
        edit()
        memo.fill('닫을 때 버릴 메모')
        close()
        check(f'P10 {label} → 모달만 닫고 저장 목록으로 돌아옴', not dialog.is_visible()
              and favs_open() and evaluate(more_focused) and stored() == edited)
    page.locator('#favClose').click()

    evaluate("__QA.pointView('sheet')")
    page.locator('#starBtn').click()
    same = not stored() and not dialog.is_visible() and page.locator('#starBtn').get_attribute('aria-pressed') == 'false'
    toast.get_by_role('button', name='되돌리기').tap()
    check('P11 큰 시트 ☆도 창 없이 빼고, 되돌리면 메모까지 돌아오며 시트는 그대로', same and stored() == edited
          and page.locator('#starBtn').get_attribute('aria-pressed') == 'true' and evaluate("__QA.PV.mode==='sheet'"))
    evaluate("__QA.pointView('card'); __QA.select(34.88,128.01,'내 위치')")
    star.tap()
    check('P12 내 위치의 기본 이름', stored()[0]['name'] == evaluate(
        "(() => {const d=new Date();return `내 자리 ${d.getMonth()+1}/${d.getDate()}`;})()") and len(stored()) == 2)
    star.tap()

    page.locator('#mapFavBtn').click()
    row = page.locator('#favList .fav')
    one_line = row.locator('.favMemo').evaluate("""e=>({value:e.textContent,
      white:getComputedStyle(e).whiteSpace, ellipsis:getComputedStyle(e).textOverflow,
      lines:e.clientHeight<=parseFloat(getComputedStyle(e).fontSize)*1.7*2, tagged:e.childElementCount})""")
    check('P13 목록 이름 바로 아래 메모 두 줄까지', one_line == {
        'value': MEMO, 'white': 'normal', 'ellipsis': 'clip', 'lines': True, 'tagged': 0}
        and row.locator('b + .favMemo').count() == 1)

    page.locator('#favExport').click()
    backup = evaluate('window.exportedPointText')
    evaluate('__QA.saveFavs([])')
    page.locator('#favImportOpen').click()
    page.locator('#favImportText').fill(backup)
    page.locator('#favImport').click()
    check('P14 저장한 자리 백업 글 메모 왕복', backup.startswith(PREFIX) and len(stored()) == 1
          and {k: stored()[0][k] for k in ('name','lat','lng','memo')} ==
          {k: edited[0][k] for k in ('name','lat','lng','memo')})
    for i, prefix in enumerate([OLD_PREFIX, PREFIX]):
        page.locator('#favImportOpen').click()
        page.locator('#favImportText').fill(prefix + json.dumps([dict(n='예전 자리', a=35+i, o=128)]))
        page.locator('#favImport').click()
        check(f'P15 이름·좌표만 있는 옛 백업 {i+1}', stored()[-1]['name'] == '예전 자리'
              and stored()[-1]['lat'] == 35+i and 'memo' not in stored()[-1])
    xfer = evaluate("__QA.xferParse(__QA.xferMake({fav:true}))")
    evaluate('__QA.saveFavs([])')
    evaluate('d=>__QA.xferApply(d)', xfer)
    check('P16 설정 옮기기 링크에서 새 메모와 옛 항목 왕복', len(stored()) == 3
          and stored()[0].get('memo') == MEMO and all('memo' not in f for f in stored()[1:]))
    settings = evaluate('__QA.bakMake()')
    transferred = stored()
    page.locator('#favClose').click()
    page.locator('#layersBtn').click()
    page.locator('#setBtn').click()
    evaluate("document.querySelector('#grpBak').open=true")
    page.locator('#bakOut').click()   # 2026-12-31: 백업은 '데이터 옮기기' 창 하나에서
    page.locator('#movePanel #bakIn').click()
    page.locator('#bakText').fill(settings)
    evaluate('__QA.saveFavs([])')
    page.locator('#bakApply').click()
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('#bakReplace').click()
    page.wait_for_function('!!window.__QA')
    check('P17 설정 전체 백업에서도 메모 복원', stored() == transferred)
    page.locator('[data-main-tab=map]').click()
    evaluate('args=>__QA.select(...args)', [LAT, LNG, NAME])

    for width in (360, 390, 411):
        for font in (1, 1.3):
            for theme in ('light', 'dark', 'night'):
                page.set_viewport_size({'width': width, 'height': 844})
                evaluate("""([font,theme])=>{
                  document.documentElement.style.setProperty('--fs',font);
                  document.documentElement.dataset.theme=theme;
                }""", [font, theme])
                edit()
                wide = evaluate(GEOMETRY)
                memo.focus()
                page.set_viewport_size({'width': width, 'height': 360})
                page.wait_for_function("Math.abs(document.querySelector('#pointDlg').getBoundingClientRect().height-visualViewport.height)<1")
                short = evaluate(GEOMETRY)
                check(f'P18 {width}px / {font:.0%} / {theme}', short['memoVisible'] and all(
                    m['overflow'] == 0 and m['contrast'] >= 4.5 and not m['animations']
                    and len(m['buttons']) == 3
                    and all(b['w'] >= 44 and b['h'] >= (48 if b['id'] != 'pointRemove' else 44)
                            and b['hit'] and m['above'] <= b['top'] < b['bottom'] <= m['below']
                            for b in m['buttons']) for m in (wide, short)),
                    f'넘침 {max(wide["overflow"], short["overflow"])}px, '
                    f'대비 {min(wide["contrast"], short["contrast"]):.2f}:1, '
                    f'최소 높이 {min(b["h"] for b in short["buttons"]):g}px, '
                    f'축소 시 저장 아래 {short["below"]-short["buttons"][1]["bottom"]:.1f}px')
                if width == 360 and font == 1.3:
                    page.screenshot(path=shot(f'point_dialog_keyboard_{theme}.png'))
                cancel.tap()

    page.set_viewport_size({'width': 360, 'height': 844})
    evaluate("document.documentElement.style.setProperty('--fs',2)")
    edit()
    memo.focus()
    page.set_viewport_size({'width': 360, 'height': 320})
    page.wait_for_function("Math.abs(document.querySelector('#pointDlg').getBoundingClientRect().height-visualViewport.height)<1")
    large = evaluate(GEOMETRY)
    check('P19 글자 200%·높이 320px에서도 메모와 저장에 닿음', large['overflow'] == 0
          and large['memoVisible'] and all(b['hit'] and b['bottom'] <= 320 for b in large['buttons']))
    cancel.tap()

    page.set_viewport_size({'width': 390, 'height': 844})
    evaluate("document.documentElement.style.setProperty('--fs',1)")
    edit()
    memo.fill('경고가 오기 전 작성 중인 메모')
    evaluate("""() => {
      const now=Date.now(), t=[], h=[];
      for(let k=-18;k<=36;k++){t.push(now+k*600000);h.push(.8+.5*k/6);}
      __QA.TIDE.cur={ser:{t,h,unit:1},st:{n:'삼천포',c:'X'}};
      __QA.ROCK.data=[[34.9204,128.0703,1,-1]];
      __QA.FOLLOW.on=true;
      __QA.riseCheck(34.9203,128.0702,true);
    }""")
    check('P20 물 차오름 경고가 모달보다 먼저 보이고 확인 단추에 초점', not dialog.is_visible()
          and page.locator('#riseWarn').is_visible() and evaluate('document.activeElement.id') == 'riseOk'
          and evaluate("(()=>{const r=document.querySelector('#riseOk').getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')?.id==='riseOk';})()")
          and stored() == transferred)
    check('P21 자바스크립트 오류 없음', not errors, errors)
    browser.close()

print(f'결과: {sum(results)}/{len(results)}')
raise SystemExit(0 if all(results) else 1)
