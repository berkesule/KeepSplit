#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/trafik-cesit/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/trafik-cesit
setsid nohup bash simulasyon/trafik-cesit/calistir.sh hepsi >> sonuclar/hibrit/trafik-cesit/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "trafik-cesit/(calistir|yonet)" | head -3
