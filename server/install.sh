#!/bin/sh
# 라즈베리파이에서: sudo sh install.sh   (다시 돌려도 키·미리받기 설정은 안 덮는다)
set -eu
cd "$(dirname "$0")"
install -d /opt/fishmap /etc/fishmap
install -m 644 fishmap_server.py ocean.py /opt/fishmap/
[ -f /etc/fishmap/keys.env ] || install -m 600 keys.env.example /etc/fishmap/keys.env
[ -f /etc/fishmap/prefetch.json ] || install -m 644 prefetch.json /etc/fishmap/
install -m 644 fishmap.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable fishmap
systemctl restart fishmap
echo "설치 끝. 키: sudo nano /etc/fishmap/keys.env → sudo systemctl restart fishmap"
echo "확인: curl http://127.0.0.1:8080/healthz"
