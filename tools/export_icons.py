#!/usr/bin/env python3
"""앱(index.html)에 들어 있는 아이콘을 SVG 파일·모아보기 페이지·manifest.json으로 내보낸다.

쓰는 법:  python tools/export_icons.py --out <폴더>
  - 앱 코드가 원본이다. 이 폴더의 파일을 손으로 고치지 않는다(다시 내보내면 덮어쓴다).
  - 베타를 낼 때마다 한 번 돌려서 GitHub(fishmap-web/icons)에 올린다.

그룹:
  ui     화면 속 글자 사이 아이콘(UI_I)          · 닫기·검색·재생 등
  chart  해도 기호 계열(CHART_INK)                · 설정·시계·물때 등
  spot   지도 핀 안 글리프(SPOT_GLYPH)            · 갯바위·방파제·어항·연안사고
  nav    버튼에 직접 박힌 아이콘(.navIcon/.fishmapIcon) · 내 위치(상태별)·지도·즐겨찾기 등
"""
import argparse, json, re, html
from pathlib import Path

STYLE = ('<style>svg{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:butt;stroke-linejoin:miter;'
         'stroke-miterlimit:3}.hair{stroke-width:1.2}.dot,.f{fill:currentColor;stroke:none}</style>')


def svg(body, size=24):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="{size}" height="{size}" '
            f'color="#0b3a55">{STYLE}{body}</svg>')


def ui_icons(src):
    m = re.search(r'const UI_I=(\{.*?\});', src)
    return json.loads(m.group(1)) if m else {}


def obj_icons(src, name):
    """const NAME={ 'k':'<path…>', … };  (작은따옴표 객체)"""
    m = re.search(r'const ' + name + r'=\{(.*?)\n\};', src, re.S)
    out = {}
    if not m:
        return out
    for k, v in re.findall(r"'?([\w-]+)'?:\s*'((?:\\'|[^'])*)'", m.group(1)):
        out[k] = v.replace("\\'", "'")
    return out


def rig_parts(src, out):
    """채비 부품(RIG_PARTS) → out/rig/*.svg. 앱 화면과 같은 좌표·모양."""
    style = ('<style>svg{fill:none;stroke:#17364a;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.f{fill:#17364a}'
             '.a{fill:#006279;stroke:#006279}.w{stroke:#006279;stroke-width:4}.e{fill:#fff;stroke:none}.sea{stroke:#006279}.bed{stroke:#435e6e;stroke-width:3}</style>')
    wide = {'worm', 'branch', 'jighead', 'assist', 'sideegi', 'shrimp', 'arm', 'armhook', 'sea', 'bed'}
    parts = obj_icons(src, 'RIG_PARTS')
    d = out / 'rig'
    d.mkdir(parents=True, exist_ok=True)
    for k, v in parts.items():
        box = '-58 -30 120 52' if k in wide else '-22 -22 44 44'
        (d / f'{k}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{style}{v}</svg>', encoding='utf-8')
    return sorted(parts)


def nav_icons(src):
    out = {}
    for m in re.finditer(r'<button[^>]*?id="(\w+)"[^>]*>\s*<svg class="(?:navIcon|fishmapIcon)[^"]*"[^>]*>(.*?)</svg>', src, re.S):
        out[m.group(1)] = m.group(2)
    # 내 위치는 조각을 끼우고 빼서 상태를 가른다 → 상태별 파일로 나눈다
    loc = out.pop('locBtn', None)
    if loc:
        parts = {c: re.search(r'<[^>]*class="[^"]*\b' + c + r'\b[^"]*"[^>]*/>', loc).group(0)
                 for c in ('pinO', 'pRing', 'pDot', 'pSeek', 'pWave') if re.search(r'class="[^"]*\b' + c + r'\b', loc)}
        if len(parts) == 5:
            out['locBtn-꺼짐'] = parts['pinO'] + parts['pRing']
            out['locBtn-찾는중'] = parts['pinO'] + parts['pSeek']
            out['locBtn-켜짐'] = parts['pinO'] + parts['pDot']
            out['locBtn-따라가기'] = parts['pinO'] + parts['pDot'] + parts['pWave']
        else:
            out['locBtn'] = loc
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='app/src/main/assets/index.html')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    s = Path(a.src).read_text(encoding='utf-8')
    groups = {'ui': ui_icons(s), 'chart': obj_icons(s, 'CHART_INK'), 'spot': obj_icons(s, 'SPOT_GLYPH'),
              'nav': nav_icons(s)}
    out = Path(a.out)
    manifest = {}
    cards = []
    for g, icons in groups.items():
        d = out / g
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob('*.svg'):
            old.unlink()
        for k, body in sorted(icons.items()):
            if g == 'spot':   # 핀 안에서는 흰 글리프라 핀 모양 위에 얹어서 보여 준다
                full = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 30 39" width="30" height="39">' + STYLE +
                        '<path d="M15 37C15 37 3 24.5 3 14.5a12 12 0 0 1 24 0C27 24.5 15 37 15 37Z" fill="#7a4fb0" stroke="none"/>'
                        '<g transform="translate(7.5 7) scale(.625)" color="#fff" style="stroke-width:2.9">' + body + '</g></svg>')
                full = full.replace('svg{fill:none;', 'g{fill:none;stroke:#fff;stroke-linecap:round;stroke-linejoin:round}svg{')
            else:
                full = svg(body)
            (d / f'{k}.svg').write_text(full, encoding='utf-8')
            manifest.setdefault(g, []).append(k)
            cards.append((g, k, full))
    for k in rig_parts(s, out):
        manifest.setdefault('rig', []).append(k)
        cards.append(('rig', k, (out / 'rig' / f'{k}.svg').read_text(encoding='utf-8')))
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    rows = ''.join(
        f'<figure><div class="sv">{svg_}</div><figcaption><b>{html.escape(k)}</b><small>{g}/{html.escape(k)}.svg</small></figcaption></figure>'
        for g, k, svg_ in cards)
    page = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>FishMap 아이콘</title><style>body{font-family:system-ui,"Malgun Gothic",sans-serif;margin:16px;background:#f4f7f7;color:#0b2a3a}'
            'main{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:10px}'
            'figure{margin:0;background:#fff;border:1px solid #cdd;border-radius:12px;padding:10px;text-align:center}'
            '.sv svg{width:44px;height:44px}figcaption b{display:block;font-size:13px;margin-top:6px;word-break:break-all}'
            'small{color:#567;font-size:10px;word-break:break-all}</style>'
            f'<h1>FishMap 아이콘 {sum(len(v) for v in manifest.values())}개</h1>'
            '<p>앱 코드에서 자동으로 내보낸 목록입니다. 베타를 낼 때마다 갱신됩니다.</p><main>' + rows + '</main>')
    (out / 'index.html').write_text(page, encoding='utf-8')
    print({g: len(v) for g, v in manifest.items()})


if __name__ == '__main__':
    main()
