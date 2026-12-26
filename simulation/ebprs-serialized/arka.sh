#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/rakip/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/rakip
setsid nohup bash simulasyon/rakip/calistir.sh "${1:?kapi ya da seri}" >> sonuclar/hibrit/rakip/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "rakip/(calistir|yonet)" | head -3
