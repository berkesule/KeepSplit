#!/usr/bin/env bash
# Yalnız bu deneyi durdurur. Biten koşular kalır; yeniden başlatınca kalanlar koşulur.
pgrep -f simulasyon/kismi/yonet.py > /dev/null || { echo "Bu deney çalışmıyor."; exit 0; }
pkill -TERM -f simulasyon/kismi/yonet.py
sleep 20
pkill -TERM -f simulasyon/kismi/isci.py
pkill -TERM -f veins_launchd; pkill -TERM -x sumo
sleep 3
echo "kalan:"; pgrep -af "run_lte|opp_run|veins_launchd|sumo|kismi" | grep -v dur.sh
sync
