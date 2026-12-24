#!/usr/bin/env python3
"""어종 그림(흰 바탕 원본 PNG) → 목록용 작은 그림(species/t/<id>.webp)과, 사진이 없는 어종의 카드 그림(species/<id>.jpg).

사용: python tools/make_species_art.py --art-dir <원본 PNG 폴더>
원본은 직접 생성한 도감풍 그림(2026-12-24, codex 그림 생성 도구)이라 저작자 표시가 필요 없다.
"""
import argparse, json, os
from PIL import Image, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'species')


def trimmed(path):
    im = Image.open(path).convert('RGB')
    diff = ImageChops.difference(im, Image.new('RGB', im.size, (255, 255, 255))).convert('L')
    box = diff.point(lambda v: 255 if v > 18 else 0).getbbox()
    return im.crop(box) if box else im


def fit(im, w, h, pad):
    c = Image.new('RGB', (w, h), (255, 255, 255))
    t = im.copy()
    t.thumbnail((w - 2 * pad, h - 2 * pad), Image.LANCZOS)
    c.paste(t, ((w - t.width) // 2, (h - t.height) // 2))
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--art-dir', required=True)
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(ROOT, 'tools', 'species', 'lines.json'), encoding='utf-8'))
    os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
    missing = []
    for sp in cfg['species']:
        src = os.path.join(a.art_dir, sp['id'] + '.png')
        if not os.path.exists(src):
            missing.append(sp['id'])
            continue
        im = trimmed(src)
        fit(im, 144, 76, 3).save(os.path.join(OUT, 't', sp['id'] + '.webp'), 'WEBP', quality=80, method=6)
        if not sp.get('photo'):
            fit(im, 720, 360, 16).save(os.path.join(OUT, sp['id'] + '.jpg'), 'JPEG', quality=82, optimize=True)
    print('그림 없음:', ' '.join(missing) or '없음')


if __name__ == '__main__':
    main()
