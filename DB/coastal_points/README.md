# 연안 포인트 데이터 (갯바위 · 어항 · 방파제)

낚시·연안 구조물 위치를 앱에서 바로 읽어 쓰기 위한 정리본입니다. 좌표계는 전부 **WGS84
(EPSG:4326)**, 위·경도 소수 6자리 내외입니다. 원본은 공공데이터포털 파일데이터 3종과
OpenStreetMap이며, 아래 표에 행수와 좌표 보유 수를 적었습니다.

| 파일 | 행수 | 좌표 있음 | 좌표 출처 | 원본 |
|------|------|-----------|-----------|------|
| `datago_15148580_rock_fishing_points.csv` | 1,076 | **1,076 (100%)** | `epsg5179_converted` | [해양수산부_공동활용체계_갯바위낚시포인트](https://www.data.go.kr/data/15148580/fileData.do) (2022-12-31) |
| `datago_15147455_fishing_ports.csv` | 2,299 | **1,878 (81.7%)** | `official_csv` 423 · `osm_harbour_match` 70 · `osm_place_village` 1,385 · `missing` 421 | [해양수산부_공동활용체계_어항](https://www.data.go.kr/data/15147455/fileData.do) (2021-11-23) |
| `datago_15062764_tongyeong_breakwaters.csv` | 516 | **516 (100%)** | `official_csv` | [경상남도 통영시_도시정보시스템_방파제](https://www.data.go.kr/data/15062764/fileData.do) (2026-04-22) |
| `osm_kr_breakwaters_piers.geojson` | 2,765 | 2,765 (100%) | `osm_extract_20261215` | OpenStreetMap (Geofabrik 한국 추출본, 2026-12-15) |
| `osm_kr_breakwaters_piers_points.csv` | 2,765 | 2,765 (100%) | `osm_extract_20261215` | 위 GeoJSON의 중심점 |

원본 파일의 SHA-256(내려받은 CP949 원본 기준, UTF-8 사본은 내용 동일):

```
e19e4d62abcac286fd65cc6658b428ec0a38b7ef8477a2bf37398063f73192ac  datago_15148580_갯바위낚시포인트_20221231.csv
2db23818e044e62b36a2881b4748a3bf2a8f8dd563e4f73255f2a39651d89aeb  datago_15147455_어항_20211123.csv
625453b0b7c29c931edb215e7760801bad72532cc4878b2cd3cc043c3e65e28d  datago_15062764_통영시_방파제_20260422.csv
```

---

## 1. 갯바위낚시포인트 — `datago_15148580_rock_fishing_points.csv`

원본 1,076행에는 위도가 도분초(`34-39-41.6N`)로만 있고 경도 컬럼은 975행이 비어 있습니다.
대신 전 행에 `공간정보` = `POINT (x y)`(EPSG:5179, GRS80 UTM-K)가 있어, 이를 역변환해
위·경도를 모두 복원했습니다.

- 변환: `pyproj`의 `EPSG:5179 → EPSG:4326` (GRS80, `lat_0=38`, `lon_0=127.5`, `k=0.9996`,
  `FE=1,000,000`, `FN=2,000,000`). 소수 6자리로 반올림.
- 검증: 복원한 위도를 원본 도분초와 비교해 1,073/1,076행이 **0.01°(약 1 km) 이내**로 일치,
  대부분 0.0002° 이내. 원본 경도가 있는 101행과의 차이도 최대 0.00037°였습니다.
- `coord_source`는 전 행 `epsg5179_converted`입니다.

컬럼: `id`(공간정보일련번호), `포인트지역명`, `포인트명`, `행정구역명`, `수심범위내용`,
`주원료내용`, `조수물때내용`, `낚시방법대상내용`, `lat_orig`, `lon_orig`(원본 도분초를 십진도로
푼 값, `lon_orig`는 101행만 존재), `lat_orig_dms`, `lon_orig_dms`(원본 문자열 그대로),
`epsg5179_x`, `epsg5179_y`(원본 `공간정보`), `lat_wgs84`, `lon_wgs84`, `coord_source`, `note`.

**원본 위도 오타 3행** — `lat_orig`가 변환값과 1도 또는 10분 어긋나며, `note` 컬럼에 표시했습니다.
앱에서는 `lat_wgs84`·`lon_wgs84`를 쓰면 됩니다.

| id | 포인트명 | 원본 도분초 | 변환값 | 차이 |
|----|----------|-------------|--------|------|
| 227 | 복여 (전라남도 신안군) | 35-04-17.2N | 34.071400 | 1도 |
| 698 | 고이도 서측 철탑밑 (전라남도 신안군) | 34-47-48.4N | 34.963444 | 10분 |
| 910 | 하조도 매동여(낚시배) (전라남도 진도군) | 35-16-31.8N | 34.275500 | 1도 |

(원본 227번·910번 행의 도분초 문자열에는 각각 슬래시가 덧붙은 `33-23-53.4N/` 형태의 자리도
있어, 파서는 숫자만 읽도록 처리했습니다.)

## 2. 어항 — `datago_15147455_fishing_ports.csv`

원본 2,299행 중 좌표(`경도`,`위도`)가 있는 행은 423행(18.4%)뿐이었습니다. 나머지 1,876행을
아래 순서로 채워 **1,878행(81.7%)**까지 늘렸습니다. 없는 좌표를 지어내지 않았고, 채운 방식은
행마다 `coord_source`·`coord_accuracy`·`match_note`에 남겼습니다.

| 단계 | 방식 | 행수 | `coord_source` | `coord_accuracy` |
|------|------|------|----------------|------------------|
| 1 | 원본 좌표 그대로 | 423 | `official_csv` | `source` |
| 2 | OSM 항만 지물 이름 매칭 | 70 | `osm_harbour_match` | `feature` |
| 3 | OSM 리·동 중심점 | 1,385 | `osm_place_village` | `ri_centroid` |
| — | 못 채움 | 421 | `missing` | (빈 값) |

**원본 `보고서경도`/`보고서위도`는 좌표로 쓰지 않았습니다.** 좌표가 없는 1,876행 가운데 614행의
보고서 좌표는 `34`, `128`처럼 **정수 도(1° 격자)** 값이어서, 한 점에 수십~수백 개 항구가
겹칩니다(예: `34,128` 202행, `34,127` 152행). 실제 항구와의 거리가 최대 55 km까지 벌어질 수
있어 위치값으로는 부적합합니다. 대신 이 격자를 **후보를 지역으로 걸러내는 창**으로만 썼고
(원본 좌표가 있는 416행 가운데 411행이 자기 격자 ±0.5° 안에 들어오는 것을 확인), 격자 표기가
1도 어긋난 행도 있어 창은 ±1.05°로 넓게 잡았습니다.

- **2단계(OSM 항만 이름)**: OSM의 `seamark:type=harbour*`, `harbour=*`, `landuse=harbour`,
  `leisure=marina`, 이름이 `~항`·`~포구`·`~선착장`인 점·선형 지물 923건을 이름으로 맞췄습니다
  (원본 `어항명`의 괄호 안 다른 이름도 후보로 사용). `match_note`에 OSM 객체 ID를 적었습니다.
- **3단계(리·동 중심)**: 주소에서 법정 리·동 이름(`… 해리면 광승리`, `… 실안동 875-21`)을 뽑아
  OSM `place` 점(village·hamlet·quarter·neighbourhood 등)과 맞추고 **리·동 중심 좌표**를
  넣었습니다. 항구 자체 위치가 아니라 마을 중심이므로 정밀도는 수백 m~2 km 수준이고, 한 리에
  여러 항구가 있으면 같은 좌표를 공유합니다(1,385행 → 761개 지점).
- **후보가 여럿일 때**: 같은 시군구 안에서 **공식 좌표를 가진 다른 어항까지의 거리가 가장 짧은
  후보**를 고르고, 25 km를 넘으면 쓰지 않았습니다. 이 시군구 안 실제 어항 간 거리가 95%에서
  15.9 km, 99%에서 27.1 km였으므로 25 km는 실제 배치를 거의 다 덮으면서 다른 지역 동명 지물을
  걸러내는 선입니다. 1,455행이 이 방식으로 결정됐고, 채택된 모든 좌표가 같은 시군구의 공식
  좌표 25 km 안에 있습니다. 시군구에 공식 좌표가 하나도 없는 경우(27행)는 격자 창 안에 후보가
  하나뿐일 때만 채택했습니다.
- **남은 421행**: 주소의 리·동이 OSM에 없거나(289행), 후보가 여럿인데 25 km 안으로 좁히지
  못한 경우(132행)입니다. 좌표를 비우고 `missing`으로 두었고 `match_note`에 이유를 적었습니다.

컬럼: `어항명`, `주소`, `비고`, `lat_orig`, `lon_orig`(원본 좌표, 없으면 빈 값),
`보고서위도`, `보고서경도`(원본 값 그대로), `lat`, `lon`, `coord_source`, `coord_accuracy`,
`match_note`.

> 앱에서 정확한 항구 위치만 쓰려면 `coord_accuracy`가 `source` 또는 `feature`인 행만 고르고,
> 넓은 범위를 흐리게 보여주려면 `ri_centroid`까지 포함하면 됩니다.

## 3. 통영시 방파제 — `datago_15062764_tongyeong_breakwaters.csv`

원본 516행이 전부 WGS84 소수 7자리 좌표를 갖고 있어 값은 그대로 두고 UTF-8 CSV로 정리했습니다.
`coord_source`는 `official_csv`. 좌표 범위는 경도 128.1371~128.5747, 위도 34.6191~34.9955로
전부 통영시 관할입니다. 점 1개/방파제이며 시점·종점 정보는 없습니다.

컬럼: `지형지물부호`, `관리번호`, `행정읍면동`, `도엽번호`, `관리기관`, `구분`, `lat`, `lon`,
`coord_source`.

## 4. 전국 방파제·부두·돌제 (OSM) — `osm_kr_breakwaters_piers.geojson`, `osm_kr_breakwaters_piers_points.csv`

OpenStreetMap의 `man_made=breakwater|pier|groyne` 선형(way) 전체를 한국 범위에서 뽑았습니다.

- **2,765개 way**, 총 길이 약 **850.7 km**. 종류: `pier` 1,793 · `breakwater` 889 · `groyne` 83.
  이름이 붙은 것은 85개입니다. 범위는 경도 124.618~131.868, 위도 33.122~38.500(독도 포함).
- `osm_kr_breakwaters_piers.geojson`: `LineString` FeatureCollection. 속성은 `osm_id`,
  `osm_type`(`way`), `man_made`, `name`, `node_count`, `seamark`(있을 때), `coord_source`.
- `osm_kr_breakwaters_piers_points.csv`: 같은 구조물의 대표점. `lat`·`lon`은 선형의
  **길이 가중 중점**(양 끝의 산술 평균이 아니라 선을 따라 절반 지점)입니다. 그 밖에
  `length_m`, `node_count`, `coord_source`.
- 출처 표기: 데이터는 © OpenStreetMap contributors, **ODbL 1.0**입니다. 지도를 그리거나
  앱에 넣을 때 `© OpenStreetMap contributors`를 반드시 표시해야 하며, 가공본을 배포할 때도
  같은 라이선스를 따라야 합니다.

### 왜 Overpass가 아니라 추출본인가

계획은 Overpass API 호출이었지만, 공용 Overpass 인스턴스가 이 작업 환경에서 쓸 수 없었습니다
(`overpass-api.de`는 IP 차단 응답, `kumi.systems`·`private.coffee`·`monicz.dev`는 데이터베이스
오류, `openstreetmap.fr`는 화이트리스트 전용, `osm.jp`는 응답 없음). 대신 **Geofabrik의
`south-korea-latest.osm.pbf`(2026-12-15 02:11 GMT 생성)** 를 내려받아 `pyosmium`으로 같은
조건(`man_made in (breakwater, pier, groyne)`, way)을 걸러 만들었습니다. 같은 날짜의 OSM
데이터이므로 결과는 같고, `coord_source`에는 Overpass 대신 실제 경로인
`osm_extract_20261215`를 적었습니다. 어항 이름 매칭(2단계)과 리 중심(3단계)도 같은 추출본의
지물을 썼습니다.

## 라이선스

- 공공데이터포털 3종(갯바위낚시포인트·어항·통영시 방파제)은 모두 **이용허락범위 제한 없음**,
  무료입니다. 출처는 위 표의 링크와 같습니다.
- OSM에서 만든 두 파일은 **ODbL 1.0**이며 © OpenStreetMap contributors 표기가 필요합니다.
