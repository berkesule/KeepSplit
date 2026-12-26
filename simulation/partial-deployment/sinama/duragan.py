"""Derlenen kaynakta kısmi yaygınlık yamasının durağan denetimi. Simülasyon açmaz.

    python -B -X utf8 simulasyon/kismi/sinama/duragan.py <model>/src
"""
import re
import sys
from pathlib import Path

S = Path(sys.argv[1])
oku = lambda p: (S / p).read_text()
hib, kal, cift, tel, olc, app = oku("Hibrit.h"), oku("Kal.h"), oku("Cift.h"), oku("Tel.h"), oku("Olcum.h"), oku("apps/mode4App/Mode4App.cc")
kayit = app[app.index("auto* mobility = check_and_cast<veins::VeinsInetMobility*>"):]
govde = lambda ad: tel[tel.index(f"inline {ad}"):tel.index("\n}\n", tel.index(f"inline {ad}"))]
d = {
    "Karma.h, hKol'den önce": hib.index('#include "Karma.h"') < hib.index("inline HKol hKolTaban()"),
    "hKol donanımsızda S döner": "inline HKol hKol() {const HKol k = hKolTaban(); return k != HKol::S && !kSimdi() ? HKol::S : k;}" in hib,
    "hKol tek tanım": len(re.findall(r"inline HKol hKol\(\)", hib)) == 1,
    "statik ilk değerler bağlamsız": "aktif=hKolTaban()==HKol::D" in hib and "hKolTaban() == HKol::EB" in tel,
    "Keep, T2, A4 eşikleri araç başına": all(x in kal for x in ("return kSimdi() ? v : 0;}", "return kSimdi() ? v : 1;}")) and kal.count("kSimdi()") == 3,
    "Split araç başına": "return v && kSimdi();}" in cift,
    "donanımsız gönderici boş alan": govde("tel::Alan tGonder(").count("if (!kDonanimli(me)) return tel::Alan{};") == 1,
    "alıcı: sıfır alan ve donanımsız alıcı yok sayılır": "if (!kDonanimli(me) || std::all_of(x.begin(), x.end(), [](uint8_t b) {return b == 0;})) return;" in govde("void tAl("),
    "boş alan denetimi dilim silindikten sonra": govde("void tAl(").index("t.dilim.erase(it);") < govde("void tAl(").index("kDonanimli(me)"),
    "araç, bayrak soran ilk satırdan önce kaydediliyor": app.count("kKaydet(") == 1 and kayit.index("kKaydet(") < kayit.index("hAcikAta(") < kayit.index("hAnten()") < kayit.index('olcum("PLAN")'),
    "KARMA kaydı yazılıyor": 'std::strcmp(olay,"KARMA")' in olc,
    "karma kapalıyken etkisiz": "if (!kKarma()) return true;" in oku("Karma.h") and oku("Karma.h").count("if (!kKarma()) return true;") == 2,
    "özet karıştırıcılı": "karistir(h) >> 11" in oku("KarmaCekirdek.h"),
}
for a, b in d.items():
    print("geçti" if b else "KALDI", "·", a)
sys.exit(not all(d.values()))
