"""r39: 재생바는 지도만 볼 때(A)만 보인다. 상태창(B)·상세(C)에서는 없고, "HH:MM 기준" 딱지를 누르면 재생바가 올라온다(고른 자리는 그대로)."""
from playwright.sync_api import sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR

BRIDGE = """window.AndroidBridge={
  _p:{onbSeen:'1',theme:'dark',currentDisplayUnit:'m/s'},
  getPref(k){return this._p[k]||''},setPref(k,v){this._p[k]=v},
  haptic(){},openExt(){return 'ok';},
  httpGet(url,id){setTimeout(()=>window.__nativeCb(id,200,'{"response":{"header":{"resultCode":"03"}}}'),3);}
}"""
OPEN = """() => {
  const pt=__QA.map.containerPointToLatLng([innerWidth/2,420]);
  __QA.select(pt.lat,pt.lng,'삼천포 낚시 자리');
}"""
# 재생바가 사람 눈에 보이는가(아래로 내려갔거나 visibility 가림이면 안 보임)
BAR_SEEN = """() => {
  const t=document.querySelector('#timeControls'), s=document.querySelector('#slider');
  const r=s.getBoundingClientRect(); if(!r.width||!r.height)return false;
  if(!t.checkVisibility({visibilityProperty:true,opacityProperty:true}))return false;
  const m=document.querySelector('#mapTime'); if(getComputedStyle(m).visibility==='hidden')return false;
  const cx=r.left+r.width/2, cy=r.top+r.height/2; if(cy>innerHeight||cy<0)return false;
  const hit=document.elementFromPoint(cx,cy); return !!hit&&(hit===s||s.contains(hit)||!!hit.closest('#timeControls'));
}"""


def settle(page):
    page.wait_for_timeout(450)


