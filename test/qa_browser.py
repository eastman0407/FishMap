# 묶음지원: 브라우저 시험의 Chromium 실행 도우미
import os


# 시험이 실제 서버의 지도 한도를 쓰지 않게 그 주소만 막는다. page.route로 흉내 내는 것은 그대로 된다
BLOCK = ['--host-resolver-rules=MAP kt-pi5.taild86a06.ts.net ~NOTFOUND']


def launch_chromium(playwright):
    if 'QA_CHROME' in os.environ:
        return playwright.chromium.launch(executable_path=os.environ['QA_CHROME'], args=BLOCK)

    for path in (
        '/usr/bin/google-chrome',
        '/usr/bin/chromium',
        '/usr/bin/chromium-browser',
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    ):
        if os.path.isfile(path):
            return playwright.chromium.launch(executable_path=path, args=BLOCK)

    return playwright.chromium.launch(args=BLOCK)
