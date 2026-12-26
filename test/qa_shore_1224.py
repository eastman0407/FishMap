# 물 차오름 경고의 '가장 가까운 뭍': 물 위 갯바위·작은 바위섬은 뭍이라 하지 않고, 믿을 수 없으면 말하지 않는다
import sys, math
sys.argv = sys.argv[:1]
src = open('test/qa_realshape.py', encoding='utf-8').read().split("    c0=calls()")[0]
# 작은 바위섬(지름 약 40m)을 시험 지도에 하나 더 그린다
src = src.replace("    b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()", "    d.ellipse([P(CX-405,CY+645),P(CX-395,CY+655)],fill=(242,239,233))\n    b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue()")
exec(src + r'''
    def at(gx, gy, east=0, north=0):
        q = E(f"(()=>{{const q=_map.unproject([{gx},{gy}],15);return [q.lat,q.lng]}})()")
        return q[0] + north/111320, q[1] + east/(111320*math.cos(math.radians(q[0])))
    shore = lambda la, lo: E(f"__QA.riseShore({la},{lo})")
    E("__QA.FINE.on=false; __QA.ROCK.data=[]")  # 시험 지도의 섬으로 재려고 실제 해안선 자료는 끈다
    la, lo = at(CX+300, CY+650, east=-150)
    go(16, la, lo, 1500); r = shore(la, lo)
    check('S1 큰 섬 끝까지 약 150m, 동쪽 근처', r and 100 <= r['m'] <= 200 and r['dir'] in ['북동','동북동','동','동남동','남동'], r)
    E(f"__QA.ROCK.data=[[{la}+20/111320,{lo},0,1.5]]")
    go(16, la, lo, 1500); r = shore(la, lo); x = E(f"(()=>{{const p=_map.latLngToContainerPoint([{la}+20/111320,{lo}]);return __QA.isWater(p.x,p.y)}})()")
    check('S2 20m 옆 갯바위는 흐름선은 비우되 뭍이라 하지 않음', x is False and r and 100 <= r['m'] <= 200, [x, r])
    E("__QA.ROCK.data=[]")
    la2, lo2 = at(CX-400, CY+650, east=-60)
    go(17, la2, lo2, 1500); r = shore(la2, lo2); x = E(f"(()=>{{const p=_map.latLngToContainerPoint([{la2},{lo2}+60/{111320*math.cos(math.radians(la2))}]);return __QA.isWater(p.x,p.y)}})()")
    check('S3 60m 옆 작은 바위섬은 뭍이라 하지 않음', x is False and (r is None or r['m'] > 100), [x, r])
    w17 = E("[__QA.W(),__QA.H()]")
    # 바위섬이 화면 오른쪽 끝에 반쯤 걸치게 옮긴다
    edge = E(f"(()=>{{const p=_map.latLngToContainerPoint([{la2},{lo2}+60/{111320*math.cos(math.radians(la2))}]);return p.x}})()")
    c = E(f"(()=>{{const q=_map.containerPointToLatLng([{w17[0]}/2-({w17[0]}-{edge}),{w17[1]}/2]);return [q.lat,q.lng]}})()")
    go(17, c[0], c[1], 1500); r = shore(la2, lo2)
    check('S3b 화면 끝에 반쯤 걸친 바위섬도 뭍이라 하지 않음', r is None or r['m'] > 100, [edge, w17, r])
    go(12, la, lo, 1500); r = shore(la, lo)
    check('S4 많이 줄인 지도에서는 거리를 말하지 않음', r is None, r)
    go(16, 34.90, 128.0, 1500); r = shore(34.90, 128.0)
    check('S5 가까이 뭍이 없으면 말하지 않음', r is None, r)
    # 지도 그림 가운데 일부만 못 받음: 빈 조각을 뭍으로 읽으면 안 된다
    pg.route('**/tile.openstreetmap.org/15/**', lambda route: route.abort() if int(route.request.url.split('/')[-2]) % 2 else route.fallback())
    go(15, la, lo, 1800); r = shore(la, lo); part = E("__QA.maskPart()")
    check('S7 지도 조각을 일부 못 받으면 방향을 말하지 않음', r is None and part[0] is True and 0 < part[1] < part[2], [r, part])
    check('S6 오류 없음', not errs, errs[:2])
    br.close()
print(f'결과: {sum(res)}/{len(res)}')
''')
sys.exit(0 if all(res) else 1)
