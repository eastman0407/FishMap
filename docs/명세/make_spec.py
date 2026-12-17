"""화면 명세 자동 생성기.
화면마다 폰·데스크탑 그림(번호표 포함)과 요소 목록(이름·아이콘·핸들러에서 읽은 진동/문구)을 만든다.
실행: PYTHONUTF8=1 python docs/명세/make_spec.py [화면코드 ...]
Chrome 경로는 환경변수 QA_CHROME 으로 바꿀 수 있다. 핸들러 분석은 '코드 직접 호출' 기준이라
함수 안에서 일어나는 진동·문구는 못 잡는다 → 명세에 '자동 추출'로 표시하고 사람이 확인한다."""
import os, sys, json, html, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "명세"
SRC = (ROOT / "app/src/main/assets/index.html").as_uri()
CHROME = os.environ.get("QA_CHROME", "C:/Program Files/Google/Chrome/Application/chrome.exe")

TAB = lambda t: ("click", f"[data-main-tab={t}]")
VIEW = ("js", "map.setView([34.845,128.433],11,{animate:false})")
MAPTAP = ("tap", 195, 420)
SCREENS = [
    dict(code="A1", name="오늘 (장소 없음)", pre=[], root="#todayPage", mode="page"),
    dict(code="A6", name="장소 고르기", pre=[("click", "#todayChoose")], root="#todayPlacePanel", mode="panel"),
    dict(code="B1", name="지도", pre=[TAB("map")], root=".app", mode="page"),
    dict(code="B3", name="지도 보기", pre=[TAB("map"), ("click", "#layersBtn")], root="#layerPanel", mode="panel"),
    dict(code="B4", name="자리 카드", pre=[TAB("map"), MAPTAP], root="#fCard", mode="page"),
    dict(code="B5", name="자리 상세", pre=[TAB("map"), MAPTAP, ("click", "#fcGraph")], root="#info", mode="page"),
    dict(code="B10", name="저장한 자리", pre=[TAB("map"), ("click", "#mapFavBtn")], root="#favPanel", mode="panel"),
    dict(code="B6", name="자리 추천", pre=[TAB("map"), ("click", "#planBtn")], root="#planPanel", mode="panel"),
    dict(code="D1", name="기록", pre=[TAB("record")], root="#recordPage", mode="page"),
]

INIT = """(()=>{const o=EventTarget.prototype.addEventListener;
EventTarget.prototype.addEventListener=function(t,f,op){try{if(typeof f==='function'&&this.nodeType===1){(this.__L=this.__L||[]).push([t,f.toString().slice(0,1500)]);}}catch(e){}return o.call(this,t,f,op);};})();"""

EXTRACT = r"""(root)=>{
const R=document.querySelector(root); if(!R) return [];
const KW=new Set(['if','for','while','switch','catch','function','return','typeof','await','async','new','setTimeout','$','pref','setPref','Number','String','Math','parseInt','parseFloat','JSON','isFinite','Array','Object']);
const visible=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>4&&r.height>4&&s.visibility!=='hidden'&&s.display!=='none'&&e.closest('[hidden]')==null;};
const els=[...R.querySelectorAll('button,a[href],input,select,textarea,summary,[role=button],[role=tab],[onclick]')].filter(visible);
const seen=new Set();const out=[];
for(const e of els){
  const lab=(e.getAttribute('aria-label')||e.title||e.innerText||e.placeholder||'').trim().replace(/\s+/g,' ').slice(0,40);
  const ic=e.querySelector('[data-chart-icon]');const icon=(e.dataset&&e.dataset.chartIcon)||(ic&&ic.dataset.chartIcon)||(e.querySelector('svg')?'svg':'');
  const srcs=[];if(typeof e.onclick==='function')srcs.push(e.onclick.toString().slice(0,1500));
  for(const [t,s] of (e.__L||[]))if(/click|change|input|pointer|touch/.test(t))srcs.push(s);
  const code=srcs.join('\n');
  const hap=[...code.matchAll(/haptic\(\s*['"`](\w+)['"`]?/g)].map(m=>m[1]);
  const toast=[...code.matchAll(/toast\(\s*([`'"])([\s\S]*?)\1/g)].map(m=>m[2].replace(/\s+/g,' ').slice(0,80));
  const calls=[...new Set([...code.matchAll(/\b([A-Za-z_][A-Za-z0-9_]{3,})\(/g)].map(m=>m[1]).filter(n=>!KW.has(n)&&n!=='haptic'&&n!=='toast'&&n!=='stopPropagation'&&n!=='preventDefault'))].slice(0,6);
  const key=(e.id||'')+'|'+lab+'|'+e.tagName;if(seen.has(key))continue;seen.add(key);
  const r=e.getBoundingClientRect();
  out.push({id:e.id||'',tag:e.tagName.toLowerCase(),type:e.type||'',label:lab,icon,hap,toast,calls,hasCode:!!code,x:r.left,y:r.top,w:r.width,h:r.height});
}
return out;}"""

BADGE = r"""([items,code])=>{document.querySelectorAll('.nobadge').forEach(x=>x.remove());
items.forEach((it,i)=>{const b=document.createElement('div');b.className='nobadge';b.textContent=code+'-'+(i+1);
b.style.cssText='position:fixed;z-index:99999;left:'+Math.max(0,it.x-2)+'px;top:'+Math.max(0,it.y-9)+'px;background:#d6336c;color:#fff;font:700 11px/1 sans-serif;padding:3px 5px;border-radius:6px;pointer-events:none';document.body.appendChild(b);});}"""


