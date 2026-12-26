"""Gerçek paket profili ve EB-PRS katmanı. Sıra: hibrit -> kal -> dcc-guc -> cift -> bu dosya. Eski dosyalar değişmez.
CV2X_TEL tanımsızken davranış ve kayıt aynıdır (teknik kapı arşivle satır satır karşılaştırır)."""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1]) / "src"
for f in ("Tel.h", "TelCekirdek.h"):
    shutil.copy2(HERE / f, src / f)
PHY, MAC, APP = "stack/phy/layer/LtePhyVUeMode4.cc", "stack/mac/layer/LteMacVUeMode4.cc", "apps/mode4App/Mode4App.cc"


def duzelt(rel, old, new):
    p = src / rel
    s = p.read_text()
    if s.count(old) != 1:
        raise ValueError(f"{rel}: hedef metin {s.count(old)} kez bulundu: {old[:70]!r}")
    p.write_text(s.replace(old, new, 1))


# 0. ortak
duzelt("Hibrit.h", "enum class HKol { S, WS, LA, WSLA, H, D };", "enum class HKol { S, WS, LA, WSLA, H, D, EB };")
duzelt("Hibrit.h", '        if (s=="H") return HKol::H;', '        if (s=="EB") return HKol::EB;\n        if (s=="H") return HKol::H;')
duzelt("Olcum.h", '#include "Cift.h"', '#include "Cift.h"\n#include "Tel.h"')
duzelt("Olcum.h", 'std::strcmp(olay,"CIFT")', 'std::strcmp(olay,"CIFT") && std::strcmp(olay,"TEL") && std::strcmp(olay,"TELRX") && std::strcmp(olay,"TELSCI") && std::strcmp(olay,"EBEV") && std::strcmp(olay,"AWAR2")')
duzelt("apps/alert/AlertPacket.msg", "    NeighborReading reports[];", "    NeighborReading reports[];\n    unsigned char ek[32];")

# 1. Uygulama: eski komşu ölçümü listesi gönderilmez, boyut 361 bayt kalır (190 + 11 + 32 + 128 dolgu yükü)
duzelt("CamOlcum.inc", '    if (par("reportNeighbors").boolValue()) {', '    if (!tTel() && par("reportNeighbors").boolValue()) {')
duzelt("CamOlcum.inc", "    if (gGuc()) gArac(nodeId_).duyulan[", r'''    if (tTel()) {
        tel::Alan x;
        for (int i = 0; i < tel::BOY; ++i) x[i] = cam.getEk(i);
        tAl(nodeId_, cam.getCamSource(), cam.getTreeId(), x, sample.distanceCm/100.0, sample.observedMs);
        if (tIz()) olcum("TELRX") << nodeId_ << '\t' << sample.source << '\t' << sample.sequence << '\t' << sample.distanceCm << '\n';
    } else if (gGuc()) gArac(nodeId_).duyulan[''')
duzelt("CamOlcum.inc", "    if (!hAnten()) hToplamaEkle(", "    if (tTel()) {}\n    else if (!hAnten()) hToplamaEkle(")
duzelt(APP, '            olcum("PLAN")', '            tArac(nodeId_).adres = tel::adres(id);\n            olcum("PLAN")')

# 2. PHY, gönderim: alan yayın anında doldurulur ve gerçek paketin içine yazılır
duzelt(PHY, "                hSnapAl(nodeId_, alert->getTreeId(), now);\n", r'''                if (tTel()) {
                    const auto x = tGonder(nodeId_, now);
                    auto* yuk = check_and_cast<AlertPacket*>(payload);
                    for (int i = 0; i < tel::BOY; ++i) yuk->setEk(i, x[i]);
                    olcum("TEL") << nodeId_ << '\t' << alert->getSno() << '\t' << tHex(x) << '\n';
                } else
                hSnapAl(nodeId_, alert->getTreeId(), now);
''')
# 3. PHY, alım: yalnız SCI ve veri bloğu birlikte çözülünce
duzelt(PHY, "                        app->recordLocalRadio(alert->getTreeId(), lteInfo->getSourceId(), rsrp);\n",
       "                        app->recordLocalRadio(alert->getTreeId(), lteInfo->getSourceId(), rsrp);\n"
       "                        if (tTel()) tCozuldu(nodeId_, lteInfo->getSourceId(), alert->getTreeId(), radioTxTime.inUnit(SIMTIME_MS));\n")
#    SCI tek başına çözülünce plan artık öğrenilmez
duzelt(PHY, "                    if (hLA()) {\n                        const auto& kaynak", "                    if (tIz()) olcum(\"TELSCI\") << nodeId_ << '\\t' << lteInfo->getSourceId() << '\\t' << frame->getCreationTime().inUnit(SIMTIME_MS) << '\\n';\n"
       "                    if (hLA() && !tTel()) {\n                        const auto& kaynak")

