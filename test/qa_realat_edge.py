"""실데이터 보간이 0.1° 예보 구역의 경계에서 이어지는지 잰다."""
import json
from pathlib import Path

src = (Path(__file__).parent / 'qa_redesign_today.py').read_text(encoding='utf-8')
exec(src.split('\nwith sync_playwright() as playwright:')[0])

MEASURE = r"""() => {
  const {ROMS, realAt, setPref} = __QA;
  const lonEdge = 128.1, latEdge = 34.9, hour = 10;
  const west = [1280, 348], east = [1281, 348];
  const nw = [1280, 349], ne = [1281, 349];
  const expected = (lat,lon) => [0.2 + 3*(lon-128.0), 0.1*(lat-34.9)];
  const distance = (a,b) => a && b ? Math.hypot(a[0]-b[0], a[1]-b[1]) : null;
  let stamp = 0;
  setPref('speedUnit', 'kn');
  setPref('dirIsFrom', 'false');
  ROMS.run = 'qa-realat-edge';

  function load(tiles, stale) {
    ROMS.mem.clear();
    for (const tile of tiles) {
      const [x,y] = tile;
      const b = {s:y/10, n:(y+1)/10, w:x/10, e:(x+1)/10};
      const items = [];
      for (let j=0; j<5; j++) for (let i=0; i<5; i++) {
        // 0.02° 간격이며 각 축의 첫 점은 구역 시작점에서 0.005° 안에 둔다.
        const lat = (y*100+5+j*20)/1000, lon = (x*100+5+i*20)/1000;
        const [u,v] = expected(lat,lon);
        for (const time of ['09:00', '11:00']) {
          items.push({lat,lon,dir:Math.atan2(u,v)*180/Math.PI,
            speed:Math.hypot(u,v),time:'2026-12-08T'+time+':00+09:00'});
        }
      }
      ROMS.mem.set('p66_'+x+'_'+y, {items,b,at:++stamp,
        run:tile === stale ? 'qa-stale' : ROMS.run});
    }
  }

  function sample(lat,lon) {
    const v = realAt(lat,lon,hour);
    const value = v && Number.isFinite(v.vE) && Number.isFinite(v.vN) && v.real
      ? [v.vE,v.vN] : null;
    const want = expected(lat,lon);
    return {lat,lon,value,want,error:distance(value,want)};
  }

  const lonSamples = d => [-d,d].map(dx => sample(latEdge-0.05,lonEdge+dx));
  const latSamples = d => [-d,d].map(dy => sample(latEdge+dy,lonEdge-0.05));
  const cornerSamples = d => [-d,d].flatMap(dy => [-d,d].map(dx => sample(latEdge+dy,lonEdge+dx)));
  const cases = [
    ['경도', [west,east], lonSamples, [[0,1]]],
    ['위도', [west,nw], latSamples, [[0,1]]],
    ['모서리', [west,east,nw,ne], cornerSamples, [[0,1],[2,3],[0,2],[1,3],[0,3],[1,2]]],
  ];
  const edges = cases.map(([label,tiles,samples,pairs]) => {
    load(tiles);
    const near = samples(1e-6);
    return {label, accuracy:[0.005,0.02,0.04].map(d => [d,samples(d)]),
      near, jumps:pairs.map(([i,j]) => distance(near[i].value,near[j].value)),
      interior:samples(0.085)};
  });

  load([west]);
  const single = sample(latEdge-0.05,lonEdge-0.085);
  const singleEdge = lonSamples(0.005)[0];
  load([west,east],east);
  const stale = lonSamples(0.005);
  const staleDelta = distance(singleEdge.value,stale[0].value);
  load([west,east]);
  const matchDelta = distance(singleEdge.value,lonSamples(0.005)[0].value);

  // r39 A7: 이웃 칸이 같은 키·같은 회차·같은 크기로 교체돼도 보간장이 새로 만들어져야 한다.
  load([west,east]);
  const probe = sample(latEdge-0.05,lonEdge-0.005);
  const old = ROMS.mem.get('p66_'+east[0]+'_'+east[1]);
  const sizeBefore = ROMS.mem.size;
  ROMS.mem.set('p66_'+east[0]+'_'+east[1], {...old, at:++stamp,
    items: old.items.map(it => { const u=Math.hypot(0,it.speed)+0, ang=it.dir*Math.PI/180;
      const uu=it.speed*Math.sin(ang)+0.7, vv=it.speed*Math.cos(ang);
      return {...it, dir:Math.atan2(uu,vv)*180/Math.PI, speed:Math.hypot(uu,vv)}; })});
  ROMS.memRev++;   // loadCell이 저장할 때 하는 일
  const swapped = sample(latEdge-0.05,lonEdge-0.005);
  const swap = {sizeSame: ROMS.mem.size===sizeBefore, moved: distance(probe.value,swapped.value)};
  let first = 0, second = 0;
  for (let i=0; i<100; i++) {
    load([west,east]); // 새 수신 시각으로 캐시를 비운 호출과 바로 뒤의 호출을 짝지어 잰다.
    const t1 = performance.now();
    realAt(latEdge-0.05,lonEdge-0.005,hour);
    const t2 = performance.now();
    realAt(latEdge-0.05,lonEdge-0.005,hour);
    first += t2-t1;
    second += performance.now()-t2;
  }
  return {edges,single,singleEdge,stale,staleDelta,matchDelta,swap,first:first/100,second:second/100};
}"""


def within(values, threshold):
    return all(value is not None and value < threshold for value in values)


with sync_playwright() as playwright:
    browser = launch_chromium(playwright)
    page = page_for(browser, False)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    data = page.evaluate(MEASURE)
    for edge in data['edges']:
        label = edge['label']
        for offset, points in edge['accuracy']:
            check(f'A1 {label} ±{offset}° 벡터 오차 < 0.02kn',
                  within([point['error'] for point in points], 0.02),
                  [point['error'] for point in points])
        check(f'A2 {label} ±1e-6° 벡터 차이 < 0.005kn',
              within(edge['jumps'], 0.005), edge['jumps'])
        check(f'A3 {label} ±0.085° 벡터 오차 < 0.02kn',
              within([point['error'] for point in edge['interior']], 0.02),
              [point['error'] for point in edge['interior']])
    check('A4 단일 구역 안쪽에서 값 반환 및 실행 오류 없음',
          within([data['single']['error']], 0.02) and not errors, data['single'])
    check('A5 다른 회차의 이웃은 단일 구역과 같은 값이며 해당 구역 조회는 빈 값',
          data['staleDelta'] == 0 and data['stale'][1]['value'] is None,
          {'stale_delta': data['staleDelta'], 'matching_delta': data['matchDelta']})
    check('A7 이웃 칸이 같은 키로 교체되면(크기·회차 그대로) 보간값이 갱신됨',
          data['swap']['sizeSame'] and data['swap']['moved'] is not None and data['swap']['moved'] > 0.1, data['swap'])
    check('A6 캐시 재사용으로 두 번째 호출이 더 빠름', data['second'] < data['first'])
    print('측정값', json.dumps(data, ensure_ascii=False))
    browser.close()

print(f'\n결과: {sum(results)}/{len(results)} 통과')
raise SystemExit(0 if all(results) else 1)
