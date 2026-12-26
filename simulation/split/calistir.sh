#!/usr/bin/env bash
# Çift ayırma, tam simülatör. Proje kökünden: wsl -d CV2X-Mode4 --cd "$PWD" -- bash simulasyon/cift/calistir.sh derle|kuru|kapi|hepsi
set -euo pipefail
if [[ ${1:-} != --ortam ]]; then
    export V2X_PROJECT=$(cd "$(dirname "$0")/../.." && pwd)
    export CF_EYLEM=${1:-derle}
    [[ $CF_EYLEM == derle || $CF_EYLEM == kuru || $CF_EYLEM == kapi || $CF_EYLEM == hepsi ]]
    source "$HOME/.venv/bin/activate"
    source "$HOME/.nix-profile/etc/profile.d/nix.sh"
    cd "$HOME/v2x"
    envfile=/nix/store/56p4h79d489k1rpk9vklcvf1ndyb2xl6-omnetpp-5.5.1+inet-3.6.6+veins-5.2+opencv2x_veins-1.4.1-env
    nix print-dev-env --offline "$envfile" | sed 's|simulasyon/seri/baslat.sh|simulasyon/cift/calistir.sh|g' | bash
    exit
fi
cd "$V2X_PROJECT"
for kilit in /tmp/cv2x-hibrit.lock /tmp/cv2x-makale1-ek.lock; do
    exec 9>"$kilit"
    flock -n 9 || { echo "Başka bir seri çalışıyor ($kilit)"; exit 1; }
    flock -u 9
done
exec 8>/tmp/cv2x-kal.lock
flock -n 8 || { echo "Başka bir deney çalışıyor"; exit 1; }
export V2X_DIZI="$V2X_PROJECT/sonuclar/hibrit/cift"
mkdir -p "$V2X_DIZI"
h=simulasyon/hibrit; k=simulasyon/guc-kontrolu/kisa; w=simulasyon/kal; e=simulasyon/makale1-ek; g=simulasyon/dcc-guc; f=simulasyon/cift
sig=$(cat "$f/model.py" "$f/Cift.h" "$g/model.py" "$g/Guc.h" "$e/model.py" "$w/model.py" "$w/Kal.h" "$w/BantHarita.h" "$h/model.py" "$h/Hibrit.h" "$k/model.py" "$k/power_link.h" "$k/short_radio.h" \
      simulasyon/guc-kontrolu/pilot_model.py simulasyon/adim5/model.py simulasyon/eslenmis-uretim/model.py | sha256sum | cut -c1-16)
export V2X_MODEL="$HOME/.cache/cv2x-cift/$sig/model"
export SUMO_HOME="$SUMO_ROOT/share/sumo"
base=$(dirname "$V2X_MODEL")
mkdir -p "$base"
if [[ ! -f "$base/built" ]]; then
    stage=$(mktemp -d "$base/build.XXXXXXXX")
    cp -a "$OPENCV2X_VEINS_ROOT" "$stage/model"
    for m in simulasyon/adim5/model.py simulasyon/guc-kontrolu/pilot_model.py "$k/model.py" "$h/model.py" "$w/model.py" "$g/model.py" "$f/model.py"; do python3 "$m" "$stage/model"; done
    make -C "$stage/model/src" -j8 MODE=release > "$V2X_DIZI/derleme.log" 2>&1 || { grep -n "error" "$V2X_DIZI/derleme.log" | head -20; exit 1; }
    mv "$stage/model" "$V2X_MODEL"
    rm -rf "$stage"
    touch "$base/built"
fi
echo "Model: $V2X_MODEL"
[[ $CF_EYLEM == derle ]] || python3 -u "$f/yonet.py" "$CF_EYLEM"
