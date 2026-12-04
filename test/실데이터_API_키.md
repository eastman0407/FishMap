# 실 공공데이터 API 테스트 키 (ROMS·조석·조류예보)

실 API(국립해양조사원 ROMS·조석 고저조·조류예보 시계열)를 직접 호출해 검증할 때 쓰는 공공데이터포털 **일반 인증키(Decoding)**.

## ⚠️ 저장소가 공개(public)다 — 키를 커밋하지 말 것
키를 저장소에 커밋하면 인터넷에 즉시 공개되고, 하루 1만 건 쿼터가 외부에 소진되어 실제 앱 사용자 데이터가 끊길 수 있다.
그래서 키는 **`test/.datakey` 파일(gitignore 처리됨)에만** 둔다. 이 파일은 로컬/컨테이너에만 있고 git에 안 올라간다.

## 키 두는 곳
- `test/.datakey` — 한 줄에 Decoding 키. (이미 세팅돼 있으면 그대로 사용.)
- 새 컨테이너·새 세션에선 이 파일이 없을 수 있다(ephemeral) → 사용자에게 다시 받아 같은 경로에 넣는다.

## 쓰는 법
**셸:**
```bash
K=$(cat test/.datakey)
curl -s "https://apis.data.go.kr/1192136/roms/GetRomsApiService?serviceKey=$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))' "$K")&type=json&numOfRows=300&pageNo=1&ymin=34.97&ymax=34.99&xmin=127.99&xmax=128.01"
```
**node:**
```js
const KEY = require('./tools/realkey.js')();   // test/.datakey 읽음, 없으면 친절한 오류
```

## 주요 엔드포인트 (serviceKey는 URL 인코딩해서 붙임)
| 용도 | URL | 핵심 파라미터 |
|---|---|---|
| ROMS 격자 유향·유속 | `.../1192136/roms/GetRomsApiService` | `ymin/ymax/xmin/xmax`(bbox), `numOfRows`, `pageNo` → `predcDt,lat,lot,crdir,crsp,wtem` |
| 조석 고·저조 | `.../1192136/tideFcstHghLw/GetTideFcstHghLwApiService` | `obsCode`(예 SO_0710 봉우항), `reqDate`(YYYYMMDD) → `predcDt,predcTdlvVl,extrSe`(1·3=만조,2·4=간조) |
| 조류예보 시계열 | `.../1192136/crntFcstTime/GetCrntFcstTimeApiService` | `obsCode`, `reqDate`, `min=60` |

- `crdir`는 나침반 방위(0=N,90=E), 물이 **흘러가는 방향**. 앱 변환: `vE=sin(crdir), vN=cos(crdir)`.
- ROMS 격자는 예보 회차가 하루 단위로 굴러감 → 과거 시각은 빠지고 다음날부터 나올 수 있다(위상 분석은 아무 날이나 만조·간조 기준으로 맞추면 됨).

## 보안 사고 시
키가 샜다고 판단되면 공공데이터포털에서 **재발급(폐기)** 후 `test/.datakey`만 교체. 코드·커밋 수정 불필요.
