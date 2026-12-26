#!/usr/bin/env bash
# Hibrit kaynak seçimi ve anten sağlığı dizisi. Proje kökünden:
#   wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/hibrit/calistir.sh [derle|duman|teknik|anten|teslim|tum|esik732|esik-teslim]
set -euo pipefail
if [[ ${1:-} != --ortam ]]; then
    export V2X_PROJECT=$(cd "$(dirname "$0")/../.." && pwd)
    export HIBRIT_EYLEM=${1:-tum}
    [[ $HIBRIT_EYLEM == derle || $HIBRIT_EYLEM == duman || $HIBRIT_EYLEM == teknik || $HIBRIT_EYLEM == anten || $HIBRIT_EYLEM == teslim || $HIBRIT_EYLEM == tum || $HIBRIT_EYLEM == esik732 || $HIBRIT_EYLEM == esik-teslim ]]
    source "$HOME/.venv/bin/activate"
    source "$HOME/.nix-profile/etc/profile.d/nix.sh"
    cd "$HOME/v2x"
    envfile=/nix/store/56p4h79d489k1rpk9vklcvf1ndyb2xl6-omnetpp-5.5.1+inet-3.6.6+veins-5.2+opencv2x_veins-1.4.1-env
    nix print-dev-env --offline "$envfile" | sed 's|simulasyon/seri/baslat.sh|simulasyon/hibrit/calistir.sh|g' | bash
    exit
fi
cd "$V2X_PROJECT"
h=simulasyon/hibrit
k=simulasyon/guc-kontrolu/kisa
if [[ $HIBRIT_EYLEM == esik732 || $HIBRIT_EYLEM == esik-teslim ]]; then
    # Ek 7: −110 dBm PSSCH-RSRP eşiğiyle ayrı dizi (732 kontrolü ve araştırma serisi).
    export V2X_DIZI="$V2X_PROJECT/sonuclar/hibrit/dizi-2"
    export CV2X_RSRP_ESIK_DBM=-110
else
    export V2X_DIZI="$V2X_PROJECT/sonuclar/hibrit/dizi-1"
    unset CV2X_RSRP_ESIK_DBM
fi
mkdir -p "$V2X_DIZI"
exec 8>/tmp/cv2x-hibrit.lock
flock -n 8 || { echo "Hibrit dizisi zaten çalışıyor"; exit 1; }
sig=$(cat "$h/model.py" "$h/Hibrit.h" "$k/model.py" "$k/power_link.h" "$k/short_radio.h" \
      simulasyon/guc-kontrolu/pilot_model.py simulasyon/adim5/model.py simulasyon/eslenmis-uretim/model.py | sha256sum | cut -c1-16)
export V2X_MODEL="$HOME/.cache/cv2x-hibrit/$sig/model"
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
    make -C "$stage/model/src" -j8 MODE=release > "$V2X_DIZI/derleme.log" 2>&1 || { tail -40 "$V2X_DIZI/derleme.log"; exit 1; }
    mv "$stage/model" "$V2X_MODEL"
    rm -rf "$stage"
    touch "$base/built"
fi
echo "Model: $V2X_MODEL"
if [[ $HIBRIT_EYLEM == duman ]]; then
    python3 -u "$h/duman.py"
elif [[ $HIBRIT_EYLEM != derle ]]; then
    python3 -u "$h/yonet.py" "$HIBRIT_EYLEM"
fi
