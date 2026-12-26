# 시험용 페이지에 window.__QA를 붙이고 내장 자료와 가짜 지도를 QA_DIR에 복사
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_paths import QA_DIR as OUT, ROOT

A=ROOT / 'app/src/main/assets'; T=ROOT / 'test'
OUT.mkdir(parents=True,exist_ok=True)
L=(A / 'index.html').read_text(encoding='utf-8').split('\n')
i=max(k for k,l in enumerate(L) if l=='})();' and L[k+1]=='</script>')
base="toast,SIM,RD,VIEW,CONF,TIDE,WIND,FOLLOW,EV:()=>EV,sel:()=>sel,tMin:()=>tMin,flowAt,baseAt,isWater,W:()=>W,H:()=>H,mode:()=>mode,ROMS,parts:()=>parts,loadFavs,mulddae,tideNow,tH,runDiag,TIDAL,tidalLayer,setRealData,simTimeChanged,bucket,simCache,SIMDB,tideExtremes,tideDay,mulWord,tideSt:()=>tideStMarker,PLAN,openPlan,sunTimes,select,"
extra=' '.join((T / 'tools/qa_exports.txt').read_text(encoding='utf-8').split())
L.insert(i,"window.__QA={"+base+extra+"};")
# 시험은 실제 중계 서버를 부르지 않는다
import re
L=[re.sub(r"SERVER_DEF='[^']*'", "SERVER_DEF=''", x) for x in L]
(OUT / 'index.html').write_text('\n'.join(L),encoding='utf-8')
for f in ('sgg.json','rocks.json','tidal.json','fishing-spots.json','species.json','banzones.json','official-rock-spots.json','coastal-points.json','lifesaving-points.json','coast-low.bin'):
    if (A / f).exists(): shutil.copy(A / f,OUT)
if (A / 'species').is_dir():
    shutil.copytree(A / 'species',OUT / 'species',dirs_exist_ok=True)
if (A / 'depth').is_dir():  # 번들 수심 타일 (있으면)
    d=OUT / 'depth'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(A / 'depth',d)
if (A / 'coast12').is_dir():  # 12m 해안선 마스크 타일 (있으면)
    d=OUT / 'coast12'; shutil.rmtree(d,ignore_errors=True); shutil.copytree(A / 'coast12',d)
shutil.copy(T / 'leaflet_stub.js',OUT / 'stub.js')
print('시험 페이지 준비:',OUT)
