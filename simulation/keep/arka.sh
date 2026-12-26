#!/usr/bin/env bash
# Koşuyu pencereden bağımsız başlatır: arka.sh <kisa|dalga1|...>. Günlük: sonuclar/hibrit/kal/arka-<eylem>.log
cd "$(dirname "$0")/../.."
mkdir -p sonuclar/hibrit/kal
setsid nohup bash simulasyon/kal/calistir.sh "$1" >> "sonuclar/hibrit/kal/arka-$1.log" 2>&1 < /dev/null &
sleep 4
pgrep -af "kal/calistir|kal/yonet" | head -3
