"""r34 갯바위(보라 ▲)·방파제(노랑 ■) 표시를 실제 Leaflet에서 확인한다."""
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
    "reduced_motion='reduce', device_scale_factor=1)",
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
    E("localStorage.removeItem('fishingSpotsOn'); localStorage.removeItem('rockSpotsOn'); localStorage.removeItem('bwSpotsOn')")
    info = E("""(async () => {
      const o = await fetch('official-rock-spots.json').then(r => r.json()).catch(() => null);
      const f = await fetch('fishing-spots.json').then(r => r.json()).catch(() => null);
      return {rock: o && o.rows.length, bw: f && f.spots.filter(p => /^방파제/.test(p.kind)).length};
    })()""")
    check('S0 자료: 공식 갯바위 1,076 · 방파제 37', info['rock'] == 1076 and info['bw'] == 37, info)
    E("document.querySelector('#fishingLayerBtn').click()")
    pg.wait_for_function("document.querySelector('#fishingLayerBtn').classList.contains('on')")
    pos = E("(async()=>{const r=await fetch('official-rock-spots.json').then(r=>r.json()); return r.rows[5].slice(0,3)})()")
    E(f"__QA.map.setView([{pos[0]},{pos[1]}],17,{{animate:false}})"); pg.wait_for_timeout(700)
    k = E("[...document.querySelectorAll('.fishingPin')].map(e=>e.className)")
    check('S1 확대하면 갯바위가 보라 물방울 핀으로 보임', any('k-rock' in c for c in k), k[:6])
    shape = E("""(() => { const e=document.querySelector('.fishingPin.k-rock'); const p=e.querySelector('svg.kp .pinBody'), cs=getComputedStyle(p); const r=e.querySelector('svg.kp').getBoundingClientRect(), b=e.getBoundingClientRect(), m=document.querySelector('#map').getBoundingClientRect();
      const tip=document.querySelector('#map').querySelector('.leaflet-marker-icon.k-rock')?.getBoundingClientRect();
      return {fill:cs.fill, stroke:cs.stroke, w:Math.round(r.width), h:Math.round(r.height), hit:Math.round(b.width), glyph:!!e.querySelector('.pinGlyph path'), tipBottom:Math.round(r.bottom-m.top), centerY:Math.round(m.height/2)}; })()""")
    check('S2 물방울 핀 보라 채움·흰 테두리·그림 있음·누르는 범위 44·끝이 실제 위치', shape['hit'] >= 44 and shape['w'] >= 30 and shape['h'] >= 40 and shape['glyph'] and abs(shape['tipBottom'] - shape['centerY']) <= 4 and shape['stroke'].replace(' ', '') == 'rgb(255,255,255)' and shape['fill'].replace(' ', '') == 'rgb(123,79,201)', shape)
    E("document.querySelector('.fishingPin.k-rock').click()")
    pg.wait_for_timeout(300)
    panel = E("""(() => { const p=document.querySelector('#fishingPanel'); return {show:p.classList.contains('show'), rock:p.classList.contains('rockSpot'), kind:document.querySelector('#fishingKind').textContent,
      desc:document.querySelector('#fishingDescription').textContent, hist:getComputedStyle(document.querySelector('.fishingHistory')).display, name:document.querySelector('#fishingName').textContent}; })()""")
    check('S3 갯바위를 누르면 종류 딱지·직선 거리·점수 영향 없음, 과거 조과 칸 숨김',
          panel['show'] and panel['rock'] and '갯바위' in panel['kind'] and '직선' in panel['desc'] and '점수에는 쓰이지 않아요' in panel['desc'] and panel['hist'] == 'none' and bool(panel['name']), panel)
    E("document.querySelector('#fishingClose').click()")
    bw = E("(async()=>{const f=await fetch('fishing-spots.json').then(r=>r.json()); const p=f.spots.find(p=>/^방파제/.test(p.kind)); return [p.lat,p.lng,p.name]})()")
    E(f"__QA.map.setView([{bw[0]},{bw[1]}],17,{{animate:false}})"); pg.wait_for_timeout(700)
    kinds = E("[...document.querySelectorAll('.fishingPin')].map(e=>e.className)")
    check('S4 방파제는 노랑 물방울 핀', any('k-bw' in c for c in kinds), kinds[:6])
    sq = E("getComputedStyle(document.querySelector('.fishingPin.k-bw svg.kp .pinBody')).fill")
    check('S5 방파제 핀 채움색 노랑', sq.replace(' ', '') == 'rgb(242,183,5)', sq)
    E("document.querySelector('#bwSpotChk').click()"); pg.wait_for_timeout(300)
    off = E("document.querySelectorAll('.fishingPin.k-bw').length")
    saved = E("[__QA.pref('bwSpotsOn',''), document.querySelector('#bwSpotChk').checked]")
    check('S6 방파제 끄면 ■가 사라지고 설정이 저장됨', off == 0 and saved[0] == '0' and saved[1] is False, [off, saved])
    E("document.querySelector('#bwSpotChk').click()"); pg.wait_for_timeout(300)
    check('S7 다시 켜면 ■ 복귀', E("document.querySelectorAll('.fishingPin.k-bw').length") >= 1)
    E("document.querySelector('#rockSpotChk').click()"); pg.wait_for_timeout(300)
    check('S8 갯바위 끄면 ▲ 사라짐(방파제는 그대로)', E("document.querySelectorAll('.fishingPin.k-rock').length") == 0 and E("document.querySelectorAll('.fishingPin.k-bw').length") >= 1)
    E("document.querySelector('#rockSpotChk').click()")
    E("__QA.map.setView([34.9,127.9],9,{animate:false})"); pg.wait_for_timeout(700)
    multi = E("[...document.querySelectorAll('.fishingPin.multi span')].map(s=>[s.textContent.trim(), getComputedStyle(s).backgroundColor])")
    check('S9 멀리서는 회색 숫자로 묶임', len(multi) >= 1 and all(m[0].isdigit() and m[1].replace(' ', '') == 'rgb(91,103,112)' for m in multi), multi[:3])
    E("document.querySelector('#fishingLayerBtn').click()"); pg.wait_for_timeout(300)
    check('S10 낚시 자리를 끄면 모두 사라짐', E("document.querySelectorAll('.fishingPin').length") == 0)
    E("document.querySelector('#layerPanel').classList.add('show')")
    sw = E("""(() => { const q=i=>document.querySelector(i); const p=q('#layerPanel .pbox');
      return {rock:q('#rockSpotName').textContent.trim(), bw:q('#bwSpotName').textContent.trim(), over:p.scrollWidth>p.clientWidth+1,
              h:[q('#rockSpotChk'),q('#bwSpotChk')].map(e=>Math.round(e.closest('label').getBoundingClientRect().height))}; })()""")
    check('S11 지도 보기에 갯바위·방파제 스위치, 넘침 없음, 높이 44 이상', sw['rock'].startswith('갯바위') and sw['bw'].startswith('방파제') and not sw['over'] and all(h >= 44 for h in sw['h']), sw)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
raise SystemExit(not all(res))
'''
exec(src + body)
