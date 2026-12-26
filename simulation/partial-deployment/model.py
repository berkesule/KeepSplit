"""Kısmi yaygınlık katmanı. Sıra: hibrit -> kal -> dcc-guc -> cift -> rakip -> bu dosya. Eski dosyalar değişmez.
CV2X_KARMA tanımsızken davranış ve kayıt aynıdır (teknik kontrol rakip kaydıyla satır satır karşılaştırır).
Ön plan: belgeler/KISMI-YAYGINLIK-ON-PLAN.md"""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) / "src"
for f in ("Karma.h", "KarmaCekirdek.h"):
    shutil.copy2(HERE / f, src / f)
APP = "apps/mode4App/Mode4App.cc"


def duzelt(rel, old, new):
    p = src / rel
    s = p.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{rel}: hedef metin {s.count(old)} kez bulundu: {old[:70]!r}")
    p.write_text(s.replace(old, new, 1))


# 1. Kol: donanımsız araç, kolun ne olduğundan bağımsız olarak S gibi davranır
duzelt("Hibrit.h", "#include <omnetpp.h>\n", "#include <omnetpp.h>\n#include \"Karma.h\"\n")
duzelt("Hibrit.h", "inline HKol hKol() {", "inline HKol hKolTaban() {")
duzelt("Hibrit.h", "    return kol;\n}\n", "    return kol;\n}\ninline HKol hKol() {const HKol k = hKolTaban(); return k != HKol::S && !kSimdi() ? HKol::S : k;}\n")
duzelt("Hibrit.h", "static const bool aktif=hKol()==HKol::D;", "static const bool aktif=hKolTaban()==HKol::D;")
duzelt("Tel.h", "static const bool v = hKol() == HKol::EB;", "static const bool v = hKolTaban() == HKol::EB;")

# 2. Keep, T2 ve A4 eşikleri, Split: yalnız donanımlı araçta
duzelt("Kal.h", 'inline int hT2Kes() {static const int v = 100 - int(hOrtam("CV2X_T2", 100)); return v;}',
       'inline int hT2Kes() {static const int v = 100 - int(hOrtam("CV2X_T2", 100)); return kSimdi() ? v : 0;}')
duzelt("Kal.h", 'inline int hCekilis() {static const int v = int(hOrtam("CV2X_CEKILIS", 1)); return v;}',
       'inline int hCekilis() {static const int v = int(hOrtam("CV2X_CEKILIS", 1)); return kSimdi() ? v : 1;}')
duzelt("Kal.h", 'inline double hKal() {static const double v = hOrtam("CV2X_KAL", 0); return v;}',
       'inline double hKal() {static const double v = hOrtam("CV2X_KAL", 0); return kSimdi() ? v : 0;}')
duzelt("Cift.h", 'inline bool hCift() {static const bool v = hOrtam("CV2X_CIFT", 0) > 0; return v;}',
       'inline bool hCift() {static const bool v = hOrtam("CV2X_CIFT", 0) > 0; return v && kSimdi();}')

# 3. Alan: donanımsız araç sıfır gönderir; alıcı sıfır alanı ve donanımsızsa her alanı yok sayar
duzelt("Tel.h", "inline tel::Alan tGonder(int me, long now) {\n", "inline tel::Alan tGonder(int me, long now) {\n    if (!kDonanimli(me)) return tel::Alan{};\n")
duzelt("Tel.h", "    t.dilim.erase(it);\n",
       "    t.dilim.erase(it);\n    if (!kDonanimli(me) || std::all_of(x.begin(), x.end(), [](uint8_t b) {return b == 0;})) return;\n")

# 4. Kayıt: araç uygulama katmanı kurulurken (SUMO adı ve tohum o anda belli), bayrak soran ilk satırdan (hAcikAta, hAnten) önce.
#    19 Aralık teknik kontrolü: kayıt PLAN'ın hemen önündeyken hAnten() kayıtsız araçta sorulup hata fırlattı.
duzelt(APP, "            {\n                const auto etiket=hAcikAta(nodeId_,id,seed);\n",
       "            if (kKarma()) olcum(\"KARMA\") << nodeId_ << '\\t' << id << '\\t' << kKaydet(getParentModule()->getId(), nodeId_, id, seed) << '\\n';\n"
       "            {\n                const auto etiket=hAcikAta(nodeId_,id,seed);\n")
duzelt("Olcum.h", 'std::strcmp(olay,"AWAR2")', 'std::strcmp(olay,"AWAR2") && std::strcmp(olay,"KARMA")')
print("Kısmi yaygınlık yaması uygulandı.")
