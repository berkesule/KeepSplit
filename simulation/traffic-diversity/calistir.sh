#!/usr/bin/env bash
# Trafik çeşitliliği deneyi. Proje kökünden: wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/trafik-cesit/calistir.sh kuru|kapi|hepsi
# Derleme yapmaz; ana serinin hazır derlemesini kullanır.
set -euo pipefail
if [[ ${1:-} != --ortam ]]; then
    export V2X_PROJECT=$(cd "$(dirname "$0")/../.." && pwd)
    export TC_EYLEM=${1:-kuru}
    [[ $TC_EYLEM == kuru || $TC_EYLEM == kapi || $TC_EYLEM == hepsi ]]
    source "$HOME/.venv/bin/activate"
    source "$HOME/.nix-profile/etc/profile.d/nix.sh"
    cd "$HOME/v2x"
    envfile=/nix/store/56p4h79d489k1rpk9vklcvf1ndyb2xl6-omnetpp-5.5.1+inet-3.6.6+veins-5.2+opencv2x_veins-1.4.1-env
    nix print-dev-env --offline "$envfile" | sed 's|simulasyon/seri/baslat.sh|simulasyon/trafik-cesit/calistir.sh|g' | bash
    exit
fi
cd "$V2X_PROJECT"
exec 9>/tmp/cv2x-hibrit.lock
flock -n 9 || { echo "simulasyon/hibrit çalışıyor"; exit 1; }
flock -u 9
exec 8>/tmp/cv2x-kal.lock
flock -n 8 || { echo "Kal zaten çalışıyor"; exit 1; }
export V2X_DIZI="$V2X_PROJECT/sonuclar/hibrit/trafik-cesit"
export V2X_MODEL="$HOME/.cache/cv2x-kal/46320412eb948074/model"
export SUMO_HOME="$SUMO_ROOT/share/sumo"
[[ -f "$(dirname "$V2X_MODEL")/built" ]] || { echo "Hazır derleme bulunamadı"; exit 1; }
mkdir -p "$V2X_DIZI"
python3 -u simulasyon/trafik-cesit/yonet.py "$TC_EYLEM"
