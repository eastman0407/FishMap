"""지도 위 겹침 (2026-12-31): 지도만 보기에서 돌아오거나 길게 눌러 카드를 열 때, 필터·추천 칸·끊김 알림·물 차오름 띠·확대 단추가 서로 안 겹치는가."""
from pathlib import Path
src = (Path(__file__).parent / 'qa_redesign_map.py').read_text(encoding='utf-8').split('\nwith sync_playwright() as playwright:')[0]
exec(src)
JS = """()=>{ window.__ov=()=>{
 const S={search:'.mapbox>.top .search',flt:'#mapFishFlt',chip:'#recChip',back:'#backToday',side:'.mapbox>.side',zoom:'.zoomb',legend:'.legend',bite:'#biteFab',torch:'#torchBtn',rise:'#riseBand',pill:'#risePill',off:'#offBar',card:'#fCard',rec:'#recCard',pop:'#pinPop',toast:'#toast',time:'#mapTime',nav:'.mainNav',resume:'#fishResume',credits:'#mapCredits'};
 const o={}, mb=document.querySelector('.mapbox').getBoundingClientRect();
 for(const [k,s] of Object.entries(S)){const e=document.querySelector(s); if(!e||!e.checkVisibility({visibilityProperty:true,opacityProperty:true}))continue; let r=e.getBoundingClientRect(); if(r.width<2||r.height<2)continue; let a=[r.left,r.top,r.right,r.bottom];
  if(k==='flt'){const c=[...e.querySelectorAll('button')].map(b=>b.getBoundingClientRect()); if(!c.length)continue; a=[Math.max(r.left,Math.min(...c.map(x=>x.left))),Math.min(...c.map(x=>x.top)),Math.min(r.right,Math.max(...c.map(x=>x.right))),Math.max(...c.map(x=>x.bottom))];}
  o[k]=a.map(v=>Math.round(v*10)/10);}
 const hit=[], K=Object.keys(o); for(let i=0;i<K.length;i++)for(let j=i+1;j<K.length;j++){const a=o[K[i]],b=o[K[j]],w=Math.min(a[2],b[2])-Math.max(a[0],b[0]),h=Math.min(a[3],b[3])-Math.max(a[1],b[1]); if(w>1&&h>1)hit.push([K[i]+'×'+K[j],Math.round(w),Math.round(h)]);}
 for(const k of K)if(!['nav','time','resume','credits'].includes(k)){const a=o[k]; if(a[0]<-1||a[2]>innerWidth+1||a[1]<mb.top-1||a[3]>mb.bottom+1)hit.push([k+'×밖',a.join('/')+' 지도 '+Math.round(mb.top)+'~'+Math.round(mb.bottom),0]);}
 const bl=[]; for(const q of ['#fcClose','#fcStar','#pinPop .x','#recCard .rcClose','#locBtn','#layersBtn','#mapFavBtn','#planBtn','#biteFab','#zoomInBtn','#zoomOutBtn','#torchBtn','#recChipList','#recChipHide','#mapFishFlt .fltBtn','#mapFishFlt [data-way=b]','#backToday','#legendToggle','#riseFold','#risePill','#q','#toast .undo','#fcMore','#fcNav']){const e=document.querySelector(q); if(!e||!e.checkVisibility({visibilityProperty:true,opacityProperty:true}))continue; const r=e.getBoundingClientRect(); if(r.width<4)continue; const t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2); if(!t||!e.contains(t)){const c=t&&t.closest('#fCard,#pinPop,#recCard,#mapFishFlt,#recChip,#toast,#riseBand,#offBar,.side,.zoomb,.top,.legend,nav,#mapTime,#torchBtn,#backToday,#biteFab'); hit.push(['막힘 '+q+' ← '+(c?(c.id||c.className):t?t.id||t.className:'화면밖'),0,0]);}}
 return {o,hit};}; }"""
res = []
def ok(n, c, x=''):
    res.append(bool(c)); print('PASS' if c else 'FAIL', n, '' if c else x, flush=True)
