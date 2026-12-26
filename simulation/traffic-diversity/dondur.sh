#!/usr/bin/env bash
# Deneyi kapatmadan dondurur (STOP) veya sürdürür (CONT). Yalnız bu deneyin süreç ağacına dokunur. Kullanım: dondur.sh dur|devam
[[ $1 == dur ]] && S=STOP || S=CONT
kok=$(pgrep -f "simulasyon/trafik-cesit/yonet.py" | head -1); [[ $kok ]] || { echo "Bu deney çalışmıyor."; exit 1; }
agac() { echo $1; for c in $(pgrep -P $1); do agac $c; done; }
l=$(agac $kok); kill -$S $l; sleep 1
ps -o stat=,comm= -p $(echo $l | tr ' ' ',') | sort | uniq -c
