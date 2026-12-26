# Codex 작업 지시: 라즈베리파이에 FishMap 서버 올리기

대상: `pi@kt-pi5` (SSH 접속됨). 코드는 다 되어 있다. **설치·점검·보고**가 네 일이다.

## 지켜야 할 것
- API 키·비밀번호·SSH 키는 읽어서 출력하지도, 보고에 적지도, GitHub에 올리지도 않는다.
- `server/` 코드를 파이에서 고치지 않는다. 문제가 있으면 보고한다.
- 공유기 포트 열기(포트 포워딩)는 하지 않는다.

## 순서
1. 파이 점검: OS, `python3 --version`(3.9 이상), 시각 동기(`timedatectl`), 남은 용량. 업데이트 후 `git` 설치.
2. 내려받기
   ```sh
   GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 -b claude/keen-clarke-1cbl9k https://github.com/eastman0407/FishMap.git
   cd FishMap/server && python3 -m unittest -v test_server
   ```
   시험이 하나라도 실패하면 멈추고 출력을 보고한다.
3. `sudo sh install.sh`
4. 키를 `/etc/fishmap/keys.env`에 넣는다: `DATA_KEY`(공공데이터), `NIFS_KEY`(수과원), `VWORLD_KEY`(브이월드).
   사용자가 너에게 키를 주면 네가 넣어도 된다(화면에 다시 출력하지 말고, 파일 권한 600 유지). 아니면 사용자가 `sudo nano`로 넣는다.
   `sudo systemctl restart fishmap` 뒤 `curl http://127.0.0.1:8080/healthz`에서 세 키가 `true`인지 확인한다.
5. 실제 원본 확인 (키 값 없이 서버에만 묻는다):
   ```sh
   curl -si 'http://127.0.0.1:8080/data/1192136/roms/GetRomsApiService?type=json&numOfRows=300&pageNo=1&ymin=34.9&ymax=35&xmin=128&xmax=128.1' | head -c 700
   ```
   `resultCode`, `totalCount`, `X-Cache`를 적고(클라우드에서는 8종 정상, 브이월드만 연결이 끊겼다 — 파이에서 `/vworld/address`도 확인해 적어라), 한 번 더 불러 `X-Cache: HIT`인지 본다.
6. Tailscale 설치 → `sudo tailscale up`(로그인 링크는 사용자에게) → `sudo tailscale funnel --bg 8080` → `tailscale funnel status`.
   휴대폰 와이파이를 끄고 `https://…ts.net/healthz`가 열리는지 사용자에게 확인받는다.
7. 재부팅 후 `systemctl is-active fishmap`, `tailscale funnel status`가 그대로인지 확인한다.
8. 켠 지 몇 분 뒤 `journalctl -u fishmap | tail`에서 `prefetch done=… failed=…`를 확인한다.

## 코드 검토도 해 줘
`server/fishmap_server.py`를 읽고 **반론**을 내라(고치지는 말고): 키 노출, 호출 한도 남용, 동시성, 틀린 자료를 내주는 경우.
GPT·Grok API 크레딧이 없어 다른 팀원의 검토를 못 받았다.

## 마지막 보고 (사용자가 Claude에게 붙여넣는다)
Funnel 주소(`https://…ts.net`) · 단계별 성공/실패 · ROMS의 `totalCount` · prefetch 줄 · 검토 지적.
