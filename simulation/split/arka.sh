#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/cift/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/cift
setsid nohup bash simulasyon/cift/calistir.sh hepsi >> sonuclar/hibrit/cift/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "cift/(calistir|yonet)" | head -3
