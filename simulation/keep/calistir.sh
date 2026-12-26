#!/usr/bin/env bash
# WSLA-Kal, A4 ve birleşimi. Proje kökünden:
#   wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/kal/calistir.sh [derle|deneme|kisa|dalga1|seri]
set -euo pipefail
if [[ ${1:-} != --ortam ]]; then
    export V2X_PROJECT=$(cd "$(dirname "$0")/../.." && pwd)
    export KAL_EYLEM=${1:-derle}
    [[ $KAL_EYLEM == derle || $KAL_EYLEM == deneme || $KAL_EYLEM == kisa || $KAL_EYLEM == dalga1 || $KAL_EYLEM == seri ]]
    source "$HOME/.venv/bin/activate"
    source "$HOME/.nix-profile/etc/profile.d/nix.sh"
    cd "$HOME/v2x"
    envfile=/nix/store/56p4h79d489k1rpk9vklcvf1ndyb2xl6-omnetpp-5.5.1+inet-3.6.6+veins-5.2+opencv2x_veins-1.4.1-env
    nix print-dev-env --offline "$envfile" | sed 's|simulasyon/seri/baslat.sh|simulasyon/kal/calistir.sh|g' | bash
    exit
fi
cd "$V2X_PROJECT"
exec 9>/tmp/cv2x-hibrit.lock
if ! flock -n 9; then
    echo "simulasyon/hibrit çalışıyor"
    exit 1
fi
flock -u 9

export V2X_DIZI="$V2X_PROJECT/sonuclar/hibrit/kal"
mkdir -p "$V2X_DIZI"
exec 8>/tmp/cv2x-kal.lock
flock -n 8 || { echo "Kal zaten çalışıyor"; exit 1; }

h=simulasyon/hibrit
k=simulasyon/guc-kontrolu/kisa
w=simulasyon/kal
sig=$(cat "$w/model.py" "$w/Kal.h" "$w/BantHarita.h" "$h/model.py" "$h/Hibrit.h" "$k/model.py" "$k/power_link.h" "$k/short_radio.h" \
      simulasyon/guc-kontrolu/pilot_model.py simulasyon/adim5/model.py simulasyon/eslenmis-uretim/model.py | sha256sum | cut -c1-16)
export V2X_MODEL="$HOME/.cache/cv2x-kal/$sig/model"
export SUMO_HOME="$SUMO_ROOT/share/sumo"
base=$(dirname "$V2X_MODEL")
mkdir -p "$base"
if [[ ! -f "$base/built" ]]; then
    stage=$(mktemp -d "$base/build.XXXXXXXX")
    cp -a "$OPENCV2X_VEINS_ROOT" "$stage/model"
    python3 simulasyon/adim5/model.py "$stage/model"
    python3 simulasyon/guc-kontrolu/pilot_model.py "$stage/model"
    python3 "$k/model.py" "$stage/model"
    python3 "$h/model.py" "$stage/model"
    python3 "$w/model.py" "$stage/model"
    make -C "$stage/model/src" -j8 MODE=release > "$V2X_DIZI/derleme.log" 2>&1 || { tail -40 "$V2X_DIZI/derleme.log"; exit 1; }
    mv "$stage/model" "$V2X_MODEL"
    rm -rf "$stage"
    touch "$base/built"
fi
echo "Model: $V2X_MODEL"
if [[ $KAL_EYLEM != derle ]]; then
    python3 -u "$w/yonet.py" "$KAL_EYLEM"
fi