def run_pre(pg, pre):
    for a in pre:
        if a[0] == "click":
            pg.evaluate("s=>{const e=document.querySelector(s); if(e) e.click();}", a[1])
        elif a[0] == "wait":
            pg.wait_for_timeout(a[1])
        elif a[0] == "js":
            pg.evaluate(a[1])
        elif a[0] == "tap":
            pg.mouse.click(a[1], a[2])
        pg.wait_for_timeout(900)


def shoot(b, sc, dev):
    vw, vh, scale, tall = (390, 844, 2, 3000) if dev == "폰" else (1280, 800, 1, 2600)
    pg = b.new_page(viewport={"width": vw, "height": tall if sc["mode"] == "panel" else vh}, device_scale_factor=scale)
    pg.add_init_script(INIT)
    pg.goto(SRC); pg.wait_for_timeout(2500)
    run_pre(pg, sc["pre"]); pg.wait_for_timeout(500)
    items = pg.evaluate(EXTRACT, sc["root"])
    items = [i for i in items if i["w"] < vw * 0.99 or i["tag"] != "div"]
    name = f"{sc['code']}_{dev}.png"
    pg.evaluate(BADGE, [items, sc["code"]])
    if sc["mode"] == "panel":
        pg.locator(sc["root"] + " .pbox").screenshot(path=str(OUT / name))
        pg.evaluate("document.querySelectorAll('.nobadge').forEach(x=>x.remove())")
    else:
        pg.screenshot(path=str(OUT / name))
    pg.close()
    return items, name


def card(code, i, it):
    n = f"{code}-{i+1}"
    name = html.escape(it["label"] or it["id"] or it["tag"])
    kind = {"button": "단추", "a": "링크", "select": "선택 상자", "input": "입력칸" if it["type"] not in ("checkbox", "radio", "range") else {"checkbox": "체크 상자", "radio": "선택 단추", "range": "조절 막대"}[it["type"]], "summary": "접는 제목", "textarea": "입력칸"}.get(it["tag"], "누르는 곳")
    rows = [("종류", kind + (f" · id <code>{it['id']}</code>" if it["id"] else "")), ("아이콘", html.escape(it["icon"]) or "없음")]
    if it["hasCode"]:
        hap = "<span class=\"vib\">" + ", ".join(it["hap"]) + "</span>" if it["hap"] else "<span class=\"todo\">핸들러에 직접 호출 없음 (확인 필요)</span>"
        rows.append(("진동", hap))
        rows.append(("문구", html.escape(" / ".join(it["toast"])) if it["toast"] else "핸들러에 토스트 없음"))
        rows.append(("호출", ", ".join(f"<code>{html.escape(c)}</code>" for c in it["calls"]) or "-"))
    else:
        rows.append(("진동·동작", "<span class=\"todo\">자동으로 못 읽음 — 확인 필요</span>"))
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return f'<div class="it"><h3><span class="no">{n}</span>{name}</h3><dl>{dl}</dl></div>'


CSS = (OUT / "P2_설정.html").read_text(encoding="utf-8").split("<style>")[1].split("</style>")[0]


def page(sc, shots, items):
    cards = "".join(card(sc["code"], i, it) for i, it in enumerate(items))
    figs = "".join(f'<figure><img src="{n}" alt="{sc["name"]} {d}"><figcaption>{d}</figcaption></figure>' for d, n in shots)
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{sc['code']} {sc['name']} — 화면 명세</title><style>{CSS}</style></head><body><main>
<h1>{sc['code']} {sc['name']}</h1>
<p class="sub">자동 생성 명세(<code>make_spec.py</code>) · 요소 목록은 화면에서 읽은 것, 진동·문구는 핸들러 코드를 직접 읽은 것. <span class="todo">확인 필요</span>는 사람이 확인하기 전 칸. <a href="README.md">작성 규칙</a> · <a href="index.html">전체 목록</a></p>
<h2>화면 그림 (분홍 번호표 = 아래 카드 번호)</h2><div class="shots">{figs}</div>
<h2>요소 {len(items)}개</h2><div class="items">{cards}</div></main></body></html>"""


def main():
    want = set(sys.argv[1:])
    done = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME)
        for sc in SCREENS:
            if want and sc["code"] not in want:
                continue
            shots = []
            for dev in ("폰", "데스크탑"):
                items, n = shoot(b, sc, dev)
                shots.append((dev, n))
                if dev == "폰":
                    phone_items = items
            fn = f"{sc['code']}_{sc['name'].split(' (')[0].replace(' ', '')}.html"
            (OUT / fn).write_text(page(sc, shots, phone_items), encoding="utf-8")
            done.append((sc["code"], sc["name"], fn, len(phone_items)))
            print(sc["code"], sc["name"], len(phone_items))
        b.close()
    meta = OUT / "_screens.json"
    old = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    for c, nm, fn, n in done:
        old[c] = [nm, fn, n]
    meta.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = "".join(f'<li><a href="{v[1]}">{k} {html.escape(v[0])}</a> · 요소 {v[2]}개</li>' for k, v in old.items())
    (OUT / "index.html").write_text(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>화면 명세 목록</title><style>{CSS}</style></head><body><main><h1>화면 명세 목록</h1><ul><li><a href="P2_설정.html">P2 설정</a> · 손으로 확인한 시범</li>{rows}</ul></main></body></html>', encoding="utf-8")


if __name__ == "__main__":
    main()