def main():
    stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
    res = []
    with sync_playwright() as p:
        b = launch_chromium(p)
        for width in (360, 411):
            for scale in ('m', 'l'):
                page = b.new_page(viewport={'width': width, 'height': 780}, device_scale_factor=1, is_mobile=True,
                                  has_touch=True, reduced_motion='reduce')
                errs = []
                page.on('pageerror', lambda e: errs.append(str(e)))
                page.add_init_script(BRIDGE)

                def route(request):
                    u = request.request.url
                    if u.endswith('/leaflet.min.js'):
                        return request.fulfill(body=stub, content_type='text/javascript')
                    if u.endswith('/leaflet.min.css'):
                        return request.fulfill(body='', content_type='text/css')
                    if u.startswith(APP_URL.rsplit('/', 1)[0] + '/'):
                        return request.continue_()
                    return request.abort()
                page.route('**/*', route)
                page.goto(APP_URL)
                page.locator('[data-main-tab=map]').click()
                page.wait_for_function('window.__QA')
                page.evaluate("__QA.map.setView([34.92,128.07],15); document.fonts.ready")
                page.locator(f'#fontSeg [data-fs="{scale}"]').evaluate('b=>b.click()')
                tag = f'{width}/{"130" if scale=="l" else "100"}'

                def chk(name, ok, extra=''):
                    res.append((f'{tag} {name}', bool(ok), extra))
                settle(page)
                chk('A 재생바 보임', page.evaluate(BAR_SEEN))
                chk('A 자리 보기 단추 숨김', page.evaluate("document.querySelector('#timeBack').hidden"))
                page.evaluate(OPEN)
                page.wait_for_function("__QA.PV.mode==='card'")
                settle(page)
                chk('B 재생바 안 보임', not page.evaluate(BAR_SEEN))
                chip = page.locator('#fcName .timeChip')
                chk('B 딱지 있음', chip.count() == 1, chip.inner_text() if chip.count() else '')
                txt = chip.inner_text() if chip.count() else ''
                chk('B 딱지 형식 “HH:MM 기준 ›”', ' 기준' in txt and ':' in txt, txt)
                box = chip.bounding_box() if chip.count() else None
                chk('B 딱지 누르는 범위 44 이상', box and box['height'] >= 43.5, str(box and box['height']))
                chk('B 딱지 한 줄', page.evaluate("(()=>{const s=document.querySelector('#fcName .timeChip span');const r=s.getClientRects();return r.length===1})()"))
                chk('B 딱지가 카드 안', page.evaluate("(()=>{const a=document.querySelector('#fcName .timeChip').getBoundingClientRect(), c=document.querySelector('#fCard').getBoundingClientRect();return a.left>=c.left&&a.right<=c.right&&a.bottom<=c.bottom})()"))
                # 상세
                page.evaluate("document.querySelector('#fcGraph').click()")
                page.wait_for_function("__QA.PV.mode==='sheet'")
                settle(page)
                chk('C 재생바 안 보임', not page.evaluate(BAR_SEEN))
                chk('C 시간 조작부가 상세 안에 없음', page.evaluate("!document.querySelector('#pointTime #timeControls')"))
                # 상세 시트의 시각은 글자만이다(2026-12-29 사용자). 재생바로 가는 딱지는 상태창에 있다
                chk('C 시각은 글자만', page.locator('#iname .timeAt').count() == 1 and page.locator('#iname .timeChip').count() == 0)
                t_before = page.evaluate('__QA.tMin()')
                page.evaluate("__QA.pointView('card')")
                settle(page)
                page.locator('#fcName .timeChip').click()
                page.wait_for_function("__QA.PV.mode==='time'")
                settle(page)
                chk('딱지 → 재생바 보임', page.evaluate(BAR_SEEN))
                chk('딱지 → 고른 자리 유지', page.evaluate('!!__QA.sel()'))
                chk('딱지 → 카드·상세 닫힘', page.evaluate("!document.querySelector('#fCard').classList.contains('show')&&!document.querySelector('#info').classList.contains('show')"))
                chk('딱지 → 시각 그대로', page.evaluate('__QA.tMin()') == t_before)
                chk('딱지 → 자리 보기 단추 보임', page.evaluate("!document.querySelector('#timeBack').hidden"))
                chk('딱지 → 값 줄이 고른 자리', page.evaluate("document.querySelector('#mnWhere').textContent==='고른 자리'"))
                # 시각 바꾸고 자리 보기
                page.evaluate("(()=>{const s=document.querySelector('#slider');s.value=+s.value+120;s.dispatchEvent(new Event('input',{bubbles:true}));})()")
                settle(page)
                t_after = page.evaluate('__QA.tMin()')
                chk('시각 바뀜', t_after != t_before, f'{t_before}->{t_after}')
                page.locator('#timeBack').click()
                page.wait_for_function("__QA.PV.mode==='card'")
                settle(page)
                chk('자리 보기 → 상태창', page.evaluate("document.querySelector('#fCard').classList.contains('show')"))
                chk('자리 보기 → 재생바 안 보임', not page.evaluate(BAR_SEEN))
                chk('자리 보기 → 딱지 시각이 새 시각', page.evaluate("document.querySelector('#fcName .timeChip').textContent") != txt,
                    page.evaluate("document.querySelector('#fcName .timeChip').textContent"))
                # 닫기 → A
                page.evaluate("document.querySelector('#fcClose').click()")
                page.wait_for_function("__QA.PV.mode==='none'")
                settle(page)
                chk('닫기 → 재생바 다시 보임', page.evaluate(BAR_SEEN))
                chk('오류 없음', not errs, str(errs[:1]))
                page.close()
        b.close()
    bad = [r for r in res if not r[1]]
    for n, ok, ex in res:
        print(('✅' if ok else '❌'), n, ex)
    print(f'결과 {len(res)-len(bad)}/{len(res)}')
    raise SystemExit(1 if bad else 0)


if __name__ == '__main__':
    main()
