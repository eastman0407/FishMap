"""간단한 md → html 변환(정리 규칙 쪽용). 사용: python3 -I md2html.py <in.md> <out.html> <title> <back_href>"""
import re, html, sys, os
src_p, out_p, title, back = sys.argv[1:5]
here = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(here, "build_study.py"), encoding="utf-8").read(); c0 = s.index('CSS = """'); c1 = s.index('"""', c0 + 9) + 3; ns = {}; exec(s[c0:c1], ns)
CSS = ns["CSS"] + "table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd;padding:5px;text-align:left;vertical-align:top}th{background:#eef2f7}"
def inl(t):
    t = html.escape(t.replace("\\~", "~"))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"\[(.+?)\]\(([^)]+?)\.md\)", r'<a href="\2.html">\1</a>', t); return t
out = []; inlist = intab = False
for line in open(src_p, encoding="utf-8").read().splitlines():
    if line.startswith("|"):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if set("".join(cells)) <= set("-"): continue
        if not intab:
            out.append("<table>"); intab = True; out.append("<tr>" + "".join(f"<th>{inl(c)}</th>" for c in cells) + "</tr>"); continue
        out.append("<tr>" + "".join(f"<td>{inl(c)}</td>" for c in cells) + "</tr>"); continue
    if intab: out.append("</table>"); intab = False
    if re.match(r"^(- |\d+\. )", line):
        if not inlist: out.append("<ul>"); inlist = True
        out.append("<li>" + inl(re.sub(r"^(- |\d+\. )", "", line)) + "</li>"); continue
    if inlist: out.append("</ul>"); inlist = False
    m = re.match(r"^(#+) (.*)", line)
    if m: out.append(f"<h{len(m[1])}>{inl(m[2])}</h{len(m[1])}>")
    elif line.startswith("> "): out.append(f'<p class="note">{inl(line[2:])}</p>')
    elif line.strip() and not line.startswith("[←"): out.append(f"<p>{inl(line)}</p>")
if inlist: out.append("</ul>")
if intab: out.append("</table>")
body = f'<p class="nav"><a href="{back}">← 뒤로</a></p>' + "".join(out)
open(out_p, "w", encoding="utf-8").write(f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>{CSS}</style></head><body>{body}</body></html>\n')
