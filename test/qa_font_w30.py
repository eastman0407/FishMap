"""글자 설정 이사와 보조 글자의 바닥을 확인한다."""
from playwright.sync_api import sync_playwright
import sys
from qa_browser import launch_chromium
from qa_paths import APP_URL, QA_DIR

with sync_playwright() as p:
    browser = launch_chromium(p)
    passed = 0
    for old, expected in [('s', 's'), ('m', 'm'), ('l', 'l'), ('xl', 'l'), ('xxl', 'l')]:
        page = browser.new_page(viewport={'width': 360, 'height': 780})
        page.add_init_script("localStorage.setItem('fontScale', " + repr(old) + ")")
        stub = (QA_DIR / 'stub.js').read_text(encoding='utf-8')
        def route(r):
            u = r.request.url
            if u.endswith('/leaflet.min.js'): r.fulfill(body=stub, content_type='text/javascript')
            elif u.endswith('/leaflet.min.css'): r.fulfill(body='', content_type='text/css')
            elif u.startswith(APP_URL.rsplit('/', 1)[0] + '/'): r.continue_()
            else: r.abort()
        page.route('**/*', route)
        page.goto(APP_URL)
        page.wait_for_function('window.__QA')
        actual = page.evaluate("[localStorage.getItem('fontScale'),document.documentElement.dataset.fs,[...document.querySelectorAll('#fontSeg button')].map(b=>b.dataset.fs)]")
        caption = page.locator('#mnState').evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")
        ok = actual == [expected, expected, ['s', 'm', 'l']] and caption >= 12
        print(('✅' if ok else '❌'), old, actual, 'caption', caption)
        passed += ok
        if old == 'm':
            labels = page.evaluate("""() => {const old=__QA.tMin(), out=[];
              for (const t of [0,1430,1440,2880]) {__QA.setT(t); out.push(document.querySelector('#timeLabel').textContent.trim())}
              __QA.setT(old); return out;}""")
            dates = [label.split()[0] for label in labels]
            dates_ok = dates[0] == dates[1] and dates[1] != dates[2] and dates[2] != dates[3] and page.locator('#slDate').count() == 0
            print(('✅' if dates_ok else '❌'), 'date boundary', labels)
            passed += dates_ok
        page.close()
    browser.close()
    print(f'결과: {passed}/6')
    sys.exit(0 if passed == 6 else 1)
