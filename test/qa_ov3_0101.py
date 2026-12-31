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
    for W,H,fs in ((390,844,1),(390,844,1.3),(360,780,1.3),(360,640,1.3),(320,568,1.3),(740,360,1)):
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
            if W==320: skip=tuple(skip)+('막힘 #mapFishFlt [data-way=b] ← map',)   # 옆으로 밀어 보는 줄이라 끝 단추는 밀려 있다
            h=[x for x in E('__ov()')['hit'] if not any(k in x[0] for k in skip)]; ok(f'{tag} {n}', not h, h[:6])
        px,py=(W*.4,H*.35) if H>W else (W*.35,130)
        tiny=W==320
        rst(1); r=E('__ov()')['o']; clean('기본(히트와 추천 단추)'); ok(f'{tag} 히트 누르는 크기 48 이상', min(r['bite'][2]-r['bite'][0], r['bite'][3]-r['bite'][1])>=48, r['bite'])
        for y in (.75,.2):
            rst(); py=E("y=>{const m=document.querySelector('#map'), h=m.clientHeight; __QA.recCardOpen(__QA.loadLog()[0].t,{containerPoint:{x:100,y:h*y}}); return m.getBoundingClientRect().top+h*y;}",y); w(400); clean(f'기록 카드(잡은 자리 {y})', ('rec×밖',)); c=E('__ov()')['o'].get('rec'); ok(f'{tag} 카드가 잡은 자리를 안 덮음 {y}', c and (H<400 or not c[1]<py<c[3]), [c,py])
            E("document.querySelector('#recCard .rcClose').click()"); w(400); ok(f'{tag} 닫으면 단추가 모두 돌아옴 {y}', {'search','side','bite','legend','flt','chip'}<=set(E('__ov()')['o']), E('__ov()')['o'])
        rst(1); E("""()=>{const p=__QA.map.containerPointToLatLng([150,200]),n=Date.now(); __QA.pinPop({la:p.lat,lo:p.lng,dong:'삼천포',score:.696,best:{sp:.4,f:1,w:{s:n,t:n+5400000,ms:n+2700000,hi:true}}},0,{n:'삼천포'});}"""); w(500); clean('추천 창',('torch×pop',) if tiny else ()); ok(f'{tag} 추천 창 옆 손전등을 누를 수 있음', not any('#torchBtn' in x[0] for x in E('__ov()')['hit'])); E("__QA.pinPopClose()"); w(400); ok(f'{tag} 추천 창을 닫으면 돌아옴', {'search','side','bite','legend','flt','chip'}<=set(E('__ov()')['o']))
        soft=('legend×toast',)+(('flt×toast','chip×toast','side×toast','zoom×toast','bite×toast','← toast','legendToggle') if tiny else ('legendToggle ← toast',)) + (('search×toast','flt×toast','chip×toast','← toast') if H<W else ())
        for n,js in (('두 줄 알림',"__QA.toast('바람 예보를 새로 받았어요\\n두 줄 알림이에요',5000)"),('되돌리기 알림',"__QA.toastUndo('추천 번호를 지웠어요',()=>{})"),('자리 되돌리기 알림',"__QA.toastUndo('자리를 지웠어요',()=>{},true)")):
            for card in (0,1):
                rst(1)
                if card: E("([x,y])=>lp(x,y)",[px,py]); w(700)
                E(js); w(300); clean(n+(' + 카드' if card else ''), soft); o=E('__ov()')['o']; ok(f'{tag} {n} 손전등을 안 덮고 화면 안{card}', 'toast' in o and not (o['toast'][0]<o['torch'][2] and o['toast'][2]>o['torch'][0] and o['toast'][1]<o['torch'][3] and o['toast'][3]>o['torch'][1]) and o['toast'][0]>=0 and o['toast'][2]<=W and o['toast'][1]>=0, [o.get('toast'),o['torch']])
                E("document.querySelector('#toast').style.display='none'; document.querySelector('#toast').removeAttribute('data-fav-undo')")
        rst(1); E("__QA.toastUndo('추천 번호를 지웠어요',()=>{})"); w(200); E("tab('record')"); w(500); E("__QA.toast('기록 탭 알림이에요',5000)"); w(300); t=E("(()=>{const r=document.querySelector('#toast').getBoundingClientRect(); return [(r.left+r.right)/2,r.bottom]})()"); ok(f'{tag} 다른 탭 알림은 가운데', abs(t[0]-W/2)<2 and t[1]<H-40, t)
        E("tab('map')"); w(400); E("none(); __QA.setMapOnly(true)"); w(450); E("__QA.toast('길게 누르면 자리를 찍어요\\n한 번 더 누르면 단추가 나와요',5000)"); w(300); clean('지도만 보기 알림')
        E("none(); document.querySelector('#layersBtn').click()"); w(400); E("__QA.toast('창 위 알림이에요',5000)"); w(400); t=E("(()=>{const r=document.querySelector('#toast').getBoundingClientRect(); return [(r.left+r.right)/2,r.bottom]})()"); ok(f'{tag} 창 위 알림은 가운데 아래', abs(t[0]-W/2)<2 and t[1]>H*.6, t)
        pg.context.close()
    ok('화면 오류 없음', not errs, errs[:3]); br.close()
print(f'결과: {sum(res)}/{len(res)}')
