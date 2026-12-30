# 바다흐름지도 서버 (라즈베리파이 5)

앱은 키 없이 이 서버에 묻고, 서버가 키를 붙여 원본에서 받아 저장해 둔다.
앱은 `index.html`의 `SERVER_DEF` 주소로 이 서버에 묻는다.

## 설치 (파이에서)
```sh
git clone --depth 1 https://github.com/eastman0407/FishMap.git
cd FishMap/server
python3 -m unittest -v test_server
sudo sh install.sh
sudo nano /etc/fishmap/keys.env      # 키는 여기에만. 채팅·GitHub에 붙여넣지 않는다
sudo systemctl restart fishmap
curl http://127.0.0.1:8080/healthz   # 키가 true 인지 확인
```
저장소 복제 때 LFS(DB/) 파일은 필요 없다. `GIT_LFS_SKIP_SMUDGE=1`을 앞에 붙이면 건너뛴다.

## 밖에서 접속 (Tailscale Funnel)
```sh
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up                    # 화면에 나온 주소로 로그인
sudo tailscale funnel --bg 8080      # 처음이면 Funnel·HTTPS를 켜라는 링크가 나온다
tailscale funnel status              # https://<기기이름>.<이름>.ts.net 주소 확인
```
휴대폰 와이파이를 끄고 `https://…ts.net/healthz`가 열리면 성공. 끄기: `sudo tailscale funnel reset`.

## 경로
| 서버 경로 | 원본 |
|---|---|
| `/data/<서비스>/<기능>` | `apis.data.go.kr/<서비스>/<기능>` |
| `/nifs?id=risaList` | 수산과학원 |
| `/vworld/address`, `/vworld/search` | 브이월드 주소·검색 (저장 안 함) |
| `/ocean/point?lat=&lon=` | NOAA GFS 바람·돌풍(0.25°), GFS-Wave 파도·너울(0.16°) 10일. 가까운 바다 칸 값 |
| `/ocean/wind` | 같은 바람을 한반도 격자로 (바람 지도) |

`/ocean/`은 키가 필요 없다. `ocean.py`가 30분마다 새 회차를 확인해 `/var/lib/fishmap/ocean.json` 하나에 저장한다(한 회차 약 20분, 요청 사이 10초).

인자는 앱이 쓰는 것만 받는다. 앱이 붙인 `serviceKey`·`key`는 버린다.

## 미리 받기 (`/etc/fishmap/prefetch.json`)
- `areas`: `[서, 남, 동, 북]` 목록. 기본값은 **예시 구역**(사천·남해 일대)이니 자주 가는 곳으로 바꾼다.
- `tide_stations`, `current_stations`: 관측소 코드 목록.
- ROMS는 0.1° 칸마다 여러 쪽이다. 칸당 7쪽이라 가정하면 기본 구역 6칸 × 7 × 하루 약 4~5번 ≈ 200회.
  실제 쪽수는 켜 보고 확인한다. 포털 계정의 하루 한도보다 `DAILY_MAX`(기본 8000)를 낮게 둔다.

## 알아둘 것
- 키는 `/etc/fishmap/keys.env`(관리자만 읽음). 로그에는 요청 좌표·검색어를 남기지 않는다.
- 하루 호출 수는 저장되어 다시 켜도 이어 센다(재시도 포함). 원본 장애 때 너무 오래된 저장본은 내주지 않는다.
- 주소를 아는 사람은 누구나 부를 수 있다. 접속자별 횟수 제한과 하루 한도로 막는 수준이다.
- 상태: `systemctl status fishmap` · `journalctl -u fishmap -f`
