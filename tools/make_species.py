#!/usr/bin/env python3
"""어종 카드 데이터 만들기.

tools/species/lines.json (사람이 검수한 요령 5줄·별칭)과
study/md/fish/<어종>.md (근거 자료 목록)를 합쳐
app/src/main/assets/species.json 을 만든다.

사용: python tools/make_species.py --md-dir <study/md/fish 폴더> [--out app/src/main/assets/species.json]

- 요령 문장은 자동으로 뽑지 않는다. lines.json에서만 가져온다(검수 필수).
- 근거 목록은 md에서 자동으로 뽑는다. '검색 결과 제목만 보고 적음' 표시가 붙은 자료는
  checked=false 로 두고, 카드에는 checked=true 인 것만 보인다.
"""
import argparse, datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SECTION_KIND = {'유튜브': '영상', '논문': '논문', '잡지': '기사', '신문': '기사', '커뮤니티': '글', '기관': '기관'}
MAX_SOURCES = 6


def kind_of(header):
    for k, v in SECTION_KIND.items():
        if k in header:
            return v
    return '자료'


def parse_sources(text):
    srcs, kind = [], '자료'
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r'^### (.+)$', ln)
        if m:
            kind = kind_of(m.group(1))
        m = re.match(r'^\*\*(\d+)\. \[(.+)\]\((https?://[^)]+)\)\*\*', ln)
        if m:
            meta = lines[i + 1].strip() if i + 1 < len(lines) else ''
            outlet = meta.split(' · ')[0].strip()
            srcs.append({
                'n': int(m.group(1)), 'title': m.group(2).replace('\\', ''),
                'url': m.group(3), 'kind': kind, 'outlet': outlet,
                'checked': '검색 결과 제목만 보고 적음' not in meta,
            })
        i += 1
    return srcs


def asset(rel):
    """그림이 아직 없으면 None: 목록은 물고기 아이콘, 카드는 그림 칸 없이 보인다(make_species_art.py를 먼저 돌린다)."""
    return rel if os.path.exists(os.path.join(ROOT, 'app', 'src', 'main', 'assets', rel)) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--md-dir', required=True)
    ap.add_argument('--lines', default=os.path.join(HERE, 'species', 'lines.json'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'species.json'))
    a = ap.parse_args()

    cfg = json.load(open(a.lines, encoding='utf-8'))
    reg = cfg['reg_default']
    out = []
    for sp in cfg['species']:
        srcs = []
        if sp.get('md'):   # 근거 문서가 없는 어종(2026-12-24 추가분)은 sources를 lines.json에 직접 적는다
            path = os.path.join(a.md_dir, sp['md'])
            if not os.path.exists(path):
                sys.exit('md 파일이 없어요: ' + path)
            text = open(path, encoding='utf-8').read()
            srcs = [s for s in parse_sources(text) if s['checked']][:MAX_SOURCES]
        else:
            srcs = sp.get('sources', [])
        ls = dict(sp['lines']); ls['reg'] = sp.get('reg', reg)
        for k, v in ls.items():
            assert isinstance(v, list) and 1 <= len(v) <= 2 and all(isinstance(x, str) and x for x in v), (sp['id'], k)
        out.append({'id': sp['id'], 'name': sp['name'], 'group': sp['group'],
                    'aliases': sp['aliases'], 'walk': sp['walk'], 'boat': sp['boat'], 'pick': sp['pick'], 'thumb': asset('species/t/' + sp['id'] + '.webp'),
                    'lines': ls, 'photo': sp.get('photo') or asset('species/' + sp['id'] + '.jpg'), 'art': not sp.get('photo'), 'credit': sp.get('credit'),
                    'sources': [{'title': s['title'], 'url': s['url'], 'kind': s['kind'], 'outlet': s['outlet']} for s in srcs]})
    doc = {'version': 1, 'updated': datetime.date.today().isoformat(), 'species': out}
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'어종 {len(out)}개, 근거 {sum(len(s["sources"]) for s in out)}개 → {a.out}')


if __name__ == '__main__':
    main()
