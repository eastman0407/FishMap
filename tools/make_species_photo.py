#!/usr/bin/env python3
"""어종 사진 원본 → 카드용(species/<id>.jpg, 720×360)과 목록용(species/t/<id>.webp, 160×80). 모두 2:1로 맞춘다.

사용: python tools/make_species_photo.py --src-dir <원본 폴더: id.jpg>
tools/species/lines.json의 credit이 있는 어종만 만든다(출처를 적을 수 없는 사진은 쓰지 않는다).
crop은 [왼쪽, 위, 너비](원본 대비 0~1). 없으면 가운데를 가장 크게 자른다. 어종마다 그림·사진을 섞지 않는다.
"""
import argparse, json, os
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'species')


def frame(im, crop):
    w, h = im.size
    if crop:
        x, y, cw = crop[0] * w, crop[1] * h, crop[2] * w
    else:
        cw = min(w, h * 2)
        x, y = (w - cw) / 2, (h - cw / 2) / 2
    cw = min(cw, w, h * 2)
    ch = cw / 2
    x, y = min(max(0, x), w - cw), min(max(0, y), h - ch)
    return im.crop((round(x), round(y), round(x + cw), round(y + ch)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src-dir', required=True)
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(ROOT, 'tools', 'species', 'lines.json'), encoding='utf-8'))
    os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
    none = []
    for sp in cfg['species']:
        src = os.path.join(a.src_dir, sp['id'] + '.jpg')
        card, thumb = os.path.join(OUT, sp['id'] + '.jpg'), os.path.join(OUT, 't', sp['id'] + '.webp')
        if not sp.get('credit') or not os.path.exists(src):
            none.append(sp['name'])
            for old in (card, thumb):
                if os.path.exists(old):
                    os.remove(old)
            continue
        im = frame(ImageOps.exif_transpose(Image.open(src)).convert('RGB'), sp.get('crop'))
        im.resize((720, 360), Image.LANCZOS).save(card, 'JPEG', quality=80, optimize=True, progressive=True)
        im.resize((160, 80), Image.LANCZOS).save(thumb, 'WEBP', quality=80, method=6)
    print('사진 없음:', ', '.join(none) or '없음')


if __name__ == '__main__':
    main()
