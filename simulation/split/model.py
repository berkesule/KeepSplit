"""Çift ayırma katmanı. Sıra: hibrit -> kal -> dcc-guc -> bu dosya. Eski dosyalar değişmez."""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) / "src"
shutil.copy2(HERE / "Cift.h", src / "Cift.h")
PHY, MAC = "stack/phy/layer/LtePhyVUeMode4.cc", "stack/mac/layer/LteMacVUeMode4.cc"


def duzelt(rel, old, new):
    p = src / rel
    s = p.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{rel}: hedef metin {s.count(old)} kez bulundu: {old[:70]!r}")
    p.write_text(s.replace(old, new, 1))


duzelt("Olcum.h", '#include "Guc.h"', '#include "Guc.h"\n#include "Cift.h"')
duzelt("Olcum.h", 'std::strcmp(olay,"GUC")', 'std::strcmp(olay,"GUC") && std::strcmp(olay,"CIFT")')
duzelt("stack/phy/layer/LtePhyVUeMode4.h", "    KRisk hRisk(int k, int c, int L);",
       "    KRisk hRisk(int k, int c, int L);\n    std::vector<std::tuple<double, int, int, bool>> hTemizle(const std::vector<std::tuple<double, int, int, bool>>& v, int L, int& temiz);")
duzelt(PHY, "// A4 sıralaması: düşük değer temiz.", r'''// Öbür alt kanalında güçlü bir rezervasyon duyulmayan adaylar. Yeterince yoksa öbür alt kanalı en zayıf yarı.
std::vector<std::tuple<double, int, int, bool>> LtePhyVUeMode4::hTemizle(const std::vector<std::tuple<double, int, int, bool>>& v, int L, int& temiz) {
    Enter_Method_Silent();
    const double esik = hTemizEsik(nodeId_);
    std::vector<std::pair<double, int>> guc;
    std::vector<std::tuple<double, int, int, bool>> iyi;
    for (size_t i = 0; i < v.size(); ++i) {
        const int k = std::get<1>(v[i]), c = hObur(std::get<2>(v[i]));
        double dbm = -999;
        const long an = NOW.inUnit(SIMTIME_MS) + k - 101;
        if (k >= 1 && k <= 99 && an >= 0) {
            const int tz = translateIndex(100 - k);
            double lin = 0; bool rez = false;
            for (int x = c; x < c + L; ++x) {
                auto* sc = sensingWindow_[tz][x];
                if (sc->getSubframeTime().inUnit(SIMTIME_MS) != an) continue;
                if (sc->getReserved() && sc->getResourceReservationInterval() > 0) rez = true;
                if (sc->getAverageRSRP() != -std::numeric_limits<double>::infinity()) lin += dBmToLinear(sc->getAverageRSRP());
            }
            if (rez && lin > 0) dbm = linearToDBm(lin / L);
        }
        guc.emplace_back(dbm, int(i));
        if (dbm <= esik) iyi.push_back(v[i]);
    }
    temiz = iyi.size();
    if (temiz >= C_AZ || v.empty()) return iyi;
    std::stable_sort(guc.begin(), guc.end(), [](const std::pair<double, int>& a, const std::pair<double, int>& b) {return a.first < b.first;});
    iyi.clear();
    for (size_t i = 0; i < std::max<size_t>(1, v.size() / 2); ++i) iyi.push_back(v[guc[i].second]);
    return iyi;
}

// A4 sıralaması: düşük değer temiz.''')
# 1. Keep "kal" dediyse öbür alt kanalın raporlarına bak.
duzelt(MAC, "                        bool tut;\n", "                        bool tut;\n                        int es = 0, er = 0, ea = 0;\n")
duzelt(MAC, "                        } else tut = tutabilir && dblrand(1) < probResourceKeep_;\n", r'''                            if (hCift() && yeter && tut) {
                                for (int m = 1; m <= 2; ++m) {
                                    const long s = son - 100L * m;
                                    if (s < h.grantBasi || s >= nowMs) continue;
                                    const HToplam* q = hToplam(nodeId_, s);
                                    if (q) {er += q->rapor300[hObur(h.kanal)]; ea += q->ack300[hObur(h.kanal)];}
                                }
                                es = hEs(er, ea);
                                if (es) tut = false;
                            }
                        } else tut = tutabilir && dblrand(1) < probResourceKeep_;
''')
# 2. Yeni yer temiz adaylardan seçilir; taşınma için temiz aday azsa kalınır.
duzelt(MAC, "                            auto v = phy->hOnSecim(g);\n                            if (!v.empty()) {\n", r'''                            auto v = phy->hOnSecim(g);
                            bool kalsin = false;
                            if (hCift()) {
                                int temiz = 0; const size_t hepsi = v.size();
                                auto iyi = phy->hTemizle(v, p.L, temiz);
                                kalsin = es && temiz < (es == 1 ? C_AZ : C_COK);
                                v.swap(iyi);
                                olcum("CIFT") << nodeId_ << '\t' << son << '\t' << h.kanal << '\t' << er << '\t' << ea << '\t' << es << '\t' << temiz << '\t' << hepsi << '\t' << kalsin << '\n';
                            }
                            if (kalsin) {p.tut = true; p.n = son + 100; p.c = h.kanal; p.gecerli = true;}
                            else if (!v.empty()) {
''')
duzelt(MAC, "    int index = intuniform(0, CSRs.size()-1, 1);\n", r'''    if (hCift()) {
        int temiz = 0;
        auto iyi = check_and_cast<LtePhyVUeMode4*>(getParentModule()->getSubmodule("phy"))->hTemizle(CSRs, mode4Grant->getNumSubchannels(), temiz);
        if (!iyi.empty()) CSRs.swap(iyi);
    }
    int index = intuniform(0, CSRs.size()-1, 1);
''')
print("Çift ayırma yaması uygulandı.")
