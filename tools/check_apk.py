#!/usr/bin/env python3
"""APK에 저장소 밖에서 만들어 넣는 자료가 다 들어 있는지 본다 (2026-12-24).
CI는 빌드 때 Leaflet·전국 수심·섬 다리 자료를 만들어 넣는다. PC에서 바로 빌드한 알파 a8~a18에는 이 단계가 빠져
인터넷 없이 처음 켜면 화면이 안 뜨고, 유속 계산이 수심 없이 돌았다. PC에서 만든 APK는 보내기 전에 반드시 이 검사를 거친다.
사용: python tools/check_apk.py <파일.apk>"""
import json, sys, zipfile
z = zipfile.ZipFile(sys.argv[1]); N = {i.filename: i.file_size for i in z.infolist()}; bad = []
def need(ok, text): print(('✅ ' if ok else '❌ ') + text); ok or bad.append(text)
A = 'assets/'
need(N.get(A + 'lib/leaflet.min.js', 0) > 100000 and A + 'lib/leaflet.min.css' in N, f"Leaflet {N.get(A + 'lib/leaflet.min.js', 0)}바이트 (흉내 파일은 5KB)")
d = [n for n in N if n.startswith(A + 'depth/') and not n.endswith('index.json')]
need(A + 'depth/index.json' in N and len(d) >= 100, f'전국 수심 타일 {len(d)}장')
need(N.get(A + 'bridges.json', 0) > 1000, f"섬 다리 자료 {N.get(A + 'bridges.json', 0)}바이트")
c = json.loads(z.read(A + 'coast12/index.json'))['tiles'] if A + 'coast12/index.json' in N else []
need(len(c) > 1000 and all(f"{A}coast12/{t['bx']}_{t['by']}.bin" in N for t in c), f'해안선 타일 {len(c)}장')
sys.exit(1 if bad else 0)
