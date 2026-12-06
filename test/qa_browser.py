# 묶음지원: 브라우저 시험의 Chromium 실행 도우미
import os


def launch_chromium(playwright):
    if 'QA_CHROME' in os.environ:
        return playwright.chromium.launch(executable_path=os.environ['QA_CHROME'])

    for path in (
        '/usr/bin/google-chrome',
        '/usr/bin/chromium',
        '/usr/bin/chromium-browser',
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    ):
        if os.path.isfile(path):
            return playwright.chromium.launch(executable_path=path)

    return playwright.chromium.launch()
