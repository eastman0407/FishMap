from playwright.sync_api import sync_playwright
src="file:///C:/Users/eastm/Documents/Codex/2026-12-08/redesign/app/src/main/assets/index.html"
out="C:/Users/eastm/Documents/Codex/2026-12-08/redesign/docs/명세/"
M=[("1","#currentDisplayUnit"),("2","#redKn"),("3","#alertLead"),("4","#hapticSettings"),("5","#themeSeg"),("6","#fontSeg"),("7","#mulSeg"),("8","#zoomButtonsChk"),("9","#patEstChk"),("10","#grpKey>summary"),("11","#grpBak>summary"),("12","#grpMap>summary"),("13","#grpTest>summary"),("14","#creditsBox>summary")]
JS="""(M)=>{const box=document.querySelector('#setPanel .pbox');box.style.position='relative';const br=box.getBoundingClientRect();
for(const [n,s] of M){const e=document.querySelector(s);if(!e)continue;const r=e.getBoundingClientRect();
const b=document.createElement('div');b.className='nobadge';b.textContent='P2-'+n;
b.style.cssText='position:absolute;z-index:99;left:'+(r.left-br.left-2)+'px;top:'+(r.top-br.top-9+box.scrollTop)+'px;background:#d6336c;color:#fff;font:700 12px/1 sans-serif;padding:3px 6px;border-radius:6px;pointer-events:none';
box.appendChild(b);}}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe")
    for name,vw,sc in (("폰",390,2),("데스크탑",900,1)):
        pg=b.new_page(viewport={"width":vw,"height":3000},device_scale_factor=sc)
        pg.goto(src); pg.wait_for_timeout(2500)
        pg.evaluate("document.querySelector('#setBtn').click()"); pg.wait_for_timeout(600)
        pg.evaluate(JS,M)
        pg.locator("#setPanel .pbox").screenshot(path=out+f"P2설정_{name}_접힘.png")
        pg.evaluate("document.querySelectorAll('.nobadge').forEach(x=>x.remove());document.querySelectorAll('#setPanel details.sgrp').forEach(d=>d.open=true)"); pg.wait_for_timeout(400)
        pg.evaluate(JS,M)
        pg.locator("#setPanel .pbox").screenshot(path=out+f"P2설정_{name}_펼침.png")
    b.close()
