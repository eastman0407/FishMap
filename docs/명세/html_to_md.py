"""명세 HTML → 마크다운. GitHub에서는 HTML이 화면으로 안 열리고 마크다운은 그림·표가 그대로 보이므로
GitHub 쪽 열람용 사본을 만든다. 원본은 make_spec.py 가 만든 HTML(+ P2_설정.html 손글)이다.
실행: python docs/명세/html_to_md.py  (make_spec.py 뒤에 돌린다)"""
import re, html, pathlib

D = pathlib.Path(__file__).resolve().parent


def txt(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"</?(code|b|small|span)[^>]*>", lambda m: "`" if m.group(1) == "code" else "", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).replace("|", "\\|").strip()


def convert(f):
    s = f.read_text(encoding="utf-8")
    title = txt(re.search(r"<h1>(.*?)</h1>", s, re.S).group(1))
    out = [f"# {title}", ""]
    sub = re.search(r'<p class="sub">(.*?)</p>', s, re.S)
    if sub:
        out += [f"> {txt(sub.group(1))}", ""]
    flow = re.search(r'<p class="flow-links">(.*?)</p>', s, re.S)
    if flow:
        links = re.findall(r'<a href="([^"]+)\.html">(.*?)</a>', flow.group(1), re.S)
        out += ["동작 흐름 보기 → " + " · ".join(f"[{txt(label)}]({target}.md)" for target, label in links), ""]
    note = re.search(r'<p class="note">(.*?)</p>', s, re.S)
    if note:
        out += [f"> ⚠️ {txt(note.group(1))}", ""]
    figs = re.findall(r'<img src="(.*?)" alt=".*?"><figcaption>(.*?)</figcaption>', s, re.S)
    if figs:
        out += ["## 화면 그림", ""] + [f"**{txt(c)}**  \n![{txt(c)}]({src})\n" for src, c in figs]
    cards = re.findall(r'<div class="it"><h3>(.*?)</h3><dl>(.*?)</dl></div>', s, re.S)
    if cards:
        out += [f"## 요소 {len(cards)}개", ""]
        for h, dl in cards:
            no = re.search(r'<span class="no">(.*?)</span>', h).group(1)
            name = txt(re.sub(r'<span class="no">.*?</span>', "", h))
            out.append(f"### {no} {name}")
            for dt, dd in re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", dl, re.S):
                out.append(f"- **{txt(dt)}**: {txt(dd)}")
            out.append("")
    todo = re.search(r'<h2 id="todo">.*?</h2>\s*<div class="note">(.*?)</div>', s, re.S)
    if todo:
        out += ["## 확인 필요 · 정리 후보", ""] + [f"- {txt(li)}" for li in re.findall(r"<li>(.*?)</li>", todo.group(1), re.S)] + [""]
    f.with_suffix(".md").write_text("\n".join(out), encoding="utf-8")


def main():
    pages = []
    for f in sorted(D.glob("*.html")):
        if f.name == "index.html" or f.name.startswith("흐름_"):
            continue
        convert(f)
        pages.append(f)
    idx = ["# 화면 명세 목록", "", "화면마다 폰 화면 그림(분홍 번호표 = 요소 번호)과 요소 목록이 있다. 작성 규칙은 [README](README.md), 요구 번호는 [요구 목록](../요구목록.md).", ""]
    for f in pages:
        h1 = re.search(r"<h1>(.*?)</h1>", f.read_text(encoding="utf-8")).group(1)
        idx.append(f"- [{txt(h1)}]({f.stem}.md)")
    idx += ["", "## 동작 흐름", ""]
    for f in sorted(D.glob("흐름_*.html")):
        h1 = re.search(r"<h1>(.*?)</h1>", f.read_text(encoding="utf-8")).group(1)
        idx.append(f"- [{txt(h1)}]({f.stem}.md)")
    idx += ["", "## 함께 보는 문서", "", "- [UX 용어와 적용](UX용어와_적용.md) — 사용자가 만든 가이드북의 낱말을 우리 화면에 연결", "- [진동 규칙](진동규칙_초안.md) · [알림 규칙](메시지규칙_초안.md)"]
    (D / "index.md").write_text("\n".join(idx) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
