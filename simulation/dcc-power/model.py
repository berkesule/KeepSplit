"""DCC + güç katmanı. Sıra: hibrit -> kal -> makale1-ek (DCC kayıtları) -> bu dosya. Hiçbir eski dosya değişmez."""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) / "src"

# 1. makale1-ek yaması kal'dan önce yazıldı. İkisi de Olcum.h içindeki aynı satırı genişletiyor; yalnız o satırın aranan hâli güncellenir.
ek = (HERE.parent / "makale1-ek/model.py").read_text(encoding="utf-8")
for eski, yeni in ((r"""'std::strcmp(olay,"HUYG")) return skip;',""", r"""'std::strcmp(olay,"DORTLU")) return skip;',"""),
                   (r"""'std::strcmp(olay,"HUYG") && std::strcmp(olay,"APP")""", r"""'std::strcmp(olay,"DORTLU") && std::strcmp(olay,"GUC") && std::strcmp(olay,"APP")""")):
    if ek.count(eski) != 1:
        raise ValueError(f"makale1-ek/model.py beklenen biçimde değil: {ek.count(eski)}")
    ek = ek.replace(eski, yeni)
exec(compile(ek, "makale1-ek/model.py (uyarlanmış)", "exec"))

# 2. güç
shutil.copy2(HERE / "Guc.h", src / "Guc.h")


def duzelt(rel, old, new):
    p = src / rel
    s = p.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{rel}: hedef metin {s.count(old)} kez bulundu: {old[:70]!r}")
    p.write_text(s.replace(old, new, 1))


P = "stack/phy/layer/LtePhyVUeMode4.cc"
duzelt("Olcum.h", '#include "ShortStudy.h"', '#include "ShortStudy.h"\n#include "Guc.h"')
duzelt(P, '    if (std::getenv("CV2X_CBR_ETSI")) cbrValue = cbrEtsi;\n', r'''    if (std::getenv("CV2X_CBR_ETSI")) cbrValue = cbrEtsi;
    if (gGuc()) {
        auto& g = gArac(nodeId_);
        g.olc(cbrEtsi, NOW.inUnit(SIMTIME_MS));
        shortVehicle(nodeId_).control.power = g.dbm();
        olcum("GUC") << nodeId_ << '\t' << getCoord().x << '\t' << g.duz << '\t' << g.ortak << '\t' << g.guc << '\t' << g.duyulan.size() << '\n';
    }
''')
# Bildirilen değer yayın anında donar.
duzelt(P, "    if (measureDelivery() || shortUnit()) d2dTxPower_=shortVehicle(nodeId_).control.power;\n",
       "    if (measureDelivery() || shortUnit()) d2dTxPower_=shortVehicle(nodeId_).control.power;\n"
       "    if (gGuc() && lteInfo->getFrameType() != SCIPKT) {auto& g = gArac(nodeId_); g.yayilan = std::max(0.0, g.duz);}\n")
# Eski güç deneyinin seçim anında 23 dBm'e döndüren kuralı kapatılır.
duzelt("stack/mac/layer/LteMacVUeMode4.cc", "    if (shortUnit() || measureDelivery()) self.control.select(", "    if (!gGuc() && (shortUnit() || measureDelivery())) self.control.select(")
duzelt("CamOlcum.inc", "    if (!hAnten()) hToplamaEkle(", "    if (gGuc()) gArac(nodeId_).duyulan[cam.getCamSource()] = {long(simTime().inUnit(SIMTIME_MS)), gArac(cam.getCamSource()).yayilan};\n    if (!hAnten()) hToplamaEkle(")
print("DCC + güç yaması uygulandı.")
