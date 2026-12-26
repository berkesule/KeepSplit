#!/usr/bin/env bash
# calistir.sh derle'den sonra: derlenmiş kaynak üzerinde birim ve durağan testler. Simülasyon açmaz.
set -euo pipefail
cd "$(dirname "$0")/../../.."
MODEL=${1:-$(ls -td "$HOME"/.cache/cv2x-rakip/*/model | head -1)}
ORTAM=$(ls -d /nix/store/56p4h79d489k1rpk9vklcvf1ndyb2xl6-*-env)
source "$HOME/.nix-profile/etc/profile.d/nix.sh"
G=$(mktemp -d)
cat > "$G/d.sh" <<S
set -e
g++ -std=c++14 -O1 -w -I "$MODEL/src" -I "\$OMNETPP_ROOT/include" simulasyon/rakip/sinama/alici.cpp -L "\$OMNETPP_ROOT/lib" -loppsim -loppcommon -loppnedxml -Wl,-rpath,"\$OMNETPP_ROOT/lib" -o "$G/alici"
g++ -std=c++14 -O1 -w -I "$MODEL/src" -I "\$OMNETPP_ROOT/include" simulasyon/rakip/sinama/kayit.cpp -L "\$OMNETPP_ROOT/lib" -loppsim -loppcommon -loppnedxml -Wl,-rpath,"\$OMNETPP_ROOT/lib" -o "$G/kayit"
S
(cd "$HOME/v2x" && nix print-dev-env --offline "$ORTAM") > "$G/env.sh" 2>/dev/null || true
echo "MODEL $MODEL"
{ sed '/baslat.sh/d;/^ *exec /d' "$G/env.sh"; echo "cd '$PWD'"; cat "$G/d.sh"; } > "$G/hepsi.sh"
bash "$G/hepsi.sh" 2>&1 | tail -15
for k in "WSLA" "EB"; do CV2X_HIBRIT_KOL=$k CV2X_TEL=1 "$G/alici"; done
CV2X_HIBRIT_KOL=WSLA CV2X_TEL=1 CV2X_GUC=1 "$G/alici"
if CV2X_HIBRIT_KOL=EB "$G/alici" > /dev/null 2>&1; then echo "HATA: EB, CV2X_TEL olmadan çalıştı"; exit 1; else echo "EB, paket profili olmadan reddediliyor"; fi
python3 simulasyon/rakip/sinama/duragan.py "$MODEL/src"
python3 simulasyon/rakip/sinama/denetim_sina.py "$G/kayit"
rm -rf "$G"
