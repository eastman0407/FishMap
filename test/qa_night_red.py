"""밤낚시 모드에 푸른빛이 남지 않는지 본다. 파랑이 빨강보다 센 색을 쓰는 글자·바탕·테두리와, 붉게 거르지 않은 사진·체크 칸을 찾는다."""
import sys

import os
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR


BRIDGE = r"""
window.AndroidBridge = {
  prefs: {onbSeen:'1', theme:'light', tideMode:'hl'},
  getPref(k) { return localStorage.getItem('qa:'+k) ?? this.prefs[k] ?? ''; },
  setPref(k,v) { localStorage.setItem('qa:'+k,v); },
  notifyPrep() { return 'ok'; },
  exactAlarmOk() { return 'yes'; },
  scheduleAlarm(id,at,title) { (window.alarms ??= {})[id]={at,title}; return 'exact'; },
  cancelAlarm(id) { delete window.alarms[id]; },
  cacheGet() { return ''; },
  cachePut() {},
  clearCache() {},
  dropCache() {},
  httpGet(url,id) {
    const q = new URL(url).searchParams, items = [];
    if (url.includes('tideFcstHghLw') && q.get('obsCode')==='DT_0061') {
      const d=q.get('reqDate').replace(/^(....)(..)(..)$/, '$1-$2-$3');
      for(const [time,h,code] of [['03:00',300,1],['09:00',30,2],['15:00',290,3],['21:00',40,4]])
        items.push({obsvtrNm:'삼천포', lat:'34.92', lot:'128.07', predcDt:d+' '+time, predcTdlvVl:h, extrSe:code});
    }
    if (url.includes('getVilageFcst') && !window.noWeather) {
      for(const [category,fcstValue] of [['UUU','4'],['VVV','-3'],['WAV','0.7'],['SKY','1'],['PTY','0']])
        items.push({category,fcstValue,fcstDate:'20261208',fcstTime:'1000'});
    }
    const body=JSON.stringify({response:{header:{resultCode:items.length?'00':'03'},body:{items:{item:items},totalCount:items.length}}});
    const delay=url.includes('tideFcstHghLw')||url.includes('getVilageFcst')?window.forecastDelay:0;
    setTimeout(()=>window.__nativeCb(id,200,body),delay||10);
  }
};
if (KEYED) {
  AndroidBridge.prefs.todayPlaceV1=JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'});
  AndroidBridge.prefs.dataKey='test';
  AndroidBridge.prefs.tideSt2=JSON.stringify([
    {c:'DT_0061',n:'삼천포',la:34.92,lo:128.07},
    {c:'DT_0005',n:'부산',la:35.10,lo:129.03}
  ]);
}
"""

results = []


def check(label, condition, detail=''):
    results.append(bool(condition))
    print(f"{'✅' if condition else '❌'} {label} {detail}", flush=True)


def page_for(browser, keyed, fresh=False):
    page = browser.new_page(viewport={'width': 390, 'height': 844}, timezone_id='Asia/Seoul',
                            is_mobile=True, device_scale_factor=1, has_touch=True, reduced_motion='reduce')
    page.set_default_timeout(6000)
    page.clock.set_fixed_time(datetime.fromisoformat('2026-12-08T10:00:00+09:00'))
    page.add_init_script(BRIDGE.replace('KEYED', 'true' if keyed else 'false'))
    stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
    if fresh:
        stub = stub.replace('_z:16,_c:{lat:34.92,lng:128.07}', '_z:7,_c:{lat:35.5,lng:127.6}')
        page.add_init_script("""Object.defineProperty(navigator,'geolocation',{value:{
          getCurrentPosition(ok) { ok({coords:{latitude:34.925,longitude:128.07,accuracy:6}}); }
        }});""")
    page.route('**/leaflet.min.js', lambda r: r.fulfill(body=stub, content_type='text/javascript'))
    page.route('**/lib/leaflet.min.css', lambda r: r.fulfill(body='', content_type='text/css'))
    page.route('**/tile.openstreetmap.org/**', lambda r: r.abort())
    page.route('**/rocks.json', lambda r: r.fulfill(json=[[34.92, 128.07, 1, -1.2]]))
    page.goto(APP_URL)
    return page