with sync_playwright() as pw:
    br = launch_chromium(pw); errs = []
    for W,H,fs in ((390,844,1),(360,780,1.3),(360,640,1.3),(740,360,1)):
        pg = br.new_context(viewport=dict(width=W,height=H),has_touch=True,is_mobile=True).new_page(); pg.on('pageerror',lambda e: errs.append(str(e)))
        open_page(pg); pg.clock.set_system_time(FIXED_TIME); pg.wait_for_timeout(600); set_font(pg,'l' if fs>1 else 'm',130 if fs>1 else 100); pg.evaluate(JS); E=pg.evaluate; w=pg.wait_for_timeout; tag=f'{W}x{H} {fs}'
        E("""()=>{const t=Date.now()-6e5; localStorage.setItem('mapOnlyTold','1'); __QA.setPref('mapOnlyTold','1'); __QA.saveLog([{t,lat:34.925,lng:128.075,fish:'감성돔',name:'시험',way:'w'},{t:t-9e5,lat:34.915,lng:128.06,fish:'볼락',name:'시험2',way:'b'}]);
          window.flt=on=>{__QA.setPref('logPins',on?'1':'0'); __QA.drawLogPins();};
          window.rec=on=>{const R=__QA.REC; R.layer.clearLayers(); R.pinSource='rec'; R.pinsVisible=true; if(on){R.res={pick:[1,2,3]}; for(let i=0;i<3;i++)L.marker([34.91+i*.006,128.05+i*.01]).addTo(R.layer);} R.layer.addTo(__QA.map);};
          window.tab=t=>document.querySelector('[data-main-tab='+t+']').click();
          window.lp=(x,y)=>{const p=__QA.map.containerPointToLatLng([x,y]); __QA.map.fire('contextmenu',{latlng:p,containerPoint:L.point(x,y),originalEvent:{}});};
          window.none=()=>{__QA.pointView('none'); __QA.pinPopClose(); document.querySelector('#recCard .rcClose')?.click(); __QA.setMapOnly(false); const t=document.querySelector('#toast'); t.style.display='none'; t.removeAttribute('data-record');};
          window.zb=on=>{const c=document.querySelector('#zoomButtonsChk'); if(c.checked!==on)c.click();};}""")
        def rst(z=0):
            E("z=>{none(); flt(true); rec(true); zb(!!z); document.querySelector('#torchBtn').hidden=!z;}",z); w(450)
        def clean(n, skip=()):
            h=[x for x in E('__ov()')['hit'] if not any(k in x[0] for k in skip)]; ok(f'{tag} {n}', not h, h[:6])
        px,py=(W*.4,H*.35) if H>W else (W*.35,130)
        rst(1); clean('필터·추천 칸·확대·손전등'); a=E('__ov()')['o']
        E("__QA.setMapOnly(true)"); w(450); E("__QA.setMapOnly(false)"); w(500); clean('지도만 보기에서 돌아온 뒤'); b=E('__ov()')['o']
        ok(f'{tag} 돌아오면 모두 제자리', all(k in b and max(abs(p-q) for p,q in zip(a[k],b[k]))<=1.5 for k in a), [a,b])
        E("([x,y])=>lp(x,y)",[px,py]); w(700); clean('자리 카드'); a=E('__ov()')['o']
        rst(1); E("__QA.setMapOnly(true)"); w(450); E("([x,y])=>lp(x,y)",[px,py]); w(800); clean('지도만 보기에서 길게 눌러 연 카드'); b=E('__ov()')['o']; ok(f'{tag} 카드 자리가 같음', a['card']==b['card'], [a['card'],b['card']])
        E("none()"); w(500); ok(f'{tag} 카드를 닫으면 필터·추천 칸이 돌아옴', {'flt','chip'}<=set(E('__ov()')['o']))
        rst(); E("dispatchEvent(new Event('offline'))"); w(500); clean('인터넷 끊김 알림'); E("document.querySelector('#offBar').classList.remove('show')")
        rst(); E("()=>{const n=Date.now(),t=[],h=[]; for(let i=-30;i<60;i++){t.push(n+i*36e5);h.push(2+Math.sin(i/2));} const R=__QA.RISE; R.mini=true; R.done.set('zz',n+18e5); R.ev={key:'zz',ms:n+18e5,shore:null,tide:{ser:{t,h},st:{n:'삼천포'}}}; __QA.riseShow();}"); w(500); clean('물 차오름 알약'); E("__QA.RISE.mini=false; __QA.riseShow()"); w(500); clean('물 차오름 띠', ('밖','legend') if H<700 else ()); E("__QA.RISE.ev=null; __QA.riseShow()"); w(400); clean('띠가 걷힌 뒤')
        pg.context.close()
    ok('화면 오류 없음', not errs, errs[:3]); br.close()
print(f'결과: {sum(res)}/{len(res)}')
