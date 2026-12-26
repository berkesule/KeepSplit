pkill -TERM -f simulasyon/kal/yonet.py
sleep 1
pkill -TERM -f simulasyon/kal/isci.py
sleep 1
pkill -TERM -x run_lte; pkill -TERM -f veins_launchd; pkill -TERM -x sumo
sleep 2
pkill -KILL -f veins_launchd; pkill -KILL -f 'sumo -c highway'; pkill -KILL opp_run
sleep 1
echo "kalan:"; pgrep -af "run_lte|veins_launchd|sumo|kal/isci|kal/yonet" | grep -v dur.sh
sync