OLD = [{'t': 1765000000000 - i * 7200000, 'lat': 34.92, 'lng': 128.07, 'name': '삼천포', 'mul': '8물', 'fish': ['감성돔', '한치', '참돔'][i % 3], 'sp': .4, 'phase': '들물'} for i in range(6)]
BLUE = r"""()=>{const out=new Set(), rgb=c=>{const m=(c.match(/[0-9.]+/g)||[]).map(Number); if(c.startsWith('color('))for(let i=0;i<3;i++)m[i]*=255; return m;};
 const filtered=e=>{for(let x=e;x;x=x.parentElement)if(/sepia|hue-rotate/.test(getComputedStyle(x).filter))return true; return false;};
 for(const e of document.querySelectorAll('body *')){ if(!e.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue; const r=e.getBoundingClientRect(); if(r.width<4||r.height<4||filtered(e)||e.closest('.legend .bar,.leaflet-container canvas'))continue;
  const c=getComputedStyle(e), nm=(e.id?'#'+e.id:e.tagName.toLowerCase()+'.'+String(e.className?.baseVal??e.className).split(' ')[0])+' '+(e.children.length?'':e.textContent.trim().slice(0,8));
  const bad=v=>{const m=rgb(v); return m.length>=3&&(m[3]??1)>.15&&m[2]>m[0]+12;};
  if(bad(c.backgroundColor))out.add('바탕 '+nm); if([...e.childNodes].some(n=>n.nodeType===3&&n.data.trim())&&bad(c.color))out.add('글자 '+nm);
  if(parseFloat(c.borderTopWidth)>0&&bad(c.borderTopColor))out.add('테두리 '+nm);
  if(e.tagName==='IMG')out.add('사진 '+nm+(e.closest('[id]')?.id||''));
  if(e.matches('input[type=checkbox],input[type=radio]')&&c.appearance!=='none'&&c.colorScheme!=='dark')out.add('체크 칸 '+nm);}
 return [...out];}"""
TAB = "document.querySelector('[data-main-tab=%s]').click()"
VIEWS = [('오늘', [TAB % 'today']), ('이번 주', [TAB % 'today', "document.querySelector('#todayWeek').click()"]), ('설정', [TAB % 'today', "document.querySelector('#todaySettings').click(); document.querySelectorAll('#setPanel details').forEach(d=>d.open=true)"]),
         ('지도', [TAB % 'map']), ('도우미', [TAB % 'map', "document.querySelector('#planBtn').click()"]), ('기록 통계', [TAB % 'record', "document.querySelector('#insTabStat').click()"]),
         ('기록 편집', [TAB % 'record', "document.querySelector('#logList [data-edit]').click()"]), ('기록 자세히', [TAB % 'record', "document.querySelector('#logList [data-more]').click()"]),
         ('어종 필터', [TAB % 'record', "document.querySelector('[data-fishstat]').click()"]), ('낚시', [TAB % 'today', "document.querySelector('#fishStart').click()"])]
with sync_playwright() as p:
    br = launch_chromium(p)
    got = page_for(br, True)
    page = got[0] if isinstance(got, tuple) else got
    page.evaluate("o=>{localStorage.setItem('qa:todayPlaceV1',JSON.stringify({lat:34.92,lng:128.07,name:'삼천포'}));localStorage.setItem('fishmap.log.v1',JSON.stringify(o))}", OLD)
    page.reload()
    page.wait_for_timeout(2000)
    page.evaluate("()=>{document.documentElement.dataset.theme='night'}")
    done = []
    for name, steps in VIEWS:
        page.evaluate("()=>{for(let i=0;i<6;i++)__onBack()}")
        for js in steps:
            page.evaluate(js)
            page.wait_for_timeout(600)
        left = page.evaluate(BLUE)
        done.append(not left)
        print(f"{'✅' if not left else '❌'} 밤 {name}: 푸른빛이 남지 않는다 {'' if not left else str(left)[:900]}", flush=True)
    br.close()
print(f'결과: {sum(done)}/{len(done)}')
sys.exit(0 if all(done) else 1)
