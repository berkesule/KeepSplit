#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır. Günlük: sonuclar/hibrit/dcc-guc/arka.log, durum: DURUM.md
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/dcc-guc
setsid nohup bash simulasyon/dcc-guc/calistir.sh hepsi >> sonuclar/hibrit/dcc-guc/arka.log 2>&1 < /dev/null &
sleep 4
pgrep -af "dcc-guc/(calistir|yonet)" | head -3
