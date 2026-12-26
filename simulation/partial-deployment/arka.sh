#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/kismi/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/kismi
setsid nohup bash simulasyon/kismi/calistir.sh "${1:?kapi ya da seri}" >> sonuclar/hibrit/kismi/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "kismi/(calistir|yonet)" | head -3
