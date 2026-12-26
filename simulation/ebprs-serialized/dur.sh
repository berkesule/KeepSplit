#!/usr/bin/env bash
# Yalnız bu kontrolü durdurur. Biten koşular kalır; yeniden başlatınca kalanlar koşulur.
pgrep -f simulasyon/rakip/yonet.py > /dev/null || { echo "Bu kontrol çalışmıyor."; exit 0; }
pkill -TERM -f simulasyon/rakip/yonet.py
sleep 20
pkill -TERM -f simulasyon/rakip/isci.py
pkill -TERM -f veins_launchd; pkill -TERM -x sumo
sleep 3
echo "kalan:"; pgrep -af "run_lte|opp_run|veins_launchd|sumo|rakip" | grep -v dur.sh
sync
