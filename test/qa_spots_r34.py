"""r34 갯바위(보라 ▲)·방파제(노랑 ■) 표시를 실제 Leaflet에서 확인한다."""
import os
import re
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from qa_card import ACTIONS, set_font, settle
from qa_card_sheet import drag_grip
from qa_paths import real_leaflet


leaflet = real_leaflet()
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
    panel = E("""(() => { const p=document.querySelector('#fishingPanel'); return {show:p.classList.contains('show'), plain:p.classList.contains('plainSpot'), kind:document.querySelector('#fishingKind').textContent,
      desc:document.querySelector('#fishingFacts').textContent+' '+document.querySelector('#fishingNote2').textContent, hist:getComputedStyle(document.querySelector('.fishingHistory')).display, name:document.querySelector('#fishingName').textContent}; })()""")
    check('S3 갯바위를 누르면 종류 딱지·자료 줄, 내 위치를 모르면 거리 없음(점수 문구 없음), 과거 조과 칸 숨김',
          panel['show'] and panel['plain'] and '갯바위' in panel['kind'] and '직선' not in panel['desc'] and '자료: 해양수산부' in panel['desc'] and '점수' not in panel['desc'] and panel['hist'] == 'none' and bool(panel['name']), panel)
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
    multi = E("[...document.querySelectorAll('.fishingPin.multi:not(.m-safe) span')].map(s=>[s.textContent.trim(), getComputedStyle(s).backgroundColor])")
    check('S9 멀리서는 회색 네모 N곳으로 묶임(추천 순위 숫자와 다르게)', len(multi) >= 1 and all(re.fullmatch(r'\d+곳', m[0]) and m[1].replace(' ', '') == 'rgb(91,103,112)' for m in multi), multi[:3])
    red = E("[...document.querySelectorAll('.fishingPin.m-safe span')].map(s=>[s.textContent.trim(), getComputedStyle(s).backgroundColor])")
    check('S9b 사고 구역 표시는 붉은 ! N곳(하나뿐이면 !)', len(red) >= 1 and all(re.fullmatch(r'!( \d+곳)?', m[0]) and m[1].replace(' ', '') == 'rgb(196,54,31)' for m in red), red[:3])
    E("document.querySelector('#fishingLayerBtn').click()"); pg.wait_for_timeout(300)
    check('S10 낚시 자리를 끄면 모두 사라짐', E("document.querySelectorAll('.fishingPin').length") == 0)
    E("document.querySelector('#fishingLayerBtn').click()")   # 2026-12-28: 자리 종류는 낚시 자리를 켰을 때만 보인다
    E("document.querySelector('#layerPanel').classList.add('show')")
    sw = E("""(() => { const q=i=>document.querySelector(i); const p=q('#layerPanel .pbox');
      return {rock:q('#rockSpotName').textContent.trim(), bw:q('#bwSpotName').textContent.trim(), over:p.scrollWidth>p.clientWidth+1,
              h:[q('#rockSpotChk'),q('#bwSpotChk')].map(e=>Math.round(e.closest('label').getBoundingClientRect().height))}; })()""")
    check('S11 지도 보기에 갯바위·방파제 스위치, 넘침 없음, 높이 44 이상', sw['rock'].startswith('갯바위') and sw['bw'].startswith('방파제') and not sw['over'] and all(h >= 44 for h in sw['h']), sw)
    # ── r36: 방파제·어항 자료 4,268곳 ──
    cp = E("""(async () => {
      const d = await fetch('coastal-points.json').then(r => r.json());
      const f = await fetch('fishing-spots.json').then(r => r.json());
      const dm = (a,b,c,e) => Math.hypot((a-c)*111000, (b-e)*111000*Math.cos(a*Math.PI/180));
      const cur = f.spots.filter(p => /^방파제/.test(p.kind));
      let nearCur = 0, dup = 0; const rows = d.rows;
      for (const r of rows) for (const s of cur) if (Math.abs(r[0]-s.lat) < .003 && dm(r[0],r[1],s.lat,s.lng) <= 150) nearCur++;
      const g = new Map();
      for (const r of rows) { const k = r[3]+'|'+Math.floor(r[0]/.003)+'|'+Math.floor(r[1]/.004); (g.get(k) || g.set(k, []).get(k)).push(r); }
      for (const r of rows) for (let dy=-1; dy<=1; dy++) for (let dx=-1; dx<=1; dx++) for (const q of (g.get(r[3]+'|'+(Math.floor(r[0]/.003)+dy)+'|'+(Math.floor(r[1]/.004)+dx)) || [])) if (q !== r && dm(r[0],r[1],q[0],q[1]) <= 145) dup++;
      return {n: rows.length, bw: rows.filter(r => r[3]===0).length, port: rows.filter(r => r[3]===1).length, oldSido: d.regions.filter(x => /^(강원도|전라북도)( |$)/.test(x)).length,
              newSido: d.regions.filter(x => /^(강원특별자치도|전북특별자치도)/.test(x)).length, nearCur, dup, osm: rows.filter(r => d.srcs[r[4]].startsWith('osm')).length, danger: rows.filter(r => r[7]).length};
    })()""")
    check('T1 방파제·어항 자료: 4,268곳(방파제 3,782 · 어항 486), 마을 중심점 없음', cp['n'] == 4268 and cp['bw'] == 3782 and cp['port'] == 486, cp)
    check('T2 조행기 방파제 150m 안에 자료 행이 없음(조행기 우선) · 같은 종류 145m(좌표 반올림 여유) 안 중복 없음', cp['nearCur'] == 0 and cp['dup'] == 0, cp)
    check('T3 시도 표기는 강원특별자치도·전북특별자치도로 통일(옛 표기 0)', cp['oldSido'] == 0 and cp['newSido'] > 0, cp)
    E("document.querySelector('#fishingLayerBtn').classList.contains('on')||document.querySelector('#fishingLayerBtn').click()"); pg.wait_for_timeout(400)
    # OSM 방파제를 눌러 ODbL 표기 확인
    osm = E("(async()=>{const d=await fetch('coastal-points.json').then(r=>r.json()); const i=d.srcs.findIndex(s=>s.startsWith('osm')); const r=d.rows.find(r=>r[4]===i&&r[3]===0); return [r[0],r[1],r[2]]})()")
    E(f"__QA.map.setView([{osm[0]},{osm[1]}],19,{{animate:false}})"); pg.wait_for_timeout(800)
    E("document.querySelector('.fishingPin.k-bw').click()"); pg.wait_for_timeout(300)
    sh = E("({show:document.querySelector('#fishingPanel').classList.contains('show'), kind:document.querySelector('#fishingKind').textContent, text:document.querySelector('#fishingFacts').textContent+' '+document.querySelector('#fishingNote2').textContent, name:document.querySelector('#fishingName').textContent})")
    check('T4 OSM 방파제 시트에 © OpenStreetMap contributors (ODbL) 표기 + 가운데 지점 안내', sh['show'] and '© OpenStreetMap contributors' in sh['text'] and 'ODbL' in sh['text'] and '가운데 지점' in sh['text'] and 'OpenStreetMap' in sh['kind'], sh)
    E("document.querySelector('#fishingClose').click()")
    # 위험구역 표시
    dg = E("(async()=>{const d=await fetch('coastal-points.json').then(r=>r.json()); const r=d.rows.find(r=>r[7]===2); return [r[0],r[1]]})()")
    E(f"__QA.map.setView([{dg[0]},{dg[1]}],19,{{animate:false}})"); pg.wait_for_timeout(800)
    E("document.querySelector('.fishingPin.k-bw').click()"); pg.wait_for_timeout(300)
    sh = E("document.querySelector('#fishingFacts').textContent")
    check('T5 해경 위험구역·사망사고 구역 방파제는 시트에 안전 칸이 붉은 줄로 보임', '사망사고 발생구역' in sh and E("!!document.querySelector('#fishingFacts .warn')"), sh)
    E("document.querySelector('#fishingClose').click()")
    # 어항
    pt = E("(async()=>{const d=await fetch('coastal-points.json').then(r=>r.json()); const r=d.rows.find(r=>r[3]===1&&r[2]); return [r[0],r[1],r[2]]})()")
    E(f"__QA.map.setView([{pt[0]},{pt[1]}],19,{{animate:false}})"); pg.wait_for_timeout(800)
    col = E("(()=>{const e=document.querySelector('.fishingPin.k-port'); return e?getComputedStyle(e.querySelector('.pinBody')).fill:null})()")
    check('T6 어항은 청록 물방울 핀', col is not None and col.replace(' ', '') == 'rgb(12,113,104)', col)
    E("document.querySelector('#portSpotChk').click()"); pg.wait_for_timeout(300)
    check('T7 어항 스위치를 끄면 어항 핀이 사라지고 저장됨', E("document.querySelectorAll('.fishingPin.k-port').length") == 0 and E("__QA.pref('portSpotsOn','')") == '0')
    E("document.querySelector('#portSpotChk').click()")
    # ── r36: 해경 연안사고 구역 459곳(방파제 제외) ──
    lf = E("""(async () => { const d = await fetch('lifesaving-points.json').then(r => r.json());
      const by = {}; d.rows.forEach(r => { const p = d.places[r[2]]; by[p] = (by[p] || 0) + 1; }); return {n: d.rows.length, by, hasBw: d.places.includes('방파제')}; })()""")
    check('U1 해경 연안사고 구역 459곳(선착장 180 · 갯바위 55 포함, 방파제는 방파제 레이어에서)', lf['n'] == 459 and lf['by'].get('선착장') == 180 and lf['by'].get('갯바위') == 55 and not lf['hasBw'], lf)
    pt = E("(async()=>{const d=await fetch('lifesaving-points.json').then(r=>r.json()); const r=d.rows.find(r=>d.places[r[2]]==='선착장'); return [r[0],r[1]]})()")
    E(f"__QA.map.setView([{pt[0]},{pt[1]}],19,{{animate:false}})"); pg.wait_for_timeout(800)
    col = E("(()=>{const e=document.querySelector('.fishingPin.k-safe'); return e?getComputedStyle(e.querySelector('.pinBody')).fill:null})()")
    check('U2 연안사고 구역은 붉은 물방울 핀', col is not None and col.replace(' ', '') == 'rgb(196,54,31)', col)
    keep = E("[__QA.map.getCenter().lat,__QA.map.getCenter().lng,__QA.map.getZoom()]")
    seen = []
    for z in (17, 15, 13):
        E(f"__QA.map.setView([{keep[0]},{keep[1]}],{z},{{animate:false}})"); pg.wait_for_timeout(500)
        seen.append(E("[...document.querySelectorAll('.fishingPin.k-safe,.fishingPin.m-safe')].map(e=>e.textContent.trim())"))
        if os.environ.get('SPOT_SHOT'): pg.screenshot(path=os.environ['SPOT_SHOT'] + f'_{z}.png')
    check('U2b 넓게 봐도 사고 구역이 낚시 자리 묶음에 숨지 않음', all(seen), seen)
    hit = []
    for z in (14, 15, 16):
        E(f"__QA.map.setView([33.20611,126.29083],{z},{{animate:false}})"); pg.wait_for_timeout(500)
        hit.append(E("(()=>{const R=e=>{const r=e.querySelector('span').getBoundingClientRect(); return [r.left,r.top,r.right,r.bottom]}, S=[...document.querySelectorAll('.fishingPin.k-safe,.fishingPin.m-safe')].map(R), F=[...document.querySelectorAll('.fishingPin:not(.k-safe):not(.m-safe)')].map(R); let w=0; for(const a of S)for(const b of F){const x=Math.min(a[2],b[2])-Math.max(a[0],b[0]), y=Math.min(a[3],b[3])-Math.max(a[1],b[1]); if(x>0&&y>0)w=Math.max(w,x*y/((a[2]-a[0])*(a[3]-a[1])));} return [S.length,F.length,Math.round(w*100)]})()"))
    check('U2c 사고 구역 표식이 낚시 자리 표식에 절반 넘게 가려지지 않는다', all(h[0] and h[1] and h[2] < 50 for h in hit), hit)
    E(f"__QA.map.setView([{keep[0]},{keep[1]}],{keep[2]},{{animate:false}})"); pg.wait_for_timeout(500)
    E("document.querySelector('.fishingPin.k-safe').click()"); pg.wait_for_timeout(300)
    sh = E("({kind:document.querySelector('#fishingKind').textContent, facts:document.querySelector('#fishingFacts').textContent, warn:!!document.querySelector('#fishingFacts .warn'), note:document.querySelector('#fishingNote2').textContent})")
    check('U3 시트: 장소·구역 구분(붉은 줄) · 자료 출처만(공통 주의는 ⓘ에)', '선착장' in sh['facts'] and '구역 구분' in sh['facts'] and sh['warn'] and '해양경찰청' in sh['note'], sh)
    E("document.querySelector('#fishingClose').click()")
    E("document.querySelector('#safeSpotChk').click()"); pg.wait_for_timeout(300)
    check('U4 연안사고 구역 스위치를 끄면 사라지고 저장됨', E("document.querySelectorAll('.fishingPin.k-safe').length") == 0 and E("__QA.pref('safeSpotsOn','')") == '0')
    E("document.querySelector('#safeSpotChk').click()")
    # 유속 범례: 출처 줄이 없어져 아래 시간 줄 바로 위(10px)
    E("document.querySelector('#fishingLayerBtn').click()"); pg.wait_for_timeout(200)
    lg = E("(()=>{const l=document.querySelector('.legend').getBoundingClientRect(), m=document.querySelector('.mapbox').getBoundingClientRect(); return {gap:Math.round(m.bottom-l.bottom), biteGap:Math.round(m.bottom-document.querySelector('#biteFab').getBoundingClientRect().bottom)}})()")
    check('T8 유속 범례와 입질 단추가 지도 바닥에서 10px 위(36px에서 내림)', abs(lg['gap'] - 10) <= 2 and abs(lg['biteGap'] - 10) <= 2, lg)
    check('Z 스크립트 오류 없음', not errs, errs[:3])
    br.close()
print(f'\n결과 {sum(res)}/{len(res)}')
raise SystemExit(not all(res))
'''
exec(src + body)
