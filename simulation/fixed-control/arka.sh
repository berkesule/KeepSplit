#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/kal-kontrol/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/kal-kontrol
setsid nohup bash simulasyon/kal-kontrol/calistir.sh hepsi >> sonuclar/hibrit/kal-kontrol/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "kal-kontrol/(calistir|yonet)" | head -3
