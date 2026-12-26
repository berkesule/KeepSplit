#!/usr/bin/env bash
# Yalnız bu kontrolü durdurur. Biten koşular kalır; yeniden başlatınca kalanlar koşulur.
pgrep -f simulasyon/trafik-cesit/yonet.py > /dev/null || { echo "Bu kontrol çalışmıyor."; exit 0; }
pkill -TERM -f simulasyon/trafik-cesit/yonet.py
sleep 20
pkill -TERM -f simulasyon/trafik-cesit/isci.py
pkill -TERM -f veins_launchd; pkill -TERM -x sumo
sleep 3
echo "kalan:"; pgrep -af "run_lte|opp_run|veins_launchd|sumo|trafik-cesit" | grep -v dur.sh
sync