# 4. Aday listesi: aracın kendi yayın dilimi bütün kollarda dışlanır (OpenCV2X bir öncekini dışlıyordu, o da dışlı kalır)
duzelt(PHY, "    // Lookahead (Jeon vd.): başkalarının duyurduğu bir sonraki kaynak, algılamaya ek olarak dışlanır.\n", r'''    if (tTel()) {
        const auto& ha = hArac(nodeId_);
        const long simdi = NOW.inUnit(SIMTIME_MS);
        for (auto it = possibleCSRs.begin(); it != possibleCSRs.end();) {
            const long t = simdi + (it->first - sensingWindowLength) - 1 - 100;
            if (t >= 0 && ha.txZaman[t & 255] == t) it = possibleCSRs.erase(it); else ++it;
        }
    }
    if (hEB()) {
        auto secilen = hEbSec(possibleCSRs, grant, totalPossibleCSRs, sensingWindowLength);
        olcum("CSRN") << nodeId_ << '\t' << hKaydirma_ << '\t' << totalPossibleCSRs << '\t' << secilen.size() << "\t0\t0\n";
        return secilen;
    }
    // Lookahead (Jeon vd.): başkalarının duyurduğu bir sonraki kaynak, algılamaya ek olarak dışlanır.
''')
duzelt("stack/phy/layer/LtePhyVUeMode4.h", "    int hKaydirma_ = 0;", "    std::vector<std::tuple<double, int, int, bool>> hEbSec(std::unordered_map<int, std::set<int>>& possibleCSRs,\n"
       "        LteMode4SchedulingGrant* grant, int totalPossibleCSRs, int sensingWindowLength);\n    int hKaydirma_ = 0;")
duzelt(PHY, "// Lookahead son denetimi: başka bir duyuru", r'''// EB-PRS Algoritma 3: ayrılmış yerin puanı 0 (dBm ölçeğinde en kötü), öbürlerinin puanı son ölçülen S-RSSI. En düşük %20'den rastgele.
std::vector<std::tuple<double, int, int, bool>> LtePhyVUeMode4::hEbSec(std::unordered_map<int, std::set<int>>& possibleCSRs,
        LteMode4SchedulingGrant* grant, int totalPossibleCSRs, int Lw) {
    const int gl = grant->getNumSubchannels();
    const double eksi = -std::numeric_limits<double>::infinity();
    std::vector<std::tuple<double, int, int, bool>> puan;
    for (const auto& kv : possibleCSRs) {
        const int tz = translateIndex(Lw - (kv.first - pStep_));
        for (int j : kv.second) {
            bool rez = false; double lin = 0;
            for (int c = j; c < j + gl; ++c) {
                auto* sc = sensingWindow_[tz][c];
                if (sc->getReserved() && sc->getResourceReservationInterval() > 0) rez = true;
                const double v = sc->getAverageRSSI();
                if (v != eksi) lin += dBmToLinear(v);
            }
            puan.emplace_back(rez ? 0.0 : lin > 0 ? linearToDBm(lin) : -999.0, kv.first - Lw, j, rez);
        }
    }
    std::random_shuffle(puan.begin(), puan.end());
    std::stable_sort(puan.begin(), puan.end(), [](const std::tuple<double, int, int, bool>& a, const std::tuple<double, int, int, bool>& b) {return std::get<0>(a) < std::get<0>(b);});
    puan.resize(std::min(puan.size(), size_t(std::max(1L, std::lround(totalPossibleCSRs * .2)))));
    return puan;
}

// Lookahead son denetimi: başka bir duyuru''')

# 5. MAC: EB-PRS kararı paket üretilirken (Algoritma 2), sayaç bitiminde koruma olasılığı 0,8 (Tablo III)
duzelt(MAC, "            if (!hLA() && randomReReserve < probResourceKeep_)", "            if (!hLA() && randomReReserve < (hEB() ? EB_KEEP : probResourceKeep_))")
duzelt(MAC, "                    // W–S tepkisi: raporlama penceresi tamamlanmış kendi yayınları değerlendirilir.\n", r'''                    if (hEB() && tArac(nodeId_).eb.sonTx >= h.grantBasi) {      // bu rezervasyondan en az bir yayın yapılmış olmalı
                        const auto& e = tArac(nodeId_).eb;
                        const double q = tel::yenile(e.N, e.a, EB_BETA);
                        const bool degis = e.N > 0 && dblrand(1) < q;
                        olcum("EBEV") << nodeId_ << '\t' << e.sonTx << '\t' << e.N << '\t' << e.a << '\t' << q << '\t' << degis << '\n';
                        if (degis) {h.sebep = "eb"; delete schedulingGrant_; schedulingGrant_ = NULL; h.grantBasi = -1;}
                    }
                    // W–S tepkisi: raporlama penceresi tamamlanmış kendi yayınları değerlendirilir.
''')

# 6. Kimlikli ve planlayıcıdan bağımsız farkındalık: her aracın 100 ms'lik doluluk ölçüm saatinde, saniyede bir
duzelt(PHY, "    emit(cbr, cbrValue);\n    emit(cbrPscch, cbrPscchValue);\n", r'''    if (tTel()) {
        const long now = NOW.inUnit(SIMTIME_MS);
        auto& a = tArac(nodeId_);
        if (now >= (tIz() ? 2000 : 7000) && now < 21000 && inCentre(getCoord().x) && now / 1000 != a.sonFark) {
            a.sonFark = now / 1000;
            const auto& al = hArac(nodeId_).sonAlim;
            int B = 0; std::string eksik;
            for (const auto* ue : *binder_->getUeList()) {
                if (ue->id == nodeId_) continue;
                const double d = getCoord().distance(ue->phy->getCoord());
                if (d > 300) continue;
                ++B;
                auto f = al.find(ue->id);
                if (f == al.end() || now - f->second > 1000) eksik += '\t' + std::to_string(ue->id) + ':' + std::to_string(std::lround(d));
            }
            olcum("AWAR2") << nodeId_ << '\t' << B << eksik << '\n';
        }
    }
    emit(cbr, cbrValue);
    emit(cbrPscch, cbrPscchValue);
''')
print("Paket profili ve EB-PRS yaması uygulandı.")
