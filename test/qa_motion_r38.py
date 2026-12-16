"""r38 모든 창이 사라질 때도 움직임(.closing)이 붙었다가 끝나면 닫히는지 확인한다."""
import os
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from qa_card import ACTIONS, set_font, settle
from qa_card_sheet import drag_grip
from qa_paths import QA_DIR


leaflet = Path(os.environ.get('NAMETAG_LEAFLET_DIR') or QA_DIR / 'leaflet')
source = Path('test/qa_b49.py').read_text(encoding='utf-8')
head = source.split('    # ── U-10 상태창 ──')[0]
fixture = head.split("exec(src+r'''")[0]
exec(fixture)
src = src.split('    def go(')[0].replace(
    "br.new_page(viewport={'width':411,'height':700})",
    "br.new_page(viewport={'width':390,'height':844}, is_mobile=True, has_touch=True, "
    "reduced_motion='no-preference', device_scale_factor=1)",
).replace(
    "r.fulfill(body=stub,content_type='text/javascript')",
    "r.fulfill(path=leaflet / 'leaflet.min.js', content_type='text/javascript')",
).replace(
    "r.fulfill(body='',content_type='text/css')",
    "r.fulfill(path=leaflet / 'leaflet.min.css', content_type='text/css')",
)

body = r'''
    pg.set_default_timeout(8000)
    main_tab('map')
    E("window.__MOTION_TEST=true")
    pg.evaluate("document.querySelector('#onb button')?.click()"); pg.wait_for_timeout(200)
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
    check('M1 지도 보기 창 열림 → show', E("document.querySelector('#layerPanel').classList.contains('show')"))
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(60)
    mid = E("(()=>{const p=document.querySelector('#layerPanel'); return {closing:p.classList.contains('closing'), show:p.classList.contains('show'), disp:getComputedStyle(p).display, anim:getComputedStyle(p.querySelector('.pbox')).animationName}})()")
    check('M2 닫는 순간 .closing이 붙고 창이 아직 보이며 아래로 내려가는 움직임(sheetDown)', mid['closing'] and not mid['show'] and mid['disp'] == 'block' and mid['anim'] == 'sheetDown', mid)
    pg.wait_for_timeout(450)
    end = E("(()=>{const p=document.querySelector('#layerPanel'); return {closing:p.classList.contains('closing'), disp:getComputedStyle(p).display}})()")
    check('M3 움직임이 끝나면 .closing이 빠지고 창이 완전히 사라짐', not end['closing'] and end['disp'] == 'none', end)
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(80)
    E("document.querySelector('#layersBtn').click()"); pg.wait_for_timeout(500)
    again = E("(()=>{const p=document.querySelector('#layerPanel'); return {show:p.classList.contains('show'), closing:p.classList.contains('closing'), disp:getComputedStyle(p).display}})()")
    check('M4 닫는 도중 다시 열면 .closing이 풀리고 열린 채 유지', again['show'] and not again['closing'] and again['disp'] == 'block', again)
    E("window.__MOTION_TEST=false")
    E("document.querySelector('#layerClose').click()"); pg.wait_for_timeout(60)
    q = E("document.querySelector('#layerPanel').classList.contains('closing')")
    check('M5 시험 중(__QA)에는 닫힘 움직임을 건너뛰어 바로 닫힘(기존 시험 보호)', not q)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
raise SystemExit(not all(res))
'''
exec(src + body)
